"""Offline UI verification, optionally one explicitly requested live creative session."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
import tkinter as tk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aura.core import Store
from aura.workspace import WorkspaceStore
from aura.workspace_ui import WorkspacePanel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--screenshot", type=Path)
    parser.add_argument("--live-profile", type=Path)
    parser.add_argument("--provider", choices=("codex", "ollama"), default="codex")
    args = parser.parse_args()
    if args.live_profile:
        from aura.workspace_runner import creative_session
        project_id = creative_session(args.live_profile, provider=args.provider, invitation="Choose a small creative project of your own, unrelated to software development. Make a charming first draft we can keep in your workspace.")
        workspace = WorkspaceStore(args.live_profile)
        print(json.dumps({"project_id": project_id, "project": workspace.read_project(project_id),
                          "usage": workspace.usage_report()}, ensure_ascii=False, indent=2), flush=True)
        return
    with tempfile.TemporaryDirectory() as temp:
        owner = Store(Path(temp) / "aura.db")
        workspace = WorkspaceStore(owner.path)
        workspace.configure(True, False, True)
        workspace.save_project("clouds", "Cloud atlas", "creative", "Imaginary cloud shapes", "Write a short scene")
        root = tk.Tk()
        root.withdraw()
        panel = WorkspacePanel(root, owner.path)
        try:
            root.update()
            assert panel.title.get() == "Cloud atlas"
            panel.entry.insert("1.0", "A cloud shaped like a tiny library.")
            panel.add_entry()
            assert "tiny library" in panel.entries.get("1.0", "end")
            assert "cap not yet enforced" in panel.usage_text.get("1.0", "end")
            panel.close()
            panel = WorkspacePanel(root, owner.path)
            root.update()
            assert "tiny library" in panel.entries.get("1.0", "end")
            if args.screenshot:
                import ctypes
                from PIL import ImageGrab
                args.screenshot.parent.mkdir(parents=True, exist_ok=True)
                hwnd = ctypes.windll.user32.GetAncestor(panel.window.winfo_id(), 2)
                ImageGrab.grab(window=hwnd).save(args.screenshot)
            print("Offline create, journal, usage disclosure and reopened UI passed.")
        finally:
            panel.close()
            root.destroy()


if __name__ == "__main__":
    main()
