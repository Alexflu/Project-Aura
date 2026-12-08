import random
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from aura.core import Store, AuraError
from aura.workspace import WorkspaceStore
from aura.workspace_creativity import CreativityStore
from aura.workspace_runner import DraftResult, creative_session
from aura.workspace_gallery import history, read_draft
from aura.studio_activity import StudioMotion, session_activity
from test_idle_creativity import draft


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.profile = Path(self.temp.name) / "aura.db"
        self.owner = Store(self.profile)
        self.workspace = WorkspaceStore(self.profile)
        self.workspace.configure(True, False, True, local_model="fixture")
        self.creativity = CreativityStore(self.workspace)
        self.creativity.configure(True)

    def test_rest_persists_without_draft_or_rewards_and_blocks_unattended_restart(self):
        rest = {**draft(), "activity": "rest", "rest_minutes": 90,
                **dict.fromkeys(("title", "purpose", "next_step", "draft_title", "draft"), "")}
        with patch("aura.workspace_runner.OllamaDraftProvider.generate", return_value=DraftResult(rest, "fixture")):
            self.assertIsNone(creative_session(self.profile, "ollama", unattended=True))
        self.assertFalse(self.workspace.projects())
        self.assertEqual(self.creativity.inventory()["xp"], 0)
        self.assertFalse(self.creativity.interests())
        latest = self.creativity.recent()[0]
        self.assertEqual(latest["status"], "resting")
        with self.assertRaisesRegex(AuraError, "Resting by choice"):
            CreativityStore(self.workspace).claim(True, time.time() + 1900)
        # A user invitation can override a rest; it cannot clear saved drafts.
        self.assertTrue(self.creativity.claim(False))
        self.assertEqual(session_activity([latest], time.time())[0], "rest")
        self.assertIn("rest_until", self.workspace.export()["creativity"]["creative_runs"][0])
        self.workspace.reset()
        self.assertFalse(self.creativity.recent())

    def test_revoked_or_cancelled_rest_is_not_committed(self):
        for action in ("pause", "disable", "cancel", "reset"):
            self.owner.set_paused(False)
            self.workspace.configure(True, False, True, local_model="fixture")
            self.creativity.configure(True)
            run = self.creativity.claim(True)
            cancel = threading.Event()
            if action == "pause": self.owner.set_paused(True)
            if action == "disable": self.creativity.configure(False)
            if action == "cancel": cancel.set()
            if action == "reset": self.workspace.reset()
            with self.assertRaises(AuraError):
                self.creativity.save_rest(run, "A quiet pause", 30, cancel)
            self.assertFalse(any(r["status"] == "resting" for r in self.creativity.recent()))
            self.workspace.reset()
            self.creativity = CreativityStore(self.workspace)

    def test_free_direction_rejects_revisit_and_bad_activity(self):
        for value in (dict(activity="revisit", project_id="outside"), dict(activity="shell"),
                      dict(activity="rest", rest_minutes=100000), dict(activity="rest", rest_minutes=True)):
            content = draft()
            content.update(value)
            with patch("aura.workspace_runner.OllamaDraftProvider.generate", return_value=DraftResult(content, "fixture")):
                with self.assertRaises(AuraError):
                    creative_session(self.profile, "ollama", unattended=True)
            self.assertFalse(self.workspace.projects())
            self.workspace.reset()
            self.workspace.configure(True, False, True, local_model="fixture")
            self.creativity = CreativityStore(self.workspace)
            self.creativity.configure(True)

    def test_gallery_can_read_old_revisions_and_compare_without_writing(self):
        self.workspace.save_project("poem", "Rain", "creative", "A poem", "", expected_revision=0)
        with self.workspace.connection() as db:
            for i in range(25):
                db.execute("INSERT INTO entries VALUES(?,?,?,?,?,?,?)", (f"draft-{i}", "poem", "draft", f"Rain {i}", f"Rain verse {i}", "Fixture", f"2026-12-{i+1:02}T00:00:00Z"))
        before = self.workspace.export()
        rows = history(self.workspace, "poem")
        self.assertEqual(len(rows), 25)
        self.assertEqual(read_draft(self.workspace, "poem", "draft-0"), "Rain verse 0")
        delta = read_draft(self.workspace, "poem", "draft-24", compare=True)
        self.assertIn("-Rain verse 23", delta)
        self.assertIn("+Rain verse 24", delta)
        with self.assertRaises(AuraError):
            read_draft(self.workspace, "poem", "outside")
        self.assertEqual(before["projects"], self.workspace.export()["projects"])

    def test_existing_run_schema_migrates_without_losing_saved_history(self):
        with self.workspace.connection() as db:
            db.execute("DROP TABLE creative_runs")  # Disposable fixture of the beta.11 schema.
            db.execute("CREATE TABLE creative_runs(id TEXT PRIMARY KEY,autonomous INTEGER,intent TEXT,started REAL,expires REAL,status TEXT,project_id TEXT,message TEXT)")
            db.execute("INSERT INTO creative_runs VALUES('old',1,'free',1,0,'completed','saved','Original note')")
        reopened = CreativityStore(self.workspace)
        old = reopened.recent()[0]
        self.assertEqual(old["message"], "Original note")
        self.assertEqual(old["rest_until"], 0)
        self.assertEqual(old["activity"], "")
        self.assertTrue(reopened.claim(False))

    def test_room_moves_to_work_and_rest_stations_and_respects_pause(self):
        motion = StudioMotion(random.Random(5))
        position = (500, 73)
        for _ in range(100):
            pose = motion.step(.1, position, (1000, 275), ("working", "Working", "desk"))
            position = pose.x, pose.y
        self.assertEqual(pose.state, "running")
        self.assertAlmostEqual(pose.x, 120)
        for _ in range(80):
            pose = motion.step(.1, position, (1000, 275), ("rest", "Rest", "rug"))
            position = pose.x, pose.y
        self.assertEqual(pose.state, "idle")
        self.assertAlmostEqual(pose.x, 483)
        paused = motion.step(.1, position, (1000, 275), ("working", "Working", "desk"), paused=True)
        self.assertEqual(paused, pose)
        reduced = motion.step(.1, position, (1000, 275), ("working", "Working", "desk"), reduced=True)
        self.assertEqual(reduced.x, pose.x)
