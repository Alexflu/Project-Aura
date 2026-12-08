"""Opt-in, loopback-only camera/microphone preview and expiring observations.

Capture and inference happen in the browser. No cloud calls, audio recording,
profile access or avatar commands live here. One producer owns a short lease;
revocation discards its latest image and rejects late writes.
"""
from __future__ import annotations

from collections import deque
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import secrets
import threading
import time
import webbrowser

ASSETS = Path(__file__).parent / "assets" / "perception"
MAX_FRAME_BYTES = 512 * 1024
LEASE_SECONDS = 6.0
OBSERVATION_SECONDS = 2.0


class SessionError(ValueError):
    """A session was stopped, superseded or never granted."""


class PerceptionBuffer:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self.lock = threading.RLock()
        self.enabled = True
        self.session = None
        self.observation = None
        self.frame = None
        self.events = deque(maxlen=8)
        self.reason = "Not started"

    def _expire(self):
        if self.session and self.clock() - self.last_seen >= LEASE_SECONDS:
            self._stop("Connection expired")

    def _stop(self, reason):
        self.session = self.observation = self.frame = None
        self.reason = reason

    def set_enabled(self, enabled):
        with self.lock:
            self.enabled = bool(enabled)
            if not enabled:
                self._stop("Aura is paused")

    def start(self, options):
        fields = {"camera", "microphone", "share_frames", "gesture_stop"}
        if not isinstance(options, dict) or set(options) != fields:
            raise ValueError("Choose camera, microphone, frame sharing and gesture controls")
        if any(type(options[key]) is not bool for key in fields):
            raise ValueError("Device options must be true or false")
        if not (options["camera"] or options["microphone"]):
            raise ValueError("Select a camera or microphone")
        if (options["share_frames"] or options["gesture_stop"]) and not options["camera"]:
            raise ValueError("Frame sharing and gestures require a camera")
        with self.lock:
            self._expire()
            if not self.enabled or self.session:
                raise SessionError("Aura is paused or another preview is already active")
            self.options = options.copy()
            self.session = secrets.token_urlsafe(24)
            self.last_seen = self.clock()
            self.sequence = 0
            self.observation = self.frame = None
            self.reason = "Starting devices"
            return self.session

    def _require(self, session):
        self._expire()
        if not isinstance(session, str) or not session.isascii() or not self.session or not hmac.compare_digest(session, self.session):
            raise SessionError("Preview ended; start a new session")

    def observe(self, data):
        fields = {"session", "sequence", "camera", "microphone", "level", "palm_score"}
        if not isinstance(data, dict) or set(data) != fields:
            raise ValueError("Invalid observation fields")
        if type(data["sequence"]) is not int or not 0 < data["sequence"] <= 2**53:
            raise ValueError("Invalid observation sequence")
        for key in ("camera", "microphone"):
            if type(data[key]) is not bool:
                raise ValueError("Invalid device state")
        for key in ("level", "palm_score"):
            value = data[key]
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError("Invalid observation level")
        with self.lock:
            self._require(data["session"])
            if data["sequence"] <= self.sequence:
                raise ValueError("Out-of-order observation")
            if any(data[key] and not self.options[key] for key in ("camera", "microphone")):
                raise ValueError("Device was not selected")
            if (data["level"] and not data["microphone"]) or (data["palm_score"] and not self.options["gesture_stop"]):
                raise ValueError("Observation was not enabled")
            self.sequence = data["sequence"]
            self.last_seen = self.clock()
            self.reason = "Active"
            self.observation = {key: data[key] for key in fields - {"session"}}
            self.observation.update(source="local_browser", received_at=self.last_seen,
                                    expires_at=self.last_seen + OBSERVATION_SECONDS)

    def put_frame(self, session, frame):
        if not 4 <= len(frame) <= MAX_FRAME_BYTES or not (frame.startswith(b"\xff\xd8") and frame.endswith(b"\xff\xd9")):
            raise ValueError("Expected a JPEG no larger than 512 KiB")
        with self.lock:
            self._require(session)
            if not self.options["share_frames"]:
                raise SessionError("Local frame sharing is off")
            self.frame = (self.clock(), bytes(frame))

    def latest_frame(self):
        with self.lock:
            self._expire()
            if self.frame and self.clock() - self.frame[0] >= OBSERVATION_SECONDS:
                self.frame = None
            return self.frame[1] if self.frame else None

    def stop(self, session, reason="user"):
        if reason not in ("user", "gesture"):
            raise ValueError("Unknown stop reason")
        with self.lock:
            self._require(session)
            if reason == "gesture":
                if not self.options["gesture_stop"]:
                    raise SessionError("Gesture control is off")
                self.events.append("gesture_stop")
            self._stop("Open palm stopped capture" if reason == "gesture" else "Stopped")

    def revoke(self):
        with self.lock:
            self._stop("Stopped from Aura")

    def take_events(self):
        with self.lock:
            events = list(self.events)
            self.events.clear()
            return events

    def status(self):
        with self.lock:
            self._expire()
            if self.observation and self.clock() >= self.observation["expires_at"]:
                self.observation = None
            return {"enabled": self.enabled, "active": bool(self.session), "reason": self.reason,
                    "observation": dict(self.observation) if self.observation else None,
                    "frame_available": self.latest_frame() is not None}


class PerceptionService:
    """Owned by the desktop (or a bounded developer CLI), never an autostart service."""
    def __init__(self, port=0, vendor=None):
        self.buffer = PerceptionBuffer()
        self.token = secrets.token_urlsafe(32)
        self.vendor = Path(vendor) if vendor else ASSETS / "vendor"
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def setup(self):
                super().setup()
                self.connection.settimeout(5)

            def log_message(self, *args):
                pass  # Never log tokens, device names or frame payloads.

            def reply(self, code, body=b"", mime="application/json"):
                if isinstance(body, dict):
                    body = json.dumps(body, allow_nan=False).encode()
                self.send_response(code)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Permissions-Policy", "camera=(self), microphone=(self)")
                self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self'; img-src 'self' blob:; media-src 'self' blob:; worker-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'")
                self.end_headers()
                self.wfile.write(body)

            def trusted(self, private=False):
                if self.headers.get("Host") != owner.authority or self.headers.get("Origin", owner.origin) != owner.origin:
                    self.reply(403, {"error": "Local origin required"})
                    return False
                if self.headers.get("Sec-Fetch-Site") == "cross-site":
                    self.reply(403, {"error": "Cross-site requests are not supported"})
                    return False
                if private and not hmac.compare_digest(self.headers.get("Authorization", "").encode(), ("Bearer " + owner.token).encode()):
                    self.reply(401, {"error": "Open the panel using Aura's private local link"})
                    return False
                return True

            def do_GET(self):
                if not self.trusted(self.path.startswith("/api/")):
                    return
                if self.path == "/api/status":
                    return self.reply(200, {**owner.buffer.status(), "gestures_installed": owner.gestures_installed})
                if self.path == "/api/frame":
                    frame = owner.buffer.latest_frame()
                    return self.reply(200 if frame else 204, frame or b"", "image/jpeg")
                if self.path == "/favicon.ico":
                    return self.reply(204)
                static = {"/": "index.html", "/panel.js": "panel.js", "/panel.css": "panel.css",
                          "/gesture-worker.js": "gesture-worker.js", "/palm-hold.js": "palm-hold.js"}
                if self.path in static:
                    path = ASSETS / static[self.path]
                elif self.path in owner.vendor_files:
                    path = owner.vendor / owner.vendor_files[self.path]
                else:
                    return self.reply(404, {"error": "Not found"})
                try:
                    content = path.read_bytes()
                except FileNotFoundError:
                    return self.reply(404, {"error": "Optional gesture model is not installed"})
                mime = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
                        ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
                        ".wasm": "application/wasm"}.get(path.suffix, "application/octet-stream")
                self.reply(200, content, mime)

            def do_POST(self):
                if not self.trusted(True):
                    return
                try:
                    limit = MAX_FRAME_BYTES if self.path == "/api/frame" else 4096
                    length = int(self.headers.get("Content-Length", "-1"))
                    if self.headers.get("Transfer-Encoding") or not 0 <= length <= limit:
                        return self.reply(413, {"error": "Request exceeds local capture limits"})
                    raw = self.rfile.read(length)
                    if len(raw) != length:
                        raise ValueError("Incomplete request")
                    if self.path == "/api/frame":
                        if self.headers.get("Content-Type") != "image/jpeg":
                            raise ValueError("Expected image/jpeg")
                        owner.buffer.put_frame(self.headers.get("X-Aura-Session"), raw)
                        return self.reply(200, {"ok": True})
                    if self.headers.get("Content-Type") != "application/json":
                        raise ValueError("Expected application/json")
                    data = json.loads(raw)
                    if self.path == "/api/start":
                        return self.reply(200, {"session": owner.buffer.start(data)})
                    if self.path == "/api/observe":
                        owner.buffer.observe(data)
                    elif self.path == "/api/stop":
                        if not isinstance(data, dict) or set(data) != {"session", "reason"}:
                            raise ValueError("Invalid stop request")
                        owner.buffer.stop(data["session"], data["reason"])
                    else:
                        return self.reply(404, {"error": "Not found"})
                    self.reply(200, {"ok": True})
                except SessionError as exc:
                    self.reply(409, {"error": str(exc)})
                except (ValueError, UnicodeError) as exc:
                    self.reply(400, {"error": str(exc)})

        self.vendor_files = {"/vendor/vision_bundle.mjs": "vision_bundle.mjs",
                             "/vendor/gesture_recognizer.task": "gesture_recognizer.task"}
        for name in ("vision_wasm_internal", "vision_wasm_module_internal"):
            for ext in ("js", "wasm"):
                self.vendor_files[f"/vendor/wasm/{name}.{ext}"] = f"wasm/{name}.{ext}"
        self.server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
        self.server.daemon_threads = True
        self.authority = f"127.0.0.1:{self.server.server_port}"
        self.origin = "http://" + self.authority
        self.url = self.origin + "/#" + self.token
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True, name="Aura local perception")
        self.thread.start()

    @property
    def gestures_installed(self):
        return all((self.vendor / relative).is_file() for relative in self.vendor_files.values())

    def open(self):
        if not webbrowser.open(self.url):
            raise RuntimeError("Could not open the camera panel in your browser")

    def close(self):
        self.buffer.revoke()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
