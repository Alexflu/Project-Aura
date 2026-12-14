"""Opt-in, pinned-HTTPS phone signaling. Audio and account credentials never pass here."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
from pathlib import Path
import re
import secrets
import socket
import ssl
import threading
import time
from urllib.parse import urlencode

from .call_lease import CallLease
from .chat import ChatError, conversation_items
from .chat_context import companion_context, voice_history
from .core import Store
from .live_voice import VOICE_PERSONA, is_standby_phrase

PORT = 27985
MAX_BODY = 131072


class HandoffWaiting(ChatError):
    pass


def phone_directory(profile):
    profile = Path(profile)
    return profile.parent / (profile.name + ".phone")


def lan_address():
    # Selecting a route does not send a UDP packet or contact a public service.
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
        try:
            route.connect(("192.0.2.1", 9))
            address = route.getsockname()[0]
        except OSError:
            address = "127.0.0.1"
    return address


def _write(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(data)
    temporary.chmod(0o600)
    temporary.replace(path)


def call_directive(text):
    if not isinstance(text, str):
        return None
    if is_standby_phrase(text):
        return "end"
    words = " ".join(re.findall(r"[a-z0-9]+", text.casefold().replace("’", "'").replace("'", "")))
    words = re.sub(r"^(?:(?:okay|ok|please|aura) ){0,3}(?:(?:can|could|would) you (?:please )?)?", "", words)
    words = re.sub(r"(?: (?:please|thanks|thank you|for me)){1,2}$", "", words)
    if words in {"keep this call open", "keep the call open", "keep this conversation open", "stay on the line", "disable the timeout for this call", "dont time out this call"}:
        return "hold"
    if words in {"use the usual timeout again", "resume the timeout", "restore the timeout", "use the normal timeout", "dont keep this call open"}:
        return "resume"
    if words in {"stop listening", "stop listening aura"}:
        return "suspend"
    if words in {"end this call", "end the call", "hang up"}:
        return "end"
    return None


class PhoneIdentity:
    """Per-profile TLS identity and revocable, hashed device capabilities."""
    def __init__(self, profile, address, clock=time.monotonic):
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID

        self.directory = phone_directory(profile)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "devices.json"
        self.clock, self.lock = clock, threading.RLock()
        self.code = None
        self.expires = 0
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {"enabled": False, "devices": {}}
        self.cert, self.key = self.directory / "server.pem", self.directory / "server-key.pem"
        cert = x509.load_pem_x509_certificate(self.cert.read_bytes()) if self.cert.exists() else None
        ips = {ipaddress.ip_address("127.0.0.1"), ipaddress.ip_address(address)}
        if cert:
            ips.update(cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.IPAddress))
        renew = (cert is None or not self.key.exists() or cert.not_valid_after_utc <= datetime.now(timezone.utc)
                 or ipaddress.ip_address(address) not in cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value.get_values_for_type(x509.IPAddress))
        if renew:
            key = (serialization.load_pem_private_key(self.key.read_bytes(), password=None) if self.key.exists()
                   else rsa.generate_private_key(public_exponent=65537, key_size=2048))
            name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Project Aura phone connection")])
            now = datetime.now(timezone.utc)
            cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
                    .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(minutes=5))
                    .not_valid_after(now + timedelta(days=730))
                    .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip) for ip in sorted(ips, key=str)]), critical=False)
                    .sign(key, hashes.SHA256()))
            if not self.key.exists():
                _write(self.key, key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                  serialization.NoEncryption()).decode())
            _write(self.cert, cert.public_bytes(serialization.Encoding.PEM).decode())
        cert = x509.load_pem_x509_certificate(self.cert.read_bytes())
        names = cert.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        self.pin = cert.fingerprint(hashes.SHA256()).hex()

    @staticmethod
    def enabled(profile):
        path = phone_directory(profile) / "devices.json"
        try:
            data = json.loads(path.read_text())
            return isinstance(data, dict) and data.get("enabled") is True
        except (OSError, ValueError):
            return False

    def save(self):
        _write(self.path, json.dumps(self.data, indent=2) + "\n")

    def pairing_uri(self, endpoint):
        with self.lock:
            self.code, self.expires = secrets.token_urlsafe(32), self.clock() + 300
            self.data["enabled"] = True
            self.save()
            return "projectaura://pair?" + urlencode({"endpoint": endpoint, "pin": self.pin, "code": self.code})

    def pair(self, code, label):
        with self.lock:
            if (not isinstance(code, str) or not self.code or self.clock() >= self.expires
                    or not secrets.compare_digest(code, self.code)):
                raise PermissionError("This pairing link expired. Create a new one in Aura.")
            self.code = None
            device, secret = secrets.token_hex(12), secrets.token_urlsafe(32)
            self.data["devices"][device] = {"hash": hashlib.sha256(secret.encode()).hexdigest(),
                                             "label": str(label or "Android phone")[:80]}
            self.save()
            return device + "." + secret

    def authorize(self, credential):
        if not isinstance(credential, str) or len(credential) > 160 or credential.count(".") != 1:
            raise PermissionError("Pair this phone with Aura again.")
        device, secret = credential.split(".")
        with self.lock:
            saved = self.data["devices"].get(device)
            if not saved or not secrets.compare_digest(saved["hash"], hashlib.sha256(secret.encode()).hexdigest()):
                raise PermissionError("Pair this phone with Aura again.")
        return device

    def revoke(self, device=None):
        with self.lock:
            if device:
                self.data["devices"].pop(device, None)
            else:
                self.data["devices"].clear()
                self.data["enabled"] = False
            self.code = None
            self.save()


class PhoneCall:
    def __init__(self, client, thread_id, profile, device, request_id, lease, clock=time.monotonic):
        self.client, self.thread_id, self.profile = client, thread_id, profile
        self.device, self.request_id = device, request_id
        self.call_id = secrets.token_hex(16)
        self.clock, self.lease = clock, lease
        self.condition = threading.Condition(threading.RLock())
        self.rpc_lock = threading.Lock()
        self.phase, self.reason, self.answer = "connecting", "Connecting to Aura", None
        self.start_sent = self.keep_open = False
        self.stop_listening = False
        self.stop_failures = 0
        self.stop_retry_at = 0
        self.created = self.last_activity = self.heartbeat = clock()
        self.busy_until = 0
        self.unfinished_speech_at = None
        self.connected_at = None
        self.messages = {}
        self.store = Store(profile)
        self.idle_seconds = self.store.standby_settings()["idle_seconds"] or 30

    def connect(self, sdp):
        try:
            self.lease.claim(self)
            if self.store.read()["paused"]:
                raise ChatError("Aura is paused on the PC.")
            context = companion_context(self.profile)
            identity = "You are Aura.\n"
            startup = identity + VOICE_PERSONA + context
            if len(startup.encode("utf-8")) > 28000:
                raise ChatError("Shared phone context is too large. Shorten the shared startup notes before retrying.")
            history = voice_history(
                conversation_items({"auraTimeline": self.client.read_timeline(self.thread_id)}),
                byte_budget=max(0, 28000 - len(startup.encode("utf-8"))),
            )
            # V3 initial items carry conversational context. Keep the current
            # developer context after history so old missing-memory replies do
            # not masquerade as the current state of the companion.
            history.append({"role": "developer", "text": startup})
            with self.rpc_lock:
                if self.phase != "connecting":
                    raise ChatError("The phone call was cancelled.")
                if getattr(self, "ready_to_start", None) and not self.ready_to_start():
                    raise HandoffWaiting("Waiting for Aura's latest reply on the PC…")
                self.start_sent = True
                self.client.call("thread/realtime/start", {
                    "threadId": self.thread_id, "outputModality": "audio", "version": "v3", "voice": "sol",
                    "prompt": identity + VOICE_PERSONA + "\nThis call is from the paired Android phone. "
                    "The app supports completed spoken commands: keep this call open, use the usual timeout again, "
                    "and that's all for now. A keep-open request applies only to this call.\n" + context,
                    "includeStartupContext": False, "initialItems": history,
                    "transport": {"type": "webrtc", "sdp": sdp},
                    "realtimeStartInstructions": "Continue Aura's current conversation on the phone. Actions retain PC approval requirements."
                })
            with self.condition:
                ready = self.condition.wait_for(lambda: self.answer is not None or self.phase == "standby", 50)
                if not ready or self.phase == "standby" or not self.answer:
                    raise ChatError(self.reason if self.phase == "standby" else "The voice connection timed out.")
                self.phase = "active"
                self.heartbeat = self.last_activity = self.clock()
                return {"call_id": self.call_id, "sdp": self.answer, "idle_seconds": self.idle_seconds}
        except Exception:
            self.stop("The phone call did not connect.")
            raise

    def handle(self, message):
        params = message.get("params", {})
        if params.get("threadId") != self.thread_id:
            return
        method, now = message.get("method", ""), self.clock()
        if method == "thread/realtime/closed":
            with self.condition:
                self.start_sent = False
                self.stop_failures = 0
                self.stop_retry_at = 0
                if self.reason.startswith("Call ended locally."):
                    self.reason = "Call ended"
                if self.phase != "standby":
                    self.phase, self.reason = "standby", "Call ended"
                self.condition.notify_all()
            self.lease.release(self)
            return
        if self.phase == "standby":
            return
        with self.condition:
            if method == "thread/realtime/sdp" and self.phase == "connecting":
                self.answer = params.get("sdp")
            elif method in {"thread/realtime/error", "thread/realtime/closed"}:
                self.phase, self.reason = "standby", str(params.get("message", "Call ended"))[:300]
                # Cleanup is done outside the event thread's RPC reader.
            elif method == "thread/realtime/item/added" and params.get("item", {}).get("type") == "input_audio_buffer.speech_started":
                if self.unfinished_speech_at is None:
                    self.unfinished_speech_at = now
                self.busy_until = self.unfinished_speech_at + 90
            elif method in {"thread/realtime/item/started", "thread/realtime/item/completed"}:
                item = params.get("item", {})
                if item.get("type") == "transcriptSegment":
                    role, text = item.get("role"), item.get("text", "")
                    self.messages[str(item.get("id", ""))] = {"role": role, "text": str(text)[:12000]}
                    self.messages = dict(list(self.messages.items())[-48:])
                    if role == "assistant" or str(text).strip():
                        self.last_activity = now
                    self.busy_until = now + 90 if method.endswith("/started") else 0
                    if method.endswith("/completed") and role == "user":
                        self.unfinished_speech_at = None
                        directive = call_directive(text)
                        if directive == "hold":
                            self.keep_open = True
                        elif directive == "resume":
                            self.keep_open = False
                        elif directive in {"end", "suspend"}:
                            self.stop_listening = directive == "suspend"
                            self.phase, self.reason = "standby", "Listening stopped" if self.stop_listening else "That's all for now"
            elif method == "thread/realtime/item/transcript/delta":
                if params.get("itemId") in self.messages:
                    entry = self.messages[params["itemId"]]
                    entry["text"] = (entry["text"] + str(params.get("delta", "")))[:12000]
                    self.last_activity = now
                    self.busy_until = now + 90
            elif method == "turn/started":
                self.busy_until = now + 120
            elif method == "turn/completed":
                self.last_activity, self.busy_until = now, 0
            self.condition.notify_all()

    def pulse(self, data):
        with self.condition:
            if self.phase != "standby":
                self.heartbeat = self.clock()
                if data.get("connected") is True and self.connected_at is None:
                    self.connected_at = self.last_activity = self.clock()
                # Only assistant playback can extend via client telemetry. Raw
                # microphone RMS / network heartbeats cannot hold an idle call.
                if data.get("playing") is True:
                    self.last_activity = self.clock()
            return self.snapshot()

    def snapshot(self):
        return {"call_id": self.call_id, "request_id": self.request_id, "phase": self.phase,
                "reason": self.reason, "keep_open": self.keep_open, "idle_seconds": self.idle_seconds,
                "cleanup_pending": self.start_sent and self.phase == "standby",
                "stop_listening": self.stop_listening,
                "messages": [{"role": item["role"], "text": item["text"][-2000:]}
                             for item in list(self.messages.values())[-12:]]}

    def due(self):
        now = self.clock()
        if self.phase == "standby":
            return self.reason
        if self.store.read()["paused"]:
            return "Aura is paused on the PC"
        if self.phase == "connecting":
            return "Voice setup timed out" if now - self.created >= 60 else None
        if now - self.heartbeat >= 12:
            return "Phone connection lost"
        if self.connected_at is None and now - self.created >= 65:
            return "Phone audio did not connect"
        if not self.keep_open and now >= self.busy_until and now - self.last_activity >= self.idle_seconds:
            return "Returning to local standby after inactivity"
        return None

    def stop(self, reason="Call ended"):
        with self.condition:
            self.phase, self.reason = "standby", reason
            self.condition.notify_all()
        with self.rpc_lock:
            if self.start_sent:
                if getattr(self.client, "closed", False):
                    self.start_sent = False
                    self.lease.release(self)
                    return
                if self.stop_failures >= 3 or self.clock() < self.stop_retry_at:
                    return
                try:
                    self.client.call("thread/realtime/stop", {"threadId": self.thread_id}, timeout=10)
                except Exception:
                    self.stop_failures += 1
                    self.stop_retry_at = self.clock() + min(5, self.stop_failures)
                    if self.start_sent:
                        if self.stop_failures >= 3:
                            self.reason = "Call ended locally. Reconnect Aura on the PC to finish voice cleanup."
                        return
                self.start_sent = False
        self.lease.release(self)


class PhoneGateway:
    def __init__(self, profile, context, lease=None, host="0.0.0.0", port=PORT, address=None,
                 clock=time.monotonic, watch=True, handoff=None):
        self.profile, self.context = profile, context
        self.handoff = handoff
        self.lease, self.clock = lease or CallLease(), clock
        self.address = address or lan_address()
        self.identity = PhoneIdentity(profile, self.address, clock)
        self.lock, self.call = threading.RLock(), None
        self.cancelled = {}
        self.direct_events = False
        self.observed_client = self.unsubscribe = None
        self.closed = threading.Event()
        self.slots = threading.BoundedSemaphore(8)
        gateway = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

            def setup(self):
                super().setup()
                self.connection.settimeout(12)

            def reply(self, status, value):
                body = json.dumps(value).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                try:
                    self.wfile.write(body)
                except OSError:
                    pass

            def do_GET(self):
                self.reply(404, {"error": "Not found"})

            def do_POST(self):
                if not gateway.slots.acquire(blocking=False):
                    self.reply(503, {"error": "Try again shortly"})
                    return
                try:
                    if self.headers.get("Origin"):
                        raise PermissionError("Browser origins are not accepted by the phone connection.")
                    size = int(self.headers.get("Content-Length", "0"))
                    if not 0 < size <= MAX_BODY or self.headers.get_content_type() != "application/json":
                        raise ValueError("Invalid phone request")
                    data = json.loads(self.rfile.read(size))
                    if not isinstance(data, dict):
                        raise ValueError("Invalid phone request")
                    if self.path == "/v1/pair":
                        credential = gateway.identity.pair(data.get("code"), data.get("label"))
                        self.reply(200, {"credential": credential, "pc_name": socket.gethostname(), "protocol": 1})
                        return
                    device = gateway.identity.authorize(self.headers.get("Authorization", "").removeprefix("Bearer "))
                    if self.path == "/v1/unpair":
                        gateway.stop(device=device)
                        gateway.identity.revoke(device)
                        self.reply(200, {"ok": True})
                    elif self.path == "/v1/calls/prepare":
                        self.reply(200, gateway.prepare(device, data))
                    elif self.path == "/v1/calls/start":
                        self.reply(200, gateway.start(device, data))
                    elif self.path in {"/v1/calls/status", "/v1/calls/stop"}:
                        if self.path.endswith("/stop"):
                            gateway.cancel(device, data)
                            self.reply(200, {"ok": True})
                        else:
                            with gateway.lock:
                                call = gateway.match(device, data)
                            self.reply(200, call.pulse(data))
                    else:
                        self.reply(404, {"error": "Not found"})
                except PermissionError as error:
                    self.reply(403, {"error": str(error)})
                except (ValueError, TypeError, KeyError, OSError):
                    self.reply(400, {"error": "Invalid phone request"})
                except ChatError as error:
                    self.reply(409, {"error": str(error)})
                except Exception:
                    self.reply(503, {"error": "Aura could not complete this request. Check its PC connection."})
                finally:
                    gateway.slots.release()

        context_tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context_tls.minimum_version = ssl.TLSVersion.TLSv1_2
        context_tls.load_cert_chain(self.identity.cert, self.identity.key)
        connections = threading.BoundedSemaphore(8)
        class Server(ThreadingHTTPServer):
            daemon_threads = True
            def process_request(self, request, address):
                if not connections.acquire(blocking=False):
                    request.close()
                    return
                super().process_request(request, address)

            def process_request_thread(self, request, address):
                try:
                    request.settimeout(12)
                    secured = context_tls.wrap_socket(request, server_side=True)
                    super().process_request_thread(secured, address)
                except OSError:
                    request.close()
                finally:
                    connections.release()
        self.server = Server((host, port), Handler)
        self.endpoint = "https://" + self.address + ":" + str(self.server.server_port)
        self.thread = threading.Thread(target=self.server.serve_forever, name="Aura phone HTTPS", daemon=True)
        self.thread.start()
        if watch:
            threading.Thread(target=self.watch, name="Aura phone call guard", daemon=True).start()

    def pairing_uri(self):
        return self.identity.pairing_uri(self.endpoint)

    def start(self, device, data):
        request_id, sdp = data.get("request_id"), data.get("sdp")
        if not isinstance(request_id, str) or not re.fullmatch(r"[a-zA-Z0-9-]{16,64}", request_id):
            raise ValueError("Invalid request id")
        if not isinstance(sdp, str) or not sdp.startswith("v=0") or len(sdp) > 100000:
            raise ValueError("Invalid offer")
        with self.lock:
            if self.closed.is_set():
                raise ChatError("The phone connection is closed.")
            self.cancelled = {key: expires for key, expires in self.cancelled.items() if expires > self.clock()}
            if (device, request_id) in self.cancelled:
                raise ChatError("That phone call was cancelled.")
            if self.call and self.call.phase != "standby":
                raise ChatError("A phone call is already open.")
            if self.call:
                self.call.stop(self.call.reason)
                if self.call.start_sent:
                    raise ChatError("The previous phone call is still closing. Reconnect Aura on the PC if this persists.")
            if self.handoff:
                binding = self.handoff.take(device, request_id)
                if binding is None:
                    return {"ready": False, "status": "Waiting for Aura's latest reply on the PC…"}
                client, thread_id = binding
            else:
                client, thread_id = self.context()
            if not client or not thread_id:
                raise ChatError("Open Aura's chat on the PC before starting a phone call.")
            call = PhoneCall(client, thread_id, self.profile, device, request_id, self.lease, self.clock)
            if self.handoff:
                call.ready_to_start = lambda: self.handoff.take(device, request_id) == (client, thread_id)
            self.call = call
            self.subscribe(client)
        try:
            return call.connect(sdp)
        except HandoffWaiting as error:
            return {"ready": False, "status": str(error)}

    def prepare(self, device, data):
        request_id = data.get("request_id")
        if not isinstance(request_id, str) or not re.fullmatch(r"[a-zA-Z0-9-]{16,64}", request_id):
            raise ValueError("Invalid request id")
        with self.lock:
            if self.closed.is_set() or self.cancelled.get((device, request_id), 0) > self.clock():
                raise ChatError("That phone call was cancelled.")
            if self.call and self.call.phase != "standby":
                raise ChatError("A phone call is already open.")
            if self.handoff:
                if self.call and self.call.request_id != request_id:
                    self.handoff.cancel(self.call.device, self.call.request_id)
                return self.handoff.prepare(device, request_id)
            return {"ready": True, "status": "Conversation ready"}

    def subscribe(self, client):
        if client is self.observed_client:
            return
        if self.unsubscribe:
            self.unsubscribe()
        self.observed_client, self.unsubscribe = client, None
        observe = getattr(client, "observe_notifications", None)
        self.direct_events = callable(observe)
        if self.direct_events:
            def event(message):
                with self.lock:
                    if self.closed.is_set() or self.observed_client is not client:
                        return
                try:
                    if message.get("method") == "aura/disconnected":
                        self.request_stop("The PC voice connection stopped")
                    else:
                        self.handle(message)
                except Exception:
                    self.request_stop("The PC voice event connection stopped")
            self.unsubscribe = observe(event)

    def handle_queued(self, message):
        if not self.direct_events:
            self.handle(message)

    def cancel(self, device, data):
        request_id = data.get("request_id")
        if not isinstance(request_id, str) or not re.fullmatch(r"[a-zA-Z0-9-]{16,64}", request_id):
            raise ValueError("Invalid request id")
        with self.lock:
            self.cancelled[(device, request_id)] = self.clock() + 120
            self.cancelled = dict(list(self.cancelled.items())[-256:])
            call = self.call
            matches = call and call.device == device and call.request_id == request_id
            if matches and data.get("call_id") and data["call_id"] != call.call_id:
                matches = False
        if matches:
            call.stop("Call ended on phone")
        if self.handoff:
            self.handoff.cancel(device, request_id)

    def match(self, device, data):
        call = self.call
        if (not call or call.device != device or call.request_id != data.get("request_id")
                or (data.get("call_id") and call.call_id != data["call_id"])):
            raise ChatError("That phone call has ended.")
        return call

    def handle(self, message):
        with self.lock:
            if self.call:
                self.call.handle(message)

    def stop(self, reason="Call ended on PC", device=None):
        with self.lock:
            call = self.call
        if call and (device is None or call.device == device):
            call.stop(reason)

    def request_stop(self, reason="Call ended on PC"):
        """UI/event threads mark the call ended; the guard performs blocking RPC cleanup."""
        with self.lock:
            call = self.call
        if call:
            with call.condition:
                call.phase, call.reason = "standby", reason
                call.condition.notify_all()

    def check(self):
        with self.lock:
            call = self.call
        if call:
            reason = call.due()
            if reason:
                call.stop(reason)

    def watch(self):
        while not self.closed.wait(.25):
            try:
                self.check()
            except Exception:
                self.stop("The PC phone connection stopped")

    def close(self):
        if not self.closed.is_set():
            self.closed.set()
            if self.unsubscribe:
                self.unsubscribe()
            self.stop("Phone connection closed on PC")
            self.server.shutdown()
            self.server.server_close()
