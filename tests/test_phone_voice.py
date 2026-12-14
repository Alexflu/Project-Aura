from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import ssl
import tempfile
import threading
import unittest
import urllib.error
import urllib.request

from aura.call_lease import CallLease
from aura.chat import ChatError
from aura.core import Store
from aura.continuity import ContinuityStore
from aura.phone_voice import PhoneCall, PhoneGateway, PhoneIdentity, call_directive


class Clock:
    def __init__(self): self.now = 0
    def __call__(self): return self.now
    def step(self, seconds): self.now += seconds


class Client:
    def __init__(self): self.calls = []; self.started = threading.Event()
    def read_timeline(self, _thread): return []
    def call(self, method, params, **_kwargs):
        self.calls.append((method, params))
        if method.endswith("/start"): self.started.set()
        return {}


class PhoneCallTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.profile = Path(self.temp.name) / "aura.db"
        Store(self.profile).set_standby(idle_seconds=30)
        self.clock, self.client, self.lease = Clock(), Client(), CallLease()
        self.call = self.make_call()
        self.addCleanup(self.call.stop)

    def make_call(self):
        return PhoneCall(self.client, "chat", self.profile, "phone", "request-1234567890", self.lease, self.clock)

    def event(self, method, **params):
        self.call.handle({"method": "thread/realtime/" + method, "params": {"threadId": "chat", **params}})

    def active(self):
        self.lease.claim(self.call)
        self.call.phase, self.call.start_sent, self.call.connected_at = "active", True, 0

    def test_heartbeats_and_microphone_noise_do_not_postpone_inactivity(self):
        self.active()
        for _ in range(3):
            self.clock.step(10)
            self.call.pulse({"connected": True, "input_level": .9})
        self.assertIn("inactivity", self.call.due())
        self.call.stop(self.call.due())
        self.assertEqual(self.client.calls[-1][0], "thread/realtime/stop")
        self.assertTrue(self.lease.available(object()))

    def test_keep_open_is_user_only_and_scoped_to_call(self):
        self.active()
        item = {"type": "transcriptSegment", "id": "a", "role": "assistant", "text": "Keep this call open"}
        self.event("item/completed", item=item)
        self.assertFalse(self.call.keep_open)
        item.update(id="b", role="user")
        self.event("item/completed", item=item)
        self.assertTrue(self.call.keep_open)
        self.clock.step(90); self.call.pulse({"connected": True})
        self.assertIsNone(self.call.due())
        self.assertFalse(self.make_call().keep_open)
        self.event("item/completed", item=dict(item, id="c", text="Use the usual timeout again"))
        self.clock.step(30); self.call.pulse({"connected": True})
        self.assertIn("inactivity", self.call.due())

    def test_explicit_end_wins_over_keep_open_and_partial_mentions_do_not(self):
        self.active(); self.call.keep_open = True
        item = {"type": "transcriptSegment", "id": "a", "role": "user", "text": "that's all for now"}
        self.event("item/started", item=item)
        self.assertEqual(self.call.phase, "active")
        self.event("item/completed", item=dict(item, text="What happens if I say that's all for now?"))
        self.assertEqual(self.call.phase, "active")
        self.event("item/completed", item=item)
        self.assertEqual(self.call.phase, "standby")

    def test_speech_and_replies_postpone_idle_but_missing_completion_is_bounded(self):
        self.active()
        self.event("item/added", item={"type": "input_audio_buffer.speech_started"})
        self.clock.step(35); self.call.pulse({"connected": True})
        self.assertIsNone(self.call.due())
        self.clock.step(56); self.call.pulse({"connected": True})
        self.assertIn("inactivity", self.call.due())

    def test_connection_loss_ends_even_a_held_call_and_pause_always_wins(self):
        self.active(); self.call.keep_open = True
        self.clock.step(12)
        self.assertEqual(self.call.due(), "Phone connection lost")
        self.call.pulse({})
        Store(self.profile).set_paused(True)
        self.assertIn("paused", self.call.due())

    def test_call_start_uses_existing_thread_history_and_cancellation_stops_rpc(self):
        with ThreadPoolExecutor() as pool:
            result = pool.submit(self.call.connect, "v=0\r\n")
            self.assertTrue(self.client.started.wait(2))
            self.event("sdp", sdp="v=0\r\nanswer")
            self.assertEqual(result.result(2)["call_id"], self.call.call_id)
        request = self.client.calls[0][1]
        self.assertEqual(request["threadId"], "chat")
        self.assertFalse(request["includeStartupContext"])
        self.assertIn("initialItems", request)
        self.assertEqual(request["transport"]["type"], "webrtc")

    def test_other_audio_client_cannot_be_stopped_by_rejected_phone_start(self):
        desktop = object(); self.lease.claim(desktop)
        with self.assertRaises(ChatError): self.call.connect("v=0")
        self.assertFalse(self.client.calls)
        self.assertFalse(self.lease.available(self.call))

    def test_explicit_startup_context_respects_memory_sharing(self):
        Store(self.profile).preferences([], "violet", False, True, False, False)
        memory = ContinuityStore(self.profile)
        memory.configure(True, True)
        memory.save("aura-companion-context", {
            "title": "Synthetic identity", "summary": "The user is Morgan and their project is Paper Lantern.",
            "next_step": "", "completed": [], "notes": [], "status": "completed",
        }, 0, "identity-fixture")
        for sharing in (True, False):
            with self.subTest(sharing=sharing):
                memory.configure(True, sharing)
                self.client.calls.clear(); self.client.started.clear()
                self.call = self.make_call()
                self.addCleanup(self.call.stop)
                with ThreadPoolExecutor() as pool:
                    connected = pool.submit(self.call.connect, "v=0\r\n")
                    self.assertTrue(self.client.started.wait(2))
                    self.event("sdp", sdp="v=0\r\nanswer")
                    connected.result(2)
                items = self.client.calls[0][1]["initialItems"]
                self.assertEqual(items[-1]["role"], "developer")
                self.assertEqual("Paper Lantern" in items[-1]["text"], sharing)
                self.assertLessEqual(sum(len(item["text"].encode()) for item in items), 28000)
                self.call.stop()

    def test_spoken_hold_requires_an_unambiguous_complete_command(self):
        self.assertEqual(call_directive("Aura, keep this call open please."), "hold")
        self.assertEqual(call_directive("Aura, could you please keep this call open for me?"), "hold")
        self.assertEqual(call_directive("Please don't time out this call."), "hold")
        self.assertIsNone(call_directive("Can you explain what keep this call open means?"))
        self.assertIsNone(call_directive("I hope you'll stay with me"))

    def test_stop_listening_releases_the_listener_instead_of_resuming_standby(self):
        self.active();self.call.keep_open=True
        self.event("item/completed",item={"type":"transcriptSegment","id":"stop","role":"user","text":"Aura, please stop listening."})
        self.assertEqual(self.call.phase,"standby")
        self.assertTrue(self.call.snapshot()["stop_listening"])
        self.assertFalse(self.make_call().stop_listening)

    def test_repeated_vad_without_words_does_not_hold_a_call_forever(self):
        self.active()
        for _ in range(10):
            self.event("item/added", item={"type": "input_audio_buffer.speech_started"})
            self.clock.step(10); self.call.pulse({"connected": True})
        self.assertIn("inactivity", self.call.due())

    def test_failed_remote_stop_retries_are_bounded_and_do_not_claim_confirmation(self):
        self.active()
        attempts=[]
        def failed(method,params,**kwargs):
            attempts.append(method);raise ChatError("connection unavailable")
        self.client.call=failed
        for _ in range(10):
            self.call.stop("Inactivity");self.clock.step(5)
        self.assertEqual(len(attempts),3)
        self.assertTrue(self.call.snapshot()["cleanup_pending"])
        self.assertFalse(self.lease.available(object()))
        self.event("closed")
        self.assertFalse(self.call.start_sent)
        self.assertTrue(self.lease.available(object()))

    def test_confirmed_stop_during_rpc_error_still_releases_the_call(self):
        self.active()
        def closed(method,params,**kwargs):
            self.event("closed");raise ChatError("response lost after closure")
        self.client.call=closed
        self.call.stop()
        self.assertFalse(self.call.start_sent)
        self.assertTrue(self.lease.available(object()))


class PairingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.profile = Path(self.temp.name) / "aura.db"
        self.clock = Clock()
        self.identity = PhoneIdentity(self.profile, "127.0.0.1", self.clock)

    def test_pairing_is_single_use_expiring_and_saved_credentials_are_hashed(self):
        self.identity.pairing_uri("https://127.0.0.1:1234")
        code = self.identity.code
        credential = self.identity.pair(code, "Moto")
        self.assertNotIn(credential.split(".")[1], self.identity.path.read_text())
        self.assertTrue(self.identity.authorize(credential))
        with self.assertRaises(PermissionError): self.identity.pair(code, "Other")
        self.identity.pairing_uri("https://127.0.0.1:1234")
        self.clock.step(301)
        with self.assertRaises(PermissionError): self.identity.pair(self.identity.code, "Other")
        self.identity.revoke()
        with self.assertRaises(PermissionError): self.identity.authorize(credential)

    def test_pc_address_change_allows_repairing_without_replacing_its_private_key(self):
        key=self.identity.key.read_bytes()
        old_pin=self.identity.pin
        renewed=PhoneIdentity(self.profile,"192.168.1.4",self.clock)
        self.assertEqual(renewed.key.read_bytes(),key)
        self.assertNotEqual(renewed.pin,old_pin)

    def test_tls_endpoint_rejects_unknown_keys_and_browser_origins(self):
        gateway = PhoneGateway(self.profile, lambda: (None, None), host="127.0.0.1", port=0,
                               address="127.0.0.1", clock=self.clock, watch=False)
        self.addCleanup(gateway.close)
        tls = ssl.create_default_context(cafile=str(gateway.identity.cert))
        def post(path, value, **headers):
            request = urllib.request.Request(gateway.endpoint + path, json.dumps(value).encode(),
                {"Content-Type": "application/json", **headers})
            return urllib.request.urlopen(request, context=tls, timeout=3)
        with self.assertRaises(urllib.error.HTTPError) as err: post("/v1/calls/status", {})
        self.assertEqual(err.exception.code, 403); err.exception.close()
        gateway.pairing_uri(); code = gateway.identity.code
        with self.assertRaises(urllib.error.HTTPError) as err:
            post("/v1/pair", {"code": code}, Origin="https://example.com")
        self.assertEqual(err.exception.code, 403); err.exception.close()
        with post("/v1/pair", {"code": code}) as response:
            self.assertIn("credential", json.load(response))
        self.assertIsNone(gateway.call)

    def test_stale_stop_cannot_match_a_new_call(self):
        gateway = PhoneGateway(self.profile, lambda: (None, None), host="127.0.0.1", port=0,
                               address="127.0.0.1", watch=False)
        self.addCleanup(gateway.close)
        gateway.call = PhoneCall(Client(), "chat", self.profile, "phone", "new-request-123456", CallLease())
        with self.assertRaises(ChatError): gateway.match("phone", {"request_id": "old-request-123456"})
        with self.assertRaises(ChatError): gateway.match("other-phone", {"request_id": "new-request-123456"})

    def test_cancel_before_offer_arrives_prevents_late_session_start(self):
        client=Client()
        gateway=PhoneGateway(self.profile,lambda:(client,"chat"),host="127.0.0.1",port=0,address="127.0.0.1",watch=False)
        self.addCleanup(gateway.close)
        request={"request_id":"cancel-before-start-123","sdp":"v=0"}
        gateway.cancel("phone",request)
        with self.assertRaises(ChatError):gateway.start("phone",request)
        self.assertFalse(client.calls)

    def test_stalled_tls_client_does_not_block_other_connections(self):
        import socket
        gateway=PhoneGateway(self.profile,lambda:(None,None),host="127.0.0.1",port=0,address="127.0.0.1",watch=False)
        self.addCleanup(gateway.close)
        stalled=socket.create_connection(("127.0.0.1",gateway.server.server_port))
        self.addCleanup(stalled.close)
        tls=ssl.create_default_context(cafile=str(gateway.identity.cert))
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(gateway.endpoint,context=tls,timeout=2)
        self.assertEqual(error.exception.code,404);error.exception.close()

    def test_direct_event_delivery_ignores_an_old_ui_queue_after_next_call_starts(self):
        class ObservedClient(Client):
            def observe_notifications(self, callback):
                self.callback=callback
                return lambda:setattr(self,"callback",None)
        client=ObservedClient()
        gateway=PhoneGateway(self.profile,lambda:(client,"chat"),host="127.0.0.1",port=0,address="127.0.0.1",watch=False)
        self.addCleanup(gateway.close)
        gateway.subscribe(client)
        first=PhoneCall(client,"chat",self.profile,"phone","first-request-1234",gateway.lease)
        first.phase="active";gateway.call=first
        closed={"method":"thread/realtime/closed","params":{"threadId":"chat"}}
        client.callback(closed)
        self.assertEqual(first.phase,"standby")
        second=PhoneCall(client,"chat",self.profile,"phone","second-request-1234",gateway.lease)
        second.phase="active";gateway.call=second
        gateway.handle_queued(closed)
        self.assertEqual(second.phase,"active")


if __name__ == "__main__": unittest.main()
