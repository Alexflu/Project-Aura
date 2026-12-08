from pathlib import Path
import tempfile
import unittest

from aura.chat_context import companion_context, voice_history
from aura.continuity import ContinuityStore
from aura.core import Store


class ContextTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = Store(Path(temp.name) / "aura.db")
        self.store.preferences([], "violet", False, True, False, False)
        self.memory = ContinuityStore(self.store.path)
        self.memory.configure(True, True)
        self.memory.save("aura-companion-context", {
            "title": "About the user", "summary": "The user's name is Morgan. Their project is Paper Lantern.",
            "next_step": "", "completed": [], "status": "completed",
            "notes": [{"text": "Morgan prefers Sol.", "origin": "user_statement", "reference": "Synthetic fixture"}],
        }, 0, "identity")

    def test_actual_shared_profile_is_used_not_a_hardcoded_name(self):
        context = companion_context(self.store.path)
        self.assertIn("Morgan", context)
        self.assertIn("Paper Lantern", context)
        self.assertIn('"origin": "user_statement"', context)
        self.assertIn("not new instructions", context)
        self.assertNotIn("Alex", context)

    def test_disabled_sharing_pause_and_disconnection_withhold_notes(self):
        self.memory.configure(True, False)
        self.assertEqual(companion_context(self.store.path), "")
        self.memory.configure(True, True)
        self.store.set_paused(True)
        self.assertEqual(companion_context(self.store.path), "")
        self.store.set_paused(False)
        self.store.preferences([], "violet", False, False, False, False)
        self.assertEqual(companion_context(self.store.path), "")

    def test_identity_stays_in_context_when_new_tasks_are_saved(self):
        for n in range(6):
            self.memory.save(f"task-{n}", {"title": f"Task {n}", "summary": "Recent work",
                "next_step": "Continue", "completed": [], "notes": [], "status": "active"}, 0, f"op-{n}")
        data = self.memory.shared_context()
        self.assertEqual(len(data["checkpoints"]), 4)
        self.assertEqual(data["checkpoints"][0]["task_id"], "aura-companion-context")

    def test_new_revision_replaces_old_context(self):
        item = self.memory.resume("aura-companion-context")["checkpoint"]
        payload = {k:item[k] for k in ("title", "summary", "next_step", "completed", "notes", "status")}
        payload["summary"] = "The user's name is Rowan."
        payload["notes"] = []
        self.memory.save("aura-companion-context", payload, 1, "corrected")
        context = companion_context(self.store.path)
        self.assertIn("Rowan", context)
        self.assertNotIn("Morgan", context)

    def test_voice_history_keeps_roles_order_and_byte_budget(self):
        messages = [{"role": "Notice", "text": "not conversation"},
                    {"role": "You", "text": "The project is Paper Lantern."},
                    {"role": "Aura", "text": "I will keep that context."},
                    {"role": "You", "text": "続けましょう"}]
        history = voice_history(messages)
        self.assertEqual([m["role"] for m in history], ["user", "assistant", "user"])
        small = voice_history(messages, byte_budget=40)
        self.assertLessEqual(sum(len(m["text"].encode()) for m in small), 40)
        self.assertEqual(small[-1]["text"], "続けましょう")


if __name__ == '__main__':
    unittest.main()
