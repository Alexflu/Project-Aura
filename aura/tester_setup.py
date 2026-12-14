"""Opt-in account setup. Account credentials remain owned by the Codex engine."""
from __future__ import annotations

import json
from pathlib import Path
import threading
from urllib.parse import urlsplit

from .chat import ChatError, RpcClient, codex_executable


def read_setup(profile):
    path = Path(profile).with_suffix(".setup.json")
    try:
        if path.stat().st_size > 1024:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("schema") == 1 and data.get("mode") in ("local", "chatgpt"):
            return data
    except (OSError, ValueError, AttributeError):
        pass
    return None


def save_setup(profile, mode):
    if mode not in ("local", "chatgpt"):
        raise ValueError("Unknown setup choice")
    path = Path(profile).with_suffix(".setup.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps({"schema": 1, "mode": mode}), encoding="utf-8")
    temp.replace(path)


def auto_connect(profile):
    saved = read_setup(profile)
    # Existing conversations keep their current behavior. Fresh profiles never
    # launch an engine or send a cloud request until the user chooses to connect.
    return saved["mode"] == "chatgpt" if saved else Path(profile).with_suffix(".chat.json").is_file()


def safe_login_url(value):
    parsed = urlsplit(value)
    if (parsed.scheme != "https" or parsed.hostname != "auth.openai.com"
            or parsed.port not in (None, 443) or parsed.username or parsed.password):
        raise ChatError("The engine returned an unexpected sign-in address. No browser was opened.")
    return value


def account_ready(result):
    return bool(result.get("account")) or result.get("requiresOpenaiAuth") is False


class AccountSetup:
    """A separate, short-lived RPC connection; never creates a conversation."""
    def __init__(self, profile, factory=RpcClient):
        self.profile, self.factory = profile, factory
        self.client = None
        self.login_id = None
        self.closed = threading.Event()

    def check(self):
        if self.closed.is_set():
            raise ChatError("Setup was closed.")
        if self.client is None:
            client = self.factory(self.profile, command=[str(codex_executable()), "app-server", "--stdio"],
                                  usage_kind="setup")
            self.client = client
            if self.closed.is_set():
                client.close()
                raise ChatError("Setup was closed.")
            try:
                return client.initialize(require_auth=False)
            except Exception:
                client.close()
                self.client = None
                raise
        return self.client.call("account/read", {"refreshToken": False})

    def login(self):
        account = self.check()
        if account_ready(account):
            return {"ready": True, "account_status": account}
        if self.login_id:
            self.client.call("account/login/cancel", {"loginId": self.login_id}, timeout=10)
            self.login_id = None
        result = self.client.call("account/login/start", {"type": "chatgpt"})
        if self.closed.is_set():
            raise ChatError("Setup was closed.")
        self.login_id = result.get("loginId")
        if result.get("type") != "chatgpt" or not self.login_id:
            raise ChatError("The engine did not start browser sign-in.")
        return {"ready": False, "url": safe_login_url(result.get("authUrl", ""))}

    def close(self):
        self.closed.set()
        if self.client:
            # Closing our owned process also closes its pending login listener.
            self.client.close()
