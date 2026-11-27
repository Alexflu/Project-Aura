from pathlib import Path
from types import SimpleNamespace
import json
import os
import tempfile
import time
import unittest
from aura.embodied_speech import EmbodiedSpeech
from aura.core import Store
from aura.continuity import ContinuityStore
from aura.app_audio import FollowAppMeter
from aura.wardrobe import WardrobeClient
from tools.unreal_desktop import DesktopControls


class Player:
    state = "idle"
    calls = 0
    def speak(self, text):
        self.calls += 1
        self.state = "preparing"
    def stop(self):
        self.state = "idle"
    def poll(self):
        return .5 if self.state == "playing" else 0


class Process:
    code = None
    def poll(self):
        return self.code
    def terminate(self):
        self.code = -1
    def wait(self, timeout):
        return self.code


class DesktopControlTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.player = Player()
        c = self.controls = DesktopControls.__new__(DesktopControls)
        c.folder = Path(temp.name)
        c.wardrobe = WardrobeClient(c.folder)
        c.outfit_button = SimpleNamespace(configure=lambda **kw: None)
        c.outfit_status = SimpleNamespace(set=lambda text: None)
        c.store = Store(c.folder / "profile.db")
        c.memory = ContinuityStore(c.store.path)
        c.memory_refresh_at = 0
        self.memory_message = ""
        c.memory_hint = SimpleNamespace(set=lambda text: setattr(self, "memory_message", text))
        c.bridge = EmbodiedSpeech(self.player)
        self.voice_enabled = False
        c.follow_voice = SimpleNamespace(get=lambda: self.voice_enabled,
            set=lambda value: setattr(self, "voice_enabled", value))
        c.voice_follow = FollowAppMeter("ChatGPT.exe", discover=lambda: [])
        c.voice_report_at = 0
        c.process = Process()
        c.closed = c.ready = False
        c.started = time.monotonic()
        c.ready_since = time.time()
        c.last_error = ""
        c.smoke_seconds = 0
        self.destroyed = False
        c.root = SimpleNamespace(after=lambda *args: None, destroy=self.destroy)
        c.entry = SimpleNamespace(get=lambda: "Hello")
        c.speak_button = c.pause_button = SimpleNamespace(configure=lambda **kw: None)
        self.message = ""
        c.status = SimpleNamespace(set=self.set_message)

    def destroy(self):
        self.destroyed = True

    def set_message(self, text):
        self.message = text

    def test_speech_requires_ready_unpaused_renderer(self):
        c = self.controls
        c.speak()
        c.ready = True
        c.bridge.pause()
        c.speak()
        self.assertEqual(self.player.calls, 0)
        c.pause()
        c.speak()
        self.assertEqual(self.player.calls, 1)

    def test_renderer_exit_stops_audio_and_closes_controls(self):
        c = self.controls
        self.player.state = "playing"
        c.process.code = 0
        c.tick()
        self.assertTrue(self.destroyed)
        self.assertEqual(self.player.state, "idle")
        snapshot = json.loads((c.folder / "behavior.json").read_text())
        self.assertEqual(snapshot["mouth_open"], 0)
        c.close()  # Closing again must be harmless.

    def test_stale_renderer_stops_playback_and_disables_restart(self):
        c = self.controls
        c.ready = True
        self.player.state = "playing"
        status = c.folder / "desktop-status.json"
        status.write_text("{}")
        os.utime(status, (time.time() - 10, time.time() - 10))
        c.tick()
        self.assertEqual(c.process.code, -1)
        self.assertEqual(self.player.state, "idle")
        self.assertFalse(c.ready)
        self.assertIn("stopped responding", self.message)
        c.speak()
        self.assertEqual(self.player.calls, 0)

    def test_memory_hint_restores_progress_and_pause_reaches_shared_profile(self):
        c = self.controls
        c.memory.configure(True, True)
        c.memory.save("fixture", {"title": "Continue the shared task", "summary": "First part done.",
                      "next_step": "Review the next result.", "completed": [], "notes": [], "status": "active"}, 0, "op")
        c.refresh_memory_hint()
        self.assertEqual(self.memory_message, "Resume: Continue the shared task")
        c.pause()
        self.assertTrue(c.store.read()["paused"])
        self.assertTrue(c.bridge.behavior.paused)
        c.pause()
        self.assertFalse(c.store.read()["paused"])

    def test_voice_levels_reach_snapshot_but_preview_pause_and_stop_take_priority(self):
        c = self.controls
        c.ready = True
        c.follow_voice.set(True)
        c.set_voice_following()
        c.voice_follow.level = lambda: .72
        self.assertEqual(c.voice_snapshot(.03)["mouth_open"], .72)
        self.player.state = "preparing"
        self.assertEqual(c.voice_snapshot(.03)["mouth_open"], 0)
        self.player.state = "playing"
        self.assertEqual(c.voice_snapshot(.03)["mouth_open"], .5)
        c.pause()
        self.assertEqual(c.voice_snapshot(.03)["mouth_open"], 0)
        c.pause()
        self.assertEqual(c.voice_snapshot(.03)["mouth_open"], .72)
        c.stop()
        self.assertEqual(c.voice_snapshot(.03)["mouth_open"], 0)
        self.assertFalse(c.store.desktop_voice())

    def test_external_pause_and_forget_disable_metering(self):
        c = self.controls
        c.ready = True
        c.store.set_desktop_voice(True)
        c.refresh_memory_hint()
        c.voice_follow.level = lambda: .8
        self.assertEqual(c.voice_snapshot(.03)["mouth_open"], .8)
        c.store.set_paused(True)
        c.refresh_memory_hint()
        self.assertEqual(c.voice_snapshot(.03)["mouth_open"], 0)
        c.store.forget()
        c.refresh_memory_hint()
        self.assertFalse(c.follow_voice.get())
        self.assertEqual(c.voice_snapshot(.03)["mouth_open"], 0)

    def test_outfit_change_and_partial_status_do_not_interrupt_voice(self):
        c = self.controls
        c.ready = True
        c.follow_voice.set(True)
        c.set_voice_following()
        c.voice_follow.level = lambda: .72
        status = c.folder / 'wardrobe-status.json'
        status.write_text(json.dumps(dict(version=1, available=True, outfit='stealth', transitioning=False, paused=False)))
        c.transform_outfit()
        request = json.loads((c.folder / 'wardrobe-request.json').read_text())
        self.assertEqual(request['target'], 'mantle')
        self.assertEqual(request['session'], c.bridge.behavior.session)
        self.assertTrue(c.follow_voice.get())
        self.assertEqual(c.voice_snapshot(.03)['mouth_open'], .72)
        c.transform_outfit()
        self.assertEqual(json.loads((c.folder / 'wardrobe-request.json').read_text())['id'], request['id'])
        status.write_text('{"version":')
        c.tick()
        self.assertIsNone(c.process.code)
        self.assertEqual(json.loads((c.folder / 'behavior.json').read_text())['mouth_open'], .72)
