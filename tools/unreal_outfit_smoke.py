"""Exercise the real outfit renderer alongside independent mouth/idle input."""
import json
from pathlib import Path
import subprocess
import statistics
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aura.embodiment import BehaviorController, write_snapshot
from aura.wardrobe import WardrobeClient
from tools.unreal_body import PROJECT, installed_engine, launch_command, runtime_environment
from tools.unreal_runtime_smoke import assert_face_neck_binding, read_samples


def main():
    folder = PROJECT.parent / 'Saved/Aura/OutfitSmoke' / uuid.uuid4().hex[:10]
    folder.mkdir(parents=True)
    controller = BehaviorController()
    client = WardrobeClient(folder)
    states = []
    checks = []
    # A leftover request and behavior snapshot must not replay on startup.
    write_snapshot(folder/'wardrobe-request.json', dict(version=1, id='leftover', session=controller.session, target='mantle'))
    command = launch_command(installed_engine(), True) + ['-Unattended', '-RenderOffscreen', '-AuraDesktop',
        '-AuraCaptureOnly', '-AuraPreviewImage', '-AuraTransformationPreview', '-AuraClothPreview',
        '-AuraWardrobeStudy=V11', '-AuraHairStudy=V14', '-AuraFaceStudy=V11', '-AuraSkinStudy=V14',
        '-AuraTattooStudy=V10', '-AuraTelemetry', f'-AuraDataDir={folder}',
        '-abslog='+str(folder/'renderer.log')]
    with (folder/'console.log').open('w') as output:
        process = subprocess.Popen(command, env=runtime_environment(), stdout=output, stderr=subprocess.STDOUT)
        def pump(seconds, level=0, feed=True):
            until = time.monotonic()+seconds
            while time.monotonic() < until:
                if process.poll() is not None:
                    raise RuntimeError('Renderer exited: '+str(process.returncode))
                if feed:
                    snap = controller.snapshot()
                    snap.update(mouth_open=0 if controller.paused else level, mode='speaking' if level else 'idle')
                    write_snapshot(folder/'behavior.json', snap)
                    controller.tick(1/30)
                state = client.status()
                if state: states.append(state)
                time.sleep(1/30)
            return client.status()

        def wait_complete(expected, level=0):
            deadline = time.monotonic()+12
            while time.monotonic() < deadline:
                state = pump(.1, level)
                if state and state['outfit'] == expected and not state['transitioning'] and not client.pending:
                    return state
            raise AssertionError('Transformation did not finish: '+str(client.status()))

        try:
            deadline = time.monotonic()+180
            while time.monotonic() < deadline:
                state = pump(.25)
                if state and state['available'] and (folder/'appearance-preview.png').exists(): break
            else: raise RuntimeError('No ready transformation renderer: '+str(client.status()))
            render_log=(folder/'renderer.log').read_text(errors='replace')
            assert 'Default Material will be used in game' not in render_log
            assert 'SM_StealthHair_V14 attached to head' in render_log
            assert 'omitted eyebrow groom for illustrated skin' in render_log
            assert 'bounded secondary motion ready' in render_log
            assert 'uses M_StealthSkin_V14' in render_log
            assert 'uses M_StrikerTattooSkin_V10' in render_log
            assert_face_neck_binding(render_log)
            checks.append('split_collar_follows_face_without_independent_animation')
            materials = {
                'SK_StrikerSurface_V11': {1:'M_StrikerAngularPanels_V10', 2:'M_StrikerCropLeather_V10',
                                       3:'M_StrikerAngularPanels_V10', 4:'M_StrikerBrushedMetal_V8'},
                'SK_StrikerDetails_V11': {1:'M_StrikerAngularPanels_V10', 2:'M_StrikerCropLeather_V10',
                                       3:'M_StrikerVioletTrim_V8', 4:'M_StrikerBrushedMetal_V8'},
            }
            assert all(f'garment {mesh} material {slot}: {material}' in render_log
                       for mesh, slots in materials.items() for slot, material in slots.items())
            assert all('selected eye material MI_StealthEye_'+side+'_V4' in render_log for side in ('L','R'))
            checks.append('refined_hair_and_materials_loaded_without_shader_fallback')
            assert state['outfit'] == 'stealth' and state['serial'] == 0 and state['visible_parts'] == 0
            checks.append('leftover_request_ignored')
            assert state['geometry_version'] == 2 and state['deforming_vertices'] > 1500
            assert state['cloth_physics'] and state['cloth_particles'] == 714 and state['cloth_colliders'] >= 8
            checks.append('subdivided_deforming_garments_loaded')
            checks.append('physical_cloth_and_fitted_body_colliders_loaded')
            quiet = read_samples(folder/'metahuman-runtime.jsonl')
            assert quiet and all(s['jaw_curve'] == 0 for s in quiet)
            assert all('SK_StealthFace_V11' in s['face_asset'] and s['face_style_curve'] > .99 for s in quiet)
            checks += ['silent_mouth_closed', 'styled_face_preserved']
            assert client.request('mantle', controller.session)
            state = pump(.85, .8)
            assert state['transitioning'] and state['serial'] == 1
            # A competing request cannot restart or reverse the active animation.
            write_snapshot(folder/'wardrobe-request.json', dict(version=1, id='busy', session=controller.session, target='stealth'))
            state = pump(.15, .8)
            assert state['result'] == 'rejected' and state['target'] == 'mantle' and state['serial'] == 1
            checks.append('busy_request_rejected_without_restart')
            controller.paused = True
            before = pump(.3)
            after = pump(.4)
            assert before['transitioning'] and abs(before['progress']-after['progress']) < .001
            assert before['cloth_clock'] == after['cloth_clock']
            assert abs(before['deformation_signature']-after['deformation_signature']) < .001
            checks.append('pause_freezes_transformation')
            checks.append('pause_freezes_actual_fabric_vertices')
            controller.paused = False
            state = wait_complete('mantle', .8)
            assert state['visible_parts'] == 7 and state['assembly'] == 1
            assert state['max_deformation_cm'] < 25
            checks.append('mantle_fully_assembled')
            before_flutter = state['deformation_signature']
            flutter = pump(.5,.8)
            assert abs(flutter['deformation_signature']-before_flutter) > .01
            checks.append('subtle_secondary_fabric_motion')
            meta = read_samples(folder/'metahuman-runtime.jsonl')
            assert max(s['jaw_curve'] for s in meta) > .4 and max(s['jaw_curve'] for s in meta) <= .5801
            assert max(s['jaw_rotation_degrees'] for s in meta)-min(s['jaw_rotation_degrees'] for s in meta) > 5
            assert max(s['eyeBlinkL'] for s in meta) > .5
            checks += ['mouth_articulates_during_transform', 'blink_preserved']
            pump(.6)
            assert read_samples(folder/'metahuman-runtime.jsonl')[-1]['jaw_curve'] == 0
            assert client.request('stealth', controller.session)
            reverse_request = json.loads((folder/'wardrobe-request.json').read_text())
            state = wait_complete('stealth')
            assert state['visible_parts'] == 0 and state['assembly'] == 0
            checks.append('reverse_removes_all_modules')
            write_snapshot(folder/'wardrobe-request.json', reverse_request)
            state = pump(.4)
            assert state['serial'] == 2 and not state['transitioning']
            checks.append('duplicate_request_ignored')
            write_snapshot(folder/'wardrobe-request.json', dict(version=1, id='wrong-session', session='old', target='mantle'))
            state = pump(.3)
            assert state['result'] == 'rejected' and state['serial'] == 2
            checks.append('stale_session_rejected')
            assert client.request('mantle', controller.session)
            pump(.6)
            state = pump(1.7, feed=False)
            assert not state['transitioning'] and state['outfit'] == 'stealth' and state['visible_parts'] == 0
            checks.append('disconnect_restores_last_complete_outfit')
            controller = BehaviorController()
            pump(.7)
            assert client.request('mantle', controller.session)
            state = wait_complete('mantle')
            pump(.3)
            checks.append('reconnect_can_transform_again')
            assert {s['phase'] for s in states} >= {'idle','charge','unfold','reveal','settle'}
            rig = read_samples(folder/'runtime.jsonl')
            idle = [s for s in rig if s['connected'] and not s['paused'] and s['mode'] == 'idle']
            assert max(s['head_local_rotation_degrees'] for s in idle)-min(s['head_local_rotation_degrees'] for s in idle) > .1
            assert max(s['x'] for s in rig)-min(s['x'] for s in rig) < .01
            checks += ['all_transformation_phases', 'idle_head_motion_and_grounded_root']
            assert max(s['max_deformation_cm'] for s in states) > 20
            checks.append('continuous_shape_changes_in_rendered_mesh')
            # Exercise actual limb movement and a recovery from a large stage
            # relocation. This uses the same semantic input as ordinary gestures.
            movement_start=len(states)
            controller.apply(dict(version=1,id='cloth-wave',action='gesture',params=dict(name='wave',duration_s=3)))
            pump(3.4,.7)
            controller.apply(dict(version=1,id='cloth-walk',action='walk_to',params=dict(x=100,y=0)))
            pump(3.5)
            moving=states[movement_start:]
            assert moving and max(s['cloth_contacts'] for s in moving)>0
            assert max(s['cloth_max_penetration_cm'] for s in states)<.1
            assert max(s['cloth_mean_speed'] for s in moving)>1
            assert all(s['cloth_substeps'] <= 6 for s in states)
            checks += ['body_contacts_during_wave_and_walk','render_vertices_outside_body_proxies','physical_inertia_and_bounded_substeps']
            prior_resets=client.status()['cloth_resets']
            controller.position=[400.,0.];controller.target=list(controller.position)
            state=pump(.5)
            assert state['cloth_resets']>prior_resets and state['cloth_max_offset_cm']<30
            checks.append('teleport_recovers_without_cloth_explosion')
            controller.position=[0.,0.];controller.target=list(controller.position)
            state=pump(.6)
            report = dict(result='passed', checks=checks, final=state, folder=str(folder),
                          frames=len(list(folder.glob('outfit-*.png'))),
                          deforming_vertices=state['deforming_vertices'],
                          deformation_mean_us=statistics.mean(s['deformation_us'] for s in states if s['visible_parts']),
                          deformation_peak_cm=max(s['max_deformation_cm'] for s in states),
                          cloth_colliders=state['cloth_colliders'],
                          max_body_proxy_penetration_cm=max(s['cloth_max_penetration_cm'] for s in states),
                          limits='Real renderer with synthetic mouth input and fitted body collision proxies. No live ChatGPT call, cloth self-collision or arbitrary extreme-pose guarantee.')
            (folder/'report.json').write_text(json.dumps(report, indent=2))
            print(json.dumps(report, indent=2), flush=True)
        finally:
            (folder/'wardrobe-samples.json').write_text(json.dumps(states))
            process.terminate()
            process.wait(timeout=20)


if __name__ == '__main__':
    main()
