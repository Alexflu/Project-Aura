"""Connect an installed Ollama runtime and model directory to an Aura profile."""
import argparse
import json
from pathlib import Path
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from aura.core import data_path
from aura.local_model import configure_runtime, ensure_running
from aura.workspace import WorkspaceStore
from aura.workspace_runner import NoRedirect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=data_path())
    parser.add_argument("--runtime", type=Path, required=True, help="Installed ollama.exe")
    parser.add_argument("--models", type=Path, required=True, help="Model storage directory on your chosen drive")
    parser.add_argument("--model", default="qwen3.5:9b")
    parser.add_argument("--pull", action="store_true", help="Explicitly download this model if needed")
    args = parser.parse_args()
    if "cloud" in args.model.lower():
        parser.error("Choose a local model, not a cloud model")
    config = configure_runtime(args.data, args.runtime, args.models)
    ensure_running(args.data)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    if args.pull:
        request = urllib.request.Request("http://127.0.0.1:11434/api/pull",
            data=json.dumps({"model": args.model, "stream": True}).encode(),
            headers={"Content-Type": "application/json"})
        displayed = set()
        finished = False
        with opener.open(request, timeout=180) as response:
            for line in response:
                event = json.loads(line)
                if event.get("error"):
                    raise RuntimeError(event["error"])
                total, completed = event.get("total", 0), event.get("completed", 0)
                bucket = int(completed * 10 / total) if total else None
                key = (event.get("digest"), event.get("status"), bucket)
                if key not in displayed:
                    displayed.add(key)
                    suffix = f" {min(bucket * 10, 100)}%" if bucket is not None else ""
                    print(str(event.get("status", "Downloading")) + suffix, flush=True)
                finished = event.get("status") == "success"
        if not finished:
            raise RuntimeError("The model download did not report success; workspace selection was not changed.")
    request = urllib.request.Request("http://127.0.0.1:11434/api/show",
        data=json.dumps({"model": args.model}).encode(), headers={"Content-Type": "application/json"})
    with opener.open(request, timeout=20) as response:
        details = json.loads(response.read())
    if details.get("remote_host") or details.get("remote_model") or not details.get("model_info"):
        raise RuntimeError("The installed model is remote or local weights could not be verified.")
    workspace = WorkspaceStore(args.data)
    options = workspace.settings()
    workspace.configure(options["enabled"], options["sharing"], options["tracking"], options["target_percent"], args.model)
    print(json.dumps({"model": args.model, "runtime": config["executable"], "models": config["models"],
                      "workspace": str(workspace.root), "capabilities": details.get("capabilities"),
                      "cloud": False}, indent=2), flush=True)


if __name__ == "__main__":
    main()
