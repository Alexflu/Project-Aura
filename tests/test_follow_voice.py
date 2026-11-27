from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

from aura.app_audio import FollowAppMeter
from aura.core import Store, AuraError


def session(name, level):
    item = SimpleNamespace(Process=SimpleNamespace(name=lambda: name), value=level, alive=True)
    def read():
        if not item.alive:
            raise AuraError("Audio session ended")
        return item.value
    item.level = read
    return (name, item, 123)


class VoiceFollowTests(unittest.TestCase):
    def setUp(self):
        self.now = 10
        self.rows = []
        self.enumerations = 0
        def discover():
            self.enumerations += 1
            return self.rows
        self.follower = FollowAppMeter("ChatGPT.exe", discover=discover,
                                     meter_factory=lambda s, c: s, clock=lambda: self.now)

    def test_matches_only_chatgpt_and_combines_multiple_output_devices(self):
        self.rows = [session("firefox.exe", 1), session("other-ChatGPT.exe", 1),
                     session("ChatGPT.EXE", .4), session("ChatGPT.exe", .7)]
        self.assertEqual(self.follower.level(), .7)
        self.assertEqual(len(self.follower.meters), 2)
        self.rows[3][1].value = 0
        self.rows[2][1].value = 0
        self.assertEqual(self.follower.level(), 0)
        self.assertEqual(self.enumerations, 1)

    def test_waits_for_audio_then_recovers_after_session_ends(self):
        self.assertEqual(self.follower.level(), 0)
        old = session("ChatGPT.exe", .6)
        self.rows = [old]
        self.now += 2
        self.assertEqual(self.follower.level(), .6)
        old[1].alive = False
        self.assertEqual(self.follower.level(), 0)
        self.rows = [session("ChatGPT.exe", .9)]
        self.now += 2
        self.assertEqual(self.follower.level(), .9)
        self.follower.reset()
        self.assertEqual(self.follower.meters, [])

    def test_invalid_levels_and_device_discovery_failure_stay_silent(self):
        self.rows = [session("ChatGPT.exe", float("nan")), session("ChatGPT.exe", -1)]
        self.assertEqual(self.follower.level(), 0)
        def fail():
            raise OSError("Device unavailable")
        self.follower.discover = fail
        self.now += 2
        self.assertEqual(self.follower.level(), 0)
        self.assertIn("Device unavailable", self.follower.error)
        self.assertEqual(self.follower.meters, [])

    def test_local_opt_in_survives_new_store_and_forget_revokes_it(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "profile.db"
            store = Store(path)
            self.assertFalse(store.desktop_voice())
            store.set_desktop_voice(True)
            self.assertTrue(Store(path).desktop_voice())
            with self.assertRaises(AuraError):
                store.set_desktop_voice("yes")
            self.assertEqual(Store(path).read(), store.read())
            store.forget()
            self.assertFalse(Store(path).desktop_voice())
