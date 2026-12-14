"""Build the instruction-only Agensi ZIP from an explicit, public file list."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.3.0"
FILES = {
    "SKILL.md": "skills/project-aura/SKILL.md",
    "references/windows-setup.md": "docs/windows-setup.md",
    "references/worked-examples.md": "skills/project-aura/references/worked-examples.md",
    "references/contributor-quickstart.md": "docs/contributor-quickstart.md",
    "references/pets-as-models.md": "docs/pets-as-models.md",
    "references/private-workspace.md": "docs/private-workspace.md",
    "references/android-companion.md": "docs/android-companion.md",
    "scripts/check_setup.py": "tools/check_setup.py",
    "examples/isolated_preferences.py": "examples/agensi/isolated_preferences.py",
    "LICENSE": "LICENSE",
    "THIRD_PARTY_NOTICES.md": "THIRD_PARTY_NOTICES.md",
}


def build(output_dir, root=ROOT):
    root, output_dir = Path(root).resolve(), Path(output_dir).resolve()
    payload = {name: (root / source).read_bytes() for name, source in FILES.items()}
    manifest = dict(format_version=1, skill_version=VERSION, entrypoint="SKILL.md",
                    kind="instructions-and-setup-examples", application_included=False,
                    repository="https://github.com/Alexflu/Project-Aura", licence="MIT",
                    files={name: dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
                           for name, data in sorted(payload.items())})
    payload["manifest.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact = output_dir / f"ProjectAura-agensi-skill-{VERSION}.zip"
    temporary = artifact.with_suffix(".zip.tmp")
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(payload.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    temporary.replace(artifact)
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    artifact.with_suffix(".zip.sha256").write_text(f"{digest}  {artifact.name}\n", encoding="utf-8")
    return dict(artifact=str(artifact), sha256=digest, bytes=artifact.stat().st_size,
                files=list(sorted(payload)), published=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "artifacts/agensi")
    args = parser.parse_args()
    print(json.dumps(build(args.output_dir), indent=2))


if __name__ == "__main__":
    main()
