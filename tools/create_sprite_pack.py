"""Wrap a user's compatible Pets export in an independently validated Aura pack."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aura.sprite_model import load_sprite_pack


def create_pack(image, output, *, model_id, name, author, license_name, license_file=None):
    image, output = Path(image), Path(output)
    if output.exists():
        raise ValueError("Choose a new output folder; existing models are preserved.")
    if image.stat().st_size > 4_000_000:
        raise ValueError("Use a PNG or WebP export smaller than 4 MB.")
    with Image.open(image) as source:
        if source.format not in ("PNG", "WEBP") or source.size != (1536, 2288) or getattr(source, 'n_frames', 1) != 1:
            raise ValueError("Expected one 1536x2288 Pets v2 sheet; no automatic resizing or layout guessing.")
        atlas = source.convert("RGBA")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix="sprite-pack-") as directory:
        stage = Path(directory)
        atlas.save(stage / "spritesheet.png")
        digest = hashlib.sha256((stage / "spritesheet.png").read_bytes()).hexdigest()
        data = dict(schema="aura-sprite-1", id=model_id, name=name, author=author,
                    license=license_name, sockets={}, spritesheet="spritesheet.png",
                    sha256=digest, size=[1536,2288], cell=[192,208], columns=8, rows=11)
        (stage / "model.json").write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")
        provenance = dict(source="User-supplied animated character export", source_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
                          processing="Decoded to RGBA PNG; frame positions and image dimensions preserved.",
                          license=license_name, author=author)
        (stage / "provenance.json").write_text(json.dumps(provenance, indent=2)+"\n", encoding="utf-8")
        if license_file:
            notice = Path(license_file)
            if notice.stat().st_size > 65536:
                raise ValueError("License notice exceeds 64 KB.")
            (stage / "LICENSE.txt").write_text(notice.read_text(encoding="utf-8"), encoding="utf-8")
        load_sprite_pack(stage / "model.json")
        stage.rename(output)
    return output / "model.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--id", required=True, dest="model_id")
    parser.add_argument("--name", required=True)
    parser.add_argument("--author", required=True)
    parser.add_argument("--license", required=True, dest="license_name")
    parser.add_argument("--license-file", type=Path)
    args = parser.parse_args()
    try:
        print(create_pack(**vars(args)))
    except (ValueError, OSError) as exc:
        parser.exit(1, str(exc)+"\n")


if __name__ == "__main__":
    main()
