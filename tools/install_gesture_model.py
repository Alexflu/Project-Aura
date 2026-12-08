"""Install pinned MediaPipe gesture assets locally, with hashes and notices.

This explicit setup command downloads code/model assets, never camera data.
Runtime inference requires no internet connection. Existing differing files are
preserved; there is no extraction of arbitrary archive paths or executable script.
"""
import hashlib
import io
import json
from pathlib import Path
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "aura/assets/perception/vendor"
PACKAGE_URL = "https://registry.npmjs.org/@mediapipe/tasks-vision/-/tasks-vision-1.2.3.tgz"
PACKAGE_SHA256 = "469602650dab70256df387983ea44e85fa66020335bae85a54fa8fda062ca0a0"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/gesture_recognizer/float16/1/gesture_recognizer.task"
MODEL_SHA256 = "97952348cf6a6a4915c2ea1496b4b37ebabc50cbbf80571435643c455f2b0482"
LICENSE_URL = "https://raw.githubusercontent.com/google-ai-edge/mediapipe/master/LICENSE"
LICENSE_SHA256 = "8707eef0533987efc5b155d64761eeb6e20793f50b9bd1a68dad1cf4719d0ed8"


def download(url, digest):
    with urllib.request.urlopen(url, timeout=45) as response:
        content = response.read(40 * 1024 * 1024 + 1)
    if len(content) > 40 * 1024 * 1024 or hashlib.sha256(content).hexdigest() != digest:
        raise ValueError("Downloaded asset did not match the pinned SHA-256")
    return content


def main():
    package = download(PACKAGE_URL, PACKAGE_SHA256)
    model = download(MODEL_URL, MODEL_SHA256)
    names = ["vision_bundle.mjs", "package.json"]
    for name in ("vision_wasm_internal", "vision_wasm_module_internal"):
        names.extend(f"wasm/{name}.{ext}" for ext in ("js", "wasm"))
    contents = {"gesture_recognizer.task": model, "LICENSE": download(LICENSE_URL, LICENSE_SHA256)}
    with tarfile.open(fileobj=io.BytesIO(package), mode="r:gz") as archive:
        # Include any upstream license/notice files, without general extraction.
        names += [m.name.removeprefix("package/") for m in archive.getmembers()
                  if m.isfile() and m.name.startswith("package/") and "/" not in m.name[8:]
                  and any(word in m.name.lower() for word in ("license", "notice"))]
        for name in names:
            member = archive.getmember("package/" + name)
            if not member.isfile() or member.size > 30 * 1024 * 1024:
                raise ValueError("Unexpected asset in package")
            contents[name] = archive.extractfile(member).read()
    contents["provenance.json"] = json.dumps({"package": PACKAGE_URL, "package_sha256": PACKAGE_SHA256,
        "model": MODEL_URL, "model_sha256": MODEL_SHA256,
        "license": LICENSE_URL, "license_sha256": LICENSE_SHA256,
        "documentation": "https://developers.google.com/edge/mediapipe/solutions/vision/gesture_recognizer",
        "files": {name: hashlib.sha256(data).hexdigest() for name, data in contents.items()}}, indent=2).encode()
    for name, data in contents.items():
        target = DESTINATION / name
        if target.exists() and target.read_bytes() != data:
            raise FileExistsError(f"Preserving different local asset: {target}")
    for name, data in contents.items():
        target = DESTINATION / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    print(f"Installed {len(contents)} verified local gesture assets. No devices were opened.")


if __name__ == "__main__":
    main()
