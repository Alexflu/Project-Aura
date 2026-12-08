"""Opt-in Windows elevation for this user's desktop companion."""
import ctypes
import os
from pathlib import Path
import subprocess
import sys


def administrator_required():
    local = os.environ.get("LOCALAPPDATA")
    return bool(local and (Path(local) / "ProjectAura" / "administrator-required").is_file())


def relaunch_as_administrator():
    """Return True after requesting a replacement; never continue on denial."""
    if sys.platform != "win32" or not administrator_required():
        return False
    shell = ctypes.windll.shell32
    if shell.IsUserAnAdmin():
        return False
    arguments = sys.argv[1:] if getattr(sys, "frozen", False) else sys.orig_argv[1:]
    execute = shell.ShellExecuteW
    execute.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p,
                       ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_int]
    execute.restype = ctypes.c_void_p
    result = execute(None, "runas", sys.executable, subprocess.list2cmdline(arguments),
                     str(Path.cwd()), 1)
    if not result or result <= 32:
        ctypes.windll.user32.MessageBoxW(
            None, "Aura requires administrator access on this computer. "
            "Approve the Windows elevation request to open it.",
            "Aura could not start", 0x10)
        raise OSError(result or 0, "Windows did not approve Aura's administrator launch")
    return True
