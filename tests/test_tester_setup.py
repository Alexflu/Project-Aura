import json
import os
from pathlib import Path
import queue
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from aura.chat import ChatError, RpcClient, codex_executable, launch_arguments
from aura.tester_setup import AccountSetup, auto_connect, read_setup, save_setup, safe_login_url


class SetupTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.profile = self.root / "test.db"

    def test_new_and_local_profiles_never_auto_connect_but_existing_chats_do(self):
        self.assertFalse(auto_connect(self.profile))
        self.profile.with_suffix(".chat.json").write_text("{}")
        self.assertTrue(auto_connect(self.profile))
        save_setup(self.profile, "local")
        self.assertFalse(auto_connect(self.profile))
        save_setup(self.profile, "chatgpt")
        self.assertTrue(auto_connect(self.profile))
        self.assertEqual(read_setup(self.profile), {"schema": 1, "mode": "chatgpt"})

    def test_broken_setup_is_not_overwritten_by_reading(self):
        file = self.profile.with_suffix(".setup.json")
        for text in ("bad", "[]", '{"schema":1,"mode":"unknown"}'):
            file.write_text(text)
            self.assertIsNone(read_setup(self.profile))
            self.assertEqual(file.read_text(), text)

    def test_login_urls_reject_non_https_lookalikes_userinfo_and_unexpected_ports(self):
        good = "https://auth.openai.com/oauth/authorize?state=opaque"
        self.assertEqual(safe_login_url(good), good)
        for bad in ("http://auth.openai.com", "https://auth.openai.com.evil.example",
                    "https://someone@auth.openai.com", "file:///test",
                    "https://auth.openai.com:444/", "javascript:alert(1)"):
            with self.subTest(url=bad), self.assertRaises(ChatError):
                safe_login_url(bad)

    def test_bundled_engine_found_without_a_developer_checkout(self):
        engine = self.root / "engine" / "codex.exe"
        engine.parent.mkdir()
        engine.touch()
        with patch.dict(os.environ, {}, clear=True), patch("sys.frozen", True, create=True), \
                patch("sys.executable", str(self.root / "ProjectAura.exe")):
            self.assertEqual(codex_executable(), engine.resolve())
            with patch.dict(os.environ, {"AURA_CODEX_EXE": str(self.root / "absent.exe")}):
                with self.assertRaisesRegex(ChatError, "selected"):
                    codex_executable()

    def test_frozen_chat_uses_bundled_bridge_and_preserves_user_config(self):
        bridge = self.root / "bridge" / "AuraMCP.exe"
        bridge.parent.mkdir()
        bridge.touch()
        config = self.root / "config.toml"
        config.write_text('[mcp_servers.other]\ncommand="something"\n')
        with patch.dict(os.environ, {"CODEX_HOME": str(self.root)}), \
                patch("sys.frozen", True, create=True), patch("sys.executable", str(self.root / "ProjectAura.exe")), \
                patch("aura.chat.codex_executable", return_value=Path("codex.exe")):
            args = launch_arguments(self.profile)
        command = next(value.split("=", 1)[1] for value in args
                       if value.startswith("mcp_servers.project_aura.command="))
        # Windows CI can expose TEMP through an 8.3 alias (RUNNER~1).
        # Check the executable itself, regardless of the path's spelling.
        self.assertTrue(Path(json.loads(command)).samefile(bridge))
        self.assertIn("mcp_servers.project_aura.args=" + json.dumps(["--data", str(self.profile)]), args)
        self.assertIn("mcp_servers.other.enabled=false", args)
        self.assertEqual(config.read_text(), '[mcp_servers.other]\ncommand="something"\n')

    def test_unauthenticated_setup_can_initialize_without_quota_or_conversation_requests(self):
        client = RpcClient.__new__(RpcClient)
        client.call = Mock(side_effect=[{}, {"requiresOpenaiAuth": True, "account": None}])
        client.send = Mock()
        client.usage = Mock()
        self.assertIsNone(client.initialize(require_auth=False)["account"])
        self.assertEqual([call.args[0] for call in client.call.call_args_list],
                         ["initialize", "account/read"])
        client.usage.workspace.assert_not_called()

    def test_login_uses_engine_browser_flow_and_cancels_prior_attempt(self):
        client = Mock()
        client.initialize.return_value = {"requiresOpenaiAuth": True, "account": None}
        session = AccountSetup(self.profile, Mock(return_value=client))
        client.call.side_effect = [
            {"type": "chatgpt", "loginId": "first", "authUrl": "https://auth.openai.com/authorize"},
            {"requiresOpenaiAuth": True, "account": None}, {"status": "canceled"},
            {"type": "chatgpt", "loginId": "second", "authUrl": "https://auth.openai.com/authorize"}]
        with patch("aura.tester_setup.codex_executable", return_value=Path("engine.exe")):
            self.assertFalse(session.login()["ready"])
            session.login()
        self.assertEqual(client.call.call_args_list[2].args,
                         ("account/login/cancel", {"loginId": "first"}))
        self.assertEqual(session.login_id, "second")
        self.assertNotIn("thread/start", [c.args[0] for c in client.call.call_args_list])
        session.close()
        client.close.assert_called_once()

    def test_existing_signin_does_not_start_another_login(self):
        client = Mock()
        client.initialize.return_value = {"requiresOpenaiAuth": True, "account": {"type": "chatgpt"}}
        session = AccountSetup(self.profile, Mock(return_value=client))
        with patch("aura.tester_setup.codex_executable", return_value=Path("engine.exe")):
            self.assertTrue(session.login()["ready"])
        client.call.assert_not_called()
        session.close()

    def test_close_during_engine_creation_disposes_late_process(self):
        client = Mock()
        session = None
        def create(*args, **kwargs):
            session.close()
            return client
        session = AccountSetup(self.profile, create)
        with patch("aura.tester_setup.codex_executable", return_value=Path("engine.exe")):
            with self.assertRaises(ChatError):
                session.check()
        client.close.assert_called_once()
        client.initialize.assert_not_called()


if __name__ == "__main__":
    unittest.main()
