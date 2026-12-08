"""A small desktop voice-status badge that follows the avatar, independently of chat."""
import ctypes as ct
from ctypes import wintypes as wt
import time
import tkinter as tk


STATES = {
    "standby": ("Standby", "#BCA4FF"),
    "listening": ("Listening", "#66E3B2"),
    "connecting": ("Connecting", "#EBC580"),
    "starting": ("Starting listener", "#EBC580"),
    "reconnecting": ("Reconnecting", "#EBC580"),
    "offline": ("Voice offline", "#F19B9B"),
    "muted": ("Muted", "#A4ABBC"),
    "paused": ("Paused", "#A4ABBC"),
    "off": ("Voice off", "#A4ABBC"),
}


class MicrophoneButton(tk.Button):
    """One native keyboard-accessible mute control with an input-level icon."""

    def __init__(self, parent, command):
        super().__init__(parent, command=command, text="Mute mic · Off", compound="left",
                         bg="#20283B", fg="#F1EFFA", activebackground="#353F58",
                         activeforeground="#F1EFFA", relief="flat", padx=10, pady=7,
                         font=("Segoe UI", 10), cursor="hand2", anchor="w")
        self.icons = {}
        self.displayed = None

    def show_input(self, state, level, muted):
        receiving = state in ("listening", "standby") and level > .008 and not muted
        bars = min(4, max(1, round((level ** .5) * 10))) if receiving else 0
        label = "Input" if receiving else {"listening": "Quiet", "standby": "Standby"}.get(state, STATES[state][0])
        text = "Unmute mic · Muted" if muted else "Mute mic · " + label
        color = "#F19B9B" if muted else "#66E3B2" if receiving else STATES[state][1]
        key = color, bars, muted
        if key not in self.icons:
            icon = tk.PhotoImage(master=self, width=40, height=24)
            # Capsule, cradle and stand; the capsule fills with measured input.
            for x1, y1, x2, y2 in ((7,2,13,3),(5,3,7,12),(13,3,15,12),(7,12,13,14),
                                      (2,9,4,14),(16,9,18,14),(4,14,7,16),(13,14,16,16),
                                      (7,16,13,18),(9,18,11,21),(5,21,15,23)):
                icon.put(color, to=(x1,y1,x2,y2))
            if bars:
                icon.put(color, to=(7,12-bars*2,13,12))
            for index in range(4):
                height = 4 + index * 4
                icon.put(color if index < bars else "#4C5265", to=(22+index*4,22-height,24+index*4,22))
            if muted:
                for step in range(18):
                    icon.put(color, to=(1+step,2+step,3+step,4+step))
            self.icons[key] = icon
        displayed = key, text
        if displayed != self.displayed:
            self.configure(image=self.icons[key], text=text)
            self.displayed = displayed


def voice_state(service, settings, paused=False, now=None):
    """Never infer microphone readiness from account settings, SDP or speaker volume."""
    if paused:
        return "paused"
    if settings["muted"]:
        return "muted"
    if service is None or service.closed:
        return "off"
    now = time.monotonic() if now is None else now
    if now - service.heartbeat > 3 or service.wake_connection_lost:
        return "reconnecting"
    if service.starting or service.wake_request:
        return "connecting"
    if service.error or service.wake.error or service.wake_blocked:
        return "offline"
    if service.active:
        if not service.browser_connected:
            return "connecting"
        return "listening" if service.browser_mic else "muted"
    if settings["enabled"]:
        return "standby" if service.wake.listening else "starting"
    return "off"


class VoiceIndicator:
    WIDTH, HEIGHT = 154, 32

    def __init__(self, parent, open_controls):
        self.window = tk.Toplevel(parent)
        self.window.withdraw()
        self.window.title("Aura voice status")
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.attributes("-toolwindow", True)
        self.window.attributes("-transparentcolor", "#010203")
        self.window.geometry(f"{self.WIDTH}x{self.HEIGHT}+0+0")
        self.canvas = tk.Canvas(self.window, width=self.WIDTH, height=self.HEIGHT,
                                highlightthickness=0, bg="#010203", cursor="hand2")
        self.canvas.pack()
        w, h, r = self.WIDTH - 1, self.HEIGHT - 1, 12
        self.canvas.create_polygon(r, 0, w-r, 0, w, 0, w, r, w, h-r, w, h,
            w-r, h, r, h, 0, h, 0, h-r, 0, r, 0, 0, smooth=True,
            fill="#181D2D", outline="#4C4964")
        self.dot = self.canvas.create_oval(12, 12, 20, 20, outline="", fill="#A4ABBC")
        self.text = self.canvas.create_text(30, 16, anchor="w", text="Voice off",
                                          fill="#F1EFFA", font=("Segoe UI", 10))
        self.canvas.bind("<Button-1>", lambda _: open_controls())
        self.window.update_idletasks()
        self.api = ct.WinDLL("user32", use_last_error=True)
        self.api.GetAncestor.argtypes = [wt.HWND, wt.UINT]
        self.api.GetAncestor.restype = wt.HWND
        self.api.GetWindowThreadProcessId.argtypes = [wt.HWND, ct.POINTER(wt.DWORD)]
        self.api.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ct.c_int]
        self.api.GetWindowRect.argtypes = [wt.HWND, ct.POINTER(wt.RECT)]
        self.api.IsWindowVisible.argtypes = [wt.HWND]
        self.api.IsIconic.argtypes = [wt.HWND]
        self.api.ShowWindow.argtypes = [wt.HWND, ct.c_int]
        self.api.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ct.c_int, ct.c_int, ct.c_int, ct.c_int, wt.UINT]
        self.api.GetWindowLongPtrW.argtypes = [wt.HWND, ct.c_int]
        self.api.GetWindowLongPtrW.restype = ct.c_ssize_t
        self.api.SetWindowLongPtrW.argtypes = [wt.HWND, ct.c_int, ct.c_ssize_t]
        self.api.SetWindowLongPtrW.restype = ct.c_ssize_t
        self.api.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]
        self.api.MonitorFromWindow.restype = wt.HMONITOR
        self.api.GetMonitorInfoW.argtypes = [wt.HMONITOR, ct.c_void_p]
        self.callback = ct.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
        self.api.EnumWindows.argtypes = [self.callback, wt.LPARAM]
        self.hwnd = self.api.GetAncestor(self.window.winfo_id(), 2)
        # This tool window must stay visible while its logical Tk parent is minimized.
        self.api.SetWindowLongPtrW(self.hwnd, -8, 0)  # GWLP_HWNDPARENT
        style = self.api.GetWindowLongPtrW(self.hwnd, -20)
        self.api.SetWindowLongPtrW(self.hwnd, -20, (style | 0x08000080) & ~0x40000)
        self.avatar = None
        self.position = None
        self.visible = False
        self.state = "off"

    def find_avatar(self, pid):
        found = []
        @self.callback
        def visit(hwnd, _param):
            owner = wt.DWORD()
            self.api.GetWindowThreadProcessId(hwnd, ct.byref(owner))
            if owner.value == pid:
                name = ct.create_unicode_buffer(80)
                self.api.GetClassNameW(hwnd, name, 80)
                if name.value == "AuraDesktopOverlay":
                    found.append(hwnd)
            return True
        self.api.EnumWindows(visit, 0)
        return found[0] if found else None

    def update(self, avatar_pid, state):
        if self.avatar is None:
            self.avatar = self.find_avatar(avatar_pid)
        rect = wt.RECT()
        if (not self.avatar or not self.api.IsWindowVisible(self.avatar) or self.api.IsIconic(self.avatar)
                or not self.api.GetWindowRect(self.avatar, ct.byref(rect))):
            self.avatar = None
            self.hide()
            return
        if state != self.state:
            label, color = STATES[state]
            self.canvas.itemconfigure(self.text, text=label)
            self.canvas.itemconfigure(self.dot, fill=color)
            self.state = state
        # Sit in the clear space above the character and follow the user's dragging.
        x = (rect.left + rect.right - self.WIDTH) // 2
        y = rect.top + 12
        class MonitorInfo(ct.Structure):
            _fields_ = [("size", wt.DWORD), ("monitor", wt.RECT), ("work", wt.RECT), ("flags", wt.DWORD)]
        info = MonitorInfo(size=ct.sizeof(MonitorInfo))
        if self.api.GetMonitorInfoW(self.api.MonitorFromWindow(self.avatar, 2), ct.byref(info)):
            x = max(info.work.left + 6, min(x, info.work.right - self.WIDTH - 6))
            y = max(info.work.top + 6, min(y, info.work.bottom - self.HEIGHT - 6))
        if not self.visible:
            self.window.deiconify()
            self.api.SetWindowLongPtrW(self.hwnd, -8, 0)
        if not self.visible or self.position != (x, y):
            self.api.SetWindowPos(self.hwnd, wt.HWND(-1), x, y, self.WIDTH, self.HEIGHT, 0x0050)
            self.position = (x, y)
        self.visible = True

    def hide(self):
        if self.visible:
            self.window.withdraw()
            self.visible = False

    def close(self):
        self.window.destroy()
