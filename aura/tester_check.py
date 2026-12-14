"""Explicit isolated smoke check of the packaged tester paths. No model calls."""
from pathlib import Path
import json
import os
import tempfile
import traceback
from unittest.mock import patch


def run_check(report_path):
    from . import __version__
    report_path = Path(report_path).resolve()
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report = {"version": __version__, "ok": False, "checks": [], "callback_errors": []}
    app = session = None
    try:
        import tkinter as tk
        from .core import Store
        from .chat import launch_arguments, codex_executable
        from .ui import App, prepare_display
        from .tester_setup import AccountSetup, auto_connect, read_setup
        with tempfile.TemporaryDirectory(prefix="aura-tester-check-") as temp:
            profile = Path(temp) / "profile.db"
            (Path(temp) / "codex").mkdir()
            (Path(temp) / "local").mkdir()
            # These environment overrides are confined to this explicit check.
            with patch.dict(os.environ, {"CODEX_HOME": str(Path(temp) / "codex"),
                                         "LOCALAPPDATA": str(Path(temp) / "local")}):
                prepare_display()
                root = tk.Tk()
                root.withdraw()
                app = App(root, Store(profile))
                root.report_callback_exception = lambda *e: report["callback_errors"].append(str(e[1]))
                app.chat.start()
                assert app.chat.client is None and not app.chat.connecting
                assert app.model_library.selected == "@original"
                report["checks"].append("Fresh profile loads bundled avatar without starting chat")
                app.open_setup()
                setup = app.setup_dialog
                setup.window.withdraw()
                root.update()
                assert setup.session.client is None
                with patch.object(app, "show_studio"):
                    setup.finish("local")
                assert read_setup(profile)["mode"] == "local" and not auto_connect(profile)
                app.open_feedback()
                feedback = app.feedback_dialog
                feedback.window.withdraw()
                feedback.title.insert(0, "Tester feedback check")
                feedback.body.insert("1.0", "A repeatable example.\nUnicode: 日本語 🌙")
                feedback.preview()
                with patch("webbrowser.open", return_value=True) as browser:
                    feedback.github()
                    assert browser.call_args.args[0].startswith("https://github.com/Alexflu/Project-Aura/issues/new?")
                root.update()
                report["checks"].append("Setup local choice persists; feedback preview and browser draft work")
                assert not report["callback_errors"], report["callback_errors"]
                app.close()
                app = None
                report["checks"].append("Windows close cleanly")
                session = AccountSetup(profile)
                account = session.check()
                assert account.get("requiresOpenaiAuth") is True and not account.get("account")
                assert (codex_executable().parent / "codex-app-server.exe").is_file()
                args = launch_arguments(profile)
                if getattr(__import__("sys"), "frozen", False):
                    assert any("AuraMCP.exe" in part for part in args)
                    report["checks"].append("Packaged chat resolves its own MCP bridge")
                report["checks"].append("Engine starts with empty credentials and reports sign-in needed")
                session.close()
                session = None
        report["ok"] = True
    except Exception:
        report["error"] = traceback.format_exc()
    finally:
        if session:
            session.close()
        if app:
            app.close()
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0 if report["ok"] else 1
