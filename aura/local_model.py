"""Optional, explicitly configured local model runtime. No installation or cloud fallback."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import threading
import time
import urllib.error
import urllib.request
import uuid

from .core import AuraError
from .workspace import workspace_root

_START_LOCK = threading.Lock()


def runtime_config_path(profile):
    return workspace_root(profile) / "local-model.json"


def configure_runtime(profile, executable, models):
    executable, models = Path(executable).resolve(), Path(models).resolve()
    if not executable.is_file() or executable.name.lower() not in ("ollama", "ollama.exe"):
        raise AuraError("Choose the installed Ollama executable.")
    models.mkdir(parents=True, exist_ok=True)
    path = runtime_config_path(profile)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {"schema": 1, "executable": str(executable), "models": str(models)}
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    temporary.write_text(json.dumps(data, indent=2), encoding="utf-8")
    temporary.replace(path)
    return data


def runtime_config(profile):
    path = runtime_config_path(profile)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("schema") != 1:
            raise ValueError("schema")
        executable, models = Path(data["executable"]), Path(data["models"])
        if not executable.is_absolute() or not models.is_absolute():
            raise ValueError("absolute paths required")
        if executable.name.lower() not in ("ollama", "ollama.exe"):
            raise ValueError("executable")
        return data
    except (ValueError, KeyError, TypeError) as exc:
        raise AuraError("The local model runtime configuration is invalid; its file was preserved.") from exc


def runtime_environment(profile, config):
    root = workspace_root(profile)
    scratch = root / "model-temp"
    scratch.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.update({"OLLAMA_HOST": "127.0.0.1:11434", "OLLAMA_MODELS": config["models"],
                "OLLAMA_NO_CLOUD": "1", "OLLAMA_CONTEXT_LENGTH": "4096", "OLLAMA_NUM_PARALLEL": "1",
                "OLLAMA_KEEP_ALIVE": "60s", "TEMP": str(scratch), "TMP": str(scratch)})
    return env


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.URLError("The local model health check cannot redirect.")


def running():
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    try:
        with opener.open("http://127.0.0.1:11434/api/version", timeout=1) as response:
            data = json.loads(response.read(4096))
        return isinstance(data, dict) and isinstance(data.get("version"), str)
    except (OSError, ValueError, urllib.error.URLError):
        return False


def ensure_running(profile, cancel=None):
    config = runtime_config(profile)
    if config is None:
        # An independently managed Ollama installation remains supported.
        return
    with _START_LOCK:
        if cancel and cancel.is_set():
            raise AuraError("Local model startup was cancelled.")
        if running():
            return
        executable = Path(config["executable"])
        if not executable.is_file():
            raise AuraError("The configured local model runtime is missing. Restore it or choose its new location.")
        Path(config["models"]).mkdir(parents=True, exist_ok=True)
        log_path = workspace_root(profile) / "local-model-server.log"
        with log_path.open("ab") as log:
            process = subprocess.Popen([str(executable), "serve"], cwd=executable.parent,
                env=runtime_environment(profile, config), stdin=subprocess.DEVNULL,
                stdout=log, stderr=log,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if cancel and cancel.is_set():
                raise AuraError("Local model startup cancelled. The idle runtime may remain available.")
            if running():
                return
            if process.poll() is not None:
                raise AuraError("The local model runtime stopped during startup. See " + str(log_path))
            time.sleep(.2)
        raise AuraError("The local model runtime did not become ready. See " + str(log_path))
