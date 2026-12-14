from urllib.parse import parse_qs, urlsplit
import unittest
from unittest.mock import patch

from aura.feedback import environment_details, issue_draft_url, make_report, report_text, MAX_URL


class FeedbackTests(unittest.TestCase):
    def test_auto_details_are_small_allowlist_without_personal_sources(self):
        with patch("platform.node", side_effect=AssertionError("must not read hostname")):
            self.assertEqual(set(environment_details()),
                             {"Aura version", "System", "Architecture", "Build"})

    def test_unicode_newlines_and_query_characters_survive_browser_draft(self):
        description = "First line\n日本語 🌙\nA&B? # detail"
        report = make_report("Bug report", "Window jitter & text", description)
        url, copied = issue_draft_url(report)
        query = parse_qs(urlsplit(url).query)
        self.assertFalse(copied)
        self.assertEqual(query["body"][0], report["body"])
        self.assertEqual(query["title"][0], report["title"])
        self.assertIn(description, report_text(report))

    def test_long_report_is_exported_whole_and_browser_gets_paste_instruction(self):
        report = make_report("Suggestion", "Long idea", "Detailed idea 🌙\n" * 500)
        url, copied = issue_draft_url(report)
        self.assertTrue(copied)
        self.assertLessEqual(len(url), MAX_URL)
        self.assertIn("Paste", parse_qs(urlsplit(url).query)["body"][0])
        self.assertEqual(report_text(report).count("Detailed idea"), 500)

    def test_system_details_can_be_omitted_without_losing_app_version(self):
        report = make_report("Bug report", "Problem", "Description", include_system=False)
        self.assertIn("Aura version:", report["body"])
        self.assertNotIn("System:", report["body"])

    def test_blank_or_oversized_reports_require_correction_instead_of_truncation(self):
        for kind, title, body in (("Unknown", "T", "B"), ("Bug report", " ", "B"),
                                  ("Suggestion", "T", ""), ("Bug report", "x" * 121, "B"),
                                  ("Bug report", "T", "x" * 12001)):
            with self.assertRaises(ValueError):
                make_report(kind, title, body)


if __name__ == "__main__":
    unittest.main()
