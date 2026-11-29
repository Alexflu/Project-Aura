"""Check the desktop conversation adapter against real evaluated Unreal poses.

Transport state and speaker levels are synthetic; no microphone, call, or live
chat is opened. The normal DesktopControls.voice_snapshot path generates every
behavior frame, so a passing unit-only gesture generator is not sufficient.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aura.embodied_speech import EmbodiedSpeech
from aura.embodiment import write_snapshot
from aura.wardrobe import WardrobeClient
from tools.unreal_body import PROJECT, installed_engine, launch_command, runtime_environment
from tools.unreal_desktop import DesktopControls
from tools.unreal_runtime_smoke import assert_face_neck_binding, read_samples, rotation_distance


class SilentPlayback:
    state = "idle"

    def poll(self):
        return 0.0

    def stop(self):
        self.state = "idle"


def make_host():
    """Use the real host method without constructing windows or opening devices."""
    host = DesktopControls.__new__(DesktopControls)
    host.bridge = EmbodiedSpeech(SilentPlayback())
    host.ready, host.level = True, 0.0
    host.indicator_state = "standby"
    host.follow_voice = SimpleNamespace(get=lambda: True)
    host.voice_follow = SimpleNamespace(level=lambda: host.level, reset=lambda: None, error="")
    service = SimpleNamespace(closed=False, error=None, heartbeat=time.monotonic(),
        wake_connection_lost=False, active=False, starting=False,
        browser_connected=True, browser_mic=True, task_busy=False)
    host.chat = SimpleNamespace(voice_service=service, client=object(),
        thread_id="synthetic-conversation", busy=False, connecting=False,
        voice_active=lambda: service.active or service.starting,
        voice_level=lambda: host.level)
    return host


def complete_samples(path):
    try:
        return read_samples(path)
    except (OSError, json.JSONDecodeError):
        # The native telemetry writer may hold the file briefly on Windows.
        return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preview", action="store_true",
                        help="Also record the native renderer's bounded conversation-frame preview")
    parser.add_argument("--full-body", action="store_true",
                        help="Include the hand and grounded stance in the optional preview")
    args = parser.parse_args()
    folder = PROJECT.parent / "Saved/Aura/ConversationSmoke" / uuid.uuid4().hex[:10]
    folder.mkdir(parents=True)
    host = make_host()
    wardrobe = WardrobeClient(folder)
    behavior_path = folder / "behavior.json"
    body_path = folder / "runtime.jsonl"
    face_path = folder / "metahuman-runtime.jsonl"
    inputs, phases, checks = [], {}, []
    command = launch_command(installed_engine(), True) + [
        "-Unattended", "-RenderOffscreen", "-AuraDesktop", "-AuraCaptureOnly",
        "-AuraPreviewImage", "-AuraTelemetry", "-AuraWardrobeStudy=V11",
        "-AuraFaceStudy=V11", "-AuraHairStudy=V14", "-AuraSkinStudy=V14", "-AuraTattooStudy=V10",
        f"-AuraDataDir={folder}", "-abslog=" + str(folder / "renderer.log")]
    if args.preview:
        command.append("-AuraConversationPreview")
    if not args.full_body:
        command.append("-AuraBust")

    with (folder / "console.log").open("w") as output:
        process = subprocess.Popen(command, env=runtime_environment(), stdout=output, stderr=subprocess.STDOUT)

        def status(name):
            try:
                return json.loads((folder / (name + ".json")).read_text())
            except (OSError, json.JSONDecodeError):
                return None

        def pump(name, seconds, level=0.0, feed=True):
            start_body = len(complete_samples(body_path))
            start_face = len(complete_samples(face_path))
            start = time.monotonic()
            frames, cloth, observations = [], [], []
            observe_at = start
            while time.monotonic() - start < seconds:
                if process.poll() is not None:
                    raise RuntimeError("Conversation renderer exited: " + str(process.returncode))
                host.level = level(time.monotonic()-start) if callable(level) else level
                host.chat.voice_service.heartbeat = time.monotonic()
                if feed:
                    snapshot = host.voice_snapshot(1/30)
                    expected = 0 if host.bridge.behavior.paused else host.level
                    assert snapshot["mouth_open"] == expected, "Conversation animation changed the audio level"
                    write_snapshot(behavior_path, snapshot)
                    frames.append(snapshot)
                    inputs.append(dict(phase=name, expected_mouth=expected, **snapshot))
                state = wardrobe.status()
                if state:
                    cloth.append(state)
                if name == "sustained_speech" and time.monotonic() >= observe_at:
                    body, face = complete_samples(body_path), complete_samples(face_path)
                    if body and face:
                        observations.append(dict(gesture=body[-1]["gesture"],
                            wrist_z=face[-1]["wrist_z"],
                            body_time=body[-1]["elapsed_s"], face_time=face[-1]["elapsed_s"]))
                    observe_at = time.monotonic()+.12
                time.sleep(1/30)
            phase = dict(input=frames, body=complete_samples(body_path)[start_body:],
                         face=complete_samples(face_path)[start_face:], wardrobe=cloth,
                         observations=observations)
            phases.setdefault(name, []).append(phase)
            return phase

        def pose(phase, stream="body"):
            values = phase[stream]
            assert values, "No native " + stream + " samples"
            return values

        try:
            deadline = time.monotonic() + 180
            while time.monotonic() < deadline:
                pump("loading", .2)
                ready = status("hair-status")
                state = wardrobe.status()
                if (ready and ready["available"] and state and state["available"] and
                        complete_samples(face_path) and (folder / "appearance-preview.png").exists()):
                    break
            else:
                raise RuntimeError("Conversation renderer did not become ready")
            log = (folder / "renderer.log").read_text(errors="replace")
            assert "Default Material will be used in game" not in log
            for marker in ("SK_StealthFace_V11; facial rig retained", "SM_StealthHair_V14 attached to head",
                           "uses M_StealthSkin_V14", "uses M_StrikerTattooSkin_V10",
                           "selected eye material MI_StealthEye_L_V4",
                           "selected eye material MI_StealthEye_R_V4", "bounded secondary motion ready"):
                assert marker in log, "Appearance fallback: " + marker
            assert_face_neck_binding(log)
            checks.append("split_collar_follows_face_without_independent_animation")
            materials = {
                "SK_StrikerSurface_V11": {1:"M_StrikerAngularPanels_V10", 2:"M_StrikerCropLeather_V10",
                                         3:"M_StrikerAngularPanels_V10", 4:"M_StrikerBrushedMetal_V8"},
                "SK_StrikerDetails_V11": {1:"M_StrikerAngularPanels_V10", 2:"M_StrikerCropLeather_V10",
                                         3:"M_StrikerVioletTrim_V8", 4:"M_StrikerBrushedMetal_V8"},
            }
            assert all(f"garment {mesh} material {slot}: {material}" in log
                       for mesh, slots in materials.items() for slot, material in slots.items())
            assert state["cloth_physics"] and state["cloth_particles"] == 714 and state["cloth_colliders"] >= 8
            checks.append("current_appearance_moving_hair_transformations_and_cloth_loaded")

            quiet = pump("standby_baseline", 1)
            assert all(s["mode"] == "idle" and s["gesture"] == "none" for s in quiet["input"])
            assert all(s["jaw_curve"] == 0 for s in pose(quiet, "face"))
            checks.append("standby_does_not_claim_listening_or_animate_speech")

            host.chat.voice_service.active = True
            host.indicator_state = "listening"
            listening = pump("listening", 4.6)
            body, face = pose(listening), pose(listening, "face")
            assert all(s["mode"] == "listening" and s["mouth_open"] == 0 for s in listening["input"])
            assert max(s["attentive_weight"] for s in body) > .8
            assert max(s["nod_weight"] for s in body) > .4
            assert max(rotation_distance(body[0]["head_local_rotation"], s["head_local_rotation"]) for s in body) > 3
            assert max(s["browRaiseOuterL"] for s in face) > .10
            checks += ["live_listening_signal_drives_attentive_pose_and_face",
                       "conversation_nod_changes_actual_head_rotation"]

            host.chat.busy = True
            thinking = pump("thinking", 2)
            body, face = pose(thinking), pose(thinking, "face")
            assert all(s["mode"] == "idle" and s["gesture"] == "none" for s in thinking["input"])
            assert abs(body[-1]["head_yaw"] - pose(listening)[-1]["head_yaw"]) > 2
            # Eyes lead the turn, then return toward center as the head catches
            # up. Check the excursion, not just the settled final eye rotation.
            assert max(rotation_distance(s["FACIAL_L_Eye"], pose(listening, "face")[-1]["FACIAL_L_Eye"])
                       for s in face) > .3
            assert face[-1]["browRaiseOuterL"] > .15
            checks.append("thinking_signal_moves_actual_gaze_and_brow_without_invented_speech")

            host.chat.busy = False
            voiced = pump("speaking", 1.3, .72)
            assert all(s["mouth_open"] == .72 and s["mode"] == "speaking" for s in voiced["input"])
            loud_jaw = pose(voiced, "face")[-1]["jaw_curve"]
            assert .35 < loud_jaw < .58
            gap = pump("short_speech_gap", .3)
            assert all(s["mouth_open"] == 0 and s["mode"] == "speaking" for s in gap["input"])
            assert pose(gap, "face")[-1]["jaw_curve"] < loud_jaw * .25
            silent = pump("sentence_pause", 1)
            assert silent["input"][-1]["mode"] == "listening"
            assert pose(silent, "face")[-1]["jaw_curve"] == 0
            checks.append("audio_mouth_is_exact_while_gesture_state_bridges_only_short_gaps")

            sustained = pump("sustained_speech", 17.8, .64)
            assert any(s["gesture"] == "explain" for s in sustained["input"]), "Host never chose an explanatory gesture"
            assert any(s["gesture"] == "explain" for s in pose(sustained)), "Native receiver rejected explanatory gesture"
            baseline_wrist = sum(s["wrist_z"] for s in pose(silent, "face")[-3:])/3
            explanatory = [s["wrist_z"] for s in sustained["observations"] if s["gesture"] == "explain"]
            assert explanatory and max(abs(z-baseline_wrist) for z in explanatory) > 1.0, "Explanatory gesture did not move the actual wrist"
            assert all(s["mouth_open"] == .64 for s in sustained["input"])
            checks.append("sustained_speech_triggers_visible_explanatory_hand_pose_without_changing_audio")

            # Outfit requests remain a separate channel while the normal voice
            # host continues producing conversational pose and mouth snapshots.
            for target in ("mantle", "stealth"):
                assert wardrobe.request(target, host.bridge.behavior.session)
                deadline = time.monotonic() + 12
                observed = []
                while time.monotonic() < deadline:
                    phase = pump("outfit_" + target, .25, .63)
                    observed.extend(phase["wardrobe"])
                    state = wardrobe.status()
                    if state and state["outfit"] == target and not state["transitioning"] and not wardrobe.pending:
                        break
                else:
                    raise AssertionError("Conversation interrupted outfit change to " + target)
                assert any(s["transitioning"] for s in observed)
                assert state["cloth_physics"] and state["cloth_particles"] == 714
                assert complete_samples(face_path)[-1]["jaw_curve"] > .25
            checks.append("both_outfit_transitions_complete_during_conversational_speech")

            host.chat.voice_service.active = False
            host.indicator_state = "standby"
            standby = pump("return_to_standby", 1.5)
            assert all(s["mode"] == "idle" and s["gesture"] == "none" and
                       s["expression"] == "neutral" for s in standby["input"])
            assert pose(standby)[-1]["attentive_weight"] < .02
            assert pose(standby, "face")[-1]["browRaiseOuterL"] < .001
            assert pose(standby, "face")[-1]["jaw_curve"] == 0
            checks.append("ending_call_clears_conversation_pose_without_fake_listening")

            host.chat.voice_service.active = True
            host.indicator_state = "listening"
            pump("listening_before_pause", 1)
            host.bridge.pause()
            paused = pump("paused", 1, .7)
            held = pose(paused)[-4:]
            assert all(s["paused"] for s in held)
            assert rotation_distance(held[0]["head_local_rotation"], held[-1]["head_local_rotation"]) < .1
            assert all(s["jaw_curve"] == 0 and s["browRaiseOuterL"] == 0 for s in pose(paused, "face")[-3:])
            host.bridge.behavior.paused = False
            resumed = pump("resumed_listening", 1)
            assert pose(resumed)[-1]["attentive_weight"] > .8
            assert pose(resumed, "face")[-1]["browRaiseOuterL"] > .08
            checks.append("pause_holds_pose_closes_mouth_and_resume_restores_attention")

            disconnected = pump("producer_disconnect", 2.6, feed=False)
            assert not pose(disconnected)[-1]["connected"]
            assert pose(disconnected, "face")[-1]["jaw_curve"] == 0
            assert pose(disconnected, "face")[-1]["browRaiseOuterL"] == 0
            host = make_host()
            host.chat.voice_service.active = True
            host.indicator_state = "listening"
            reconnected = pump("new_producer", 1.3)
            assert pose(reconnected)[-1]["connected"]
            assert pose(reconnected, "face")[-1]["browRaiseOuterL"] > .08
            checks.append("producer_loss_and_new_session_preserve_native_recovery")

            all_body, all_face = complete_samples(body_path), complete_samples(face_path)
            assert max(s["elapsed_s"] for s in all_body) < 115, "Test exceeded bounded native telemetry"
            assert all(s["x"] == 0 and s["y"] == 0 for s in all_body)
            assert all("SK_StealthFace_V11" in s["face_asset"] and s["face_style_curve"] > .99 for s in all_face)
            hair = status("hair-status")
            assert hair and hair["available"] and hair["connected"] and hair["root_offset_cm"] == 0
            assert hair["max_tip_offset_cm"] <= .65001
            checks.append("conversation_keeps_root_grounded_face_style_and_bounded_hair")
            report = dict(result="passed", checks=checks, folder=str(folder),
                host_path="DesktopControls.voice_snapshot", input_frames=len(inputs),
                native_body_samples=len(all_body), native_face_samples=len(all_face),
                duration_s=all_body[-1]["elapsed_s"],
                limits="Real evaluated renderer poses from synthetic transport state and speaker levels; no live microphone, call or AI conversation. Sampled body proxies are not an all-pose cloth guarantee.")
            (folder / "report.json").write_text(json.dumps(report, indent=2))
            print(json.dumps(report, indent=2), flush=True)
        finally:
            (folder / "conversation-inputs.json").write_text(json.dumps(inputs))
            (folder / "conversation-phases.json").write_text(json.dumps(phases))
            if process.poll() is None:
                process.terminate()
            process.wait(timeout=20)


if __name__ == "__main__":
    main()
