import asyncio
import json
from pathlib import Path
import sys
import tempfile
import unittest

from aura.archive import ArchiveStore
from aura.core import Store

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    HAS_MCP = True
except ImportError:
    HAS_MCP = False


@unittest.skipUnless(HAS_MCP, "Install requirements-mcp.txt")
class ArchiveMcpTests(unittest.TestCase):
    def test_real_search_read_save_and_revocation(self):
        with tempfile.TemporaryDirectory() as temp:
            store = Store(Path(temp) / "aura.db")
            store.preferences([], "violet", False, True, False, False)
            archive = ArchiveStore(store.path)
            async def run():
                params = StdioServerParameters(command=sys.executable, args=["-B", str(Path(__file__).resolve().parents[1] / "run_aura.py"), "--mcp", "--data", str(store.path)])
                async with stdio_client(params) as (read, write):
                    async with ClientSession(read, write) as client:
                        await client.initialize()
                        self.assertTrue((await client.call_tool("aura_search_memories", {"query": "Juniper"})).is_error)
                        archive.configure(True, True)
                        saved = await client.call_tool("aura_save_memory", {"note_id": "pet", "title": "Pet", "text": "The user says their pet is Juniper.", "reference": "Synthetic fixture request"})
                        self.assertFalse(saved.is_error, saved.content)
                        found = await client.call_tool("aura_search_memories", {"query": "Juniper"})
                        self.assertFalse(found.is_error, found.content)
                        item = json.loads(found.content[0].text)["results"][0]
                        self.assertEqual(item["speaker"], "assistant_summary")
                        read = await client.call_tool("aura_read_memory", {"source_id": item["source_id"]})
                        self.assertFalse(read.is_error, read.content)
                        store.set_paused(True)
                        self.assertTrue((await client.call_tool("aura_search_memories", {"query": "Juniper"})).is_error)
                        store.set_paused(False)
                        archive.configure(True, False)
                        self.assertTrue((await client.call_tool("aura_read_memory", {"source_id": item["source_id"]})).is_error)
                        self.assertTrue((await client.call_tool("aura_save_memory", {"note_id": "pet", "title": "Pet", "text": "Changed", "reference": "fixture"})).is_error)
                        archive.configure(True, True)
                        store.preferences([], "violet", False, False, False, False)
                        self.assertTrue((await client.call_tool("aura_search_memories", {"query": "Juniper"})).is_error)
            asyncio.run(run())
