"""Read-only project gallery queries, including older drafts beyond the journal preview."""
import difflib

from .core import AuraError


def history(workspace, project_id):
    workspace.read_project(project_id)
    with workspace.connection() as db:
        return [dict(r) for r in db.execute(
            "SELECT id,title,created,author FROM entries WHERE project_id=? AND kind='draft' ORDER BY created DESC,rowid DESC",
            (project_id,))]


def read_draft(workspace, project_id, entry_id, compare=False):
    drafts = history(workspace, project_id)
    index = next((i for i, r in enumerate(drafts) if r["id"] == entry_id), None)
    if index is None:
        raise AuraError("That draft is no longer in this project.")
    with workspace.connection() as db:
        current = db.execute("SELECT body FROM entries WHERE id=?", (entry_id,)).fetchone()[0]
        if not compare:
            return current
        if index + 1 == len(drafts):
            return "This is the first saved draft. There is no earlier draft to compare.\n\n" + current
        earlier = db.execute("SELECT body FROM entries WHERE id=?", (drafts[index + 1]["id"],)).fetchone()[0]
    delta = "\n".join(difflib.unified_diff(earlier.splitlines(), current.splitlines(),
                                        fromfile="Earlier draft", tofile="Selected draft", lineterm=""))
    return delta or "The draft text is unchanged."
