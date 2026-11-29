"""Visible controls for the local 3D desktop-presence prototype."""
import argparse
from pathlib import Path
import subprocess
import sys
import time
import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aura.embodied_speech import EmbodiedSpeech
from aura.conversation_presence import ConversationPresence, decorate_desktop_snapshot
from aura.embodiment import write_snapshot
from aura.core import Store, AuraError
from aura.continuity import ContinuityStore
from aura.app_audio import FollowAppMeter
from aura.wardrobe import WardrobeClient
from tools.unreal_body import PROJECT, installed_engine, launch_command, runtime_environment


class DesktopControls:
    def __init__(self, root, engine, smoke_seconds=0, profile_path=None):
        self.root = root
        self.store = Store(profile_path)
        self.memory = ContinuityStore(self.store.path)
        self.memory_panel = None
        self.memory_refresh_at = 0
        self.bridge = EmbodiedSpeech()
        self.conversation_presence = ConversationPresence()
        self.voice_follow = FollowAppMeter("ChatGPT.exe")
        self.follow_voice = tk.BooleanVar(value=self.store.desktop_voice())
        self.voice_report_at = 0
        self.process = None
        self.ready = False
        self.ready_since = 0
        self.closed = False
        self.started = time.monotonic()
        self.smoke_seconds = smoke_seconds
        self.last_error = ""
        self.folder = PROJECT.parent / "Saved/Aura/Desktop" / uuid.uuid4().hex[:10]
        self.folder.mkdir(parents=True)
        self.wardrobe = WardrobeClient(self.folder)
        root.title("Aura — Desktop controls")
        root.geometry("560x455")
        root.resizable(False, False)
        panel = ttk.Frame(root, padding=16)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text="Aura desktop companion", font=("Segoe UI", 13, "bold")).pack(anchor="w")
        ttk.Label(panel, text="Drag Aura to move her • Right-click Aura to close").pack(anchor="w", pady=(4, 10))
        ttk.Checkbutton(panel, text="Follow ChatGPT voice", variable=self.follow_voice,
                        command=self.set_voice_following).pack(anchor="w")
        ttk.Label(panel, text="Start voice chat in this ChatGPT conversation.\nChatGPT controls the microphone and spoken replies.",
                  wraplength=520).pack(anchor="w", pady=(3, 10))
        ttk.Label(panel, text="Local voice preview").pack(anchor="w")
        self.entry = ttk.Entry(panel)
        self.entry.insert(0, "Hello. I'm here on your desktop.")
        self.entry.pack(fill="x")
        self.entry.bind("<Return>", lambda event: self.speak())
        row = ttk.Frame(panel)
        row.pack(fill="x", pady=10)
        self.speak_button = ttk.Button(row, text="Speak", command=self.speak, state="disabled")
        self.speak_button.pack(side="left")
        ttk.Button(row, text="Stop Aura", command=self.stop).pack(side="left", padx=5)
        self.pause_button = ttk.Button(row, text="Pause", command=self.pause)
        self.pause_button.pack(side="left")
        ttk.Button(row, text="Task memory", command=lambda: self.safe(self.open_memory)).pack(side="left", padx=5)
        ttk.Button(row, text="Close Aura", command=self.close).pack(side="right")
        self.outfit_button = ttk.Button(panel, text="Transform to Violet Mantle", command=self.transform_outfit, state="disabled")
        self.outfit_button.pack(anchor="w", pady=(0, 4))
        self.outfit_status = tk.StringVar(value="Stealth Striker")
        ttk.Label(panel, textvariable=self.outfit_status, wraplength=510).pack(anchor="w", pady=(0, 10))
        self.status = tk.StringVar(value="Loading the 3D character…")
        ttk.Label(panel, textvariable=self.status, wraplength=445).pack(anchor="w")
        self.memory_hint = tk.StringVar()
        ttk.Label(panel, textvariable=self.memory_hint, wraplength=475).pack(anchor="w", pady=(8, 0))
        self.refresh_memory_hint()
        if self.store.read()["paused"]:
            self.bridge.pause()
            self.pause_button.configure(text="Resume")
        root.protocol("WM_DELETE_WINDOW", self.close)
        command = [arg.replace("t.MaxFPS 60", "t.MaxFPS 30") for arg in launch_command(engine, metahuman=True)]
        self.process = subprocess.Popen(command + ["-AuraDesktop", "-AuraSpeechAudio", f"-AuraDataDir={self.folder}"], env=runtime_environment())
        root.after(50, self.tick)

    def safe(self, command):
        try:
            command()
        except (AuraError, OSError, sqlite3.Error, ValueError) as exc:
            self.status.set(str(exc))
            messagebox.showerror("Aura task memory", str(exc), parent=self.root)

    def open_memory(self):
        if self.memory_panel and self.memory_panel.window.winfo_exists():
            self.memory_panel.window.lift()
            return
        from aura.continuity_ui import MemoryPanel
        self.memory_panel = MemoryPanel(self)

    def refresh_memory_hint(self):
        try:
            paused = self.store.read()["paused"]
            if paused != self.bridge.behavior.paused:
                if paused:
                    self.bridge.pause()
                else:
                    self.bridge.behavior.paused = False
                self.pause_button.configure(text="Resume" if paused else "Pause")
                self.speak_button.configure(state="normal" if self.ready and not paused else "disabled")
            self.follow_voice.set(self.store.desktop_voice())
            if self.memory.settings()["enabled"]:
                task = self.memory.resume()["checkpoint"]
                self.memory_hint.set("Resume: " + task["title"] if task else "Task memory is on. No active task is saved yet.")
            else:
                self.memory_hint.set("Task memory is off. Open Task memory to keep progress across restarts.")
        except (AuraError, sqlite3.Error) as exc:
            self.memory_hint.set(str(exc))
        self.memory_refresh_at = time.monotonic() + 2

    def set_voice_following(self):
        try:
            self.store.set_desktop_voice(self.follow_voice.get())
            if self.follow_voice.get() and hasattr(self, "conversation_presence"):
                self.conversation_presence.reset()
            self.voice_follow.reset()
            self.last_error = ""
        except (AuraError, sqlite3.Error) as exc:
            self.follow_voice.set(False)
            self.voice_follow.reset()
            self.last_error = str(exc)

    def voice_snapshot(self, dt):
        snapshot = self.bridge.snapshot(dt)
        if (self.ready and self.follow_voice.get() and not self.bridge.behavior.paused
                and self.bridge.speech.state == "idle"):
            level = self.voice_follow.level()
            snapshot["mouth_open"] = level if level >= .015 else 0
            snapshot["mode"] = "speaking" if snapshot["mouth_open"] else "idle"
        else:
            self.voice_follow.reset()
        return decorate_desktop_snapshot(self, snapshot, dt)

    def voice_status(self):
        if self.bridge.behavior.paused:
            return "Aura paused. ChatGPT voice is controlled in ChatGPT."
        if self.bridge.speech.state != "idle":
            return "Local voice preview…"
        if self.follow_voice.get():
            return (self.voice_follow.error or
                    ("Following ChatGPT audio. Talk using ChatGPT's voice controls."
                     if self.voice_follow.meters else
                     "Waiting for ChatGPT audio. Start voice chat in this conversation."))
        return "Ready. Enable Follow ChatGPT voice to animate spoken replies."

    def speak(self):
        if not self.ready or self.bridge.behavior.paused:
            return
        try:
            if hasattr(self, "conversation_presence"):
                self.conversation_presence.reset()
            self.bridge.speak(self.entry.get())
            self.last_error = ""
        except Exception as exc:
            self.last_error = str(exc)
            self.status.set(self.last_error)

    def stop(self):
        self.bridge.stop()
        if hasattr(self, "conversation_presence"):
            self.conversation_presence.reset(suspended=True)
        self.follow_voice.set(False)
        self.set_voice_following()

    def transform_outfit(self):
        if not self.ready or self.bridge.behavior.paused:
            return
        try:
            state = self.wardrobe.status()
            if state:
                self.wardrobe.request('stealth' if state['outfit'] == 'mantle' else 'mantle', self.bridge.behavior.session)
            self.refresh_outfit()
        except (OSError, ValueError) as exc:
            self.outfit_status.set(str(exc))

    def refresh_outfit(self):
        state = self.wardrobe.status()
        usable = bool(state and state['available'])
        busy = bool(state and state['transitioning'])
        enabled = usable and self.ready and not self.bridge.behavior.paused and not busy and not self.wardrobe.pending
        mantle = bool(state and state['outfit'] == 'mantle')
        self.outfit_button.configure(state='normal' if enabled else 'disabled',
                                    text='Return to Stealth Striker' if mantle else 'Transform to Violet Mantle')
        if busy:
            text = ('Paused — ' if self.bridge.behavior.paused else '') + 'Transforming: ' + str(state.get('phase', 'unfold'))
        elif self.wardrobe.pending:
            text = 'Starting transformation…'
        elif self.wardrobe.error:
            text = self.wardrobe.error
        elif usable:
            text = 'Violet Mantle' if mantle else 'Stealth Striker'
        else:
            text = (state or {}).get('error') or 'Waiting for outfit controls…'
        self.outfit_status.set(text)

    def pause(self):
        self.store.set_paused(not self.bridge.behavior.paused)
        if self.bridge.behavior.paused:
            self.bridge.behavior.paused = False
            self.pause_button.configure(text="Pause")
            self.speak_button.configure(state="normal" if self.ready else "disabled")
        else:
            self.bridge.pause()
            self.voice_follow.reset()
            self.pause_button.configure(text="Resume")
            self.speak_button.configure(state="disabled")

    def tick(self):
        if self.closed:
            return
        try:
            if time.monotonic() >= self.memory_refresh_at:
                self.refresh_memory_hint()
            if self.process.poll() is not None:
                self.close()
                return
            snapshot = self.voice_snapshot(1 / 30)
            write_snapshot(self.folder / "behavior.json", snapshot)
            self.refresh_outfit()
            if time.monotonic() >= self.voice_report_at:
                report = dict(enabled=self.follow_voice.get(), paused=self.bridge.behavior.paused,
                              sessions=len(self.voice_follow.meters), status=self.voice_status(),
                              updated_at=time.time())
                write_snapshot(self.folder / "voice-status.json", report)
                self.voice_report_at = time.monotonic() + 1
            if not self.ready:
                if (self.folder / "desktop-ready.json").exists():
                    self.ready = True
                    self.ready_since = time.time()
                    self.speak_button.configure(state="disabled" if self.bridge.behavior.paused else "normal")
                    self.status.set(self.voice_status())
                    if self.smoke_seconds:
                        self.root.after(int(self.smoke_seconds * 1000), self.close)
                elif time.monotonic() - self.started > 180:
                    raise RuntimeError("Desktop setup timed out. Check the Unreal build and local MetaHuman assembly.")
            elif time.time() - ((self.folder / "desktop-status.json").stat().st_mtime
                                if (self.folder / "desktop-status.json").exists() else self.ready_since) > 4:
                raise RuntimeError("The 3D renderer stopped responding. Close Aura and try again.")
            else:
                self.status.set(self.last_error or self.voice_status())
            self.root.after(33, self.tick)
        except Exception as exc:
            self.ready = False
            self.bridge.stop()
            self.voice_follow.reset()
            if self.process.poll() is None:
                self.process.terminate()
                self.process.wait(timeout=15)
            self.speak_button.configure(state="disabled")
            self.status.set(str(exc))

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            self.bridge.stop()
            self.voice_follow.reset()
            write_snapshot(self.folder / "behavior.json", self.bridge.snapshot(0))
        finally:
            if self.process and self.process.poll() is None:
                self.process.terminate()
                self.process.wait(timeout=15)
            self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine-root", type=Path)
    parser.add_argument("--data", type=Path, help="Aura profile shared with its task-memory MCP connection")
    parser.add_argument("--smoke-seconds", type=float, default=0, help=argparse.SUPPRESS)
    args = parser.parse_args()
    root = tk.Tk()
    try:
        controls = DesktopControls(root, args.engine_root or installed_engine(), args.smoke_seconds, args.data)
        root.mainloop()
    finally:
        if "controls" in locals():
            controls.close()
        else:
            root.destroy()


if __name__ == "__main__":
    main()
