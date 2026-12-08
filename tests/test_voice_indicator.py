from types import SimpleNamespace
import unittest

from aura.voice_indicator import voice_state


class IndicatorTests(unittest.TestCase):
    def setUp(self):
        self.settings = {"enabled": True, "muted": False}
        self.voice = SimpleNamespace(closed=False, heartbeat=100, wake_connection_lost=False,
            starting=False, wake_request=None, error=None, wake_blocked=False, active=False,
            browser_connected=False, browser_mic=False, wake=SimpleNamespace(error="", listening=False))

    def state(self):
        return voice_state(self.voice, self.settings, now=101)

    def test_standby_requires_running_listener_and_live_browser(self):
        self.assertEqual(self.state(), "starting")
        self.voice.wake.listening = True
        self.assertEqual(self.state(), "standby")
        self.voice.heartbeat = 90
        self.assertEqual(self.state(), "reconnecting")

    def test_call_requires_connected_browser_and_enabled_microphone(self):
        self.voice.active = True
        self.assertEqual(self.state(), "connecting")
        self.voice.browser_connected = True
        self.assertEqual(self.state(), "muted")
        self.voice.browser_mic = True
        self.assertEqual(self.state(), "listening")
        self.voice.heartbeat = 90
        self.assertEqual(self.state(), "reconnecting")

    def test_pause_mute_error_and_shutdown_never_show_listening(self):
        self.voice.active = self.voice.browser_connected = self.voice.browser_mic = True
        self.assertEqual(voice_state(self.voice, self.settings, paused=True, now=101), "paused")
        self.settings["muted"] = True
        self.assertEqual(self.state(), "muted")
        self.settings["muted"] = False
        self.voice.error = "connection failed"
        self.assertEqual(self.state(), "offline")
        self.voice.closed = True
        self.assertEqual(self.state(), "off")
        self.assertEqual(voice_state(None, self.settings), "off")
