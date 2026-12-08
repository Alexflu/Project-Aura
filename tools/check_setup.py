"""Read-only setup checks for the portable beta and source development routes."""
from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def source_dependencies():
    packages = ("pillow", "pystray", "psutil", "mcp")
    if sys.platform == "win32":
        packages += ("pycaw", "comtypes")
    return packages


def find_engine(explicit=None):
    if explicit or os.environ.get("AURA_UNREAL_ROOT"):
        return Path(explicit or os.environ["AURA_UNREAL_ROOT"])
    manifest = Path(os.environ.get("PROGRAMDATA", "C:/ProgramData")) / "Epic/UnrealEngineLauncher/LauncherInstalled.dat"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8-sig"))
        return next(Path(item["InstallLocation"]) for item in data["InstallationList"]
                    if item.get("AppName") == "UE_5.6")
    except (OSError, ValueError, KeyError, StopIteration, TypeError):
        return None


def check_setup(root=ROOT, mode="source", portable_root=None, engine_root=None, with_chat=False):
    root = Path(root).resolve()
    checks = []

    def add(name, status, detail):
        checks.append(dict(name=name, status=status, detail=detail))

    add("platform", "ok" if sys.platform == "win32" else "warning",
        "Windows desktop routes supported." if sys.platform == "win32" else
        "This host can inspect source; Windows desktop behavior is not validated here.")
    if mode == "portable":
        if portable_root is None:
            add("portable_folder", "missing", "Supply --portable-root with the extracted ProjectAura folder.")
        else:
            portable = Path(portable_root).resolve()
            for name in ("ProjectAura.exe", "_internal", "bridge/AuraMCP.exe", "bridge/_internal", "docs", "examples", "licenses"):
                path = portable / name
                exists = path.is_file() if name.endswith(".exe") else path.is_dir()
                add(name, "ok" if exists else "missing", "Present." if exists else "Extract the entire official ZIP; this component is missing.")
        add("python", "info", "The portable Windows beta bundles Python; a separate Python installation is not required.")
    else:
        add("python", "ok" if sys.version_info >= (3, 11) else "missing",
            f"Python {sys.version.split()[0]}; Windows source CI uses Python 3.14.")
        add("tkinter", "ok" if importlib.util.find_spec("_tkinter") else "missing",
            "Tk support is needed for Studio. No window was opened by this check.")
        for name in ("run_aura.py", "aura/core.py", "requirements-desktop.txt", "requirements-mcp.txt"):
            add(name, "ok" if (root / name).is_file() else "missing", "Required source file.")
        for package in source_dependencies():
            try:
                version = importlib.metadata.version(package)
                add(package, "ok", "Installed version " + version)
            except importlib.metadata.PackageNotFoundError:
                add(package, "missing", "Install the repository's desktop and MCP requirements in the selected environment.")
        if with_chat:
            override = os.environ.get("AURA_CODEX_EXE")
            choices = ([Path(override)] if override else [
                root.parent / "codexAura/codex-rs/target/release/codex.exe",
                root.parent / "codexAura/codex-rs/target/debug/codex.exe"])
            add("codexAura", "ok" if any(p.is_file() for p in choices) else "missing",
                "Built-in source chat requires the separate compiled codexAura fork. This check does not read credentials or start a session.")
        if mode == "3d":
            engine = find_engine(engine_root)
            ready = bool(engine and (engine / "Engine/Binaries/Win64/UnrealEditor.exe").is_file())
            add("unreal_5_6", "ok" if ready else "missing",
                "Unreal 5.6 editor found." if ready else "Install Unreal 5.6 and pass --engine-root or set AURA_UNREAL_ROOT.")
            add("unreal_project", "ok" if (root / "unreal/AuraBody/AuraBody.uproject").is_file() else "missing",
                "The native source project must be present.")
            add("prepared_assets", "ok" if (root / "unreal/AuraBody/Saved/Aura/asset-manifest.json").is_file() else "warning",
                "A local prepare manifest can indicate copied template assets; it does not prove complete MetaHuman assembly or a working build.")
            add("3d_manual_setup", "warning", "C++ build tools and locally licensed MetaHuman/template assets need separate setup. See docs/windows-setup.md and docs/skeleton-zero.md.")
    status = "missing" if any(c["status"] == "missing" for c in checks) else "ready-with-notes" if any(c["status"] == "warning" for c in checks) else "ready"
    return dict(mode=mode, status=status, checks=checks,
                limits="Read-only file/dependency checks. No install, download, credential access, app launch, microphone, camera or personal profile access. This does not certify a clean-machine installation.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    parser.add_argument("--mode", choices=("source", "portable", "3d"), default="source")
    parser.add_argument("--portable-root", type=Path)
    parser.add_argument("--engine-root", type=Path)
    parser.add_argument("--with-chat", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    report = check_setup(args.repo_root, args.mode, args.portable_root, args.engine_root, args.with_chat)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("Project Aura setup: " + report["status"])
        for item in report["checks"]:
            print(f"[{item['status']}] {item['name']}: {item['detail']}")
        print(report["limits"])
    return 1 if report["status"] == "missing" else 0


if __name__ == "__main__":
    raise SystemExit(main())
