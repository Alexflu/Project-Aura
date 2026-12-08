import json
import io
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch, Mock

from aura.core import Store, AuraError
from aura.workspace import WorkspaceStore, set_workspace_location, workspace_root, location_file
from aura.workspace_runner import creative_session, DraftResult, NoRedirect
from aura.workspace_usage import CodexUsageRecorder


class WorkspaceFixture(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.profile = self.base / "profile" / "aura.db"
        self.owner = Store(self.profile)
        set_workspace_location(self.profile, self.base / "data-drive" / "Workspace")
        self.workspace = WorkspaceStore(self.profile)

    def enable(self, sharing=True):
        self.workspace.configure(True, sharing, True)

    def project(self, revision=0):
        return self.workspace.save_project("lanterns", "Lantern miniatures", "creative", "Small imagined places",
                                           "Write a miniature", expected_revision=revision)


class WorkspaceTests(WorkspaceFixture):

    def test_external_location_persists_and_profiles_stay_separate(self):
        self.assertEqual(workspace_root(self.profile), self.base / "data-drive" / "Workspace")
        self.assertEqual(WorkspaceStore(self.profile).path, self.workspace.path)
        other = WorkspaceStore(self.base / "other.db")
        self.assertNotEqual(other.root, self.workspace.root)
        self.assertFalse(self.workspace.settings()["sharing"])
        with self.assertRaisesRegex(AuraError, "already has"):
            set_workspace_location(self.profile, self.base / "elsewhere")

    def test_corrupt_location_is_preserved_instead_of_falling_back(self):
        pointer = location_file(self.profile)
        pointer.write_text("broken", encoding="utf-8")
        with self.assertRaises(AuraError):
            WorkspaceStore(self.profile)
        self.assertEqual(pointer.read_text(), "broken")

    def test_projects_drafts_offline_restart_and_stale_write(self):
        self.enable()
        self.project()
        first = self.workspace.add_entry("draft1", "lanterns", "draft", "Rain", "A lantern collects the rain.")
        duplicate = self.workspace.add_entry("draft1", "lanterns", "draft", "Rain", "A lantern collects the rain.")
        self.assertEqual(first, duplicate)
        with self.assertRaises(AuraError):
            self.workspace.add_entry("draft1", "lanterns", "draft", "Rain", "Overwrite")
        with self.assertRaisesRegex(AuraError, "changed"):
            self.project()
        self.project(1)
        reopened = WorkspaceStore(self.profile).read_project("lanterns")
        self.assertEqual(reopened["project"]["revision"], 2)
        self.assertEqual(len(reopened["entries"]), 1)
        self.assertEqual(reopened["entries"][0]["body"], first["body"])

    def test_sharing_is_separate_from_local_access_and_reset_clears_all(self):
        self.enable(False)
        self.project()
        with self.assertRaisesRegex(AuraError, "sharing"):
            self.workspace.projects(remote=True)
        self.assertEqual(len(self.workspace.projects()), 1)
        self.workspace.record_usage("example", "thread", "turn", "creative", "completed", {"total": 8})
        self.owner.forget()
        self.assertFalse(self.workspace.settings()["enabled"])
        self.assertFalse(self.workspace.projects())
        self.assertFalse(self.workspace.usage_report()["totals"])
        self.assertTrue(location_file(self.profile).exists())

    def test_text_only_ids_prevent_path_or_script_execution(self):
        self.enable()
        self.project()
        with self.assertRaises(AuraError):
            self.workspace.add_entry("../outside", "lanterns", "draft", "Bad path", "text")
        script = "<script>fetch('https://example.invalid')</script>"
        self.workspace.add_entry("plain", "lanterns", "draft", "Plain text", script)
        self.assertEqual(self.workspace.read_project("lanterns")["entries"][0]["body"], script)
        self.assertEqual([p.name for p in self.workspace.root.iterdir()], ["workspace.sqlite3"])

    def test_ledger_has_unknowns_and_keeps_provider_units_separate(self):
        self.enable()
        self.workspace.record_usage("codex", "thread", "turn", "creative", "failed")
        self.workspace.record_usage("local", "local-thread", "local-turn", "creative", "completed", {"total": 30})
        report = self.workspace.usage_report()
        self.assertFalse(report["cap_enforced"])
        self.assertEqual(report["target_percent"], 25)
        self.assertEqual(report["totals"], {"local": {"input": 0, "cached": 0, "output": 0, "reasoning": 0, "total": 30}})
        self.assertIsNone(next(r for r in report["recent"] if r["provider"] == "codex")["tokens"])
        self.workspace.configure(True, False, False)
        self.workspace.record_usage("codex", "thread", "new", "creative", "completed", {"total": 99})
        self.assertEqual(len(self.workspace.usage_report()["recent"]), 2)

    def test_user_started_creative_session_saves_actual_draft_and_reference(self):
        self.enable()
        class LocalProvider:
            cloud = False
            def generate(self, workspace, prompt, cancel):
                return DraftResult({"title": "Cloud library", "purpose": "A miniature imaginary place",
                    "next_step": "Write a second visitor", "draft_title": "First visitor", "draft": "The librarian shelved a thunderstorm."}, "synthetic:fixture")
        with patch.dict("aura.workspace_runner.PROVIDERS", {"fixture": LocalProvider}):
            project_id = creative_session(self.profile, "fixture")
        saved = self.workspace.read_project(project_id)
        self.assertEqual(saved["project"]["kind"], "creative")
        self.assertEqual(len(saved["entries"]), 2)
        self.assertTrue(any("thunderstorm" in e["body"] for e in saved["entries"]))
        self.assertFalse(self.workspace.usage_report()["totals"], "Never invent missing adapter usage")

    def test_unattended_cloud_disabled_and_revocation_during_generation_prevents_save(self):
        self.enable()
        with self.assertRaisesRegex(AuraError, "Unattended"):
            creative_session(self.profile, unattended=True)
        class RevokingProvider:
            cloud = True
            def generate(self, workspace, prompt, cancel):
                workspace.configure(True, False, True)
                return DraftResult(dict(title="Idea", purpose="Reason", next_step="", draft_title="Draft", draft="Text"), "fixture")
        with patch.dict("aura.workspace_runner.PROVIDERS", {"fixture": RevokingProvider}):
            with self.assertRaisesRegex(AuraError, "access changed"):
                creative_session(self.profile, "fixture")
        self.assertFalse(self.workspace.projects())

    def test_local_adapter_never_follows_remote_redirect(self):
        with self.assertRaisesRegex(AuraError, "redirect"):
            NoRedirect().redirect_request(None, None, 302, "", {}, "https://remote.invalid")


class UsageTests(WorkspaceFixture):
    # Independent provider-event fixtures, including replay and failed turns.
    def setUp(self):
        super().setUp()
        self.enable()
        self.recorder = CodexUsageRecorder(self.profile)

    def event(self, method, **params):
        self.recorder({"method": method, "params": params})

    def tokens(self, total, turn="t", thread="chat"):
        self.event("thread/tokenUsage/updated", threadId=thread, turnId=turn,
                   tokenUsage={"total": {"inputTokens": total // 2, "outputTokens": total - total // 2,
                               "cachedInputTokens": 0, "reasoningOutputTokens": 0, "totalTokens": total}})

    def start(self, turn="t", thread="chat"):
        self.event("turn/started", threadId=thread, turn={"id": turn})

    def test_multi_request_turn_duplicates_resume_and_failures(self):
        self.recorder.new_thread("chat")
        self.start()
        self.tokens(40)
        self.tokens(100)
        self.tokens(100)
        self.event("turn/completed", threadId="chat", turn={"id": "t", "status": "completed"})
        self.tokens(100)  # reconnect replay must not double-count
        self.recorder = CodexUsageRecorder(self.profile)
        self.tokens(100)
        self.start("second")
        self.tokens(130, "second")
        self.event("turn/completed", threadId="chat", turn={"id": "second", "status": "failed"})
        report = self.workspace.usage_report()
        self.assertEqual(report["totals"]["codex"]["total"], 130)
        self.assertEqual({r["status"] for r in report["recent"]}, {"completed", "failed"})

    def test_missing_baseline_is_explicitly_partial_and_disconnect_retains_usage(self):
        self.start()
        self.tokens(10000)
        self.tokens(10020)
        self.event("aura/disconnected")
        row = self.workspace.usage_report()["recent"][0]
        self.assertEqual(row["coverage"], "partial")
        self.assertEqual(row["status"], "disconnected")
        self.assertEqual(row["tokens"]["total"], 20)

    def test_disabled_tracking_does_not_capture_or_count_hidden_interval(self):
        self.recorder.new_thread("chat")
        self.start()
        self.tokens(20)
        self.workspace.configure(True, True, False)
        self.tokens(200)
        self.workspace.configure(True, True, True)
        self.start("new")
        self.tokens(240, "new")
        self.tokens(260, "new")
        self.assertEqual(self.workspace.usage_report()["totals"]["codex"]["total"], 40)

    def test_provider_quota_keeps_window_and_reset_without_claiming_attribution(self):
        self.event("account/rateLimits/updated", rateLimits={"limitId": "codex", "secondary":
                   {"usedPercent": 38, "windowDurationMins": 10080, "resetsAt": 1900000000}})
        report = self.workspace.usage_report()
        window = report["quotas"][0]["snapshot"]["secondary"]
        self.assertEqual(window["used_percent"], 38)
        self.assertEqual(window["minutes"], 10080)
        self.assertEqual(window["resets_at"], 1900000000)
        self.assertFalse(report["totals"])
        self.assertFalse(report["cap_enforced"])


class LocalAdapterTests(WorkspaceFixture):
    def setUp(self):
        super().setUp()
        self.workspace.configure(True, False, True, local_model="fixture:latest")

    @staticmethod
    def response(value):
        return io.BytesIO(json.dumps(value).encode())

    def test_local_model_contract_and_provider_receipts(self):
        draft = dict(title="Paper moon", purpose="A tiny poem", next_step="", draft_title="Moon", draft="Paper moon, folded light.")
        opener = Mock()
        opener.open.side_effect = [self.response({"model_info": {"general.architecture": "fixture"}, "capabilities": ["completion", "thinking"]}),
            self.response({"done": True, "done_reason": "stop", "prompt_eval_count": 90, "eval_count": 25,
                           "message": {"content": json.dumps(draft)}})]
        with patch("urllib.request.build_opener", return_value=opener):
            project_id = creative_session(self.profile, "ollama")
        self.assertEqual([c.args[0].full_url for c in opener.open.call_args_list],
                         ["http://127.0.0.1:11434/api/show", "http://127.0.0.1:11434/api/chat"])
        self.assertEqual(self.workspace.read_project(project_id)["project"]["title"], "Paper moon")
        self.assertFalse(json.loads(opener.open.call_args_list[1].args[0].data)["think"])
        self.assertEqual(self.workspace.usage_report()["totals"]["ollama"]["total"], 115)

    def test_renamed_remote_model_is_rejected_before_sending_workspace_content(self):
        opener = Mock()
        opener.open.return_value = self.response({"remote_model": "remote", "remote_host": "https://example.invalid"})
        with patch("urllib.request.build_opener", return_value=opener):
            with self.assertRaisesRegex(AuraError, "remote"):
                creative_session(self.profile, "ollama", "Private creative invitation")
        self.assertEqual(opener.open.call_count, 1)
        self.assertNotIn("Private", opener.open.call_args.args[0].data.decode())
        self.assertFalse(self.workspace.projects())

    def test_cancel_before_provider_and_incomplete_draft_do_not_create_projects(self):
        cancel = threading.Event()
        cancel.set()
        with patch("urllib.request.build_opener") as factory:
            with self.assertRaisesRegex(AuraError, "stopped"):
                creative_session(self.profile, "ollama", cancel=cancel)
            factory.assert_not_called()
        opener = Mock()
        opener.open.side_effect = [self.response({"model_info": {"general.architecture": "fixture"}}),
            self.response({"done": True, "done_reason": "length", "prompt_eval_count": 15, "eval_count": 900,
                           "message": {"content": "{unfinished"}})]
        with patch("urllib.request.build_opener", return_value=opener):
            with self.assertRaisesRegex(AuraError, "complete draft"):
                creative_session(self.profile, "ollama")
        self.assertFalse(self.workspace.projects())
        self.assertEqual(self.workspace.usage_report()["totals"]["ollama"]["total"], 915)
