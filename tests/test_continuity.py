import json
from pathlib import Path
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from aura.core import AuraError, Store
from aura.continuity import ContinuityStore


def checkpoint(**changes):
    data = {"title": "Restore a shared task", "summary": "The first part is finished.",
            "next_step": "Review the remaining draft.", "completed": ["Prepared the draft"],
            "notes": [{"text": "The user requested a restart test.", "origin": "user_statement",
                       "reference": "synthetic-user-turn-1"}], "status": "active"}
    return dict(data, **changes)


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.profile = Store(Path(temp.name) / "aura.db")
        self.memory = ContinuityStore(self.profile.path)

    def enable(self, share=True):
        self.memory.configure(True, share)

    def save(self, revision=0, operation="op-1", **changes):
        return self.memory.save("fixture", checkpoint(**changes), revision, operation)

    def test_opt_in_and_separate_remote_access(self):
        with self.assertRaises(AuraError):
            self.save()
        self.enable(share=False)
        self.save()
        self.assertEqual(self.memory.resume()["checkpoint"]["revision"], 1)
        with self.assertRaises(AuraError):
            self.memory.resume(remote=True)
        with self.assertRaises(AuraError):
            self.memory.save("fixture", checkpoint(), 1, "remote", remote=True)
        self.enable()
        self.assertEqual(self.memory.resume(remote=True)["checkpoint"]["revision"], 1)
        self.memory.configure(False, False)
        with self.assertRaises(AuraError):
            self.memory.resume(remote=True)
        self.assertEqual(len(self.memory.export()["checkpoints"]), 1)

    def test_persistence_identity_and_source_labels(self):
        self.enable()
        self.memory.save("fixture", checkpoint(), 0, "remote", remote=True)
        reopened = ContinuityStore(self.profile.path)
        self.assertEqual(reopened.resume(), self.memory.resume())
        item = reopened.resume()["checkpoint"]
        self.assertEqual(item["summary_origin"], "assistant_summary")
        self.assertEqual(item["notes"], checkpoint()["notes"])
        self.assertIn("fallible data", reopened.resume()["notice"])

    def test_stale_revision_does_not_destroy_progress(self):
        self.enable()
        self.save()
        self.save(1, "op-2", next_step="Check the new result.")
        with self.assertRaises(AuraError):
            self.save(1, "stale", next_step="Old next step.")
        self.assertEqual(self.memory.resume()["checkpoint"]["next_step"], "Check the new result.")

    def test_concurrent_writers_only_one_can_advance_same_revision(self):
        self.enable()
        self.save()
        def write(index):
            try:
                self.save(1, f"writer-{index}", next_step=f"Step {index}")
                return True
            except AuraError:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(write, (1, 2))), [False, True])
        self.assertEqual(self.memory.resume()["checkpoint"]["revision"], 2)

    def test_retry_is_idempotent_and_conflicting_reuse_rejected(self):
        self.enable()
        first = self.save()
        retry = self.save()
        self.assertEqual(first["revision"], retry["revision"])
        self.assertTrue(retry["replayed"])
        with self.assertRaises(AuraError):
            self.save(next_step="Different payload")
        self.assertEqual(len(self.memory.export()["checkpoints"]), 1)

    def test_invalid_checkpoint_never_partially_saves(self):
        self.enable()
        for changes in ({"notes": [{"text": "Unsupported source"}]}, {"next_step": ""},
                        {"summary": "x" * 4001}, {"status": "invented"},
                        {"completed": [1]}, {"notes": [dict(text="a", origin="user_statement", reference="")]},
                        {"title": "bad\x00text"}):
            with self.subTest(changes=changes), self.assertRaises(AuraError):
                self.save(**changes)
        self.assertEqual(self.memory.export()["checkpoints"], [])
        with self.assertRaises(AuraError):
            self.memory.save("../other", checkpoint(), 0, "op")
        with self.assertRaises(AuraError):
            self.memory.save("fixture", checkpoint(), True, "op")

    def test_completed_task_not_automatically_resumed(self):
        self.enable()
        self.save()
        self.save(1, "complete", status="completed", next_step="")
        self.assertIsNone(self.memory.resume()["checkpoint"])
        self.assertEqual(self.memory.resume("fixture")["checkpoint"]["status"], "completed")

    def test_retention_and_capacity_preserve_current_tasks(self):
        self.enable()
        with patch("aura.continuity.MAX_REVISIONS", 3), patch("aura.continuity.MAX_TASKS", 2):
            for revision in range(5):
                self.save(revision, f"op-{revision}")
            self.memory.save("other", checkpoint(), 0, "other-op")
            with self.assertRaises(AuraError):
                self.memory.save("overflow", checkpoint(), 0, "overflow")
            self.assertEqual([r["revision"] for r in self.memory.export()["checkpoints"] if r["task_id"] == "fixture"], [3, 4, 5])
            self.assertEqual(self.memory.resume("other")["checkpoint"]["revision"], 1)

    def test_forget_task_removes_history_but_not_other_tasks(self):
        self.enable()
        self.save()
        self.save(1, "second")
        self.memory.save("other", checkpoint(), 0, "other")
        self.memory.forget_task("fixture")
        self.assertEqual([x["task_id"] for x in self.memory.export()["checkpoints"]], ["other"])
        with self.assertRaises(AuraError):
            self.memory.resume("fixture")

    def test_reset_also_clears_task_memory_and_consent(self):
        self.enable()
        self.save()
        identity = self.memory.settings()["identity"]
        self.profile.forget()
        reopened = ContinuityStore(self.profile.path)
        self.assertFalse(reopened.settings()["enabled"])
        self.assertFalse(reopened.settings()["sharing"])
        self.assertNotEqual(identity, reopened.settings()["identity"])
        self.assertEqual(reopened.export()["checkpoints"], [])

    def test_profile_isolation(self):
        self.enable()
        self.save()
        other = ContinuityStore(self.profile.path.with_name("other.db"))
        other.configure(True, True)
        self.assertNotEqual(other.settings()["identity"], self.memory.settings()["identity"])
        self.assertIsNone(other.resume()["checkpoint"])
        same_stem = ContinuityStore(self.profile.path.with_suffix(".sqlite3"))
        same_stem.configure(True, True)
        self.assertNotEqual(same_stem.path, self.memory.path)
        self.assertIsNone(same_stem.resume()["checkpoint"])

    def test_future_schema_and_corruption_preserved(self):
        self.enable()
        self.save()
        with self.memory.connection() as db:
            db.execute("UPDATE checkpoints SET payload='broken'")
        with self.assertRaises(AuraError):
            self.memory.resume()
        with self.memory.connection() as db:
            self.assertEqual(db.execute("SELECT payload FROM checkpoints").fetchone()[0], "broken")
            db.execute("PRAGMA user_version=99")
        with self.assertRaises(AuraError):
            ContinuityStore(self.profile.path)
        with self.memory.connection() as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 99)


if __name__ == "__main__":
    unittest.main()
