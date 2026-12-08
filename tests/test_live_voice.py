from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from unittest.mock import Mock, patch

from aura.chat import ChatError, conversation_items
from aura.live_voice import VoiceService, is_standby_phrase


class Client:
    def __init__(self):
        self.calls = []
        self.started = threading.Event()

    def call(self, method, params, **kwargs):
        self.calls.append((method, params))
        if method == "thread/realtime/start":
            self.started.set()
        return {}

    def read_timeline(self, thread_id):
        return []


class VoiceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.client = Client()
        self.service = VoiceService(self.client, "current", Path(temp.name) / "aura.db")
        self.addCleanup(self.service.close)

    def post(self, path, data, token=True, origin=None):
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = "Bearer " + self.service.token
        if origin:
            headers["Origin"] = origin
        request = urllib.request.Request(self.service.origin + path, json.dumps(data).encode(), headers)
        with urllib.request.urlopen(request, timeout=3) as response:
            return json.load(response)

    def event(self, method, **params):
        self.service.handle({"method": "thread/realtime/" + method, "params": {"threadId": "current", **params}})

    def test_no_microphone_or_session_starts_on_open(self):
        self.assertFalse(self.client.calls)
        self.assertFalse(self.service.active)

    def test_a_notification_received_before_this_call_cannot_end_it(self):
        self.service.call_started_at=100
        self.service.active=True
        self.service.handle({"method":"thread/realtime/closed","_aura_received_at":99,"params":{"threadId":"current"}})
        self.assertTrue(self.service.active)

    def test_input_indicator_ignores_playback_and_clears_when_muted_stale_or_disconnected(self):
        self.service.active = True
        self.post("/status", {"level": .9, "connected": True, "mic_enabled": True,
                             "audio": {"input_level": .12}})
        self.assertEqual(self.service.microphone_level(), .12)
        self.post("/status", {"level": .9, "connected": True, "mic_enabled": True,
                             "audio": {"input_level": 0}})
        self.assertEqual(self.service.microphone_level(), 0)
        self.service.audio_diagnostics["input_level"] = .12
        self.service.store.set_standby(muted=True)
        self.assertEqual(self.service.microphone_level(), 0)
        self.service.store.set_standby(muted=False)
        self.service.heartbeat = time.monotonic() - 1
        self.assertEqual(self.service.microphone_level(), 0)
        self.service.heartbeat = time.monotonic()
        self.service.browser_mic = False
        self.assertEqual(self.service.microphone_level(), 0)

    def test_standby_input_level_expires_and_invalid_values_never_light_indicator(self):
        self.service.wake.listening = True
        self.service.wake.level = .25
        self.service.wake.level_at = time.monotonic()
        self.assertEqual(self.service.microphone_level(), .25)
        self.service.wake.level_at -= 1
        self.assertEqual(self.service.microphone_level(), 0)
        self.service.active = self.service.browser_connected = self.service.browser_mic = True
        for invalid in (float("nan"), float("inf"), -1, 2, "loud", True):
            self.service.audio_diagnostics["input_level"] = invalid
            self.assertEqual(self.service.microphone_level(), 0)

    def test_output_preference_survives_restart_and_inspection_is_read_only(self):
        from aura.core import Store
        self.service.store.set_voice_output("Voicemeeter Main Input")
        self.assertEqual(Store(self.service.profile).voice_output(), "Voicemeeter Main Input")
        self.post("/status", {"connected": True, "mic_enabled": True,
            "outputs": ["Voicemeeter Main Input"], "audio":{"output_label":"Voicemeeter Main Input", "playing":True}})
        heartbeat = self.service.heartbeat
        state = self.post("/inspect", {})
        self.assertEqual(state["output_label"], "Voicemeeter Main Input")
        self.assertTrue(state["audio"]["playing"])
        self.assertTrue(state["connected"])
        self.assertEqual(self.service.heartbeat, heartbeat)
        self.assertTrue(self.service.browser_mic)

    def test_controls_survive_poll_retry_and_acknowledge_only_once(self):
        self.service.command("start")
        first = self.post("/status", {})["commands"]
        self.assertEqual(first, self.post("/status", {})["commands"])
        self.service.command("preferences", value={"muted": True})
        remaining = self.post("/status", {"ack": first[0]["id"]})["commands"]
        self.assertEqual([c["action"] for c in remaining], ["preferences"])
        self.assertEqual(self.post("/status", {"ack": remaining[0]["id"]})["commands"], [])
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.post("/status", {"ack": 100})
        error.exception.close()
        self.assertFalse(self.client.calls)

    def test_background_permission_is_scoped_to_own_origin_and_preserves_preferences(self):
        profile = self.service.profile.parent / "browser"
        path = profile / "Default/Preferences"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps({"existing": {"keep": True}, "profile": {"content_settings": {
            "exceptions": {"media_stream_mic": {"http://127.0.0.1:1,*": {"setting": 1},
                                                   "https://example.test:443,*": {"setting": 2}}}}}}))
        self.service.prepare_background_profile(profile)
        saved = json.loads(path.read_text())
        self.assertEqual(saved["existing"], {"keep": True})
        mic = saved["profile"]["content_settings"]["exceptions"]["media_stream_mic"]
        self.assertEqual(mic, {self.service.origin + ",*": {"setting": 1},
                               "https://example.test:443,*": {"setting": 2}})
        self.assertFalse(self.client.calls)

    def test_relaunched_browser_is_alive_without_its_launcher_and_other_profiles_are_ignored(self):
        profile = self.service.profile.parent / "owned-browser"
        self.service.browser_profile = profile
        self.service.browser = Mock(poll=lambda: 0)
        self.addCleanup(setattr, self.service, "browser_profile", None)
        owned = Mock(pid=101, info={"name": "chrome.exe", "cmdline": ["chrome.exe", "--user-data-dir=" + str(profile)]})
        other = Mock(pid=102, info={"name": "chrome.exe", "cmdline": ["chrome.exe", "--user-data-dir=" + str(profile) + "-other"]})
        unrelated = Mock(pid=103, info={"name": "python.exe", "cmdline": ["--user-data-dir=" + str(profile)]})
        with patch("psutil.process_iter", return_value=[owned, other, unrelated]):
            self.assertEqual(self.service.browser_processes(), [owned])
            self.assertTrue(self.service.browser_running())
        with patch("psutil.process_iter", return_value=[other, unrelated]):
            self.assertFalse(self.service.browser_running())

    def test_stale_cleanup_preserves_live_hosts_unrelated_profiles_and_uncertain_failures(self):
        key = "test-key"
        root = self.service.profile.parent
        stale = root / ("voice-browser-" + key)
        live = root / ("voice-browser-" + key + "-live")
        uncertain = root / ("voice-browser-" + key + "-timeout")
        unrelated = root / "voice-browser-someone-else"
        outside = root.parent / ("voice-browser-" + key)
        processes = [Mock(info={"name": "chrome.exe", "cmdline": ["chrome.exe",
            "--app=http://127.0.0.1:" + str(port) + "/#private", "--user-data-dir=" + str(profile)]})
            for port, profile in enumerate((stale, live, uncertain, unrelated, outside), 1)]
        def connect(address, **_kwargs):
            if address[1] == 1:
                raise ConnectionRefusedError()
            if address[1] == 3:
                raise TimeoutError()
            return Mock(__enter__=Mock(), __exit__=Mock(return_value=False))
        with patch("psutil.process_iter", return_value=processes), \
                patch("aura.live_voice.socket.create_connection", side_effect=connect), \
                patch.object(self.service, "stop_browser") as stop:
            self.service.retire_stale_browsers(key)
        stop.assert_called_once_with(stale.resolve())

    def test_audio_host_closes_before_its_loopback_server(self):
        order = []
        shutdown = self.service.server.shutdown
        def close_server():
            order.append("server")
            shutdown()
        with patch.object(self.service, "stop_browser", side_effect=lambda: order.append("browser")), \
                patch.object(self.service.server, "shutdown", side_effect=close_server):
            self.service.close()
        self.assertEqual(order, ["browser", "server"])

    def test_concurrent_sessions_never_share_browser_profiles_or_microphone_origins(self):
        other = VoiceService(self.client, "other", self.service.profile)
        self.addCleanup(other.close)
        with patch("aura.live_voice.Path.is_file", return_value=True), \
                patch.object(VoiceService, "retire_stale_browsers"), \
                patch("aura.live_voice.subprocess.Popen", side_effect=lambda *a, **k: Mock(poll=lambda: None)), \
                patch("aura.live_voice.threading.Thread.start"):
            self.service.open(background=True)
            other.open(background=True)
        self.assertNotEqual(self.service.browser_profile, other.browser_profile)
        for service in (self.service, other):
            preferences = json.loads((service.browser_profile / "Default/Preferences").read_text())
            self.assertEqual(preferences["profile"]["content_settings"]["exceptions"]["media_stream_mic"],
                             {service.origin + ",*": {"setting": 1}})
        self.assertFalse(self.client.calls)

    def test_browser_profile_cleanup_refuses_paths_outside_owned_session(self):
        with tempfile.TemporaryDirectory() as directory:
            unrelated = Path(directory) / "keep"
            unrelated.mkdir()
            marker = unrelated / "important.txt"
            marker.write_text("keep")
            self.service.browser_profile = unrelated
            try:
                with self.assertRaisesRegex(ChatError, "unexpected"):
                    self.service.cleanup_browser_profile()
                self.assertEqual(marker.read_text(), "keep")
            finally:
                self.service.browser_profile = None

    def test_wake_mute_pause_close_and_browser_loss(self):
        from unittest.mock import Mock
        wake = Mock(listening=False, error="")
        self.service.wake = wake
        self.post("/listening", {"enabled": True, "idle_seconds": 60})
        self.service.check()
        wake.start.assert_called_once()
        self.service.woken()
        self.assertTrue(self.post("/status", {})["wake"]["request"])
        self.post("/listening", {"muted": True})
        self.assertIsNone(self.service.wake_request)
        wake.start.reset_mock()
        self.service.check()
        wake.start.assert_not_called()
        with self.assertRaises(ChatError): self.service.start("v=0")
        self.post("/listening", {"muted": False})
        self.service.store.set_paused(True)
        self.service.check()
        wake.start.assert_not_called()
        self.service.store.set_paused(False)
        self.service.heartbeat -= 11
        self.service.check()
        self.assertTrue(self.service.wake_blocked)
        wake.start.assert_not_called()
        self.service.close()
        wake.stop.assert_called()

    def test_prepare_stops_wake_before_browser_mic_and_work_keeps_call_alive(self):
        from unittest.mock import Mock
        self.service.wake = Mock(listening=False, error="")
        self.post("/listening", {"enabled": True, "muted": False, "calling": True})
        self.service.check()
        self.service.wake.start.assert_not_called()
        self.service.handle({"method":"turn/started","params":{"threadId":"current"}})
        self.assertTrue(self.service.standby()["task_busy"])
        self.service.handle({"method":"turn/completed","params":{"threadId":"current"}})
        self.assertFalse(self.service.standby()["task_busy"])

    def test_transient_browser_loss_recovers_but_mute_and_explicit_stop_do_not(self):
        from unittest.mock import Mock
        self.service.wake = Mock(listening=False, error="")
        self.post("/listening", {"enabled": True})
        self.service.heartbeat -= 11
        self.service.check()
        self.assertTrue(self.service.wake_connection_lost)
        state = self.post("/status", {"muted": True})
        self.assertFalse(state["wake"]["blocked"])
        self.assertTrue(state["wake"]["muted"])
        self.service.check()
        self.service.wake.start.assert_not_called()
        self.post("/listening", {"muted": False})
        self.service.check()
        self.service.wake.start.assert_called_once()
        self.post("/stop", {"suspend": True})
        self.service.heartbeat -= 11
        self.service.check()
        self.assertTrue(self.post("/status", {})["wake"]["blocked"])
        self.assertFalse(self.service.wake_connection_lost)

    def test_untrusted_requests_cannot_start_or_stop_voice(self):
        for token, origin in ((False, None), (True, "https://untrusted.example")):
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.post("/start", {"sdp": "v=0\r\n"}, token, origin)
            self.assertEqual(error.exception.code, 403)
            error.exception.close()
        self.assertFalse(self.client.calls)

    def test_start_requests_sol_and_existing_account_webrtc(self):
        with ThreadPoolExecutor() as executor:
            future = executor.submit(self.service.start, "v=0\r\n")
            self.assertTrue(self.client.started.wait(2))
            self.event("sdp", sdp="answer")
            self.assertEqual(future.result(timeout=2), "answer")
        _, params = self.client.calls[0]
        self.assertEqual(params["voice"], "sol")
        self.assertEqual(params["version"], "v3")
        self.assertEqual(params["transport"]["type"], "webrtc")
        self.assertNotIn("apiKey", params)
        self.assertFalse(params["includeStartupContext"])
        self.assertIn("initialItems", params)
        self.service.stop()
        self.assertEqual(self.client.calls[-1][0], "thread/realtime/stop")

    def test_stop_while_connecting_cancels_pending_offer(self):
        with ThreadPoolExecutor() as executor:
            future = executor.submit(self.service.start, "v=0\r\n")
            self.assertTrue(self.client.started.wait(2))
            self.service.stop()
            with self.assertRaisesRegex(ChatError, "cancelled"):
                future.result(timeout=2)
        self.assertFalse(self.service.active)
        self.assertFalse(self.service.start_sent)

    def test_backend_error_unblocks_connection(self):
        with ThreadPoolExecutor() as executor:
            future = executor.submit(self.service.start, "v=0\r\n")
            self.assertTrue(self.client.started.wait(2))
            self.event("error", message="Voice is unavailable")
            with self.assertRaisesRegex(ChatError, "unavailable"):
                future.result(timeout=2)

    def test_audio_levels_are_bounded_and_expire(self):
        self.service.active = True
        self.post("/status", {"level": .6})
        self.assertEqual(self.service.mouth_level(), .6)
        self.service.level_at -= 1
        self.assertEqual(self.service.mouth_level(), 0)
        for invalid in (float('nan'), -1, 1.1):
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.post("/status", {"level": invalid})
            error.exception.close()
        self.service.stop()
        self.assertEqual(self.service.mouth_level(), 0)

    def test_browser_microphone_reporting_and_stop_clear_readiness(self):
        self.service.active = True
        self.post("/status", {"connected": True, "mic_enabled": True})
        self.assertTrue(self.service.browser_connected)
        self.assertTrue(self.service.browser_mic)
        self.post("/status", {"connected": True, "mic_enabled": False})
        self.assertFalse(self.service.browser_mic)
        self.service.stop()
        self.assertFalse(self.service.browser_connected)
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.post("/status", {"connected": "yes", "mic_enabled": True})
        error.exception.close()

    def test_other_thread_events_do_not_enter_voice_chat(self):
        self.service.handle({"method": "thread/realtime/error", "params": {"threadId": "other", "message": "wrong"}})
        self.assertIsNone(self.service.error)

    def test_completed_transcript_reconciles_delta(self):
        item = {"type": "transcriptSegment", "id": "one", "role": "assistant", "text": ""}
        self.event("item/started", item=item)
        self.event("item/transcript/delta", itemId="one", delta="Hello")
        self.event("item/completed", item={**item, "text": "Hello Alex"})
        self.assertEqual(self.post("/status", {})["messages"][0]["text"], "Hello Alex")

    def test_standby_phrase_matches_only_complete_commands(self):
        for text in ("That's all for now.", "THAT’S ALL FOR NOW!", "Aura, that's all for now.",
                     "Okay, that's all for now, Aura. Thank you.", "That is all for now"):
            self.assertTrue(is_standby_phrase(text), text)
        for text in ("When I say that's all for now, stop listening", "Don't stop when I say that's all for now",
                     "That's all for now, but keep listening", "Is that all for now?", "That's all", "", None):
            self.assertFalse(is_standby_phrase(text), text)

    def test_spoken_standby_waits_for_user_completion_and_is_bound_to_call(self):
        self.service.active = True
        self.service.call_id = "first-call"
        item = {"type":"transcriptSegment", "id":"finish", "role":"assistant", "text":"That's all for now."}
        self.event("item/completed", item=item)
        self.assertIsNone(self.service.standby_request)
        item["role"] = "user"
        self.event("item/started", item=item)
        self.assertIsNone(self.service.standby_request)
        self.event("item/completed", item={**item,"text":"That's all for now, but keep listening"})
        self.assertIsNone(self.service.standby_request)
        self.event("item/completed", item=item)
        self.assertEqual(self.post("/status", {})["standby_request"], {"call_id":"first-call","item_id":"finish"})
        self.assertEqual(self.service.messages["finish"]["text"], "That's all for now.")
        self.service.stop()
        with ThreadPoolExecutor() as executor:
            future = executor.submit(self.service.start, "v=0\r\n")
            self.assertTrue(self.client.started.wait(2))
            self.event("sdp", sdp="answer")
            self.assertEqual(future.result(timeout=2), "answer")
        self.assertIsNone(self.service.standby_request)
        self.assertNotEqual(self.service.call_id, "first-call")

    def test_text_and_voice_restore_in_canonical_order(self):
        result = conversation_items({"auraTimeline": [
            {"type": "item", "item": {"id": "text", "type": "userMessage", "content": [{"type": "text", "text": "Hi"}]}},
            {"type": "realtime", "item": {"id": "voice", "type": "transcriptSegment", "role": "assistant", "text": "Hello Alex"}},
            {"type": "realtime", "item": {"id": "end", "type": "realtimeSessionClosed"}},
        ]})
        self.assertEqual([(m['role'],m['text']) for m in result], [('You','Hi'),('Aura','Hello Alex')])


if __name__ == '__main__':
    unittest.main()
