"""Translate provider receipts into a local ledger without guessing subscription costs."""
from __future__ import annotations

from .workspace import WorkspaceStore, exists


TOKEN_KEYS = {"input": "inputTokens", "cached": "cachedInputTokens", "output": "outputTokens",
              "reasoning": "reasoningOutputTokens", "total": "totalTokens"}


def counts(value):
    if not isinstance(value, dict):
        return None
    result = {key: value.get(source) for key, source in TOKEN_KEYS.items()}
    if any(type(n) is not int or n < 0 for n in result.values()):
        return None
    return result


class CodexUsageRecorder:
    """Resume replay is a baseline, never new consumption. One row per observed turn."""
    def __init__(self, profile, kind="conversation"):
        self.profile, self.kind = profile, kind
        self.latest = {}
        self.active = {}

    def new_thread(self, thread_id):
        self.latest[thread_id] = dict.fromkeys(TOKEN_KEYS, 0)

    def workspace(self):
        if not exists(self.profile):
            return None
        store = WorkspaceStore(self.profile)
        options = store.settings()
        return store if options["enabled"] and options["tracking"] else None

    def __call__(self, event):
        method = event.get("method")
        if method not in {"thread/tokenUsage/updated", "turn/started", "turn/completed",
                          "account/rateLimits/updated", "aura/disconnected"}:
            return
        store = self.workspace()
        if store is None:
            # A later opt-in must not count consumption that happened while tracking was off.
            self.latest.clear()
            self.active.clear()
            return
        params = event.get("params", {})
        if method == "account/rateLimits/updated":
            self.quota(params, store)
            return
        if method == "aura/disconnected":
            self.finish_open("disconnected", store)
            return
        thread = params.get("threadId")
        if not isinstance(thread, str):
            return
        if method == "turn/started":
            turn = params.get("turn", {}).get("id")
            if not isinstance(turn, str):
                return
            key = (thread, turn)
            if key not in self.active:
                self.active[key] = {"baseline": self.latest.get(thread), "partial": False}
                store.record_usage("codex", thread, turn, self.kind, "running")
        elif method == "thread/tokenUsage/updated":
            current = counts(params.get("tokenUsage", {}).get("total"))
            if current is None:
                return
            turn = params.get("turnId")
            row = self.active.get((thread, turn))
            if row:
                baseline = row["baseline"]
                if baseline is None or any(current[k] < baseline[k] for k in current):
                    # Missing replay or a counter reset: withhold the unmeasured portion.
                    row["baseline"], row["partial"] = current, True
                    store.record_usage("codex", thread, turn, self.kind, "running", coverage="partial")
                else:
                    delta = {k: current[k] - baseline[k] for k in current}
                    store.record_usage("codex", thread, turn, self.kind, "running", delta,
                                       "partial" if row["partial"] else "observed")
            self.latest[thread] = current
        elif method == "turn/completed":
            turn = params.get("turn", {}).get("id")
            if (thread, turn) in self.active:
                store.record_usage("codex", thread, turn, self.kind,
                                   params["turn"].get("status", "completed"))
                self.active.pop((thread, turn))

    def quota(self, params, store=None):
        store = store or self.workspace()
        if store is None:
            return
        snapshots = params.get("rateLimitsByLimitId")
        if not isinstance(snapshots, dict):
            snapshot = params.get("rateLimits")
            snapshots = {snapshot.get("limitId") or "default": snapshot} if isinstance(snapshot, dict) else {}
        for limit_id, raw in snapshots.items():
            if not isinstance(raw, dict):
                continue
            clean = {}
            for name in ("primary", "secondary"):
                window = raw.get(name)
                if not isinstance(window, dict):
                    continue
                used, duration, reset = (window.get(k) for k in ("usedPercent", "windowDurationMins", "resetsAt"))
                if type(used) not in (int, float) or not 0 <= used <= 100:
                    continue
                clean[name] = {"used_percent": used,
                               "minutes": duration if type(duration) is int and duration > 0 else None,
                               "resets_at": reset if type(reset) is int and reset > 0 else None}
            if clean:
                store.record_quota("codex", str(limit_id)[:100], clean)

    def finish_open(self, status="disconnected", store=None):
        store = store or self.workspace()
        if store:
            for thread, turn in self.active:
                store.record_usage("codex", thread, turn, self.kind, status)
        self.active.clear()
