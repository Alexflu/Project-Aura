import unittest
from unittest.mock import Mock, patch
from aura import windows_admin


class AdministratorLaunchTests(unittest.TestCase):
    def test_no_opt_in_or_already_elevated_does_not_relaunch(self):
        shell = Mock()
        with patch.object(windows_admin.sys, "platform", "win32"), \
             patch.object(windows_admin.ctypes, "windll", Mock(shell32=shell), create=True):
            with patch.object(windows_admin, "administrator_required", return_value=False):
                self.assertFalse(windows_admin.relaunch_as_administrator())
                shell.IsUserAnAdmin.assert_not_called()
            shell.IsUserAnAdmin.return_value = 1
            with patch.object(windows_admin, "administrator_required", return_value=True):
                self.assertFalse(windows_admin.relaunch_as_administrator())
                shell.ShellExecuteW.assert_not_called()

    def test_elevation_preserves_arguments_and_failure_stops_launch(self):
        shell = Mock()
        shell.IsUserAnAdmin.return_value = 0
        with patch.object(windows_admin.sys, "platform", "win32"), \
             patch.object(windows_admin.ctypes, "windll", Mock(shell32=shell), create=True), \
             patch.object(windows_admin, "administrator_required", return_value=True), \
             patch.object(windows_admin.sys, "frozen", False, create=True), \
             patch.object(windows_admin.sys, "orig_argv", ["pythonw", "-B", "D:/Aura Files/desktop.py", "--voice"]):
            shell.ShellExecuteW.return_value = 42
            self.assertTrue(windows_admin.relaunch_as_administrator())
            call = shell.ShellExecuteW.call_args.args
            self.assertEqual(call[1], "runas")
            self.assertEqual(call[3], '-B "D:/Aura Files/desktop.py" --voice')
            for result in (None, 5, 31, 32):
                shell.ShellExecuteW.return_value = result
                with self.assertRaises(OSError):
                    windows_admin.relaunch_as_administrator()
