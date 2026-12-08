"""AuraOS entry point. Desktop and optional MCP processes share transactional state."""
import argparse
import sys


def main():
    parser = argparse.ArgumentParser(description="Project Aura desktop beta")
    parser.add_argument("--data", help="Alternate SQLite data file (for testing or separate profiles)")
    parser.add_argument("--mcp", action="store_true", help="Run the optional stdio MCP server")
    parser.add_argument("--studio", action="store_true", help="Open Studio instead of starting in the tray")
    parser.add_argument("--chat", action="store_true", help="Open direct chat with Aura")
    parser.add_argument("--workspace", action="store_true", help="Open the private workspace in the running companion")
    parser.add_argument("--workspace-location", help="Choose an empty workspace folder before first use")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--voice-only", dest="mode", action="store_const", const="voice", help="Tray conversation listener without an avatar or idle creative worker")
    modes.add_argument("--avatar", dest="mode", action="store_const", const="avatar", help="Avatar companion with private studio")
    desktop = parser.add_mutually_exclusive_group()
    desktop.add_argument("--desktop", dest="floating", action="store_true", default=None, help="Show the floating companion")
    desktop.add_argument("--no-desktop", dest="floating", action="store_false", help="Start with the floating companion hidden")
    args = parser.parse_args()
    if args.workspace_location:
        from aura.core import data_path
        from aura.workspace import set_workspace_location
        set_workspace_location(args.data or data_path(), args.workspace_location)
    if args.mcp:
        from aura.mcp_server import run
        run(args.data)
    else:
        from aura.ui import run
        run(args.data, studio=args.studio, chat=args.chat, workspace=args.workspace, floating=args.floating, mode=args.mode)


if __name__ == "__main__":
    main()
