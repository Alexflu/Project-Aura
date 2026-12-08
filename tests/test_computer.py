import tempfile
from pathlib import Path
import time
import unittest
from PIL import Image

from aura.computer import Computer
from aura.core import Store, AuraError


class Desktop:
    def __init__(self):
        self.calls = []
        self.window = 123
    def geometry(self): return (-1200, -200, 2400, 1200)
    def foreground(self): return self.window
    def capture(self): return Image.new("RGB", (2400, 1200))
    def move(self, *point): self.calls.append(("move", point))
    def click(self, *args): self.calls.append(("click", args))
    def scroll(self, *args): self.calls.append(("scroll", args))
    def hotkey(self, keys): self.calls.append(("keys", keys))
    def type_text(self, text): self.calls.append(("text", text))
    def drag(self, *point): self.calls.append(("drag", point))


class ComputerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.store = Store(Path(self.temp.name) / "profile.db")
        self.store.preferences([], "violet", False, True, False, False)
        self.backend = Desktop()
        self.pc = Computer(self.store, self.backend)
        self.store.set_computer_access(True)
        self.store.computer_heartbeat()

    def test_scaled_coordinates_negative_monitor_origin_and_single_use(self):
        frame = self.pc.screen()
        self.assertEqual((frame["width"], frame["height"]), (1600, 800))
        self.pc.act(frame["frame_id"], "click", 1599, 799)
        self.assertEqual(self.backend.calls, [("move", (1199, 999)), ("click", ("left", 1))])
        with self.assertRaises(AuraError): self.pc.act(frame["frame_id"], "click", 1, 1)

    def test_pause_disable_host_shutdown_and_expired_frame(self):
        for revoke in (lambda: self.store.set_paused(True), lambda: self.store.set_computer_access(False),
                       lambda: self.store.computer_heartbeat(False)):
            frame = self.pc.screen()
            revoke()
            with self.assertRaises(AuraError): self.pc.act(frame["frame_id"], "type", text="no")
            with self.assertRaises(AuraError): self.pc.screen()
            self.store.set_paused(False)
            self.store.set_computer_access(True)
            self.store.computer_heartbeat()
        frame = self.pc.screen()
        self.pc.frame["time"] = time.monotonic() - 31
        with self.assertRaises(AuraError): self.pc.act(frame["frame_id"], "type", text="no")
        self.assertEqual(self.backend.calls, [])

    def test_window_change_and_invalid_input_never_act(self):
        frame = self.pc.screen()
        self.backend.window += 1
        with self.assertRaises(AuraError): self.pc.act(frame["frame_id"], "type", text="no")
        for args in ({"action":"click", "x":-1, "y":0}, {"action":"key", "keys":["UNKNOWN"]},
                     {"action":"type", "text":"x" * 2001}, {"action":"drag", "x":1,"y":2,"end_x":9999,"end_y":3}):
            frame = self.pc.screen()
            with self.assertRaises(AuraError): self.pc.act(frame["frame_id"], **args)
        self.assertEqual(self.backend.calls, [])

    def test_forget_disables_desktop_and_standby(self):
        self.store.set_standby(enabled=True, idle_seconds=30)
        self.store.forget()
        self.assertFalse(self.store.computer_settings()["enabled"])
        self.assertEqual(self.store.standby_settings(), {"enabled":False,"muted":False,"idle_seconds":90})
