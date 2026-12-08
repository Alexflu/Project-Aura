import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch

from aura.core import AuraError
from aura.local_model import configure_runtime, ensure_running, runtime_config, runtime_config_path, runtime_environment
from aura.workspace import set_workspace_location


class LocalRuntimeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.profile = self.base / "profile.db"
        set_workspace_location(self.profile, self.base / "workspace")
        self.executable = self.base / "runtime" / "ollama.exe"
        self.executable.parent.mkdir()
        self.executable.write_bytes(b"fixture only, never executed")
        self.models = self.base / "model-drive" / "models"

    def test_settings_preserve_selected_drive_and_cloud_disabled_environment(self):
        config = configure_runtime(self.profile, self.executable, self.models)
        self.assertEqual(runtime_config(self.profile), config)
        with patch.dict(os.environ, {"OLLAMA_NO_CLOUD": "0", "OLLAMA_MODELS": "wrong"}):
            env = runtime_environment(self.profile, config)
            self.assertEqual(env["OLLAMA_MODELS"], str(self.models))
            self.assertEqual(env["OLLAMA_HOST"], "127.0.0.1:11434")
            self.assertEqual(env["OLLAMA_NO_CLOUD"], "1")
            self.assertEqual(env["OLLAMA_KEEP_ALIVE"], "60s")
            self.assertTrue(Path(env["TEMP"]).is_relative_to(self.base / "workspace"))
            self.assertEqual(os.environ["OLLAMA_NO_CLOUD"], "0")

    def test_unconfigured_or_already_running_server_does_not_spawn(self):
        with patch("aura.local_model.subprocess.Popen") as process:
            ensure_running(self.profile)
            process.assert_not_called()
        configure_runtime(self.profile, self.executable, self.models)
        with patch("aura.local_model.running", return_value=True), patch("aura.local_model.subprocess.Popen") as process:
            ensure_running(self.profile)
            process.assert_not_called()

    def test_startup_uses_configured_executable_without_shell_and_waits_until_ready(self):
        configure_runtime(self.profile, self.executable, self.models)
        child = Mock()
        child.poll.return_value = None
        with patch("aura.local_model.running", side_effect=[False, False, True]), \
             patch("aura.local_model.subprocess.Popen", return_value=child) as process, \
             patch("aura.local_model.time.sleep"):
            ensure_running(self.profile)
        self.assertEqual(process.call_args.args[0], [str(self.executable), "serve"])
        self.assertNotIn("shell", process.call_args.kwargs)
        self.assertEqual(process.call_args.kwargs["env"]["OLLAMA_NO_CLOUD"], "1")

    def test_invalid_configuration_preserved_and_cancel_does_not_spawn(self):
        configure_runtime(self.profile, self.executable, self.models)
        cancel = threading.Event()
        cancel.set()
        with patch("aura.local_model.subprocess.Popen") as process:
            with self.assertRaisesRegex(AuraError, "cancelled"):
                ensure_running(self.profile, cancel)
            process.assert_not_called()
        runtime_config_path(self.profile).write_text('{"schema":99}', encoding="utf-8")
        with self.assertRaisesRegex(AuraError, "preserved"):
            runtime_config(self.profile)
        self.assertEqual(json.loads(runtime_config_path(self.profile).read_text()), {"schema": 99})
