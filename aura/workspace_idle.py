"""In-app, opt-in idle creativity. No task/service, network fallback, or catch-up loop."""
from __future__ import annotations

import ctypes
import os
import threading
import time

from .core import Store
from .workspace import WorkspaceStore, exists
from .workspace_creativity import CreativityStore


def idle_seconds():
    if os.name != "nt":
        return None  # Unknown idle state must never start unattended work.
    from ctypes import wintypes
    class LastInput(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]
    value = LastInput(ctypes.sizeof(LastInput), 0)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(value)):
        return None
    return ((ctypes.windll.kernel32.GetTickCount() - value.dwTime) & 0xffffffff) / 1000


def on_battery():
    if os.name != "nt":
        return False
    from ctypes import wintypes
    class Power(ctypes.Structure):
        _fields_ = [("ac", wintypes.BYTE), ("flags", wintypes.BYTE), ("percent", wintypes.BYTE),
                    ("reserved", wintypes.BYTE), ("life", wintypes.DWORD), ("full", wintypes.DWORD)]
    value = Power()
    return bool(ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(value)) and value.ac == 0)


class IdleCreativity:
    def __init__(self, profile, clock=time.monotonic):
        self.profile, self.clock = profile, clock
        self.worker = None
        self.cancel = threading.Event()
        self.closed = False
        self.quiet_since = clock()
        self.next_check = 0
        self.message = "Waiting for a quiet moment."

    @property
    def working(self):
        return bool(self.worker and self.worker.is_alive())

    def tick(self, busy=False, idle=None, battery=None):
        moment = self.clock()
        if self.closed or moment < self.next_check:
            return
        self.next_check = moment + 2
        if not exists(self.profile):
            return
        workspace = WorkspaceStore(self.profile)
        config = CreativityStore(workspace).settings()
        paused = Store(self.profile).read()["paused"]
        idle = idle_seconds() if idle is None else idle
        battery = on_battery() if battery is None else battery
        allowed = config["enabled"] and workspace.settings()["enabled"] and not paused and not busy and not battery
        if not allowed or idle is None or idle < config["idle_minutes"] * 60:
            self.cancel.set()
            if not allowed or idle is None:
                self.quiet_since = moment
            return
        if self.working or moment - self.quiet_since < config["idle_minutes"] * 60:
            return
        self.cancel = threading.Event()
        cancellation = self.cancel
        def work():
            try:
                from .workspace_runner import creative_session
                self.message = "Choosing what to do in the studio."
                project = creative_session(self.profile, "ollama", cancel=cancellation, unattended=True)
                self.message = "A creative draft is ready in the gallery." if project else "She chose a little time to rest."
            except Exception as exc:
                self.message = str(exc)
        self.worker = threading.Thread(target=work, name="Aura idle creativity", daemon=True)
        self.worker.start()
        # Persisted admission handles restarts; this also avoids repeated worker creation while resting.
        self.next_check = moment + 2
        self.quiet_since = moment

    def close(self):
        self.closed = True
        self.cancel.set()
