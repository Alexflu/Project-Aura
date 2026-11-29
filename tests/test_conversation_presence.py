from types import SimpleNamespace
import time
import unittest

from aura.conversation_presence import ConversationPresence, decorate_desktop_snapshot
from aura.embodiment import BehaviorController
from aura.embodied_speech import EmbodiedSpeech
from tools.unreal_desktop import DesktopControls


def snapshot(level=0):
    value = BehaviorController().snapshot()
    value.update(session="test-conversation", mouth_open=level, mode="speaking" if level else "idle")
    return value


class ConversationPresenceTests(unittest.TestCase):
    def test_listening_drives_pose_expression_and_sparse_nods_without_touching_voice(self):
        presence = ConversationPresence()
        original = snapshot()
        nod_starts, previous = 0, "none"
        samples = []
        for _ in range(30*35):
            value = presence.apply(original, 1/30, listening=True)
            samples.append(value)
            nod_starts += value["gesture"] == "nod" and previous != "nod"
            previous = value["gesture"]
        self.assertEqual(original, snapshot())
        self.assertTrue(all(v["mouth_open"] == 0 and v["mode"] == "listening" for v in samples))
        self.assertTrue(all(v["posture"] == "attentive" and v["expression"] == "curious" for v in samples))
        self.assertGreaterEqual(nod_starts, 2)
        self.assertLessEqual(nod_starts, 4)
        self.assertLess(sum(v["gesture"] == "nod" for v in samples), 70)
        self.assertGreater(max(v["gaze_y"] for v in samples)-min(v["gaze_y"] for v in samples), 8)
        self.assertTrue(all(abs(v["gaze_y"]) <= 14 and 160 <= v["gaze_z"] <= 163 for v in samples))

    def test_speech_gaps_keep_posture_but_never_invent_mouth_motion(self):
        presence = ConversationPresence()
        voiced = presence.apply(snapshot(.67), .03, listening=True)
        quiet = presence.apply(snapshot(), .25, listening=True)
        self.assertEqual(voiced["mouth_open"], .67)
        self.assertEqual(quiet["mouth_open"], 0)
        self.assertEqual(quiet["mode"], "speaking")
        for _ in range(3):
            quiet = presence.apply(snapshot(), .25, listening=True)
        self.assertEqual(quiet["mode"], "listening")
        soft = presence.apply(snapshot(.005), .03, listening=True)
        self.assertEqual(soft["mouth_open"], .005)
        self.assertEqual(soft["mode"], "speaking")

    def test_sustained_speech_alternates_sparse_explanation_and_nod(self):
        presence = ConversationPresence()
        samples, starts, previous = [], [], "none"
        for frame in range(30*40):
            value = presence.apply(snapshot(.6), 1/30)
            samples.append(value)
            if value["gesture"] != "none" and value["gesture"] != previous:
                starts.append((frame/30, value["gesture"]))
            previous = value["gesture"]
        self.assertEqual([name for _, name in starts], ["nod", "explain", "nod", "explain"])
        self.assertTrue(all(b[0]-a[0] >= 9 for a, b in zip(starts, starts[1:])))
        self.assertTrue(68 <= sum(v["gesture"] == "explain" for v in samples) <= 74)
        self.assertTrue(all(v["mouth_open"] == .6 for v in samples))
        # Even when interrupted mid-gesture, a completed speech gap releases
        # the arm. Listening can subsequently produce only the nod gesture.
        for _ in range(1200):
            value = presence.apply(snapshot(), 1/30, listening=True)
            if presence.state == "listening":
                self.assertNotEqual(value["gesture"], "explain")

    def test_standby_does_not_claim_listening_or_run_gestures(self):
        presence = ConversationPresence()
        for _ in range(1200):
            value = presence.apply(snapshot(), .1)
            self.assertEqual(value["mode"], "idle")
            self.assertEqual(value["gesture"], "none")
            self.assertEqual(value["expression"], "neutral")
        self.assertEqual(value["posture"], "relaxed")

    def test_thinking_and_connecting_are_distinct_from_listening(self):
        presence = ConversationPresence()
        for _ in range(60):
            thinking = presence.apply(snapshot(), 1/30, thinking=True)
        self.assertEqual(thinking["mode"], "idle")
        self.assertEqual(thinking["posture"], "attentive")
        self.assertGreater(thinking["gaze_y"], 15)
        self.assertEqual(thinking["gesture"], "none")
        self.assertEqual(presence.state, "thinking")
        value = presence.apply(snapshot(), .1, connecting=True)
        self.assertEqual(presence.state, "connecting")
        self.assertEqual(value["mode"], "idle")

    def test_explicit_pose_pause_disconnect_and_new_session_take_priority(self):
        for change in ({"gesture":"wave"}, {"expression":"concerned", "expression_intensity":.7},
                       {"posture":"relaxed"}, {"gaze_y":70}, {"moving":True}, {"paused":True}):
            presence = ConversationPresence()
            for _ in range(100): presence.apply(snapshot(.6), .03)
            value = snapshot()
            value.update(change)
            self.assertEqual(presence.apply(value, .03, listening=True), value)
        presence = ConversationPresence()
        presence.apply(snapshot(.6), .1)
        self.assertEqual(presence.apply(snapshot(), .1, available=False), snapshot())
        self.assertEqual(presence.state, "idle")
        presence.apply(snapshot(.6), .1)
        new = snapshot()
        new["session"] = "restarted"
        self.assertEqual(presence.apply(new, .1)["mode"], "idle")

    def test_stop_suspends_ongoing_attention_until_a_new_inactive_interval(self):
        presence = ConversationPresence()
        presence.apply(snapshot(.5), .1, listening=True)
        presence.reset(suspended=True)
        for _ in range(100):
            self.assertEqual(presence.apply(snapshot(), .1, listening=True), snapshot())
        presence.apply(snapshot(), .1)
        self.assertEqual(presence.apply(snapshot(), .1, listening=True)["mode"], "listening")
        presence.reset(suspended=True)
        presence.apply(snapshot(), .1, available=False)
        self.assertEqual(presence.apply(snapshot(), .1, listening=True)["mode"], "listening")

    def test_behavior_is_bounded_across_frame_rates_and_hitches(self):
        values = []
        for fps in (30, 120):
            presence = ConversationPresence()
            for _ in range(fps*12): value = presence.apply(snapshot(), 1/fps, listening=True)
            values.append(value)
            self.assertEqual(presence.gestures, 1)
            before = presence.gestures
            presence.apply(snapshot(), 90, listening=True)
            self.assertLessEqual(presence.gestures-before, 1)
        self.assertAlmostEqual(values[0]["gaze_y"], values[1]["gaze_y"], delta=.3)
        self.assertAlmostEqual(values[0]["expression_intensity"], values[1]["expression_intensity"], delta=.01)


class HostPresenceTests(unittest.TestCase):
    def make_host(self):
        speech = SimpleNamespace(state="idle", poll=lambda:0, stop=lambda:None)
        host = DesktopControls.__new__(DesktopControls)
        host.bridge = EmbodiedSpeech(speech)
        host.ready = True
        host.follow_voice = SimpleNamespace(get=lambda:True)
        host.voice_follow = SimpleNamespace(level=lambda:.6, reset=lambda:None, error="")
        host.indicator_state = "off"
        return host

    def voice(self, host, **changes):
        service = SimpleNamespace(closed=False, error=None, heartbeat=time.monotonic(),
            wake_connection_lost=False, active=True, starting=False, browser_connected=True,
            browser_mic=True, task_busy=False)
        vars(service).update(changes)
        host.chat = SimpleNamespace(voice_service=service, voice_active=lambda:service.active or service.starting,
            voice_level=lambda:0, client=object(), thread_id="thread", busy=False, connecting=False)
        host.indicator_state = "listening"
        return service

    def test_real_host_snapshot_drives_followed_speech_and_preserves_exact_level(self):
        host = self.make_host()
        value = host.voice_snapshot(.03)
        self.assertEqual(value["mouth_open"], .6)
        self.assertEqual(value["posture"], "attentive")
        self.assertEqual(value["expression"], "curious")
        host.bridge.pause()
        value = host.voice_snapshot(.03)
        self.assertEqual(value["mouth_open"], 0)
        self.assertEqual(value["gesture"], "none")

    def test_optional_direct_voice_state_drives_attention_not_wake_standby(self):
        host = self.make_host()
        service = self.voice(host)
        value = decorate_desktop_snapshot(host, snapshot(), .03)
        self.assertEqual(value["mode"], "listening")
        host.chat.voice_level = lambda:.72
        # This path runs only in the working-tree direct-chat host. The same
        # pure helper remains usable when committed HEAD has no ChatPanel.
        direct = decorate_desktop_snapshot(host, snapshot(.72), .03)
        self.assertEqual(direct["mouth_open"], .72)
        service.active = False
        host.indicator_state = "standby"
        for _ in range(30):
            value = decorate_desktop_snapshot(host, snapshot(), .03)
        self.assertEqual(value["mode"], "idle")
        self.assertEqual(value["expression"], "neutral")

    def test_busy_chat_and_fresh_mic_are_required_for_respective_states(self):
        host = self.make_host()
        service = self.voice(host)
        host.chat.busy = True
        value = decorate_desktop_snapshot(host, snapshot(), .1)
        self.assertEqual(host.conversation_presence.state, "thinking")
        self.assertEqual(value["mode"], "idle")
        service.heartbeat = time.monotonic()-4
        value = decorate_desktop_snapshot(host, snapshot(), .1)
        self.assertEqual(value, snapshot())
        self.assertEqual(host.conversation_presence.state, "idle")

    def test_not_ready_or_closed_call_clears_held_gestures(self):
        host = self.make_host()
        service = self.voice(host)
        decorate_desktop_snapshot(host, snapshot(.7), .1)
        service.closed = True
        value = decorate_desktop_snapshot(host, snapshot(), .1)
        self.assertEqual(value, snapshot())
        host.ready = False
        self.assertEqual(decorate_desktop_snapshot(host, snapshot(), .1), snapshot())

    def test_browser_disconnect_clears_speech_hold_even_with_fresh_heartbeat(self):
        host = self.make_host()
        service = self.voice(host)
        speaking = decorate_desktop_snapshot(host, snapshot(.7), .1)
        self.assertEqual(speaking["mode"], "speaking")
        # The heartbeat can remain fresh after the WebRTC connection closes.
        # Do not treat that as a normal syllable gap with a held speaking pose.
        service.browser_connected = False
        host.indicator_state = "connecting"
        disconnected = decorate_desktop_snapshot(host, snapshot(), .03)
        self.assertEqual(disconnected, snapshot())
        self.assertEqual(host.conversation_presence.state, "idle")
        service.active, service.starting = False, True
        starting = decorate_desktop_snapshot(host, snapshot(), .03)
        self.assertEqual(host.conversation_presence.state, "connecting")
        self.assertEqual(starting["posture"], "attentive")
        self.assertEqual(starting["mode"], "idle")


if __name__ == "__main__":
    unittest.main()
