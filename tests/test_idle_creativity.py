import json
import random
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from aura.core import Store, AuraError
from aura.workspace import WorkspaceStore
from aura.workspace_creativity import CreativityStore
from aura.workspace_idle import IdleCreativity
from aura.workspace_runner import creative_session, DraftResult
from aura.creative_character import roll_attributes, ABILITIES


def draft(project_id="", **changes):
    return dict(title="Lantern orchard", purpose="A tiny fable", next_step="Refine the ending",
                draft_title="The last lantern", draft="A lantern waited for a moth made of rain.",
                project_id=project_id, reflection="A quieter ending suits this experiment.",
                interest="Impossible gardens", interest_reason="Plants can hold unexpected stories.",
                room_palette="forest", room_object="books", room_note="A quiet green writing corner.",
                practice_area="Creative writing", practice_ability="Charisma", **changes)


class CreativeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.profile = Path(temp.name) / "aura.db"
        self.owner = Store(self.profile)
        self.workspace = WorkspaceStore(self.profile)
        self.workspace.configure(True, False, True, local_model="fixture")
        self.creative = CreativityStore(self.workspace)
        self.creative.configure(True)

    def save(self, content=None):
        run = self.creative.claim(False)
        context, candidates = self.creative.context(run["intent"])
        return self.creative.save_draft(run, content or draft(), candidates, "ollama", "fixture:receipt", threading.Event())

    def test_rolls_use_four_dice_drop_lowest_and_persist_without_profile_leakage(self):
        rolls = roll_attributes(random.Random(18))
        self.assertEqual([r["ability"] for r in rolls], list(ABILITIES))
        for r in rolls:
            self.assertEqual(len(r["dice"]), 4)
            self.assertTrue(all(1 <= d <= 6 for d in r["dice"]))
            self.assertEqual(r["score"], sum(sorted(r["dice"])[1:]))
        original = self.creative.attributes()
        self.assertEqual(CreativityStore(WorkspaceStore(self.profile)).attributes(), original)
        self.assertEqual(len(self.creative.skills()), 18)
        self.assertTrue(all(s["points"] == s["sessions"] == 0 for s in self.creative.skills()))

    def test_competing_process_style_claims_admit_only_one_session(self):
        barrier = threading.Barrier(2)
        results = []
        def compete():
            store = CreativityStore(WorkspaceStore(self.profile))
            barrier.wait(timeout=2)
            try:
                results.append(store.claim(False))
            except AuraError as exc:
                results.append(str(exc))
        workers = [threading.Thread(target=compete) for _ in range(2)]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join(3)
        self.assertEqual(sum(isinstance(r, dict) for r in results), 1)
        self.assertEqual(sum(isinstance(r, str) and "already running" in r for r in results), 1)

    def test_free_exploration_omits_tastes_appearance_and_continuations(self):
        self.creative.add_interest("Gothic art", "user", "I like gothic art", "fixture chat")
        self.creative.add_interest("Impossible gardens", "aura", "A playful experiment", "fixture work")
        self.save()
        context, candidates = self.creative.context("free")
        self.assertFalse(candidates)
        for key in ("interests", "visual_inspiration", "projects_to_continue_or_leave_alone"):
            self.assertNotIn(key, context)
        personal, _ = self.creative.context("personal")
        self.assertTrue(all(i["origin"] in ("aura", "seed") for i in personal["interests"]))
        shared, _ = self.creative.context("shared")
        self.assertTrue(all(i["origin"] == "user" for i in shared["interests"]))

    def test_persisted_admission_limits_overlap_cooldown_daily_attempts_and_directions(self):
        first = self.creative.claim(True, 100000)
        self.assertEqual(first["intent"], "free")
        with self.assertRaisesRegex(AuraError, "already running"):
            CreativityStore(self.workspace).claim(False, 100001)
        self.creative.finish(first["id"], "failed", "fixture failure")
        with self.assertRaisesRegex(AuraError, "Resting"):
            self.creative.claim(True, 100002)
        directions = [first["intent"]]
        for i in range(1, 6):
            run = CreativityStore(self.workspace).claim(True, 100000 + i * 1801)
            directions.append(run["intent"])
            self.creative.finish(run["id"], "cancelled")
        self.assertEqual(directions, ["free", "personal", "shared"] * 2)
        with self.assertRaisesRegex(AuraError, "24 hours"):
            self.creative.claim(True, 100000 + 6 * 1801)

    def test_atomic_continuations_keep_originals_and_award_once(self):
        project = self.save()
        original = self.workspace.read_project(project)["entries"]
        run = self.creative.claim(False)
        _, candidates = self.creative.context("invited")
        content = draft(project)
        content["draft"] = "The lantern shared its last light with the rain-moth."
        self.creative.save_draft(run, content, candidates, "ollama", "fixture:revision", threading.Event())
        saved = self.workspace.read_project(project)
        self.assertEqual(saved["project"]["revision"], 2)
        self.assertEqual(len(saved["entries"]), 4)
        self.assertTrue(all(e in saved["entries"] for e in original))
        with self.assertRaisesRegex(AuraError, "expired"):
            self.creative.save_draft(run, content, candidates, "ollama", "fixture:replay", threading.Event())
        self.assertEqual(self.creative.inventory()["xp"], 20)
        self.assertEqual(self.creative.inventory()["coins"], 10)
        learned = next(s for s in self.creative.skills() if s["name"] == "Creative writing")
        self.assertEqual((learned["sessions"], learned["revisions"]), (2, 1))

    def test_points_are_user_spent_and_purchases_are_bounded(self):
        for _ in range(3):
            self.save()
        skill = next(s for s in self.creative.skills() if s["name"] == "Creative writing")
        self.assertEqual(skill["points"], 0)
        self.assertEqual(self.creative.inventory()["skill_points"], 1)
        self.creative.allocate(skill["id"])
        with self.assertRaisesRegex(AuraError, "no unspent"):
            self.creative.allocate(skill["id"])
        self.creative.allocate(skill["id"], -1)
        self.assertEqual(self.creative.inventory()["skill_points"], 1)
        content = draft()
        content["room_object"] = "music"
        self.save(content)
        self.assertEqual(self.creative.inventory()["coins"], 0)
        self.assertIn("music", self.creative.inventory()["owned"])
        self.save(content)
        self.assertEqual(self.creative.inventory()["coins"], 5, "Owned items must not be bought twice")

    def test_pause_revocation_reset_and_revision_conflicts_leave_no_partial_rewards(self):
        for action in ("pause", "disable", "reset"):
            self.owner.set_paused(False)
            self.workspace.configure(True, False, True, local_model="fixture")
            self.creative.configure(True)
            run = self.creative.claim(True)
            if action == "pause":
                self.owner.set_paused(True)
            elif action == "disable":
                self.creative.configure(False)
            else:
                self.workspace.reset()
            with self.assertRaises(AuraError):
                self.creative.save_draft(run, draft(), {}, "ollama", "fixture", threading.Event())
            self.assertFalse(self.workspace.projects())
            self.assertEqual(self.creative.inventory()["xp"], 0)
            self.creative.finish(run["id"], "cancelled")
            self.workspace.reset()
            self.creative = CreativityStore(self.workspace)
        self.owner.set_paused(False)
        self.workspace.configure(True, False, True, local_model="fixture")
        project = self.save()
        run = self.creative.claim(False)
        _, candidates = self.creative.context("invited")
        p = self.workspace.read_project(project)["project"]
        self.workspace.save_project(project, "User edit", "creative", p["purpose"], "", expected_revision=1)
        with self.assertRaisesRegex(AuraError, "changed during"):
            self.creative.save_draft(run, draft(project), candidates, "ollama", "fixture", threading.Event())
        self.assertEqual(self.creative.inventory()["xp"], 10)
        self.assertEqual(len(self.workspace.read_project(project)["entries"]), 2)

    def test_unattended_never_uses_cloud_or_registry_substitution(self):
        with patch("aura.workspace_runner.CodexDraftProvider") as cloud:
            with self.assertRaisesRegex(AuraError, "Unattended cloud"):
                creative_session(self.profile, "codex", unattended=True)
            cloud.assert_not_called()
        with patch("aura.workspace_runner.OllamaDraftProvider.generate", return_value=DraftResult(draft(), "fixture")) as local, \
             patch.dict("aura.workspace_runner.PROVIDERS", {"ollama": lambda: self.fail("Unattended registry override was called")}):
            project = creative_session(self.profile, "ollama", unattended=True)
            self.assertTrue(project)
            self.assertEqual(json.loads(local.call_args.args[1])["direction"], "free")

    def test_failed_generation_records_attempt_without_project_or_reward(self):
        with patch("aura.workspace_runner.OllamaDraftProvider.generate", side_effect=RuntimeError("fixture failure")):
            with self.assertRaises(RuntimeError):
                creative_session(self.profile, "ollama", unattended=True)
        self.assertFalse(self.workspace.projects())
        self.assertEqual(self.creative.inventory()["xp"], 0)
        self.assertEqual(self.creative.recent()[0]["status"], "failed")

    def test_idle_worker_waits_for_quiet_and_yields_on_activity(self):
        clock = [0]
        idle = IdleCreativity(self.profile, clock=lambda: clock[0])
        gate, started = threading.Event(), threading.Event()
        def generate(*args, **kwargs):
            started.set()
            gate.wait(3)
        with patch("aura.workspace_runner.creative_session", side_effect=generate) as call:
            clock[0] = 200
            idle.tick(idle=600, battery=False)
            self.assertFalse(idle.working)
            clock[0] = 301
            idle.tick(idle=600, battery=False)
            self.assertTrue(started.wait(1))
            self.assertEqual(call.call_args.args[1], "ollama")
            self.assertTrue(call.call_args.kwargs["unattended"])
            clock[0] = 304
            idle.tick(idle=0, battery=False)
            self.assertTrue(idle.cancel.is_set())
            gate.set(); idle.worker.join(2)
        idle.close()

    def test_busy_battery_pause_or_unknown_idle_do_not_start(self):
        for mode in ("busy", "battery", "pause", "unknown"):
            clock = [0]
            idle = IdleCreativity(self.profile, clock=lambda: clock[0])
            self.owner.set_paused(mode == "pause")
            clock[0] = 600
            with patch("aura.workspace_idle.idle_seconds", return_value=None), patch("aura.workspace_runner.creative_session") as call:
                idle.tick(busy=mode == "busy", battery=mode == "battery", idle=None if mode == "unknown" else 600)
                call.assert_not_called()
                self.assertFalse(idle.working)
            idle.close()

    def test_export_and_reset_include_character_room_inventory_and_interests(self):
        self.save()
        exported = self.workspace.export()["creativity"]
        self.assertEqual(len(exported["creative_attributes"]), 6)
        self.assertTrue(exported["creative_practice"])
        self.workspace.reset()
        self.assertFalse(self.creative.settings()["enabled"])
        self.assertFalse(self.creative.interests())
        self.assertFalse(self.creative.recent())
        self.assertEqual(self.creative.inventory()["coins"], 0)
