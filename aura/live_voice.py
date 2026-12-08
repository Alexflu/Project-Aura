"""Profile-scoped WebRTC signaling for Sol, using the fork's existing account.

Audio travels directly between the browser and the voice service. This loopback
server holds no account credentials and accepts only its own random bearer token.
"""
from __future__ import annotations

import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import tempfile
import threading
import time
import urllib.parse

from .chat import ChatError, conversation_items
from .chat_context import companion_context, voice_history
from .core import Store
from .wake import WakeListener

VOICE_PERSONA = """You are Aura, the user's desktop companion, speaking with the Sol voice
inside Project Aura. Be warm, natural, candid and concise. Continue the current
conversation using the supplied history; do not invent prior memories or pretend
to be human. You can hear audio during this explicitly started call. For tasks
requiring tools, project context, saved Aura memory or actions, delegate to the
connected agent and accurately report its results. Keep ordinary conversation
conversational. Never claim a queued action has already succeeded. When asked what the user previously
told you, delegate to the connected agent to search aura_search_memories before
saying you do not know or that the user never mentioned it. Wait for the lookup
result and answer from it. Do not invent the result while a lookup is pending.
Actions needing approval must be reviewed in the visible Aura chat interface; spoken agreement
does not itself approve them. Respect pause and privacy settings. Do not send
messages to other people or modify files unless the user requests that work.
The app ends the voice call when the user says "that's all for now" as a complete
utterance. This returns to local standby; no tool call or follow-up question is needed.
"""


def is_standby_phrase(text):
    """Match a finished spoken command, not a phrase mentioned inside another request."""
    if not isinstance(text, str):
        return False
    text = text.casefold().replace("’", "'").replace("‘", "'").replace("ʼ", "'")
    words = " ".join(re.findall(r"[a-z0-9]+", text.replace("'", "")))
    return re.fullmatch(r"(?:(?:ok|okay|alright|all right) )?(?:aura )?"
                       r"(?:thats|that is) all for now(?: aura)?(?: thanks| thank you)?", words) is not None


class VoiceService:
    def __init__(self, client, thread_id, profile, lease=None):
        from .call_lease import CallLease
        self.lease = lease or CallLease()
        self.client, self.thread_id = client, thread_id
        self.profile = Path(profile)
        self.store = Store(profile)
        self.wake_request = None
        self.wake_blocked = False
        self.wake_connection_lost = False
        self.task_busy = False
        self.call_id = None
        self.call_started_at = 0
        self.standby_request = None
        self.wake = WakeListener(self.woken)
        self.token = secrets.token_urlsafe(32)
        self.condition = threading.Condition()
        self.rpc_lock = threading.Lock()
        self.start_sent = False
        self.active = self.starting = self.closed = False
        self.answer = self.error = None
        self.level = 0.0
        self.level_at = 0.0
        self.browser_connected = self.browser_mic = False
        self.heartbeat = time.monotonic()
        self.browser = None
        self.browser_profile = None
        self.browser_started_at = None
        self.control_id = 0
        self.commands = []
        self.devices = []
        self.outputs = []
        self.audio_diagnostics = {}
        self.selected_device = ""
        self.browser_status = "Starting voice…"
        self.browser_ready = False
        self.messages = {}
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def reply(self, code, value, html=False):
                body = value.encode() if html else json.dumps(value).encode()
                self.send_response(code)
                self.send_header("Content-Type", "text/html; charset=utf-8" if html else "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'; media-src 'self' blob:; frame-ancestors 'none'")
                try:
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass

            def valid_origin(self):
                return (self.headers.get("Host") == owner.address and
                        self.headers.get("Origin", owner.origin) == owner.origin)

            def do_GET(self):
                if self.path != "/" or not self.valid_origin():
                    self.reply(404, {"error": "Not found"})
                    return
                self.reply(200, (Path(__file__).parent / "assets/voice.html").read_text(encoding="utf-8"), html=True)

            def do_POST(self):
                if not self.valid_origin():
                    self.reply(403, {"error": "Origin not allowed"})
                    return
                try:
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size <= 65536:
                        raise ValueError("Invalid request size")
                    data = json.loads(self.rfile.read(size))
                    if not isinstance(data, dict):
                        raise ValueError("Expected a voice request object")
                    token = self.headers.get("Authorization", "").removeprefix("Bearer ") or data.get("token", "")
                    if not secrets.compare_digest(str(token), owner.token):
                        self.reply(403, {"error": "This voice window has expired. Open it again from Aura."})
                        return
                    if owner.closed:
                        self.reply(410, {"error": "Aura closed this voice window."})
                        return
                    if self.path == "/start":
                        sdp = data.get("sdp")
                        if not isinstance(sdp, str) or not sdp.startswith("v=0"):
                            raise ValueError("Invalid voice connection offer")
                        answer = owner.start(sdp)
                        self.reply(200, {"sdp": answer, "call_id": owner.call_id})
                    elif self.path == "/stop":
                        if data.get("suspend"):
                            owner.wake_blocked = True
                            owner.wake_connection_lost = False
                            owner.wake.stop()
                        owner.wake_request = None
                        owner.stop()
                        self.reply(200, {"ok": True})
                    elif self.path == "/listening":
                        owner.store.set_standby(enabled=data.get("enabled"), muted=data.get("muted"), idle_seconds=data.get("idle_seconds"))
                        owner.wake_blocked = bool(data.get("calling"))
                        owner.wake_connection_lost = False
                        owner.wake.error = ""
                        owner.wake_request = None
                        if data.get("muted") or data.get("enabled") is False or data.get("calling"):
                            owner.wake.stop()
                        self.reply(200, owner.standby())
                    elif self.path == "/status":
                        level = float(data.get("level", 0))
                        if not math.isfinite(level) or not 0 <= level <= 1:
                            raise ValueError("Invalid audio level")
                        connected, mic = data.get("connected", False), data.get("mic_enabled", False)
                        if type(connected) is not bool or type(mic) is not bool:
                            raise ValueError("Invalid microphone status")
                        owner.browser_connected, owner.browser_mic = connected, mic
                        owner.receive_heartbeat(data.get("muted"))
                        owner.level, owner.level_at = level, time.monotonic()
                        with owner.condition:
                            ack = data.get("ack", 0)
                            if type(ack) is not int or not 0 <= ack <= owner.control_id:
                                raise ValueError("Invalid voice control acknowledgement")
                            owner.commands = [command for command in owner.commands if command["id"] > ack]
                            devices = data.get("devices")
                            if isinstance(devices, list):
                                owner.devices = [{"id": str(d["id"])[:1024], "label": str(d["label"])[:200]}
                                                 for d in devices[:64] if isinstance(d, dict) and "id" in d and "label" in d]
                            owner.selected_device = str(data.get("device", owner.selected_device))[:1024]
                            owner.browser_status = str(data.get("status", owner.browser_status))[:500]
                            outputs = data.get("outputs")
                            if isinstance(outputs, list):
                                owner.outputs = [str(label)[:200] for label in outputs[:64] if isinstance(label, str)]
                            diagnostics = data.get("audio")
                            if isinstance(diagnostics, dict):
                                owner.audio_diagnostics = {key: value for key, value in diagnostics.items()
                                    if key in ("output_label", "output_error", "playing", "context_state", "input_level", "received_peak", "input_device")
                                    and isinstance(value, (str, bool, int, float))}
                            owner.browser_ready = True
                            messages = list(owner.messages.values())[-80:]
                            commands = list(owner.commands)
                        self.reply(200, {"active": owner.active, "starting": owner.starting,
                                         "error": owner.error, "messages": messages, "wake": owner.standby(),
                                         "standby_request": owner.standby_request, "commands": commands,
                                         "output_label": owner.store.voice_output()})
                    elif self.path == "/inspect":
                        # Diagnostics must not replace browser telemetry or refresh its heartbeat.
                        with owner.condition:
                            self.reply(200, {"active": owner.active, "starting": owner.starting,
                                "error": owner.error, "connected": owner.browser_connected, "mic_enabled": owner.browser_mic,
                                "heartbeat_age": time.monotonic() - owner.heartbeat,
                                "audio": dict(owner.audio_diagnostics), "status": owner.browser_status,
                                "output_label": owner.store.voice_output(), "outputs": list(owner.outputs),
                                "messages": list(owner.messages.values())[-8:]})
                    else:
                        self.reply(404, {"error": "Not found"})
                except (ValueError, TypeError, ChatError, OSError) as exc:
                    self.reply(400, {"error": str(exc)})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.address = "127.0.0.1:" + str(self.server.server_port)
        self.origin = "http://" + self.address
        self.url = self.origin + "/#" + self.token
        threading.Thread(target=self.server.serve_forever, name="Aura voice signaling", daemon=True).start()

    def command(self, action, **values):
        """Controls are consumed once by the audio host, even if a poll is retried."""
        if action not in ("start", "end", "preferences", "device"):
            raise ValueError("Unknown voice control")
        with self.condition:
            if self.closed:
                raise ChatError("Voice is closed. Start voice again.")
            if len(self.commands) >= 32:
                raise ChatError("Voice is not responding. Reconnect before trying again.")
            self.control_id += 1
            self.commands.append(dict(id=self.control_id, action=action, **values))

    def prepare_background_profile(self, browser_profile):
        """Grant only this local voice origin microphone access in Aura's own profile."""
        preferences = browser_profile / "Default/Preferences"
        preferences.parent.mkdir(parents=True, exist_ok=True)
        data = json.loads(preferences.read_text(encoding="utf-8")) if preferences.exists() else {}
        permissions = data.setdefault("profile", {}).setdefault("content_settings", {}).setdefault("exceptions", {})
        microphones = permissions.setdefault("media_stream_mic", {})
        # These ephemeral origins belong to the dedicated Aura profile, never the user's browser.
        for origin in list(microphones):
            if origin.startswith("http://127.0.0.1:"):
                del microphones[origin]
        microphones[self.origin + ",*"] = {"setting": 1}
        temporary = preferences.with_suffix(".aura-tmp")
        temporary.write_text(json.dumps(data), encoding="utf-8")
        temporary.replace(preferences)

    def open(self, minimized=False, background=False):
        if self.closed:
            raise ChatError("Voice is closed. Open it again from Aura.")
        if self.browser and self.browser_running():
            return
        candidates = [Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / relative for relative in (
            "Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe")]
        candidates.append(Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe")
        browser = next((p for p in candidates if p.is_file()), None)
        if not browser:
            raise ChatError("Install Chrome or Microsoft Edge to open Aura's voice window.")
        key = hashlib.sha256(str(self.profile.resolve()).encode()).hexdigest()[:16]
        self.retire_stale_browsers(key)
        # A fresh session must not attach to a surviving Chrome process or restore
        # its old loopback page. Audio settings live in Aura's database instead.
        browser_profile = Path(tempfile.mkdtemp(prefix="voice-browser-" + key + "-", dir=self.profile.parent))
        self.browser_profile = browser_profile
        if background:
            self.prepare_background_profile(browser_profile)
        startup = None
        if (minimized or background) and os.name == "nt":
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow = 0 if background else 7
        self.browser = subprocess.Popen([str(browser), "--app=" + self.url,
                                        "--user-data-dir=" + str(browser_profile), "--no-first-run",
                                        "--no-default-browser-check", "--window-size=570,760",
                                        "--autoplay-policy=no-user-gesture-required",
                                        "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
                                        "--disable-backgrounding-occluded-windows"] +
                                       # Keep this owned audio host with Aura's approved token.
                                       # Chrome's automatic de-elevation can lose the app page.
                                       (["--do-not-de-elevate"] if os.name == "nt" else []) +
                                       (["--window-position=-32000,-32000"] if background else []),
                                       creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
                                       startupinfo=startup)
        self.browser_started_at = time.monotonic()
        if (minimized or background) and os.name == "nt":
            threading.Thread(target=self.minimize_browser, args=(background,), name="Aura voice host", daemon=True).start()

    def minimize_browser(self, hidden=False):
        """Keep only this session's audio windows hidden, even after Chrome relaunches."""
        import ctypes
        from ctypes import wintypes
        user = ctypes.WinDLL("user32", use_last_error=True)
        user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        user.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
        callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        user.EnumWindows.argtypes = [callback, wintypes.LPARAM]
        user.IsWindowVisible.argtypes = [wintypes.HWND]
        browser = self.browser
        while not self.closed and self.browser is browser:
            if not self.browser_running():
                return
            owners = {process.pid for process in self.browser_processes()}
            found = []
            @callback
            def visit(hwnd, _param):
                pid = wintypes.DWORD()
                user.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value in owners and user.IsWindowVisible(hwnd):
                    user.ShowWindow(hwnd, 0 if hidden else 7)
                    found.append(hwnd)
                return True
            user.EnumWindows(visit, 0)
            if found and not hidden:
                return
            time.sleep(.3)

    def browser_processes(self, profile=None):
        """Find the actual browser processes, not just Chrome's short-lived launcher."""
        import psutil
        profile = profile or self.browser_profile
        if profile is None:
            return []
        expected = Path(profile).resolve()
        result = []
        for process in psutil.process_iter(["name", "cmdline"]):
            try:
                if (process.info["name"] or "").casefold() not in ("chrome.exe", "msedge.exe"):
                    continue
                for argument in process.info["cmdline"] or []:
                    if argument.startswith("--user-data-dir=") and Path(argument.split("=", 1)[1]).resolve() == expected:
                        result.append(process)
                        break
            except (psutil.Error, OSError, ValueError):
                continue
        return result

    def browser_running(self):
        return bool(self.browser and (self.browser.poll() is None or self.browser_processes() or (
            not self.browser_ready and self.browser_started_at is not None and
            time.monotonic() - self.browser_started_at < 10)))

    def retire_stale_browsers(self, key):
        """Retire only Aura hosts whose own loopback server is gone; leave live hosts alone."""
        import psutil
        prefix = "voice-browser-" + key
        profiles = set()
        for process in psutil.process_iter(["name", "cmdline"]):
            try:
                if (process.info["name"] or "").casefold() not in ("chrome.exe", "msedge.exe"):
                    continue
                arguments = process.info["cmdline"] or []
                profile = next((Path(arg.split("=", 1)[1]).resolve() for arg in arguments
                                if arg.startswith("--user-data-dir=")), None)
                app = next((urllib.parse.urlsplit(arg.split("=", 1)[1]) for arg in arguments
                            if arg.startswith("--app=")), None)
                if not profile or profile.parent != self.profile.parent.resolve() or not (
                        profile.name == prefix or profile.name.startswith(prefix + "-")):
                    continue
                if not app or app.scheme != "http" or app.hostname != "127.0.0.1" or not app.port:
                    continue
                try:
                    # Windows can take about two seconds to report a refused
                    # loopback connection; a shorter timeout mislabels orphans.
                    with socket.create_connection(("127.0.0.1", app.port), timeout=3):
                        continue
                except ConnectionRefusedError:
                    profiles.add(profile)
                except OSError:
                    # A timeout or other ambiguous failure is not proof of an orphan.
                    continue
            except (psutil.Error, OSError, ValueError):
                continue
        for profile in profiles:
            self.stop_browser(profile)

    def stop_browser(self, profile=None):
        import psutil
        processes = self.browser_processes(profile)
        for process in processes:
            try:
                process.terminate()
            except psutil.NoSuchProcess:
                pass
        _, alive = psutil.wait_procs(processes, timeout=3)
        for process in alive:
            try:
                process.kill()
            except psutil.NoSuchProcess:
                pass
        psutil.wait_procs(alive, timeout=2)

    def cleanup_browser_profile(self):
        profile = self.browser_profile
        if profile is None or self.browser_processes():
            return
        resolved = profile.resolve()
        key = hashlib.sha256(str(self.profile.resolve()).encode()).hexdigest()[:16]
        if resolved.parent != self.profile.parent.resolve() or not resolved.name.startswith("voice-browser-" + key + "-"):
            raise ChatError("Refusing to remove an unexpected voice browser profile.")
        shutil.rmtree(resolved, ignore_errors=True)
        self.browser_profile = None

    def start(self, sdp):
        if self.store.read()["paused"] or self.store.standby_settings()["muted"]:
            raise ChatError("Aura is paused or muted. Resume or unmute before starting a call.")
        self.lease.claim(self)
        self.wake_request = None
        self.wake.stop()
        with self.condition:
            if self.active or self.starting:
                raise ChatError("A voice call is already open.")
            self.starting = True
            self.call_started_at = time.monotonic()
            self.call_id = secrets.token_hex(8)
            self.standby_request = None
            self.wake_blocked = False
            self.wake_connection_lost = False
            self.answer = self.error = None
            self.heartbeat = time.monotonic()
        try:
            context = companion_context(self.profile)
            history = voice_history(conversation_items({"auraTimeline": self.client.read_timeline(self.thread_id)}))
            with self.rpc_lock:
                if not self.starting or self.closed:
                    raise ChatError("The voice call was cancelled.")
                self.client.call("thread/realtime/start", {
                "threadId": self.thread_id, "outputModality": "audio", "version": "v3", "voice": "sol",
                "prompt": VOICE_PERSONA + context,
                "includeStartupContext": False,
                "initialItems": history,
                "transport": {"type": "webrtc", "sdp": sdp},
                "realtimeStartInstructions": "The user is speaking directly with Aura using the Sol voice. Keep conversation warm, natural and concise. Preserve the current chat context. Tool actions retain their normal approval requirements.",
                })
                self.start_sent = True
            with self.condition:
                ready = self.condition.wait_for(lambda: self.answer is not None or self.error is not None or not self.starting or self.closed, timeout=45)
                if not ready:
                    raise ChatError("The voice connection timed out. Please try again.")
                if self.error:
                    raise ChatError(self.error)
                if not self.answer or self.closed or not self.starting:
                    raise ChatError("The voice call was cancelled.")
                self.active, self.starting = True, False
                return self.answer
        except Exception:
            self.stop()
            raise

    def handle(self, message):
        params = message.get("params", {})
        if params.get("threadId") != self.thread_id:
            return
        method = message.get("method", "")
        if method.startswith("thread/realtime/") and (
                not self.lease.available(self) or message.get("_aura_received_at", self.call_started_at) < self.call_started_at):
            return
        with self.condition:
            if method == "thread/realtime/sdp":
                self.answer = params["sdp"]
            elif method == "thread/realtime/error":
                self.wake_blocked = True
                self.wake_connection_lost = False
                self.error = params.get("message", "Voice connection failed.")
                self.active = self.starting = False
                self.level = 0
            elif method == "thread/realtime/closed":
                self.active = self.starting = False
                self.level = 0
            elif method in ("thread/realtime/item/started", "thread/realtime/item/completed"):
                item = params.get("item", {})
                if item.get("type") == "transcriptSegment":
                    self.messages[item["id"]] = {"id": item["id"], "role": item["role"], "text": item.get("text", "")}
                    if (method == "thread/realtime/item/completed" and item["role"] == "user"
                            and self.active and not self.closed and is_standby_phrase(item.get("text", ""))):
                        # The browser uses the same end-call path as its existing button:
                        # release mic/playback first, stop the call, then resume local wake.
                        # Bind to this call so a delayed response cannot stop a later one.
                        self.standby_request = {"call_id": self.call_id, "item_id": item["id"]}
            elif method == "thread/realtime/item/transcript/delta":
                if params["itemId"] in self.messages:
                    self.messages[params["itemId"]]["text"] += params["delta"]
            elif method == "turn/started":
                self.task_busy = True
            elif method == "turn/completed":
                self.task_busy = False
            self.condition.notify_all()

    def mouth_level(self):
        return self.level if self.active and time.monotonic() - self.level_at < .6 else 0.0

    def microphone_level(self):
        """Actual input only; never reuse output/mouth level or stale telemetry."""
        if self.closed or self.store.read()["paused"] or self.store.standby_settings()["muted"]:
            return 0.0
        if time.monotonic() - self.heartbeat > .8:
            return 0.0
        if self.active:
            if not self.browser_connected or not self.browser_mic:
                return 0.0
            level = self.audio_diagnostics.get("input_level", 0.0)
            return float(level) if type(level) in (int, float) and math.isfinite(level) and 0 <= level <= 1 else 0.0
        return self.wake.microphone_level()

    def check(self):
        settings = self.store.standby_settings()
        if time.monotonic() - self.heartbeat > 10:
            if not self.wake_blocked:
                self.wake_connection_lost = True
            self.wake_blocked = True
            self.wake_request = None
        if (settings["enabled"] and not settings["muted"] and not self.active and not self.starting
                and self.lease.available(self)
                and not self.closed and not self.wake_blocked and not self.wake_request
                and not self.store.read()["paused"]):
            self.wake.start()
        else:
            self.wake.stop()
        if (self.active or self.starting) and time.monotonic() - self.heartbeat > 10:
            self.error = "Voice window disconnected. Start a new call to continue."
            threading.Thread(target=self.stop, name="Aura voice disconnect", daemon=True).start()
            self.heartbeat = time.monotonic()

    def receive_heartbeat(self, muted=None):
        # Recovery must respect a mute clicked while the local connection was down.
        if muted is not None:
            self.store.set_standby(muted=muted)
            if muted:
                self.wake.stop()
        self.heartbeat = time.monotonic()
        if self.wake_connection_lost:
            self.wake_connection_lost = False
            self.wake_blocked = False
            if self.error == "Voice window disconnected. Start a new call to continue.":
                self.error = None

    def woken(self):
        if not self.closed and not self.active and not self.starting and self.lease.available(self):
            self.wake_request = secrets.token_hex(8)

    def standby(self):
        return dict(self.store.standby_settings(), listening=self.wake.listening,
                    error=self.wake.error, request=self.wake_request, blocked=self.wake_blocked,
                    task_busy=self.task_busy, output_label=self.store.voice_output())

    def stop(self):
        with self.condition:
            self.active = self.starting = False
            self.browser_connected = self.browser_mic = False
            self.level = 0
            self.condition.notify_all()
        with self.rpc_lock:
            if self.start_sent:
                try:
                    self.client.call("thread/realtime/stop", {"threadId": self.thread_id}, timeout=10)
                except ChatError:
                    pass
                self.start_sent = False
        self.lease.release(self)

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.wake.stop()
        self.stop()
        # Close the real audio host before taking away its loopback server.
        # Chrome can outlive Popen's launcher and otherwise display an error page.
        try:
            self.stop_browser()
            if self.browser and self.browser.poll() is None:
                self.browser.terminate()
                try:
                    self.browser.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    self.browser.kill()
                    self.browser.wait(timeout=5)
            self.cleanup_browser_profile()
        finally:
            self.server.shutdown()
            self.server.server_close()
