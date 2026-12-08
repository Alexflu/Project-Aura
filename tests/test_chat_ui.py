"""Real Tk layout checks with isolated history and no engine or audio capture."""
from pathlib import Path
import queue
import tempfile
import time
import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from aura.chat_ui import ChatPanel
from aura.core import Store


class ChatLayoutTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        self.root.withdraw()
        self.root.geometry("760x620")
        self.panel = ChatPanel(self.root, Store(Path(self.folder.name) / "aura.db").path, speak=Mock())
        self.panel.started = True
        self.panel.pack(fill="both", expand=True)
        self.addCleanup(self.shutdown)

    def shutdown(self):
        self.panel.voice_service = None
        self.panel.close()
        self.root.destroy()

    def settle(self):
        for _ in range(5):
            self.root.update()
            time.sleep(.02)

    def long_history(self):
        self.panel.messages = [{"role": "You" if i % 2 else "Aura", "text": f"Message {i}. " + "A wrapped line of conversation. " * 18}
                               for i in range(50)]

    def test_open_conversation_scrolls_to_latest_even_before_window_maps(self):
        self.long_history()
        self.panel.client = Mock(open_thread=lambda _: {"thread": {"id": "saved"}})
        self.panel.client.events = queue.Queue()
        self.panel.history = Mock()
        self.panel.work = lambda operation, done: done(operation())
        self.panel.refresh_chats = Mock()
        self.panel.record_chat = Mock()
        with patch("aura.chat_ui.conversation_items", return_value=self.panel.messages):
            self.panel.open_thread("saved")
        self.root.deiconify()
        self.settle()
        self.assertGreater(self.panel.transcript.yview()[1], .99)
        self.assertIn("Message 49", self.panel.transcript.get("@0,0", "end"))
        self.panel.transcript.yview_moveto(0)
        self.settle()
        with patch("aura.chat_ui.conversation_items", return_value=self.panel.messages):
            self.panel.open_thread("another")
        self.settle()
        self.assertGreater(self.panel.transcript.yview()[1], .99)

    def test_streaming_preserves_reader_position_and_follows_when_at_bottom(self):
        self.root.deiconify()
        self.long_history()
        self.panel.render(latest=True)
        self.settle()
        self.panel.transcript.yview_moveto(.25)
        self.settle()
        before = self.panel.transcript.index("@0,0")
        self.panel.messages[-1]["text"] += " More streamed text."
        self.panel.render()
        self.settle()
        # Tk estimates the total height of wrapped text lazily, so scrollbar
        # fractions can change while the actual reading position stays put.
        self.assertEqual(self.panel.transcript.index("@0,0"), before)
        self.panel.transcript.see("end")
        self.settle()
        self.panel.messages[-1]["text"] += " Another wrapped reply." * 10
        self.panel.render()
        self.settle()
        self.assertGreater(self.panel.transcript.yview()[1], .99)

    def test_settings_fit_separate_window_and_device_selection_uses_host(self):
        self.root.deiconify()
        self.settle()
        before = self.panel.transcript.winfo_height()
        with patch.object(self.panel, "open_voice") as open_voice:
            self.panel.toggle_voice_settings()
            open_voice.assert_called_once()
        self.settle()
        window = self.panel.voice_settings_window
        self.assertEqual(self.panel.transcript.winfo_height(), before)
        for control in (self.panel.microphones, self.panel.speakers, self.panel.idle):
            self.assertTrue(control.winfo_viewable())
            self.assertLessEqual(control.winfo_rooty() + control.winfo_height(), window.winfo_rooty() + window.winfo_height())
        self.assertFalse(hasattr(self.panel, "read_button"))
        service = SimpleNamespace(closed=False, active=False, starting=False, heartbeat=time.monotonic(),
            wake_connection_lost=False, wake_request=None, error=None, wake_blocked=False,
            wake=SimpleNamespace(error="", listening=False), browser_ready=True, browser_status="Ready",
            audio_diagnostics={}, commands=[], devices=[{"id":"", "label":"Default"}, {"id":"usb", "label":"USB microphone"}],
            selected_device="", outputs=["USB speakers"], command=Mock())
        self.panel.voice_service = service
        self.panel.refresh_voice_controls()
        self.panel.microphones.current(1)
        self.panel.select_microphone()
        service.command.assert_called_once_with("device", value="usb")
        self.assertIn("USB speakers", self.panel.speakers.cget("values"))
        self.panel.speakers.set("USB speakers")
        self.panel.select_speaker()
        self.assertEqual(Store(self.panel.profile).voice_output(), "USB speakers")

    def test_mute_control_shows_measured_input_quiet_and_muted_states(self):
        button = self.panel.mute_button
        button.show_input("listening", .15, False)
        self.assertIn("Input", button.cget("text"))
        input_icon = button.cget("image")
        button.show_input("listening", 0, False)
        self.assertIn("Quiet", button.cget("text"))
        self.assertNotEqual(input_icon, button.cget("image"))
        button.show_input("muted", .15, True)
        self.assertIn("Unmute mic", button.cget("text"))
        self.assertEqual(button.displayed[0][1], 0)

    def test_call_button_starts_and_ends_without_a_second_end_control(self):
        panel=self.panel
        service=SimpleNamespace(closed=False,active=False,starting=False,heartbeat=time.monotonic(),
            wake_connection_lost=False,wake_request=None,error=None,wake_blocked=False,
            wake=SimpleNamespace(error="",listening=False),browser_ready=True,browser_status="Ready",
            audio_diagnostics={},commands=[],devices=[],selected_device="",outputs=[])
        service.command=lambda action,**kw:service.commands.append(dict(action=action,**kw))
        panel.voice_service=service;panel.client=Mock();panel.thread_id="saved"
        panel.refresh_voice_controls()
        self.assertEqual(panel.voice_button.cget("text"),"Start call")
        panel.voice_button.invoke()
        self.assertEqual(service.commands,[{"action":"start"}])
        self.assertEqual(panel.voice_button.cget("text"),"End call")
        service.commands.clear();service.active=True;service.browser_connected=True;service.browser_mic=False
        panel.refresh_voice_controls();panel.voice_button.invoke()
        self.assertEqual(service.commands,[{"action":"end"}])
        self.assertEqual(panel.voice_button.cget("text"),"Ending call…")
        self.assertFalse(hasattr(panel,"end_button"))

    def test_stop_reply_interrupts_generation_without_ending_the_call(self):
        panel=self.panel;panel.busy=True
        with patch.object(panel,"close_voice") as end,patch.object(panel,"interrupt") as interrupt:
            panel.stop_speech=Mock();panel.stop_reply()
            interrupt.assert_called_once();end.assert_not_called();panel.stop_speech.assert_not_called()
        self.assertTrue(panel.stop_pending)

    def test_disconnect_queues_one_retry_and_manual_click_replaces_it(self):
        panel=self.panel
        panel.handle({"method":"aura/disconnected","params":{}})
        first=panel.retry_job
        self.assertIsNotNone(first)
        panel.handle({"method":"aura/disconnected","params":{}})
        self.assertEqual(panel.retry_job,first)
        self.assertEqual(len(panel.messages),1)
        with patch.object(panel,"connect") as connect:
            panel.connection_button.invoke()
            connect.assert_called_once()
        self.assertIsNone(panel.retry_job)
        self.assertEqual(panel.retry_attempt,0)
        with self.assertRaises(tk.TclError):self.root.tk.call('after','info',first)

    def test_retry_resumes_saved_chat_and_keeps_unsent_draft(self):
        from aura.chat import ChatHistory
        history=ChatHistory(self.panel.profile);history.select("saved-conversation")
        client=Mock();client.events=queue.Queue()
        client.open_thread.return_value={"thread":{"id":"saved-conversation","turns":[]}}
        panel=self.panel;panel.client_factory=lambda profile:client
        panel.work=lambda operation,done:done(operation())
        panel.entry.insert("1.0","Unsent draft")
        panel.recovering=True;panel.connect()
        client.initialize.assert_called_once();client.open_thread.assert_called_once_with("saved-conversation")
        client.call.assert_not_called()
        self.assertEqual(panel.entry.get("1.0","end-1c"),"Unsent draft")
        self.assertEqual(panel.thread_id,"saved-conversation")
        self.assertEqual(panel.retry_attempt,0)
        self.assertFalse(panel.recovering)

    def test_sign_in_errors_do_not_retry_forever(self):
        self.panel.connecting=True
        self.panel.fail("Sign in to Codex first, then click the connection indicator.")
        self.assertIsNone(self.panel.retry_job)
        self.assertFalse(self.panel.recovering)


if __name__ == "__main__":
    unittest.main()
