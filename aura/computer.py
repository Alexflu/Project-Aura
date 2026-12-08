"""Opt-in Windows desktop tools for Aura's existing MCP connection.

Screenshots are returned in memory, never written to disk. Input requires a recent
frame from this connection and is revoked by Pause, disconnect, or host shutdown.
"""
import base64
import ctypes as ct
from ctypes import wintypes as wt
from contextlib import contextmanager
import io
import sys
import threading
import time
import uuid

from .core import AuraError


class WindowsDesktop:
    def __init__(self):
        if sys.platform != "win32":
            raise AuraError("Desktop control currently requires Windows.")
        self.user = ct.WinDLL("user32", use_last_error=True)
        self.user.SetThreadDpiAwarenessContext.argtypes = [ct.c_void_p]
        self.user.SetThreadDpiAwarenessContext.restype = ct.c_void_p
        self.user.GetForegroundWindow.restype = wt.HWND
        self.user.SetCursorPos.argtypes = [ct.c_int, ct.c_int]
        self.user.SendInput.argtypes = [wt.UINT, ct.c_void_p, ct.c_int]
        self.user.SendInput.restype = wt.UINT
        class Mouse(ct.Structure):
            _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("data", wt.DWORD),
                        ("flags", wt.DWORD), ("time", wt.DWORD), ("extra", ct.c_size_t)]
        class Keyboard(ct.Structure):
            _fields_ = [("vk", wt.WORD), ("scan", wt.WORD), ("flags", wt.DWORD),
                        ("time", wt.DWORD), ("extra", ct.c_size_t)]
        class Union(ct.Union):
            _fields_ = [("mouse", Mouse), ("keyboard", Keyboard)]
        class Input(ct.Structure):
            _anonymous_ = ("value",)
            _fields_ = [("type", wt.DWORD), ("value", Union)]
        self.Input, self.Keyboard, self.Mouse = Input, Keyboard, Mouse

    @contextmanager
    def physical_pixels(self):
        old = self.user.SetThreadDpiAwarenessContext(ct.c_void_p(-4))
        try:
            yield
        finally:
            if old:
                self.user.SetThreadDpiAwarenessContext(old)

    def geometry(self):
        with self.physical_pixels():
            return tuple(self.user.GetSystemMetrics(n) for n in (76, 77, 78, 79))

    def foreground(self):
        return self.user.GetForegroundWindow()

    def capture(self):
        from PIL import ImageGrab
        with self.physical_pixels():
            return ImageGrab.grab(all_screens=True).convert("RGB")

    def send(self, inputs):
        data = (self.Input * len(inputs))(*inputs)
        if self.user.SendInput(len(inputs), data, ct.sizeof(self.Input)) != len(inputs):
            raise AuraError("Windows did not accept all input. Elevated or locked windows may block it.")

    def key_event(self, key, up=False, unicode=False):
        extended = not unicode and key in (33, 34, 35, 36, 37, 38, 39, 40, 45, 46, 91)
        return self.Input(type=1, keyboard=self.Keyboard(0 if unicode else key,
            key if unicode else 0, (2 if up else 0) | (4 if unicode else 0) | (1 if extended else 0), 0, 0))

    def mouse_event(self, flags, data=0):
        return self.Input(type=0, mouse=self.Mouse(0, 0, data & 0xffffffff, flags, 0, 0))

    def move(self, x, y):
        with self.physical_pixels():
            if not self.user.SetCursorPos(x, y):
                raise AuraError("Windows blocked moving the pointer.")

    def click(self, button, count):
        down, up = {"left": (2, 4), "right": (8, 16), "middle": (32, 64)}[button]
        try:
            self.send([self.mouse_event(flag) for _ in range(count) for flag in (down, up)])
        finally:
            self.send([self.mouse_event(up)])

    def scroll(self, amount):
        self.send([self.mouse_event(0x800, amount * 120)])

    def hotkey(self, keys):
        try:
            self.send([self.key_event(k) for k in keys])
        finally:
            self.send([self.key_event(k, up=True) for k in reversed(keys)])

    def type_text(self, text):
        events = []
        for char in text.replace("\r\n", "\n"):
            raw = char.encode("utf-16-le")
            for i in range(0, len(raw), 2):
                key = int.from_bytes(raw[i:i + 2], "little")
                special = {9: 9, 10: 13, 13: 13}.get(key)
                events.extend([self.key_event(special or key, up=up, unicode=not special) for up in (False, True)])
        if events:
            self.send(events)

    def drag(self, x, y):
        try:
            self.send([self.mouse_event(2)])
            self.move(x, y)
        finally:
            self.send([self.mouse_event(4)])


KEYS = {"CTRL": 17, "CONTROL": 17, "SHIFT": 16, "ALT": 18, "WIN": 91,
        "ENTER": 13, "RETURN": 13, "TAB": 9, "ESC": 27, "ESCAPE": 27,
        "SPACE": 32, "BACKSPACE": 8, "DELETE": 46, "HOME": 36, "END": 35,
        "PAGEUP": 33, "PAGEDOWN": 34, "LEFT": 37, "UP": 38, "RIGHT": 39,
        "DOWN": 40, "INSERT": 45}
KEYS.update({str(i): ord(str(i)) for i in range(10)})
KEYS.update({chr(i): i for i in range(65, 91)})
KEYS.update({f"F{i}": 111 + i for i in range(1, 13)})


class Computer:
    def __init__(self, store, backend=None):
        self.store, self.backend = store, backend
        self.frame = None
        self.lock = threading.Lock()

    @contextmanager
    def access(self):
        with self.lock, self.store.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            state = self.store._state(db)
            row = db.execute("SELECT enabled,heartbeat FROM computer_access WHERE id=1").fetchone()
            if not row[0] or not state["bridge"] or state["paused"] or not 0 <= time.time() - row[1] < 8:
                self.frame = None
                raise AuraError("Desktop access is off or Aura is paused/closed. Use the existing Companion controls.")
            if self.backend is None:
                self.backend = WindowsDesktop()
            yield self.backend

    def screen(self):
        with self.access() as backend:
            geometry = backend.geometry()
            foreground = backend.foreground()
            picture = backend.capture()
            if picture.size != geometry[2:] or min(picture.size) < 1:
                raise AuraError("The display layout changed. Take another screenshot.")
            picture.thumbnail((1600, 1200))
            stream = io.BytesIO()
            picture.save(stream, format="PNG")
            self.frame = {"id": uuid.uuid4().hex, "time": time.monotonic(), "geometry": geometry,
                          "size": picture.size, "foreground": foreground}
            return {"frame_id": self.frame["id"], "width": picture.width, "height": picture.height,
                    "coordinates": "Use pixels in this image. All monitors are included. Take a new screen after each action.",
                    "image": base64.b64encode(stream.getvalue()).decode("ascii")}

    def act(self, frame_id, action, x=None, y=None, text="", keys=None, button="left", amount=0, end_x=None, end_y=None):
        with self.access() as backend:
            frame = self.frame
            self.frame = None  # Each observation authorizes one bounded input operation, not a replay.
            if not frame or frame_id != frame["id"] or time.monotonic() - frame["time"] > 30:
                raise AuraError("Take a fresh aura_screen before each desktop action.")
            if backend.geometry() != frame["geometry"] or backend.foreground() != frame["foreground"]:
                raise AuraError("The active window or display changed. Take a fresh screenshot before acting.")
            if action not in ("move", "click", "double_click", "scroll", "type", "key", "drag"):
                raise AuraError("Choose move, click, double_click, scroll, type, key, or drag.")
            def point(a, b):
                if type(a) is not int or type(b) is not int or not 0 <= a < frame["size"][0] or not 0 <= b < frame["size"][1]:
                    raise AuraError("Coordinates must be integer pixels inside the last image.")
                left, top, width, height = frame["geometry"]
                return (left + round(a * (width - 1) / max(1, frame["size"][0] - 1)),
                        top + round(b * (height - 1) / max(1, frame["size"][1] - 1)))
            if action in ("move", "click", "double_click", "scroll", "drag"):
                start = point(x, y)
                if button not in ("left", "right", "middle") or type(amount) is not int or not -20 <= amount <= 20:
                    raise AuraError("Use a supported mouse button and up to 20 scroll steps.")
                end = point(end_x, end_y) if action == "drag" else None
                backend.move(*start)
                if action in ("click", "double_click"):
                    backend.click(button, 2 if action == "double_click" else 1)
                elif action == "scroll":
                    backend.scroll(amount)
                elif action == "drag":
                    backend.drag(*end)
            elif action == "type":
                if not isinstance(text, str) or not 0 < len(text) <= 2000 or "\x00" in text:
                    raise AuraError("Type 1 to 2000 characters without null bytes.")
                backend.type_text(text)
            else:
                if not isinstance(keys, list) or not 1 <= len(keys) <= 4 or any(not isinstance(k, str) or k.upper() not in KEYS for k in keys):
                    raise AuraError("Use 1 to 4 key names, such as ['CTRL','A'] or ['ENTER'].")
                backend.hotkey([KEYS[k.upper()] for k in keys])
            return {"sent": True, "action": action, "next": "Take aura_screen to verify the result. Sent input is not proof the task succeeded."}
