"""Desktop entry point; packaged builds check for updates only when opened."""
import argparse
import os
import subprocess
import sys

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Project Aura desktop beta")
    parser.add_argument("--data", help="Alternate local SQLite file")
    parser.add_argument("--studio", action="store_true", help="Open Studio")
    parser.add_argument("--chat", action="store_true", help="Open chat")
    parser.add_argument("--workspace", action="store_true", help="Open the private workspace")
    parser.add_argument("--workspace-location", help="Choose an empty workspace folder before first use")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--voice-only", dest="mode", action="store_const", const="voice", help="Tray conversation listener without an avatar or idle creative worker")
    modes.add_argument("--avatar", dest="mode", action="store_const", const="avatar", help="Avatar companion with private studio")
    desktop = parser.add_mutually_exclusive_group()
    desktop.add_argument("--desktop", dest="floating", action="store_true", default=None)
    desktop.add_argument("--no-desktop", dest="floating", action="store_false")
    parser.add_argument("--skip-update", action="store_true", help="Open without a network update check")
    parser.add_argument("--self-check", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--self-check-version", help=argparse.SUPPRESS)
    parser.add_argument("--release-check", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.release_check:
        from aura.release_check import run_check
        sys.exit(run_check(args.release_check))
    if args.self_check:
        from aura import __version__
        if args.self_check_version and args.self_check_version != __version__:
            sys.exit(2)
        import tkinter as tk
        from aura.model_library import REFERENCE
        from aura.sprite_model import ORIGINAL_MANIFEST, MANIFEST
        from aura.models import load_pack
        root = tk.Tk()
        root.withdraw()
        load_pack(REFERENCE)
        load_pack(ORIGINAL_MANIFEST)
        load_pack(MANIFEST)
        root.destroy()
        sys.exit(0)
    if args.workspace_location:
        from aura.core import data_path
        from aura.workspace import set_workspace_location
        set_workspace_location(args.data or data_path(), args.workspace_location)
    if getattr(sys, 'frozen', False) and os.name == 'nt' and not args.skip_update:
        from aura.core import Store
        from aura.tray import Instance
        instance = Instance(Store(args.data).path, command=args.mode or ("workspace" if args.workspace else "studio"))
        if not instance.primary:
            instance.close()
            sys.exit(0)
        try:
            from aura.updater import startup
            target = startup()
        except Exception:
            target = None
        finally:
            instance.close()
        if target:
            try:
                subprocess.Popen([str(target), '--skip-update'] + sys.argv[1:])
                sys.exit(0)
            except OSError:
                pass
    from aura.ui import run
    run(args.data, studio=args.studio, chat=args.chat, workspace=args.workspace, floating=args.floating, mode=args.mode)
