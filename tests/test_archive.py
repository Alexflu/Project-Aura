import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from aura.archive import ArchiveStore, clean_text, record_messages
from aura.archive_import import dialogue, import_codex, import_chatgpt
from aura.chat_context import companion_context
from aura.core import Store, AuraError


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.store = Store(self.root / "aura.db")
        self.store.preferences([], "violet", False, True, False, False)
        self.archive = ArchiveStore(self.store.path)
        self.archive.configure(True, True)

    def put(self, text="The favorite book is The Clockwork Orchard."):
        self.archive.put("codex:one", "conversation", "Books", "fixture", [
            {"id": "first", "role": "user", "created": "2026-01-01T00:00:00Z", "text": text}])

    def test_idempotent_import_update_and_context_provenance(self):
        self.put()
        self.put()
        self.assertEqual(self.archive.stats()["passages"], 1)
        result = self.archive.search("favorite book")["results"][0]
        self.assertEqual(result["speaker"], "user")
        self.assertEqual(result["created"], "2026-01-01T00:00:00Z")
        self.assertEqual(result["reference"], "fixture")
        self.put("The favorite book is now Winter Glass.")
        self.assertFalse(self.archive.search("Clockwork")["results"])
        self.assertIn("Winter Glass", self.archive.search("favorite")["results"][0]["excerpt"])

    def test_long_message_tail_and_shorter_replacement(self):
        self.put("x" * 6500 + " ENDING")
        self.assertEqual(self.archive.stats()["passages"], 2)
        self.assertTrue(self.archive.search("ENDING")["results"])
        self.put("short replacement")
        self.assertEqual(self.archive.stats()["passages"], 1)
        self.assertFalse(self.archive.search("ENDING")["results"])

    def test_forget_prevents_resurrection_without_touching_original(self):
        original = self.root / "original.txt"
        original.write_text("unchanged", encoding="utf-8")
        self.put()
        self.archive.forget("codex:one")
        self.put()
        self.assertEqual(self.archive.stats()["passages"], 0)
        self.assertEqual(original.read_text(), "unchanged")
        self.assertFalse(self.archive.search("Orchard")["results"])

    def test_separate_storage_sharing_and_pause_gates(self):
        self.archive.save_note("identity", "Identity", "My name is Rowan.", "fixture", pinned=True)
        self.assertIn("Rowan", companion_context(self.store.path))
        self.archive.configure(True, False)
        self.assertEqual(companion_context(self.store.path), "")
        with self.assertRaises(AuraError):
            self.archive.search("Rowan", remote=True)
        self.assertTrue(self.archive.search("Rowan")["results"])
        self.archive.configure(True, True)
        self.store.set_paused(True)
        self.assertEqual(companion_context(self.store.path), "")
        record_messages(self.store.path, "paused", [{"id": "x", "role": "You", "text": "not saved"}])
        self.assertEqual(self.archive.stats()["conversations"], 0)
        self.store.set_paused(False)
        record_messages(self.store.path, "active", [{"id": "x", "role": "You", "text": "saved now"}])
        self.assertEqual(self.archive.stats()["conversations"], 1)
        self.archive.configure(False, False)
        record_messages(self.store.path, "disabled", [{"id": "x", "role": "You", "text": "not saved"}])
        self.assertEqual(self.archive.stats()["conversations"], 1)

    def test_original_dialogue_roles_and_machine_payload_exclusion(self):
        self.assertIsNone(dialogue({"type": "reasoning", "text": "private"}))
        self.assertIsNone(dialogue({"type": "message", "role": "developer", "content": [{"type": "input_text", "text": "rules"}]}))
        self.assertIsNone(dialogue({"type": "agentMessage", "phase": "analysis", "text": "private"}))
        self.assertIsNone(dialogue({"type": "userMessage", "content": [{"type": "text", "text": "<realtime_delegation>machine</realtime_delegation>"}]}))
        value = dialogue({"type": "transcript_segment", "id": "voice", "role": "user", "text": "I like winter."})
        self.assertEqual(value["role"], "user")
        self.assertEqual(value["text"], "I like winter.")
        self.assertEqual(clean_text("<environment_context>private config</environment_context>\nHello"), "Hello")
        self.assertNotIn("sk-abc", clean_text("Key: sk-abcdefghijklmnopqrstuv"))

    def test_search_syntax_is_plain_text_and_pinned_context_bounded(self):
        self.put()
        self.assertIsInstance(self.archive.search('favorite OR " -- ()*'), dict)
        for n in range(5):
            self.archive.save_note(str(n), "Long note", "testing " * 400, "fixture", pinned=True)
        startup = self.archive.startup(budget=3500)
        self.assertEqual(len(startup["personal_notes"]), 1)
        self.assertNotIn("Orchard", json.dumps(startup))

    def test_reset_removes_archive_and_disables_capture(self):
        self.put()
        self.store.forget()
        self.assertEqual(self.archive.stats()["sources"], 0)
        self.assertEqual(self.archive.settings(), {"enabled": False, "sharing": False})

    def test_live_capture_after_import_keeps_order_and_forgotten_note_reports_failure(self):
        self.archive.put("codex:live", "conversation", "Chat", "import", [
            {"id": "old", "position": 900, "role": "user", "text": "First message"}])
        record_messages(self.store.path, "live", [
            {"id": "old", "role": "You", "text": "First message"},
            {"id": "new", "role": "Aura", "text": "Second message"}])
        self.assertEqual([r["body"] for r in self.archive.read("codex:live")["passages"]], ["First message", "Second message"])
        self.archive.save_note("note", "Note", "Remember this", "fixture")
        self.archive.forget("note:note")
        with self.assertRaises(AuraError):
            self.archive.save_note("note", "Note", "Remember this", "fixture")

    def test_local_index_and_memories_import_without_tool_output(self):
        home = self.root / "codex"
        home.mkdir()
        db = sqlite3.connect(home / "thread_history_1.sqlite")
        db.executescript("CREATE TABLE thread_items(thread_id,item_id,rollout_ordinal,created_at_ms,item_json,item_type);"
                         "CREATE TABLE thread_realtime_items(thread_id,item_id,rollout_ordinal,created_at_ms,item_json,item_type);")
        values = [{"type": "userMessage", "id": "a", "content": [{"type": "text", "text": "My pet is Juniper."}]},
                  {"type": "commandExecution", "id": "b", "text": "secret tool output"},
                  {"type": "agentMessage", "id": "c", "text": "Juniper is noted.", "phase": "final_answer"}]
        for i, v in enumerate(values):
            db.execute("INSERT INTO thread_items VALUES(?,?,?,?,?,?)", ("real", v["id"], i, 1800000000000, json.dumps(v), v["type"]))
        db.commit()
        db.close()
        (home / "memories").mkdir()
        (home / "memories" / "MEMORY.md").write_text("# Personal context\nPrefers concise replies.", encoding="utf-8")
        import_codex(self.archive, home)
        import_codex(self.archive, home)
        self.assertEqual(self.archive.stats()["sources"], 2)
        self.assertEqual(self.archive.stats()["passages"], 3)
        self.assertTrue(self.archive.search("Juniper")["results"])
        self.assertFalse(self.archive.search("secret")["results"])

    def test_chatgpt_import_uses_current_branch_and_preserves_roles(self):
        def msg(key, role, text):
            return {"id": key, "author": {"role": role}, "content": {"content_type": "text", "parts": [text]}, "create_time": 1800000000}
        path = self.root / "conversations.json"
        path.write_text(json.dumps([{"id": "chat", "title": "A saved chat", "current_node": "b", "mapping": {
            "a": {"parent": None, "message": msg("a", "user", "My cat is Pepper.")},
            "b": {"parent": "a", "message": msg("b", "assistant", "Hello Pepper.")},
            "c": {"parent": "a", "message": msg("c", "assistant", "Discarded alternative")}}}]), encoding="utf-8")
        import_chatgpt(self.archive, path)
        import_chatgpt(self.archive, path)
        self.assertEqual(self.archive.stats()["passages"], 2)
        self.assertFalse(self.archive.search("Discarded")["results"])
        self.assertEqual([r["speaker"] for r in self.archive.read("chatgpt:chat")["passages"]], ["user", "assistant"])

    def test_chatgpt_voice_and_historical_memory_are_separate_from_internal_thoughts(self):
        path = self.root / "conversations.json"
        path.write_text(json.dumps([{"id": "voice", "title": "Books", "current_node": "c", "mapping": {
            "a": {"parent": None, "message": {"id": "a", "author": {"role": "user"}, "content": {
                "content_type": "multimodal_text", "parts": [{"content_type": "audio_asset_pointer", "asset_pointer": "private-audio"},
                {"content_type": "audio_transcription", "text": "My book is Blue Meadow."}]}}},
            "b": {"parent": "a", "message": {"id": "b", "author": {"role": "assistant"}, "recipient": "bio", "content": {
                "content_type": "text", "parts": ["The user's book is Blue Meadow."]}}},
            "c": {"parent": "b", "message": {"id": "c", "author": {"role": "assistant"}, "channel": "analysis", "content": {
                "content_type": "thoughts", "thoughts": ["Internal reasoning"]}}}}}]), encoding="utf-8")
        result = import_chatgpt(self.archive, path)
        self.assertEqual(result, {"conversations": 1, "memories": 1, "passages": 2})
        self.assertEqual(self.archive.read("chatgpt:voice")["passages"][0]["body"], "My book is Blue Meadow.")
        note = self.archive.read("chatgpt-memory:voice:b")
        self.assertEqual(note["passages"][0]["speaker"], "assistant_summary")
        self.assertIn("Historical", note["source"]["title"])
        self.assertFalse(self.archive.search("Internal")["results"])
        self.assertFalse(self.archive.search("private-audio")["results"])
        self.assertEqual(self.archive.search("Meadow")["results"][0]["passage_offset"], 0)


if __name__ == "__main__":
    unittest.main()
