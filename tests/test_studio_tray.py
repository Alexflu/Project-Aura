from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from aura.core import Store
from aura.tray import Instance
from aura.ui import App
from aura.presence import centered_position


class StudioTrayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.profile = Path(self.temp.name) / "aura.db"
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = App(self.root, Store(self.profile))
        self.app.tray = Mock(visible=True)

    def tearDown(self):
        try:
            if self.root.winfo_exists():
                self.app.close()
        except tk.TclError:
            pass
        self.temp.cleanup()

    def test_closing_studio_keeps_tray_and_floating_companion_alive(self):
        self.app.toggle_float()
        self.app.show_studio()
        self.root.update()
        self.app.hide_studio()
        self.root.update()
        self.assertEqual(self.root.state(), "withdrawn")
        self.assertTrue(self.app.tray.visible)
        self.assertTrue(self.app.floating.winfo_viewable())
        self.assertFalse(self.app.chat.closed)
        self.app.show_studio()
        self.root.update()
        self.assertTrue(self.root.winfo_viewable())

    def test_restart_preserves_profile_windows_and_pause_without_executing_in_test(self):
        self.app.store.set_paused(True)
        self.app.toggle_float()
        self.app.show_studio()
        self.app.chat.open_workspace()
        self.root.update()
        self.app.restart()
        args = self.app.restart_arguments
        self.assertIn(str(self.profile), args)
        self.assertIn("--studio", args)
        self.assertIn("--desktop", args)
        self.assertIn("--workspace", args)
        self.assertTrue(Store(self.profile).read()["paused"])
        self.assertTrue(self.app.chat.closed)

    def test_workspace_launch_signals_existing_companion_instead_of_second_app(self):
        first = Instance(self.profile)
        try:
            second = Instance(self.profile, command="workspace")
            try:
                self.assertFalse(second.primary)
                self.assertTrue(first.workspace_requested())
                self.assertFalse(first.requested())
                self.assertFalse(first.workspace_requested())
            finally:
                second.close()
        finally:
            first.close()

    def test_workspace_reopen_restores_minimized_window_without_duplicate(self):
        self.app.chat.open_workspace()
        panel = self.app.chat.workspace_panel
        self.root.update()
        panel.window.iconify()
        self.root.update()
        self.assertEqual(panel.window.state(), "iconic")
        self.app.chat.open_workspace()
        self.root.update()
        self.assertIs(self.app.chat.workspace_panel, panel)
        self.assertIn(panel.window.state(), ("normal", "zoomed"))
        self.assertTrue(panel.window.winfo_viewable())

    def test_workspace_captures_active_monitor_before_creating_window(self):
        area = (-1680, 35, 0, 1037)
        with patch("aura.presence.work_area", return_value=area), patch("aura.workspace_ui.WorkspacePanel") as panel:
            self.app.chat.open_workspace()
        panel.return_value.present.assert_called_once_with(area=area)
        self.app.chat.workspace_panel = None

    def test_centered_window_fits_secondary_monitor_and_small_work_area(self):
        self.assertEqual(centered_position((-1680, 35, 0, 1037), 1040, 860), (-1360, 106, 1040, 860))
        self.assertEqual(centered_position((-800, -600, 0, 0), 1040, 860), (-800, -600, 800, 600))
