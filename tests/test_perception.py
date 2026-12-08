import http.client
import json
import math
import unittest

from aura.perception import MAX_FRAME_BYTES, PerceptionBuffer, PerceptionService, SessionError

OPTIONS = dict(camera=True, microphone=True, share_frames=True, gesture_stop=True)
JPEG = b"\xff\xd8\xff\xd9"


class BufferTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.buffer = PerceptionBuffer(lambda: self.now)
        self.session = self.buffer.start(OPTIONS)

    def sample(self, sequence=1, **changes):
        return dict(session=self.session, sequence=sequence, camera=True, microphone=True,
                    level=.2, palm_score=0, **changes)

    def test_stop_revokes_late_frames_and_observations(self):
        self.buffer.observe(self.sample())
        self.buffer.put_frame(self.session, JPEG)
        self.buffer.stop(self.session)
        self.assertFalse(self.buffer.status()["active"])
        self.assertIsNone(self.buffer.latest_frame())
        with self.assertRaises(SessionError):
            self.buffer.observe(self.sample(2))
        with self.assertRaises(SessionError):
            self.buffer.put_frame(self.session, JPEG)

    def test_expiry_and_restart_cannot_replay_old_producer(self):
        self.buffer.observe(self.sample())
        self.buffer.put_frame(self.session, JPEG)
        self.now += 2
        self.assertIsNone(self.buffer.status()["observation"])
        self.assertIsNone(self.buffer.latest_frame())
        self.now += 4
        self.assertFalse(self.buffer.status()["active"])
        new_session = self.buffer.start(OPTIONS)
        self.assertNotEqual(new_session, self.session)
        with self.assertRaises(SessionError):
            self.buffer.observe(self.sample(2))

    def test_validation_does_not_extend_lease(self):
        for update in ({"level": math.nan}, {"level": True}, {"palm_score": 2},
                       {"sequence": True}, {"camera": "yes"}, {"extra": "field"}):
            data = self.sample()
            data.update(update)
            with self.assertRaises(ValueError):
                self.buffer.observe(data)
        self.now += 6
        self.assertFalse(self.buffer.status()["active"])

    def test_pause_is_revocation_and_resume_never_restarts(self):
        self.buffer.set_enabled(False)
        with self.assertRaises(SessionError):
            self.buffer.start(OPTIONS)
        self.buffer.set_enabled(True)
        self.assertFalse(self.buffer.status()["active"])
        with self.assertRaises(SessionError):
            self.buffer.observe(self.sample())

    def test_one_owner_and_out_of_order_sequence(self):
        with self.assertRaises(SessionError):
            self.buffer.start(OPTIONS)
        self.buffer.observe(self.sample(2))
        with self.assertRaises(ValueError):
            self.buffer.observe(self.sample(1))

    def test_opt_ins_are_enforced_and_events_are_once_only(self):
        self.buffer.stop(self.session)
        session = self.buffer.start({**OPTIONS, "share_frames": False, "gesture_stop": False})
        with self.assertRaises(SessionError):
            self.buffer.put_frame(session, JPEG)
        with self.assertRaises(SessionError):
            self.buffer.stop(session, "gesture")
        self.buffer.stop(session)
        session = self.buffer.start(OPTIONS)
        self.buffer.stop(session, "gesture")
        self.assertEqual(self.buffer.take_events(), ["gesture_stop"])
        self.assertEqual(self.buffer.take_events(), [])

    def test_large_or_wrong_frame_cannot_replace_current_frame(self):
        self.buffer.put_frame(self.session, JPEG)
        for frame in (b"<script>", b"\xff\xd8" + b"0" * MAX_FRAME_BYTES + b"\xff\xd9"):
            with self.assertRaises(ValueError):
                self.buffer.put_frame(self.session, frame)
        self.assertEqual(self.buffer.latest_frame(), JPEG)

    def test_non_ascii_session_is_rejected_without_crashing_handler(self):
        with self.assertRaises(SessionError):
            self.buffer.stop("\u2603")
        self.assertTrue(self.buffer.status()["active"])


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = PerceptionService()

    @classmethod
    def tearDownClass(cls):
        cls.service.close()

    def setUp(self):
        self.service.buffer.revoke()

    def request(self, method, path, data=None, **headers):
        conn = http.client.HTTPConnection(self.service.authority, timeout=3)
        self.addCleanup(conn.close)
        defaults = {"Authorization": "Bearer " + self.service.token,
                    "Content-Type": "application/json", "Origin": self.service.origin}
        defaults.update(headers)
        conn.request(method, path, json.dumps(data).encode() if data is not None else None, defaults)
        response = conn.getresponse()
        return response.status, response.read(), dict(response.getheaders())

    def test_token_host_origin_and_static_path_boundaries(self):
        self.assertEqual(self.request("GET", "/api/status", Authorization="")[0], 401)
        self.assertEqual(self.request("POST", "/api/start", OPTIONS, Origin="https://other.example")[0], 403)
        self.assertEqual(self.request("GET", "/", Host="rebound.example")[0], 403)
        self.assertEqual(self.request("GET", "/../core.py")[0], 404)
        self.assertEqual(self.request("GET", "/vendor/../core.py")[0], 404)
        status, page, headers = self.request("GET", "/", Authorization="")
        self.assertEqual(status, 200)
        self.assertNotIn(self.service.token.encode(), page)
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])

    def test_lifecycle_and_missing_frame_over_http(self):
        status, body, _ = self.request("POST", "/api/start", OPTIONS)
        self.assertEqual(status, 200)
        session = json.loads(body)["session"]
        self.assertEqual(self.request("GET", "/api/frame")[0], 204)
        self.assertEqual(self.request("POST", "/api/start", OPTIONS)[0], 409)
        self.assertEqual(self.request("POST", "/api/stop", dict(session=session, reason="user"))[0], 200)
        self.assertFalse(json.loads(self.request("GET", "/api/status")[1])["active"])

    def test_strict_inputs_fail_without_capture(self):
        for data in ([], None, {}, {**OPTIONS, "camera": 1}):
            self.assertEqual(self.request("POST", "/api/start", data)[0], 400)
        self.assertEqual(self.request("POST", "/api/start", OPTIONS, **{"Content-Type": "text/plain"})[0], 400)
        self.assertFalse(self.service.buffer.status()["active"])


if __name__ == "__main__":
    unittest.main()
