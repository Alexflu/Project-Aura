"""User-reviewed reports: no telemetry, logs, accounts or profile reads."""
import platform
import sys
from urllib.parse import urlencode

from . import __version__

ISSUES = "https://github.com/Alexflu/Project-Aura/issues/new"
MAX_URL = 1800


def environment_details():
    # Deliberately exclude hostname, user name, paths, account IDs and device names.
    return {"Aura version": __version__, "System": f"{platform.system()} {platform.release()}",
            "Architecture": platform.machine(),
            "Build": "Windows portable" if getattr(sys, "frozen", False) else "Source"}


def make_report(kind, title, description, include_system=True):
    if kind not in ("Bug report", "Suggestion"):
        raise ValueError("Choose Bug report or Suggestion.")
    title = " ".join(title.split())
    description = description.strip()
    if not title or not description:
        raise ValueError("Add a title and describe what you noticed or would like.")
    if len(title) > 120 or len(description) > 12000:
        raise ValueError("Use up to 120 characters for the title and 12,000 for the description.")
    details = environment_details() if include_system else {"Aura version": __version__}
    body = f"## {kind}\n\n{description}\n\n## Version and environment\n\n"
    body += "\n".join(f"- {key}: {value}" for key, value in details.items()) + "\n"
    return {"title": title, "body": body, "kind": kind}


def report_text(report):
    return report["title"] + "\n\n" + report["body"]


def issue_draft_url(report):
    params = {"title": report["title"], "body": report["body"],
              "labels": "bug" if report["kind"] == "Bug report" else "enhancement"}
    url = ISSUES + "?" + urlencode(params)
    if len(url) <= MAX_URL:
        return url, False
    # Windows browser handlers have URL length limits. Never silently drop text.
    params["body"] = "Paste the report copied from Project Aura here before submitting."
    return ISSUES + "?" + urlencode(params), True
