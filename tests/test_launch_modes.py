import json
import tempfile
import unittest
import tkinter as tk
from pathlib import Path
from unittest.mock import patch

from aura.core import AuraError, Store
from aura.chat import codex_executable, launch_arguments, save_engine, ChatError
from aura.launch_mode import read_mode, save_mode, restart_arguments


class LaunchModeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.profile = Store(self.root / "aura.db").path

    def test_modes_share_profile_and_preserve_private_settings(self):
        before = Store(self.profile).read()
        self.assertEqual(read_mode(self.profile), "avatar")
        save_mode(self.profile, "voice")
        self.assertEqual(read_mode(self.profile), "voice")
        args = restart_arguments(self.profile, "voice", visible=True)
        self.assertIn("--voice-only", args)
        self.assertIn(str(self.profile), args)
        self.assertNotIn("--desktop", args)
        self.assertEqual(Store(self.profile).read(), before)
        save_mode(self.profile, "avatar")
        self.assertEqual(read_mode(self.profile), "avatar")

    def test_invalid_mode_is_visible_and_can_be_recovered(self):
        self.profile.with_suffix(".launch.json").write_text("broken")
        with self.assertRaises(AuraError): read_mode(self.profile)
        save_mode(self.profile, "avatar")
        self.assertEqual(read_mode(self.profile), "avatar")

    def test_portable_engine_and_bridge_are_found_without_source_python(self):
        engine = self.root / "codexAura/codex-rs/target/debug/codex.exe"
        engine.parent.mkdir(parents=True)
        engine.touch()
        app = self.root / "Project-Aura-Windows/preview/ProjectAura/ProjectAura.exe"
        bridge = app.parent / "bridge/AuraMCP.exe"
        bridge.parent.mkdir(parents=True)
        bridge.touch()
        config = self.root / "config"
        config.mkdir()
        with patch("aura.chat.sys.frozen", True, create=True), patch("aura.chat.sys.executable", str(app)), \
             patch("aura.chat.ROOT", app.parent / "_internal"), \
             patch.dict("os.environ", {"AURA_CODEX_EXE": "", "CODEX_HOME": str(config)}):
            self.assertEqual(codex_executable(self.profile), engine.resolve())
            args = launch_arguments(self.profile)
            self.assertIn("mcp_servers.project_aura.command=" + json.dumps(str(bridge)), args)
            self.assertIn("mcp_servers.project_aura.args=" + json.dumps(["--data", str(self.profile)]), args)
            self.assertFalse(any("run_aura.py" in a for a in args))

    def test_explicit_engine_setting_takes_priority_and_missing_path_is_reported(self):
        engine = self.root / "engine/codex.exe"
        engine.parent.mkdir()
        engine.touch()
        save_engine(self.profile, engine)
        with patch.dict("os.environ", {"AURA_CODEX_EXE": ""}):
            self.assertEqual(codex_executable(self.profile), engine.resolve())
        with patch.dict("os.environ", {"AURA_CODEX_EXE": str(self.root / "missing.exe")}):
            with self.assertRaises(ChatError): codex_executable(self.profile)

    def test_mode_launch_signals_existing_profile_once(self):
        from aura.tray import Instance
        import os
        if os.name != "nt": self.skipTest("Windows named events")
        first = Instance(self.profile)
        try:
            for mode in ("voice", "avatar"):
                second = Instance(self.profile, command=mode)
                try:
                    self.assertFalse(second.primary)
                    self.assertEqual(first.mode_requested(), mode)
                    self.assertIsNone(first.mode_requested())
                    self.assertFalse(first.requested())
                finally:
                    second.close()
        finally:
            first.close()

    def test_voice_host_hides_to_tray_without_loading_avatar_or_idle_worker(self):
        from unittest.mock import Mock
        from aura.voice_app import VoiceApp
        root = tk.Tk()
        root.withdraw()
        with patch("aura.shell.Avatar", side_effect=AssertionError("Avatar loaded")), \
             patch("aura.workspace_idle.IdleCreativity", side_effect=AssertionError("Idle worker loaded")):
            app = VoiceApp(root, Store(self.profile))
            app.chat.started = True  # UI test never connects to a provider.
            app.tray = Mock()
            try:
                app.show_studio()
                root.update()
                app.hide_studio()
                root.update()
                self.assertEqual(root.state(), "withdrawn")
                self.assertFalse(app.chat.closed)
                self.assertFalse(hasattr(app, "idle_creativity"))
                self.assertFalse(hasattr(app, "model"))
                app.switch_mode("avatar")
                self.assertIn("--avatar", app.restart_arguments)
                self.assertTrue(app.chat.closed)
                self.assertEqual(read_mode(self.profile), "avatar")
            finally:
                if not app.chat.closed: app.close()
