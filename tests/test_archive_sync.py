import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from contextlib import closing

from aura.archive_sync import ArchiveSync
from aura.core import AuraError


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sync = ArchiveSync(self.root / "profile.db", self.root)
        self.sync.archive.configure(True, True)
        self.sync.configure(True)
        self.history = self.root / "thread_history_1.sqlite"
        with closing(sqlite3.connect(self.history)) as db, db:
            for table in ("thread_items", "thread_realtime_items"):
                db.execute(f"CREATE TABLE {table}(thread_id,item_id,rollout_ordinal,created_at_ms,item_json,item_type)")
        self.message("one", "Hello Rowan")

    def message(self, key, text):
        raw = json.dumps({"type":"userMessage", "content":[{"type":"text","text":text}]})
        with closing(sqlite3.connect(self.history)) as db, db:
            db.execute("DELETE FROM thread_items WHERE item_id=?", (key,))
            db.execute("INSERT INTO thread_items VALUES(?,?,?,?,?,?)", ("thread",key,1,1800000000000,raw,"userMessage"))

    def test_incremental_same_length_edits_and_restart(self):
        self.assertEqual(self.sync.run_once()["conversations"], 1)
        self.assertEqual(self.sync.run_once()["conversations"], 0)
        self.message("one", "Hello Avery")
        self.assertEqual(self.sync.run_once()["conversations"], 1)
        self.assertEqual(self.sync.archive.stats()["passages"], 1)
        self.assertTrue(self.sync.archive.search("Avery")["results"])
        self.assertFalse(self.sync.archive.search("Rowan")["results"])
        new = ArchiveSync(self.sync.store.path, self.root)
        self.assertEqual(new.run_once()["conversations"], 0)
        self.assertTrue(new.settings()["last_success"])

    def test_pause_disable_forget_and_original_preservation(self):
        self.sync.run_once()
        original = self.history.read_bytes()
        self.sync.store.set_paused(True)
        with self.assertRaises(AuraError): self.sync.run_once()
        self.sync.store.set_paused(False)
        self.sync.configure(False)
        with self.assertRaises(AuraError): self.sync.run_once()
        self.sync.configure(True)
        self.sync.archive.forget("codex:thread")
        self.message("two", "New message")
        self.sync.run_once()
        self.assertEqual(self.sync.archive.stats()["sources"], 0)
        with closing(sqlite3.connect(self.history)) as db, db:
            self.assertEqual(db.execute("SELECT count(*) FROM thread_items").fetchone()[0], 2)
        self.sync.store.forget()
        self.assertFalse(self.sync.settings()["enabled"])
