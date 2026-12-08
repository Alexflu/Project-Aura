import hashlib
import json
from pathlib import Path
import posixpath
import re
import tempfile
import unittest
import zipfile

from tools.build_agensi_skill import FILES, ROOT, build
from tools.check_setup import check_setup


class SetupPackagingTests(unittest.TestCase):
    def test_portable_checks_do_not_require_a_python_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("ProjectAura.exe", "bridge/AuraMCP.exe"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            for name in ("_internal", "bridge/_internal", "docs", "examples", "licenses"):
                (root / name).mkdir(parents=True, exist_ok=True)
            report = check_setup(root, "portable", root)
            self.assertNotEqual(report["status"], "missing")
            self.assertFalse(any(c["name"] == "mcp" for c in report["checks"]))
            (root / "bridge/AuraMCP.exe").unlink()
            self.assertEqual(check_setup(root, "portable", root)["status"], "missing")

    def test_inspection_of_missing_checkout_does_not_create_files(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "not-created"
            report = check_setup(root, "source")
            self.assertEqual(report["status"], "missing")
            self.assertFalse(root.exists())

    def test_instruction_zip_is_reproducible_and_contains_only_public_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            first = build(Path(directory) / "first")
            second = build(Path(directory) / "second")
            self.assertEqual(first["sha256"], second["sha256"])
            self.assertFalse(first["published"])
            with zipfile.ZipFile(first["artifact"]) as archive:
                self.assertEqual(set(archive.namelist()), set(FILES) | {"manifest.json"})
                manifest = json.loads(archive.read("manifest.json"))
                self.assertFalse(manifest["application_included"])
                for name, source in FILES.items():
                    content = archive.read(name)
                    self.assertEqual(content, (ROOT / source).read_bytes())
                    self.assertEqual(hashlib.sha256(content).hexdigest(), manifest["files"][name]["sha256"])
                    if name.endswith(".md"):
                        for target in re.findall(r"\]\(([^)]+)\)", content.decode("utf-8")):
                            if "://" not in target and not target.startswith("#"):
                                resolved = posixpath.normpath(posixpath.join(posixpath.dirname(name), target.split("#")[0]))
                                self.assertIn(resolved, archive.namelist(), (name, target))


if __name__ == "__main__":
    unittest.main()
