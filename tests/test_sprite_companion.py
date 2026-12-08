import json
from pathlib import Path
import random
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from aura.core import AuraError
from aura.sprite_behavior import SpriteCompanion, chat_activity
from aura.sprite_model import load_catgirl, load_original, MANIFEST, ORIGINAL_MANIFEST, STATES, TIMINGS
from aura.tray import Preferences


class SpriteArtworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = load_catgirl()

    def test_all_animation_and_direction_cells_have_alpha_and_artwork(self):
        self.assertEqual(sum(map(len, self.model.frames.values())), 73)
        for frames in self.model.frames.values():
            for frame in frames:
                self.assertEqual(frame.mode, 'RGBA')
                self.assertEqual(frame.size, (192, 208))
                self.assertEqual(frame.getchannel('A').getextrema(), (0, 255))

    def test_playback_respects_frame_durations_and_wraps(self):
        for state, timings in zip(STATES, TIMINGS):
            elapsed = 0
            for index, duration in enumerate(timings):
                key, _ = self.model.frame(state, (elapsed + duration / 2) / 1000)
                self.assertEqual(key, (state, index))
                elapsed += duration
            self.assertEqual(self.model.frame(state, elapsed / 1000 + .001)[0], (state, 0))

    def test_cardinals_are_up_right_down_left_and_wrap_clockwise(self):
        for degrees, index in ((0, 0), (90, 4), (180, 8), (270, 12), (360, 0), (-90, 12)):
            self.assertEqual(self.model.frame('look', 0, degrees)[0], ('look', index))

    def test_corrupted_bundled_sheet_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp) / 'model.json'
            manifest.write_bytes(MANIFEST.read_bytes())
            manifest.with_name('spritesheet.png').write_bytes(b'not the approved asset')
            with patch('aura.sprite_model.MANIFEST', manifest), self.assertRaises(AuraError):
                load_catgirl()

    def test_original_artwork_is_complete_distinct_and_jump_leaves_the_ground(self):
        original = load_original()
        self.assertEqual(sum(map(len, original.frames.values())), 73)
        for state, frames in original.frames.items():
            with self.subTest(state=state):
                for frame in frames:
                    self.assertEqual(frame.size, (192, 208))
                    self.assertEqual(frame.getchannel('A').getextrema(), (0, 255))
                    left, top, right, bottom = frame.getbbox()
                    self.assertGreater(left, 0)
                    self.assertGreater(top, 0)
                    self.assertLess(right, 192)
                    self.assertLess(bottom, 208)
                self.assertGreater(len({frame.tobytes() for frame in frames}), 1)
        bottoms = [frame.getbbox()[3] for frame in original.frames['jumping']]
        self.assertGreater(max(bottoms) - min(bottoms), 12)
        self.assertNotEqual(original.frames['idle'][0].tobytes(),
                            self.model.frames['idle'][0].tobytes())

    def test_original_manifest_cannot_substitute_another_sprite_identity(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = Path(temp) / 'model.json'
            data = json.loads(ORIGINAL_MANIFEST.read_text(encoding='utf-8'))
            data['id'] = 'aura.catgirl.v1'
            manifest.write_text(json.dumps(data), encoding='utf-8')
            with patch('aura.sprite_model.ORIGINAL_MANIFEST', manifest), self.assertRaises(AuraError):
                load_original()


class SpriteBehaviorTests(unittest.TestCase):
    def setUp(self):
        self.companion = SpriteCompanion(random.Random(42))
        self.position = (-1100., 600.)
        self.bounds = (-1280., 0., -240., 700.)

    def step(self, steps=1, **kwargs):
        for _ in range(steps):
            pose = self.companion.update(.05, self.position, self.bounds, **kwargs)
            self.position = pose.x, pose.y
        return pose

    def test_roaming_changes_location_and_visits_activities_within_negative_monitor(self):
        states, positions = set(), set()
        for _ in range(2400):
            pose = self.step()
            states.add(pose.state)
            positions.add(round(pose.x))
            self.assertTrue(self.bounds[0] <= pose.x <= self.bounds[2])
            self.assertTrue(self.bounds[1] <= pose.y <= self.bounds[3])
        self.assertGreater(len(positions), 100)
        self.assertTrue({'running-left', 'running-right', 'look', 'jumping', 'review', 'running'} <= states)

    def test_pause_freezes_animation_and_position_without_catchup(self):
        previous = self.step(50)
        paused = self.step(100, paused=True)
        self.assertEqual(previous, paused)
        resumed = self.step()
        self.assertLessEqual(abs(resumed.x - paused.x), 75 * .05 + .001)

    def test_reduce_motion_and_disabled_roaming_stop_travel(self):
        self.step(50)
        position = self.position
        reduced = self.step(100, reduced=True)
        self.assertEqual((reduced.state, reduced.elapsed), ('idle', 0))
        self.assertEqual(self.position, position)
        self.assertEqual(self.step(100, roaming=False).state, 'idle')
        self.assertEqual(self.position, position)

    def test_work_and_approvals_interrupt_walking_then_roaming_resumes(self):
        self.step(50)
        position = self.position
        self.assertEqual(self.step(50, activity='waiting').state, 'waiting')
        self.assertEqual(self.position, position)
        self.assertEqual(self.step(50, activity='running').state, 'running')
        self.assertEqual(self.position, position)
        self.step(300)
        self.assertNotEqual(self.position, position)

    def test_drag_and_controls_cancel_old_destination_and_allow_placement(self):
        self.step(50)
        self.position = (-350, 100)
        self.step(30, held=True)
        self.assertEqual(self.position, (-350, 100))
        self.assertIsNone(self.companion.target)
        self.step(20)
        self.assertEqual(self.position, (-350, 100))

    def test_resize_clamps_destination_and_narrow_canvas_still_has_activities(self):
        self.step(50)
        self.bounds = (-900, 0, -850, 200)
        for _ in range(200):
            pose = self.step()
            self.assertTrue(-900 <= pose.x <= -850)
            self.assertTrue(0 <= pose.y <= 200)
        self.bounds = (-900, 0, -900, 200)
        states = {self.step().state for _ in range(600)}
        self.assertIn('jumping', states)
        self.assertNotIn('running-left', states)
        self.assertNotIn('running-right', states)

    def test_manual_and_result_reactions_are_bounded_and_do_not_repeat_forever(self):
        self.step(20, roaming=False)
        for cue, state in (('wave', 'waving'), ('jump', 'jumping'), ('failed', 'failed'), ('review', 'review')):
            self.companion.cue(cue)
            self.assertEqual(self.step(roaming=False).state, state)
            self.assertEqual(self.step(60, roaming=False).state, 'idle')

    def test_actual_signals_have_priority_without_reading_chat_text(self):
        chat = SimpleNamespace(busy=True, connecting=False, dialogs={}, voice_service=None)
        self.assertEqual(chat_activity(chat), 'running')
        chat.dialogs = {'approval': object()}
        self.assertEqual(chat_activity(chat), 'waiting')
        chat.busy, chat.dialogs = False, {}
        self.assertEqual(chat_activity(chat, pending=True), 'waiting')
        self.assertEqual(chat_activity(chat, 'playing'), 'review')
        self.assertIsNone(chat_activity(chat))
        chat.voice_service = SimpleNamespace(closed=True, active=True, task_busy=True)
        self.assertIsNone(chat_activity(chat))
        chat.voice_service = SimpleNamespace(closed=False, active=True, task_busy=False, browser_connected=True)
        self.assertIsNone(chat_activity(chat))  # Quiet connected calls still allow roaming.
        self.assertEqual(chat_activity(chat, voice_level=.4), 'review')

    def test_roaming_preference_persists_without_changing_tray_choice(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'ui.json'
            path.write_text(json.dumps({'tray_visible': False}))
            prefs = Preferences(path)
            self.assertTrue(prefs.catgirl_roaming)
            prefs.save(prefs.tray_visible, catgirl_roaming=False)
            restored = Preferences(path)
            self.assertFalse(restored.tray_visible)
            self.assertFalse(restored.catgirl_roaming)
            restored.save(True)
            self.assertFalse(Preferences(path).catgirl_roaming)
