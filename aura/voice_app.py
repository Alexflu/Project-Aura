"""Tray-first conversation host using the same ChatPanel and VoiceService as Avatar."""
import queue
import tkinter as tk
from tkinter import messagebox

from . import __version__
from .chat_ui import ChatPanel, BG
from .launch_mode import save_mode, restart_arguments


class VoiceApp:
    def __init__(self, root, store):
        self.root, self.store = root, store
        self.instance = self.tray = self.lifecycle_job = None
        self.root.title("Project Aura " + __version__ + " · Voice only")
        self.root.geometry("780x780")
        self.root.minsize(640, 650)
        self.root.configure(bg=BG)
        self.chat = ChatPanel(root, store.path)
        self.chat.pack(fill="both", expand=True)
        self.status = self.chat.status
        self.root.protocol("WM_DELETE_WINDOW", self.hide_studio)
        self.root.report_callback_exception = lambda typ, exc, tb: messagebox.showerror("Aura", str(exc), parent=root)

    def safe(self, action):
        try:
            action()
        except Exception as exc:
            self.status.set(str(exc))
            self.show_studio()

    def show_studio(self):
        from .presence import present
        present(self.root)

    def hide_studio(self):
        if self.tray:
            self.root.withdraw()
        else:
            self.close()

    def pause(self):
        self.store.set_paused(not self.store.read()["paused"])
        if self.store.read()["paused"]:
            self.chat.close_voice()
        elif self.store.standby_settings()["enabled"]:
            self.chat.open_voice()

    def switch_mode(self, mode="avatar"):
        if mode == "voice":
            self.show_studio()
            return
        save_mode(self.store.path, mode)
        self.restart(mode)

    def restart(self, mode="voice"):
        panel = self.chat.workspace_panel
        self.restart_arguments = restart_arguments(self.store.path, mode, self.root.state() != "withdrawn",
                                                   bool(panel and panel.window.winfo_exists()))
        self.close()

    def lifecycle_poll(self):
        mode = self.instance.mode_requested() if self.instance else None
        if mode:
            self.switch_mode(mode)
            if mode != "voice":
                return
        if self.instance and self.instance.requested():
            self.show_studio()
        if self.instance and self.instance.workspace_requested():
            self.chat.open_workspace()
        if self.tray:
            while True:
                try:
                    command = self.tray.commands.get_nowait()
                except queue.Empty:
                    break
                action = {"studio": self.show_studio, "workspace": self.chat.open_workspace,
                          "pause": self.pause, "call": self.chat.toggle_call, "mute": self.chat.toggle_mute,
                          "mode": self.switch_mode, "restart": self.restart, "quit": self.close}[command]
                self.safe(action)
                if command in ("mode", "restart", "quit"):
                    return
        self.lifecycle_job = self.root.after(100, self.lifecycle_poll)

    def close(self):
        self.chat.close()
        if self.lifecycle_job:
            self.root.after_cancel(self.lifecycle_job)
            self.lifecycle_job = None
        if self.tray:
            self.tray.close()
            self.tray = None
        if self.instance:
            self.instance.close()
            self.instance = None
        self.root.destroy()
