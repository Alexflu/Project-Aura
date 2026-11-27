"""Checkpoint continuity across two real MCP server process lifetimes."""
import asyncio
from contextlib import asynccontextmanager
import json
from pathlib import Path
import sys
import tempfile
import unittest

from aura.core import Store
from aura.continuity import ContinuityStore

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    HAS_MCP = True
except ImportError:
    HAS_MCP = False


@unittest.skipUnless(HAS_MCP, "Install requirements-mcp.txt")
class ContinuityMcpTests(unittest.TestCase):
    def test_restart_resume_and_revocation(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp) / "profile.db")
            store.preferences([], "violet", False, True, False, False)
            memory = ContinuityStore(store.path)
            payload = {"task_id": "restart-fixture", "title": "Resume the prototype",
                       "summary": "The first draft was reviewed.", "next_step": "Compare the next result.",
                       "completed": ["Reviewed draft"], "status": "active",
                       "notes": [{"origin": "user_statement", "reference": "fixture-turn-1", "text": "Keep the prototype local."}],
                       "expected_revision": 0, "operation_id": "restart-save-1"}

            @asynccontextmanager
            async def connect():
                params = StdioServerParameters(command=sys.executable, args=["-B", str(Path(__file__).resolve().parents[1] / "run_aura.py"), "--mcp", "--data", str(store.path)])
                async with stdio_client(params) as (read, write):
                    async with ClientSession(read, write) as client:
                        await client.initialize()
                        yield client

            def unpack(result):
                self.assertFalse(result.is_error, result.content)
                return json.loads(result.content[0].text)

            async def exercise():
                async with connect() as first:
                    denied = await first.call_tool("aura_save_checkpoint", payload)
                    self.assertTrue(denied.is_error)
                    memory.configure(True, True)
                    receipt = unpack(await first.call_tool("aura_save_checkpoint", payload))
                    self.assertEqual(receipt["revision"], 1)
                    identity = unpack(await first.call_tool("aura_resume_context", {}))["identity"]
                # The first subprocess has exited before a new server starts.
                async with connect() as second:
                    restored = unpack(await second.call_tool("aura_resume_context", {}))
                    self.assertEqual(restored["identity"], identity)
                    self.assertEqual(restored["checkpoint"]["summary"], payload["summary"])
                    self.assertEqual(restored["checkpoint"]["next_step"], payload["next_step"])
                    self.assertEqual(restored["checkpoint"]["notes"], payload["notes"])
                    self.assertEqual(restored["checkpoint"]["summary_origin"], "assistant_summary")
                    retry = unpack(await second.call_tool("aura_save_checkpoint", payload))
                    self.assertTrue(retry["replayed"])
                    names = {t.name for t in (await second.list_tools()).tools}
                    self.assertNotIn("aura_enable_memory", names)
                    store.set_paused(True)
                    self.assertTrue((await second.call_tool("aura_resume_context", {})).is_error)
                    self.assertTrue((await second.call_tool("aura_save_checkpoint", payload)).is_error)
                    store.set_paused(False)
                    memory.configure(True, False)
                    self.assertTrue((await second.call_tool("aura_resume_context", {})).is_error)
                    self.assertTrue((await second.call_tool("aura_save_checkpoint", payload)).is_error)
                    memory.configure(True, True)
                    completed = dict(payload, expected_revision=1, operation_id="finish", status="completed", next_step="")
                    unpack(await second.call_tool("aura_save_checkpoint", completed))
                    self.assertIsNone(unpack(await second.call_tool("aura_resume_context", {}))["checkpoint"])
                    explicit = unpack(await second.call_tool("aura_resume_context", {"task_id": payload["task_id"]}))
                    self.assertEqual(explicit["checkpoint"]["status"], "completed")
                    store.preferences([], "violet", False, False, False, False)
                    self.assertTrue((await second.call_tool("aura_resume_context", {})).is_error)
            asyncio.run(exercise())
