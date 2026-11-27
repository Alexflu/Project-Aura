"""Open task-memory controls without starting an avatar, renderer or AI service."""
import argparse
from pathlib import Path
import sqlite3
import sys
import tkinter as tk
from tkinter import messagebox

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aura.core import AuraError, data_path
from aura.continuity import ContinuityStore
from aura.continuity_ui import MemoryPanel


class MemoryHost:
    def __init__(self, root, profile):
        self.root = root
        self.memory = ContinuityStore(profile)

    def safe(self, command):
        try:
            command()
        except (AuraError, OSError, sqlite3.Error, ValueError) as exc:
            messagebox.showerror("Aura task memory", str(exc), parent=self.root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    args = parser.parse_args()
    root = tk.Tk()
    root.withdraw()
    panel = MemoryPanel(MemoryHost(root, args.data or data_path()))
    panel.window.protocol("WM_DELETE_WINDOW", root.destroy)
    root.mainloop()


if __name__ == "__main__":
    main()
