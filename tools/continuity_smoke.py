"""Exercise real task-memory widgets and restart Studio with a temporary profile."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tkinter as tk
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from aura.core import Store, AuraError
from aura.ui import App, prepare_display


def worker(profile, phase, screenshots):
    prepare_display()
    root = tk.Tk()
    if phase == "desktop":
        from tools.unreal_desktop import DesktopControls
        renderer = Mock()
        renderer.poll.return_value = None
        renderer.wait.return_value = 0
        renderer.terminate.side_effect = lambda: setattr(renderer.poll, "return_value", 0)
        with patch("tools.unreal_desktop.PROJECT", profile.parent / "Unreal" / "test.uproject"), \
             patch("tools.unreal_desktop.launch_command", return_value=["mock-renderer"]), \
             patch("tools.unreal_desktop.runtime_environment", return_value={}), \
             patch("tools.unreal_desktop.subprocess.Popen", return_value=renderer):
            controls = DesktopControls(root, Path("unused-engine"), profile_path=profile)
            try:
                assert controls.memory_hint.get() == "Resume: Resume the prototype after a restart"
                controls.open_memory()
                assert controls.memory_panel.revision == 2
                controls.pause()
                assert controls.store.read()["paused"]
                controls.pause()
                assert not controls.store.read()["paused"]
                root.update_idletasks()
            finally:
                controls.close()
        return
    app = App(root, Store(profile))
    try:
        if phase == "seed":
            app.open_memory()
            panel = app.memory_panel
            panel.enabled.set(True)
            panel.sharing.set(True)
            panel.configure()
            panel.title.insert(0, "Resume the prototype after a restart")
            panel.put(panel.summary, "We finished the first prototype and recorded the result.")
            panel.put(panel.completed, "Prepared the prototype\nReviewed its first result")
            panel.put(panel.next_step, "Compare the next result with the saved baseline.")
            panel.save()
            task = app.memory.resume()["checkpoint"]
            assert task["revision"] == 1
            assert task["summary_origin"] == "local_entry"
            changed = {k: task[k] for k in ("title", "summary", "completed", "next_step", "notes", "status")}
            changed["notes"] = [{"origin": "user_statement", "reference": "Synthetic restart fixture",
                                 "text": "Keep the baseline so we can compare later results."}]
            app.memory.save(task["task_id"], changed, 1, "remote-change", remote=True)
            try:
                panel.save()
            except AuraError:
                pass
            else:
                raise AssertionError("A stale GUI editor overwrote a newer checkpoint")
            panel.refresh()
            assert panel.revision == 2
        else:
            assert "Ready to resume:" in app.status.get(), app.status.get()
            task = app.memory.resume()["checkpoint"]
            assert task["revision"] == 2
            assert task["next_step"] == "Compare the next result with the saved baseline."
            assert task["notes"][0]["origin"] == "user_statement"
            app.open_memory()
            panel = app.memory_panel
            assert panel.revision == 2
            assert panel.title.get() == task["title"]
        if screenshots:
            import ctypes
            from PIL import ImageGrab
            screenshots.mkdir(parents=True, exist_ok=True)
            panel.window.lift()
            panel.window.attributes("-topmost", True)
            root.update_idletasks()
            root.after(350, root.quit)
            root.mainloop()
            hwnd = ctypes.windll.user32.GetAncestor(panel.window.winfo_id(), 2)
            ImageGrab.grab(window=hwnd).save(screenshots / f"memory-{phase}.png")
        if phase == "resume":
            panel.done.set(True)
            panel.put(panel.next_step, "")
            panel.save()
            assert app.memory.resume()["checkpoint"] is None
            with patch("aura.continuity_ui.messagebox.askyesno", return_value=True):
                panel.forget()
            assert app.memory.export()["checkpoints"] == []
    finally:
        app.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshots", type=Path)
    parser.add_argument("--phase", choices=("seed", "desktop", "resume"))
    parser.add_argument("--profile", type=Path)
    args = parser.parse_args()
    if args.phase:
        worker(args.profile, args.phase, args.screenshots)
        return
    with tempfile.TemporaryDirectory(prefix="aura-continuity-smoke-") as temp:
        for phase in ("seed", "desktop", "resume"):
            command = [sys.executable, "-B", __file__, "--phase", phase, "--profile", str(Path(temp) / "aura.db")]
            if args.screenshots:
                command += ["--screenshots", str(args.screenshots.resolve())]
            subprocess.run(command, cwd=ROOT, check=True, timeout=45)
    print("Task-memory GUI passed: local settings, checkpoint save, stale edit rejection, source notes, separate-process restart, completion and deletion. 3D controls also verified with a mocked renderer; no engine was launched.")


if __name__ == "__main__":
    main()
