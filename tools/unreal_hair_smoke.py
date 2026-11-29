"""Check actual hair vertices through nods, pause, gaze, disconnect and teleport."""
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from aura.embodiment import BehaviorController,write_snapshot
from tools.unreal_body import PROJECT,installed_engine,launch_command,runtime_environment
from tools.unreal_runtime_smoke import assert_face_neck_binding


def main():
    folder=PROJECT.parent/'Saved/Aura/HairSmoke'/uuid.uuid4().hex[:10]
    folder.mkdir(parents=True)
    controller=BehaviorController()
    samples=[]
    checks=[]
    command=launch_command(installed_engine(),True)+[
        '-Unattended','-RenderOffscreen','-AuraDesktop','-AuraCaptureOnly','-AuraPortrait',
        '-AuraPreviewImage','-AuraHairPreview','-AuraTelemetry','-AuraWardrobeStudy=V11',
        '-AuraHairStudy=V14','-AuraFaceStudy=V11','-AuraSkinStudy=V14','-AuraTattooStudy=V10',
        f'-AuraDataDir={folder}','-abslog='+str(folder/'renderer.log')]
    with (folder/'console.log').open('w') as output:
        process=subprocess.Popen(command,env=runtime_environment(),stdout=output,stderr=subprocess.STDOUT)

        def state():
            try:
                return json.loads((folder/'hair-status.json').read_text())
            except (OSError,json.JSONDecodeError):
                # Windows briefly locks the status file while UE replaces its
                # contents. Retry on the next frame, as for an incomplete JSON.
                return None

        def pump(seconds,feed=True,mouth=0):
            deadline=time.monotonic()+seconds
            phase=[]
            while time.monotonic()<deadline:
                if process.poll() is not None:
                    raise RuntimeError('Renderer exited: '+str(process.returncode))
                if feed:
                    snap=controller.snapshot()
                    snap['mouth_open']=0 if controller.paused else mouth
                    if mouth:snap['mode']='speaking'
                    write_snapshot(folder/'behavior.json',snap)
                    controller.tick(1/30)
                sample=state()
                if sample:
                    samples.append(sample);phase.append(sample)
                time.sleep(1/30)
            return phase

        def cue(action,**params):
            result=controller.apply(dict(version=1,id=uuid.uuid4().hex,action=action,params=params))
            assert result=='accepted',(action,result)

        try:
            deadline=time.monotonic()+180
            while time.monotonic()<deadline:
                pump(.2)
                ready=state()
                if ready and ready['available'] and (folder/'appearance-preview.png').exists():break
            else:raise RuntimeError('Hair renderer did not become ready')
            log=(folder/'renderer.log').read_text(errors='replace')
            assert 'Default Material will be used in game' not in log
            assert 'SM_StealthHair_V14 attached to head' in log
            assert 'uses M_StealthSkin_V14' in log and 'uses M_StrikerTattooSkin_V10' in log
            assert_face_neck_binding(log)
            checks.append('split_collar_follows_face_without_independent_animation')
            assert ready['vertices']>=28752 and ready['pinned_vertices']>=8880
            checks.append('moving_mesh_and_original_materials_loaded')
            quiet=pump(1)
            assert all(s['root_offset_cm']==0 for s in quiet)
            checks.append('scalp_and_roots_pinned_in_live_mesh')
            cue('gesture',name='nod',duration_s=3)
            nod=pump(1.3,mouth=.7)
            assert max(s['max_tip_offset_cm'] for s in nod)>.015,'No visible tip response to head motion'
            checks.append('head_nod_drives_rendered_hair_tips')
            cue('pause')
            pump(.3)
            held=pump(.6)
            assert all(s['paused'] for s in held)
            assert max(s['signature'] for s in held)-min(s['signature'] for s in held)<.00001
            checks.append('pause_holds_actual_hair_vertices')
            cue('resume')
            resumed=pump(.8)
            assert all(s['max_tip_offset_cm']<=.65001 for s in resumed)
            checks.append('resume_has_no_unbounded_impulse')
            cue('idle')
            for y in (-120,120,0):
                cue('look_at',x=180,y=y,z=165)
                turn=pump(1)
                assert max(s['max_tip_offset_cm'] for s in turn)>.005
            checks.append('gaze_turns_drive_secondary_motion')
            resets=turn[-1]['resets']
            controller.position=[400.,0.];controller.target=list(controller.position)
            teleported=pump(.7)
            assert teleported[-1]['resets']>resets
            assert max(s['max_tip_offset_cm'] for s in teleported)<=.65001
            checks.append('teleport_resets_without_hair_explosion')
            controller.position=[0.,0.];controller.target=list(controller.position)
            pump(.7)
            disconnected=pump(2.5,feed=False)
            assert not disconnected[-1]['connected'] and disconnected[-1]['max_tip_offset_cm']==0
            checks.append('disconnect_restores_authored_hair')
            controller=BehaviorController()
            reconnected=pump(.8)
            assert reconnected[-1]['connected'] and reconnected[-1]['available']
            checks.append('new_producer_reconnects_hair_motion')
            assert all(s['max_tip_offset_cm']<=.65001 and s['root_offset_cm']==0 for s in samples)
            checks.append('all_sampled_vertices_respect_tip_bound_and_root_pin')
            report=dict(result='passed',checks=checks,folder=str(folder),samples=len(samples),
                peak_tip_offset_cm=max(s['max_tip_offset_cm'] for s in samples),
                mean_update_us=statistics.mean(s['update_us'] for s in samples if s['available']),
                vertices=ready['vertices'],pinned_vertices=ready['pinned_vertices'],
                limits='Synthetic head/mouth input. Bounded secondary motion; no hair collision or live voice claim.')
            (folder/'report.json').write_text(json.dumps(report,indent=2))
            print(json.dumps(report,indent=2),flush=True)
        finally:
            (folder/'hair-samples.json').write_text(json.dumps(samples))
            process.terminate();process.wait(timeout=20)


if __name__=='__main__':
    main()
