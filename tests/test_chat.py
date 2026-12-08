from pathlib import Path
import json
import queue
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import Mock, patch

from aura.chat import ChatError, ChatHistory, RpcClient, conversation_items, launch_arguments, launch_environment

SERVER = r'''
import json, sys, time
for line in sys.stdin:
    message = json.loads(line)
    method = message.get('method')
    if method == 'exit':
        sys.exit(0)
    if method == 'timeout':
        continue
    if method == 'echo':
        print(json.dumps({'method':'item/agentMessage/delta','params':{'delta':'Hello'}}),flush=True)
        print(json.dumps({'id':900,'method':'item/commandExecution/requestApproval','params':{'command':'example'}}),flush=True)
        print(json.dumps({'id':message['id'],'result':message['params']}),flush=True)
    if method == 'error':
        print(json.dumps({'id':message['id'],'error':{'message':'Sign-in expired'}}),flush=True)
'''


class ChatTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.profile = Path(temp.name) / "profile.db"

    def client(self):
        client = RpcClient(self.profile, [sys.executable, "-X", "utf8", "-u", "-c", SERVER])
        self.addCleanup(client.close)
        return client

    def test_interleaved_streaming_and_approval_do_not_swallow_response(self):
        client = self.client()
        self.assertEqual(client.call("echo", {"text": "violet 🌙"}), {"text": "violet 🌙"})
        self.assertEqual(client.events.get(timeout=2)["params"]["delta"], "Hello")
        request = client.events.get(timeout=2)
        self.assertEqual(request["id"], 900)
        client.send({"id": 900, "result": {"decision": "decline"}})
        self.assertFalse(client.pending)

    def test_engine_exit_unblocks_waiter_and_notifies_ui(self):
        client = self.client()
        with self.assertRaisesRegex(ChatError, "disconnected"):
            client.call("exit", {}, timeout=3)
        self.assertEqual(client.events.get(timeout=2)["method"], "aura/disconnected")

    def test_notification_observers_run_before_rpc_result_and_do_not_approve_requests(self):
        client=self.client()
        observed=[]
        remove=client.observe_notifications(observed.append)
        client.call("echo",{})
        self.assertEqual([item["method"] for item in observed],["item/agentMessage/delta"])
        self.assertIn("_aura_received_at",observed[0])
        remove();client.call("echo",{})
        self.assertEqual(len(observed),1)

    def test_timeout_and_rpc_error_are_visible_and_release_waiters(self):
        client = self.client()
        with self.assertRaisesRegex(ChatError, "did not finish"):
            client.call("timeout", {}, timeout=.05)
        with self.assertRaisesRegex(ChatError, "Sign-in expired"):
            client.call("error", {})
        self.assertFalse(client.pending)

    def test_close_is_idempotent_and_terminates_owned_process(self):
        client = self.client()
        client.close()
        client.close()
        self.assertIsNotNone(client.process.poll())
        with self.assertRaises(ChatError):
            client.call("echo", {})

    def test_saved_chat_selection_survives_restart_without_copying_transcript(self):
        history = ChatHistory(self.profile)
        history.select("first", "hello " * 50)
        history.select("second")
        history.select("second", "A familiar topic")
        reopened = ChatHistory(self.profile)
        self.assertEqual(reopened.data["selected"], "second")
        self.assertEqual(len(reopened.data["threads"]), 2)
        self.assertEqual(reopened.data["threads"][0]["title"], "A familiar topic")
        self.assertLessEqual(len(reopened.data["threads"][1]["title"]), 65)
        self.assertEqual(set(reopened.data), {"selected", "threads"})

    def test_corrupt_saved_list_is_preserved(self):
        path = self.profile.with_suffix(".chat.json")
        path.write_text("broken", encoding="utf-8")
        with self.assertRaisesRegex(ChatError, "preserved"):
            ChatHistory(self.profile)
        self.assertEqual(path.read_text(), "broken")

    def test_history_hydrates_only_user_visible_messages(self):
        thread = {"turns": [{"items": [
            {"id": "1", "type": "userMessage", "content": [{"type": "text", "text": "Hi"}]},
            {"id": "2", "type": "reasoning", "text": "private"},
            {"id": "3", "type": "agentMessage", "text": "Hello"},
        ]}]}
        self.assertEqual([(m["role"], m["text"]) for m in conversation_items(thread)], [("You", "Hi"), ("Aura", "Hello")])

    def test_unpersisted_new_thread_can_start_voice_without_hiding_saved_history_errors(self):
        client = RpcClient.__new__(RpcClient)
        client.created_threads = {"fresh"}
        def unsupported(*args, **kwargs):
            raise ChatError("thread/timeline/list is not supported yet")
        client.call = unsupported
        self.assertEqual(client.read_timeline("fresh"), [])
        with self.assertRaises(ChatError):
            client.read_timeline("saved")

    def test_config_is_scoped_to_process_and_current_aura_profile(self):
        config = self.profile.parent / "config.toml"
        original = '[mcp_servers.project_aura]\ncommand="python.exe"\n[mcp_servers.other]\ncommand="other.exe"\n'
        config.write_text(original)
        with patch.dict("os.environ", {"CODEX_HOME": str(config.parent)}), patch("aura.chat.codex_executable", return_value=Path("codex.exe")):
            args = launch_arguments(self.profile)
        self.assertIn("mcp_servers.other.enabled=false", args)
        self.assertTrue(any(str(self.profile).replace("\\", "\\\\") in arg for arg in args))
        self.assertEqual(config.read_text(), original)

    def test_new_and_resumed_chats_use_current_configured_access(self):
        from aura.chat import ROOT
        for configured in (None, "read-only", "workspace-write", "danger-full-access"):
            for thread_id in (None, "saved"):
                with self.subTest(configured=configured, thread_id=thread_id):
                    client = RpcClient.__new__(RpcClient)
                    client.profile = self.profile
                    client.created_threads = set()
                    client.read_timeline = Mock(return_value=[])
                    returned_id = thread_id or "new"
                    client.call = Mock(side_effect=[
                        {"config": {"sandbox_mode": configured}},
                        {"thread": {"id": returned_id}},
                    ])
                    with patch("aura.chat_context.companion_context", return_value="Shared context"):
                        result = client.open_thread(thread_id)
                    self.assertEqual(client.call.call_args_list[0].args,
                                     ("config/read", {"includeLayers": False, "cwd": str(ROOT)}))
                    method, params = client.call.call_args_list[1].args
                    self.assertEqual(method, "thread/resume" if thread_id else "thread/start")
                    self.assertEqual(params["sandbox"], configured or "read-only")
                    self.assertEqual(params["approvalPolicy"], "on-request")
                    self.assertEqual(params.get("threadId"), thread_id)
                    self.assertTrue(params["developerInstructions"].endswith("Shared context"))
                    self.assertEqual(result["thread"]["id"], returned_id)
                    if thread_id:
                        client.read_timeline.assert_called_once_with(thread_id)
                    else:
                        self.assertIn(returned_id, client.created_threads)

    def test_invalid_or_unreadable_access_config_does_not_open_a_thread(self):
        for config in ({"sandbox_mode": "unexpected-mode"}, ChatError("Configuration unavailable")):
            with self.subTest(config=config):
                client = RpcClient.__new__(RpcClient)
                client.profile = self.profile
                if isinstance(config, Exception):
                    client.call = Mock(side_effect=config)
                else:
                    client.call = Mock(return_value={"config": config})
                with patch("aura.chat_context.companion_context", return_value=""):
                    with self.assertRaises(ChatError):
                        client.open_thread("saved")
                self.assertEqual(client.call.call_count, 1)

    def test_standalone_child_does_not_inherit_packaged_runner_selection(self):
        import os
        with patch.dict(os.environ, {"CODEX_WINDOWS_REGISTERED_CORE": "1", "AURA_TEST_SENTINEL": "preserved"}):
            env = launch_environment()
            self.assertNotIn("CODEX_WINDOWS_REGISTERED_CORE", env)
            self.assertEqual(env["AURA_TEST_SENTINEL"], "preserved")
            self.assertEqual(os.environ["CODEX_WINDOWS_REGISTERED_CORE"], "1")


class ChatUiTests(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        from aura.chat_ui import ChatPanel
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("Desktop display unavailable")
        self.root.withdraw()
        self.panel = ChatPanel(self.root, Path(tempfile.gettempdir()) / "unused-chat.db")
        self.sent = []
        class Client:
            send = lambda _, message: self.sent.append(message)
            close = lambda _: None
        self.panel.client = Client()
        self.panel.thread_id = "open-thread"
        self.addCleanup(self.root.destroy)
        self.addCleanup(self.panel.close)

    def test_stream_final_reconciliation_filters_other_threads(self):
        panel = self.panel
        panel.handle({"method": "item/agentMessage/delta", "params": {"threadId": "different", "itemId": "x", "delta": "wrong"}})
        self.assertFalse(panel.messages)
        panel.handle({"method": "item/agentMessage/delta", "params": {"threadId": "open-thread", "itemId": "a", "delta": "Hello"}})
        panel.handle({"method": "item/completed", "params": {"threadId": "open-thread", "item": {"type": "agentMessage", "id": "a", "text": "Hello Alex"}}})
        self.assertEqual(len(panel.messages), 1)
        self.assertEqual(panel.last_reply, "Hello Alex")

    def test_approval_waits_for_user_and_close_cancels_it(self):
        panel = self.panel
        panel.request({"id": 8, "method": "item/commandExecution/requestApproval", "params": {"threadId": "open-thread", "command": "example", "availableDecisions": ["accept", "decline", "cancel"]}})
        self.assertFalse(self.sent)
        self.assertIn(8, panel.dialogs)
        self.assertNotEqual(self.root.state(), "withdrawn")
        panel.dismiss_dialogs()
        self.assertEqual(self.sent, [{"id": 8, "result": {"decision": "cancel"}}])

    def test_stop_cancels_deferred_voice_reopen(self):
        from unittest.mock import Mock, patch
        panel = self.panel
        panel.voice_closing = Mock(is_alive=lambda: True)
        callbacks = []
        with patch.object(panel, "after", side_effect=lambda delay, callback: callbacks.append(callback)):
            panel.open_voice(start_call=True)
        self.assertEqual(len(callbacks), 1)
        panel.close_voice()
        with patch.object(panel, "open_voice") as reopened:
            callbacks[0]()
            reopened.assert_not_called()

    def test_unsupported_permission_requests_never_grant_access(self):
        self.panel.request({"id": 9, "method": "item/permissions/requestApproval", "params": {"threadId": "open-thread", "permissions": {"fileSystem": {"write": ["C:/"]}}}})
        self.assertEqual(self.sent[0]["result"]["permissions"], {})

    def test_completed_turn_reenables_chat_and_retains_interruption(self):
        self.panel.busy = True
        self.panel.handle({"method": "turn/completed", "params": {"threadId": "open-thread", "turn": {"id": "t", "status": "interrupted"}}})
        self.assertFalse(self.panel.busy)
        self.assertIn("t", self.panel.completed_turns)
        self.assertIn("Stopped", self.panel.status.get())


if __name__ == "__main__":
    unittest.main()
