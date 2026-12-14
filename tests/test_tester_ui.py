from pathlib import Path
import queue
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from aura.core import Store
from aura.chat_ui import ChatPanel
from aura.feedback_ui import FeedbackDialog
from aura.setup_ui import SetupDialog
from aura.tester_setup import read_setup


class TesterUITests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.profile = Store(Path(self.folder.name) / "test.db").path
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.withdraw()
        self.addCleanup(self.root.destroy)

    def setup_dialog(self):
        session = Mock()
        session.client = None
        session.login_id = "login"
        done = Mock()
        dialog = SetupDialog(self.root, self.profile, done, session_factory=lambda _: session)
        dialog.window.withdraw()
        self.addCleanup(dialog.close)
        return dialog, session, done

    def test_local_path_is_persistent_and_starts_no_engine(self):
        dialog, session, done = self.setup_dialog()
        dialog.finish("local")
        done.assert_called_once_with("local")
        session.check.assert_not_called()
        session.login.assert_not_called()
        self.assertEqual(read_setup(self.profile)["mode"], "local")
        factory = Mock()
        panel = ChatPanel(self.root, self.profile, client_factory=factory, auto_connect=False)
        self.addCleanup(panel.close)
        panel.start()
        panel.manual_reconnect()
        factory.assert_not_called()

    def test_login_completion_before_worker_result_is_not_lost(self):
        dialog, session, done = self.setup_dialog()
        session.client = Mock(events=queue.Queue())
        session.client.events.put({"method": "account/login/completed",
                                  "params": {"loginId": "login", "success": True}})
        dialog.busy = True
        dialog.window.after_cancel(dialog.job)
        dialog.poll()
        self.assertTrue(dialog.verify_pending)
        self.assertFalse(session.check.called)
        dialog.busy = False
        dialog.check = Mock()
        dialog.window.after_cancel(dialog.job)
        dialog.poll()
        dialog.check.assert_called_once()

    def test_opening_setup_does_not_open_a_browser_or_login(self):
        with patch("webbrowser.open") as browser:
            dialog, session, done = self.setup_dialog()
            self.root.update()
            browser.assert_not_called()
            session.login.assert_not_called()
            session.check.assert_not_called()

    def test_existing_api_key_shows_separate_billing_before_continue(self):
        dialog, session, done = self.setup_dialog()
        dialog.checked({"account": {"type": "apiKey"}, "requiresOpenaiAuth": True})
        self.assertIn("billed separately", dialog.status.get())
        done.assert_not_called()

    def test_feedback_preview_matches_export_and_browser_gets_only_report(self):
        dialog = FeedbackDialog(self.root)
        dialog.window.withdraw()
        dialog.title.insert(0, "Resize issue 🌙")
        dialog.body.insert("1.0", "Resize the window.\nThe text clips.")
        dialog.preview()
        before = dialog.preview_text.get("1.0", "end-1c")
        self.assertIn("Resize issue 🌙", before)
        self.assertIn("The text clips.", before)
        with patch("webbrowser.open", return_value=True) as browser:
            dialog.github()
            self.assertTrue(browser.call_args.args[0].startswith("https://github.com/Alexflu/Project-Aura/issues/new?"))
        self.assertIn("Draft opened", dialog.status.get())

    def test_feedback_long_report_copies_complete_body(self):
        dialog = FeedbackDialog(self.root)
        dialog.window.withdraw()
        dialog.title.insert(0, "Long report")
        body = "Full report 🌙\n" * 400
        dialog.body.insert("1.0", body)
        with patch("webbrowser.open", return_value=True), \
                patch.object(dialog.window, "clipboard_clear"), \
                patch.object(dialog.window, "clipboard_append") as copy:
            dialog.github()
        self.assertEqual(copy.call_args.args[0].count("Full report"), 400)
        self.assertIn("Paste", dialog.status.get())


if __name__ == "__main__":
    unittest.main()
