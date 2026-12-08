import asyncio
import json
from pathlib import Path
import sys
import tempfile
import unittest

from aura.core import Store
from aura.workspace import WorkspaceStore

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    HAS_MCP = True
except ImportError:
    HAS_MCP = False


@unittest.skipUnless(HAS_MCP, "Install requirements-mcp.txt")
class WorkspaceMcpTests(unittest.TestCase):
    def test_real_tools_creative_draft_pause_sharing_and_no_usage_fabrication(self):
        with tempfile.TemporaryDirectory() as temp:
            owner = Store(Path(temp) / "aura.db")
            owner.preferences([], "violet", False, True, False, False)
            workspace = WorkspaceStore(owner.path)
            async def run():
                params = StdioServerParameters(command=sys.executable, args=["-B", str(Path(__file__).resolve().parents[1] / "run_aura.py"), "--mcp", "--data", str(owner.path)])
                async with stdio_client(params) as (read, write):
                    async with ClientSession(read, write) as client:
                        await client.initialize()
                        self.assertTrue((await client.call_tool("aura_workspace", {})).is_error)
                        workspace.configure(True, True, True)
                        request = dict(project_id="paper-world", title="Paper world", kind="creative",
                                       purpose="Imagine a tiny place", next_step="Write a visitor", expected_revision=0)
                        saved = await client.call_tool("aura_workspace_save_project", request)
                        self.assertFalse(saved.is_error, saved.content)
                        self.assertTrue((await client.call_tool("aura_workspace_save_project", request)).is_error)
                        entry = dict(entry_id="one", project_id="paper-world", kind="draft", title="Visitor", body="A paper bird landed.")
                        for _ in range(2):
                            saved = await client.call_tool("aura_workspace_add_entry", entry)
                            self.assertFalse(saved.is_error, saved.content)
                        project = await client.call_tool("aura_workspace_project", {"project_id": "paper-world"})
                        self.assertEqual(len(json.loads(project.content[0].text)["entries"]), 1)
                        self.assertFalse(workspace.usage_report()["totals"])
                        preference = await client.call_tool("aura_remember_creative_interest", dict(
                            topic="Rainy little worlds", user_quote="I like rainy little worlds; remember that for your projects.", source="fixture user message"))
                        self.assertFalse(preference.is_error, preference.content)
                        notebook = await client.call_tool("aura_creative_notebook", {})
                        self.assertEqual(json.loads(notebook.content[0].text)["interests"][0]["origin"], "user")
                        owner.set_paused(True)
                        self.assertTrue((await client.call_tool("aura_workspace", {})).is_error)
                        self.assertTrue((await client.call_tool("aura_creative_notebook", {})).is_error)
                        owner.set_paused(False)
                        workspace.configure(True, False, True)
                        self.assertTrue((await client.call_tool("aura_workspace_add_entry", entry)).is_error)
                        self.assertTrue((await client.call_tool("aura_remember_creative_interest", dict(topic="No", user_quote="No", source="fixture"))).is_error)
                        workspace.configure(True, True, True)
                        owner.preferences([], "violet", False, False, False, False)
                        self.assertTrue((await client.call_tool("aura_workspace", {})).is_error)
            asyncio.run(run())
