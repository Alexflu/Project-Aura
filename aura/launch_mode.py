"""One profile and conversation implementation, with two desktop hosts."""
import json
from pathlib import Path

from .core import AuraError


def read_mode(profile):
    path = Path(profile).with_suffix(".launch.json")
    if not path.exists():
        return "avatar"
    try:
        mode = json.loads(path.read_text(encoding="utf-8"))["mode"]
        if mode in ("avatar", "voice"):
            return mode
    except (ValueError, KeyError, TypeError, OSError):
        pass
    raise AuraError("The saved launch mode is unreadable. Start with --avatar or --voice-only to choose again.")


def save_mode(profile, mode):
    if mode not in ("avatar", "voice"):
        raise AuraError("Choose Avatar companion or Voice only.")
    path = Path(profile).with_suffix(".launch.json")
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps({"mode": mode}), encoding="utf-8")
    temporary.replace(path)


def restart_arguments(profile, mode, visible=False, workspace=False, floating=True):
    import sys
    frozen = getattr(sys, "frozen", False)
    args = [sys.executable] + ([] if frozen else [str(Path(__file__).resolve().parents[1] / "run_aura.py")])
    args += ["--data", str(profile), "--voice-only" if mode == "voice" else "--avatar"]
    if frozen:
        args.append("--skip-update")
    if visible:
        args.append("--chat" if mode == "voice" else "--studio")
    if workspace:
        args.append("--workspace")
    if mode == "avatar":
        args.append("--desktop" if floating else "--no-desktop")
    return args
