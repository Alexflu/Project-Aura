"""Launch the real Unreal stage and check its receiver/rig telemetry end to end."""
import argparse
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys
import time
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aura.embodiment import BehaviorController, write_snapshot
from tools.skeleton_zero import load_timeline, replay
from tools.unreal_body import PROJECT, ROOT, launch_command, runtime_environment


def read_samples(path):
    if not path.exists():
        return []
    # Only complete lines: the renderer may still be appending its next sample.
    for attempt in range(6):
        try:
            text = path.read_text(encoding="utf-8")
            break
        except PermissionError:
            # Unreal briefly opens the telemetry file exclusively on Windows.
            # Retry that sharing race; a persistent failure must still fail QA.
            if attempt == 5:
                raise
            time.sleep(.01)
    return [json.loads(line) for line in text.splitlines(keepends=True) if line.endswith("\n")]


def rotation_distance(a, b):
    return math.degrees(2 * math.acos(min(1, abs(sum(x * y for x, y in zip(a, b))))))


def assert_face_neck_binding(log):
    """Check the actual registered V11 follower, not just asset availability."""
    assert ("face garment SK_StrikerNeck_V11 follows Face (875 bones); "
            "independent animation disabled") in log, "Neck did not bind to the evaluated Face rig"
    assert "Aura wardrobe: fitted 3 garment parts" in log, "Split outfit did not finish loading"
    materials = ("M_StrikerSkinV6", "M_StrikerAngularPanels_V10", "M_StrikerCollarLeather_V11",
                 "M_StrikerVioletTrim_V8", "M_StrikerBrushedMetal_V8")
    for slot, material in enumerate(materials):
        assert f"garment SK_StrikerNeck_V11 material {slot}: {material}" in log, "Neck material fallback"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine-root", type=Path, required=True)
    parser.add_argument("--metahuman", action="store_true")
    parser.add_argument("--offscreen", action="store_true", help="Render without opening a stage window")
    parser.add_argument("--illustrated-study", action="store_true", help="Check the local face shape and solid swept hair")
    parser.add_argument("--face-study", choices=("V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10", "V11"), help="Check a separate facial shape before activating it")
    parser.add_argument("--skin-study", choices=("V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10", "V11", "V12", "V13", "V14"), help="Check a separate face material")
    parser.add_argument("--hair-study", choices=("V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10", "V11", "V12", "V13", "V14"), help="Check a separate head-attached hairstyle")
    parser.add_argument("--tattoo-version", choices=("V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10"), help="Check a versioned ink material")
    parser.add_argument("--tattoo-study", action="store_true", help="Check the local skin-bound ink material")
    parser.add_argument("--wardrobe-study", choices=("V1", "V2", "V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10", "V11"), help="Check a local fitted outfit before activating it")
    parser.add_argument("--rebuild-retarget-cache", action="store_true", help="Development comparison: rebuild skeleton mappings every frame")
    parser.add_argument("--performance-seconds", type=int, default=0, choices=range(0, 61), metavar="0..60",
                        help="Additional connected idle measurement after behavior checks")
    args = parser.parse_args()
    folder = PROJECT.parent / "Saved/Aura/Smoke" / uuid.uuid4().hex[:10]
    folder.mkdir(parents=True)
    snapshot = folder / "behavior.json"
    telemetry = folder / "runtime.jsonl"
    controller = BehaviorController()
    controller.apply({"version": 1, "id": "stale-speech", "action": "speak", "params": {"duration_s": 10}})
    write_snapshot(snapshot, controller.snapshot())
    command = launch_command(args.engine_root, args.metahuman) + ["-Unattended", "-AuraTelemetry",
        f"-AuraDataDir={folder}", "-abslog=" + str(folder / "renderer.log")]
    if args.rebuild_retarget_cache:
        command.append("-AuraRebuildRetargetCache")
    if args.offscreen:
        command.append("-RenderOffscreen")
    if args.illustrated_study:
        command.append("-AuraIllustratedStudy")
    if args.face_study:
        command.append(f"-AuraFaceStudy={args.face_study}")
    if args.skin_study:
        command.append(f"-AuraSkinStudy={args.skin_study}")
    if args.hair_study:
        command.append(f"-AuraHairStudy={args.hair_study}")
    if args.tattoo_version:
        command.append(f"-AuraTattooStudy={args.tattoo_version}")
    elif args.tattoo_study:
        command.append("-AuraTattooStudy")
    if args.wardrobe_study:
        command.append(f"-AuraWardrobeStudy={args.wardrobe_study}")
    process = subprocess.Popen(command, env=runtime_environment())
    try:
        deadline = time.monotonic() + 180
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError(f"Unreal exited with {process.returncode}; inspect Saved/Logs")
            samples = read_samples(telemetry)
            if samples and samples[-1]["rig_ready"] and samples[-1]["elapsed_s"] >= 2:
                break
            time.sleep(.25)
        else:
            raise RuntimeError("No ready skeletal rig within 180 seconds; inspect Saved/Logs")
        assert not any(s["connected"] or s["mouth"] for s in samples), "Static leftover snapshot animated"
        print("PASS static leftover snapshot is ignored; real skeletal mesh loaded", flush=True)
        # A quiet connected companion moves gently without opening the mouth or
        # translating across the desktop. Inspect actual evaluated head bones.
        idle_start = len(samples)
        idle = BehaviorController()
        for _ in range(180):
            write_snapshot(snapshot, idle.snapshot())
            idle.tick(1 / 30)
            time.sleep(1 / 30)
        quiet = [s for s in read_samples(telemetry)[idle_start:] if s["connected"]]
        assert len(quiet) > 10
        assert all(s["mouth"] == 0 for s in quiet), "Idle invented speech"
        assert max(s["x"] for s in quiet) - min(s["x"] for s in quiet) < .01, "Idle translated root"
        assert max(s["head_local_rotation_degrees"] for s in quiet) - min(s["head_local_rotation_degrees"] for s in quiet) > .1, "Idle head stayed rigid"
        replay(load_timeline(ROOT / "examples/skeleton-zero/timeline.json"), snapshot)
        time.sleep(1.5)
        samples = read_samples(telemetry)
        assert all(s["rig_ready"] and s["bones"] > 20 for s in samples)
        assert all(s["authored_motion"] for s in samples), "Authored clips did not load; fallback is not a pass"
        assert all(s["authored_pose_applied"] for s in samples), "Authored pose was not applied"
        # Timeline starts after stage startup; select pause by state rather than its wall time.
        paused = [s for s in samples if s["paused"] and s["connected"]]
        assert len(paused) >= 3
        for key in ("idle_clip_time", "walk_clip_time", "left_foot_z", "right_hand_z", "head_local_rotation_degrees"):
            assert max(s[key] for s in paused) - min(s[key] for s in paused) < .01, f"Paused authored motion advanced: {key}"
        assert {s["mode"] for s in samples} >= {"idle", "listening", "speaking"}
        assert any(s["wave_weight"] > .7 for s in samples), "No skeletal wave response"
        assert max(s["right_hand_z"] for s in samples) - min(s["right_hand_z"] for s in samples) > 30, "Wrist bone did not move"
        assert max(s["left_foot_z"] for s in samples) - min(s["left_foot_z"] for s in samples) > 3, "Foot bone did not move"
        assert any(abs(s["head_yaw"]) > 15 for s in samples), "No gaze response"
        assert max(s["x"] for s in samples) > 180, "No stage movement"
        assert any(s["mouth"] > .1 for s in samples), "No synthetic speech cue"
        assert not samples[-1]["connected"] and samples[-1]["mouth"] == 0, "Stale producer did not idle"
        assert abs(samples[-1]["x"] - samples[-3]["x"]) < .01, "Stale producer did not hold position"
        # Reconnect, then corrupt input during active motion/speech.
        controller = BehaviorController()
        controller.apply({"version": 1, "id": "move", "action": "walk_to", "params": {"x": 400, "y": 0}})
        controller.apply({"version": 1, "id": "speak", "action": "speak", "params": {"duration_s": 10}})
        for _ in range(30):
            write_snapshot(snapshot, controller.snapshot())
            controller.tick(1 / 30)
            time.sleep(1 / 30)
        assert read_samples(telemetry)[-1]["connected"], "Producer restart failed"
        write_snapshot(snapshot, {"invalid": True})
        time.sleep(1.5)
        tail = read_samples(telemetry)[-3:]
        assert all(not s["connected"] and s["mouth"] == 0 for s in tail)
        assert max(s["x"] for s in tail) - min(s["x"] for s in tail) < .01
        ms = [s["frame_ms"] for s in samples if s["elapsed_s"] > 3]
        report = {"result": "passed", "samples": len(samples), "bones": samples[-1]["bones"],
                  "sampled_mean_frame_ms": statistics.mean(ms), "sampled_worst_frame_ms": max(ms),
                  "checks": ["skeletal_mesh", "quiet_idle_head_motion", "idle_root_hold", "authored_pose_application", "authored_pause_hold", "static_leftover", "six_cue_channels", "producer_restart",
                             "stale_disconnect", "malformed_input_stop"],
                  "limits": "Sampled frame times; offline cues; mannequin has no facial rig or audio."}
        if args.metahuman:
            meta = read_samples(folder / "metahuman-runtime.jsonl")
            assert meta, "MetaHuman adapter did not start; mannequin fallback is not a pass"
            if args.wardrobe_study == "V11":
                assert_face_neck_binding((folder / "renderer.log").read_text(errors="replace"))
                report["checks"].append("split_collar_follows_face_without_independent_animation")
            if args.illustrated_study or args.face_study:
                expected_face=f"SK_StealthFace_{args.face_study or 'V1'}"
                assert all(expected_face in s["face_asset"] for s in meta), "Face study silently fell back"
                assert all(s["face_style_curve"] > .99 for s in meta), "Facial shape did not stay active"
                report["checks"].append("styled_face_preserves_expression_rig")
            if args.face_study in ("V3", "V4", "V5", "V6", "V7", "V8", "V9", "V10", "V11"):
                opened=next(s for s in meta if s['connected'] and s['eyeBlinkL']<.01)
                closed=max(meta,key=lambda s:s['eyeBlinkL'])
                assert opened['eyeWidenL']>.1 and closed['eyeBlinkL']>.8
                assert closed['eyeWidenL']<.02, 'Resting eye opening opposed the blink'
                # The lid pivots around an almost stationary root; rotation,
                # rather than root translation, measures its closing motion.
                assert rotation_distance(opened['eyelid_upper_rotation'],closed['eyelid_upper_rotation'])>5, 'Blink did not rotate the actual lid'
                report['checks'].append('illustrated_eye_opening_yields_to_blink')
            for key in ("body_cache_builds", "face_cache_builds"):
                count = meta[-1][key]
                expected = count > 10 if args.rebuild_retarget_cache else count == 1
                assert expected, f"Unexpected {key}: {count}"
            warm = [s for s in meta if s["elapsed_s"] > 3]
            report["retarget_pose_mean_us"] = {part: statistics.mean(s[f"{part}_pose_us"] for s in warm) for part in ("body", "face")}
            report["rebuild_retarget_cache"] = args.rebuild_retarget_cache
            assert .25 < max(s["jaw_curve"] for s in meta) <= .5801, "Jaw did not respond within its restrained range"
            jaw_range = max(s["jaw_rotation_degrees"] for s in meta) - min(s["jaw_rotation_degrees"] for s in meta)
            assert jaw_range > 5, f"Facial jaw bone did not articulate: {jaw_range} degrees"
            assert max(s["wrist_z"] for s in meta) - min(s["wrist_z"] for s in meta) > 30
            assert max(s["x"] for s in meta) > 180
            assert all(s["jaw_curve"] == 0 for s in meta[-3:]), "Disconnected MetaHuman jaw stayed active"
            assert all(s[key] == 0 for s in meta[-3:] for key in ("eyeBlinkL", "browRaiseOuterL", "mouthCornerPullL", "mouthCornerDepressL")), "Disconnected facial controls stayed active"
            assert max(s["eyeBlinkL"] for s in meta) > .5, "Blink never closed"
            # Sustained loud input stays below the old full-jaw gape, then closes
            # completely. This checks the evaluated face, not just helper math.
            mouth_controller = BehaviorController()
            for level in (1, 0):
                for _ in range(24):
                    snap = mouth_controller.snapshot()
                    snap.update(mouth_open=level, mode="speaking" if level else "idle")
                    write_snapshot(snapshot, snap)
                    time.sleep(1 / 30)
                jaw = read_samples(folder / "metahuman-runtime.jsonl")[-1]["jaw_curve"]
                assert (.55 < jaw <= .5801) if level else jaw == 0, f"Unexpected jaw at level {level}: {jaw}"
            report["checks"] += ["restrained_loud_mouth", "silent_mouth_closure"]
            # Hold the mouth silent while checking independent facial expression poses.
            poses = {}
            controller = BehaviorController()
            for index, expression in enumerate(("neutral", "curious", "happy", "concerned", "neutral")):
                controller.apply({"version": 1, "id": f"face-{index}", "action": "expression",
                                  "params": {"name": expression, "intensity": 1}})
                for _ in range(40):
                    write_snapshot(snapshot, controller.snapshot())
                    controller.tick(1 / 30)
                    time.sleep(1 / 30)
                poses[expression] = read_samples(folder / "metahuman-runtime.jsonl")[-1]
            assert poses["curious"]["browRaiseOuterL"] > .6
            assert poses["happy"]["mouthCornerPullL"] > .95
            assert poses["concerned"]["mouthCornerDepressL"] > .38
            for expression in ("happy", "concerned"):
                assert math.dist(poses[expression]["FACIAL_L_LipCorner"], poses["neutral"]["FACIAL_L_LipCorner"]) > .01, "Expression did not deform lip bone"
            controller.apply({"version": 1, "id": "active-face", "action": "expression", "params": {"name": "happy", "intensity": 1}})
            for _ in range(30):
                write_snapshot(snapshot, controller.snapshot())
                controller.tick(1 / 30)
                time.sleep(1 / 30)
            assert read_samples(folder / "metahuman-runtime.jsonl")[-1]["mouthCornerPullL"] > .9
            controller.apply({"version": 1, "id": "pause-face", "action": "pause", "params": {}})
            for _ in range(15):
                write_snapshot(snapshot, controller.snapshot())
                controller.tick(1 / 30)
                time.sleep(1 / 30)
            stopped = read_samples(folder / "metahuman-runtime.jsonl")[-1]
            assert all(stopped[key] == 0 for key in ("jaw_curve", "eyeBlinkL", "browRaiseOuterL", "mouthCornerPullL", "mouthCornerDepressL"))
            controller.apply({"version": 1, "id": "resume-eyes", "action": "resume", "params": {}})
            eyes = []
            for index, y in enumerate((-500, 500)):
                controller.apply({"version": 1, "id": f"eyes-{index}", "action": "look_at",
                                  "params": {"x": 100, "y": y, "z": 160}})
                for _ in range(45):
                    write_snapshot(snapshot, controller.snapshot())
                    controller.tick(1 / 30)
                    time.sleep(1 / 30)
                eyes.append(read_samples(folder / "metahuman-runtime.jsonl")[-1])
            for bone in ("FACIAL_L_Eye", "FACIAL_R_Eye"):
                assert rotation_distance(eyes[0][bone], eyes[1][bone]) > 5, "Eye bone did not follow gaze"
            controller.apply({"version": 1, "id": "pause-eyes", "action": "pause", "params": {}})
            for _ in range(15):
                write_snapshot(snapshot, controller.snapshot())
                controller.tick(1 / 30)
                time.sleep(1 / 30)
            held = read_samples(folder / "metahuman-runtime.jsonl")[-3:]
            for bone in ("FACIAL_L_Eye", "FACIAL_R_Eye"):
                assert rotation_distance(held[0][bone], held[-1][bone]) < .1, "Paused eyes drifted"
            report["checks"] += ["eye_gaze_bones", "eye_pause_hold"]
            report["checks"] += ["facial_expression_bones", "blink", "facial_pause"]
            report["metahuman_jaw_range_degrees"] = jaw_range
            report["checks"] += ["metahuman_jaw_bone", "metahuman_wrist", "metahuman_movement", "metahuman_disconnect"]
            report["limits"] = "Sampled frame times; synthetic facial controls, no audio or live AI; prototype retargeting."
        # Exercise a short nod through onset, expiry and recovery with steady gaze.
        controller = BehaviorController()
        for _ in range(30):
            write_snapshot(snapshot, controller.snapshot())
            controller.tick(1 / 30)
            time.sleep(1 / 30)
        transition_start = len(read_samples(telemetry))
        controller.apply({"version": 1, "id": "nod-transition", "action": "gesture", "params": {"name": "nod", "duration_s": .8}})
        controller.apply({"version": 1, "id": "attend-transition", "action": "posture", "params": {"name": "attentive"}})
        for _ in range(60):
            write_snapshot(snapshot, controller.snapshot())
            controller.tick(1 / 30)
            time.sleep(1 / 30)
        transition = read_samples(telemetry)[transition_start:]
        assert max(s["nod_weight"] for s in transition) > .9
        assert transition[-1]["nod_weight"] < .01, "Expired nod did not settle"
        # Compare orientations directly: opposite nods can have the same scalar
        # distance from the reference pose, especially with an idle head tilt.
        nod_range = max(rotation_distance(a["head_local_rotation"], b["head_local_rotation"])
                        for a in transition for b in transition)
        assert nod_range > 4, f"Nod did not articulate head: {nod_range} degrees"
        assert any(.05 < s["attentive_weight"] < .9 for s in transition), "Posture snapped on"
        controller.apply({"version": 1, "id": "relax-transition", "action": "posture", "params": {"name": "relaxed"}})
        for _ in range(30):
            write_snapshot(snapshot, controller.snapshot())
            controller.tick(1 / 30)
            time.sleep(1 / 30)
        assert read_samples(telemetry)[-1]["attentive_weight"] < .02, "Posture did not settle"
        report["checks"] += ["nod_onset_and_recovery", "posture_blending"]
        report["nod_range_degrees"] = nod_range
        if args.performance_seconds:
            controller = BehaviorController()
            deadline = time.monotonic() + args.performance_seconds
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise RuntimeError("Unreal exited during performance measurement")
                write_snapshot(snapshot, controller.snapshot())
                controller.tick(1 / 30)
                time.sleep(1 / 30)
        final = read_samples(telemetry)[-1]
        count = final["measured_frames"]
        assert count > len(samples), "Every-frame interval counter did not advance"
        report["frame_intervals"] = {
            "frames": count, "duration_s": final["frame_interval_total_s"],
            "mean_ms": final["frame_interval_total_s"] * 1000 / count,
            "worst_ms": final["frame_interval_worst_ms"],
            "over_50ms": final["frames_over_50ms"],
            "scope": "Every game-thread tick interval after 3s warmup, including behavior checks and optional idle; not GPU/present timing"}
        if args.performance_seconds == 60:
            assert report["frame_intervals"]["duration_s"] >= 60, "One-minute measurement incomplete"
        (folder / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        print(f"Evidence: {folder}")
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=15)


if __name__ == "__main__":
    main()
