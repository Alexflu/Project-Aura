"""Read-only import of dialogue from local Codex records or a supplied ChatGPT export."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3

from .archive import clean_text
from .core import AuraError


def stamp(value):
    if isinstance(value, (float, int)):
        return datetime.fromtimestamp(value / 1000 if value > 100000000000 else value, timezone.utc).isoformat()
    return str(value or "")


def dialogue(item):
    """Allow only visible user/assistant speech, never reasoning, tool results or instructions."""
    kind = item.get("type")
    if kind in ("transcript_segment", "transcriptSegment"):
        role, text = item.get("role"), item.get("text", "")
    elif kind == "userMessage":
        role = "user"
        text = "\n".join(c.get("text", "") for c in item.get("content", []) if c.get("type") == "text")
    elif kind == "agentMessage":
        role, text = "assistant", item.get("text", "")
        if item.get("phase") not in (None, "final_answer", "final"):
            return None
    elif kind == "message" and item.get("role") in ("user", "assistant"):
        role = item["role"]
        if role == "assistant" and item.get("phase", item.get("channel")) not in (None, "final", "final_answer"):
            return None
        text = "\n".join(c.get("text", "") for c in item.get("content", []) if c.get("type") in ("input_text", "output_text", "text"))
    else:
        return None
    text = clean_text(text)
    return {"id": item.get("id"), "role": role, "text": text} if role in ("user", "assistant") and text else None


def import_codex(archive, home, *, exclude=(), fingerprints=None, check=None):
    """Import available local history; no account requests, raw audio, media, or tool payloads."""
    home = Path(home)
    excluded = set(exclude)
    cache = fingerprints if fingerprints is not None else {}
    def changed(key, value):
        if check:
            check()
        return cache.get(key) != value
    report = {"conversations": 0, "memories": 0, "passages": 0, "excluded": 0,
              "unavailable_threads": 0, "malformed_records": 0}
    meta, imported = {}, set()
    state = home / "state_5.sqlite"
    if state.is_file():
        db = sqlite3.connect(state.as_uri() + "?mode=ro", uri=True)
        try:
            for row in db.execute("SELECT id,title,created_at,rollout_path,name FROM threads"):
                meta[row[0]] = {"title": row[4] or row[1], "created": stamp(row[2]), "path": row[3]}
                if (row[4] or "").startswith("[Aura test]"):
                    excluded.add(row[0])
        finally:
            db.close()

    def save(thread_id, items, reference, title=""):
        if thread_id in excluded:
            report["excluded"] += 1
            return
        if not items:
            return
        first = next((m["text"] for m in items if m["role"] == "user"), "Saved conversation")
        if first.startswith("This is a direct-chat integration check."):
            report["excluded"] += 1
            return
        title = title or meta.get(thread_id, {}).get("title") or first[:100]
        count = archive.put("codex:" + thread_id, "conversation", title, reference, items)
        imported.add(thread_id)
        report["conversations"] += bool(count)
        report["passages"] += count

    history = home / "thread_history_1.sqlite"
    if history.is_file():
        db = sqlite3.connect(history.as_uri() + "?mode=ro", uri=True)
        try:
            # A single read transaction supplies a consistent snapshot while Codex is open.
            db.execute("BEGIN")
            threads = [r[0] for r in db.execute("SELECT thread_id FROM thread_items UNION SELECT thread_id FROM thread_realtime_items")]
            for tid in threads:
                if tid in excluded:
                    report["excluded"] += 1
                    continue
                rows = db.execute("""SELECT item_id,rollout_ordinal,created_at_ms,item_json FROM thread_items
                    WHERE thread_id=? AND item_type IN ('userMessage','agentMessage') UNION ALL
                    SELECT item_id,rollout_ordinal,created_at_ms,item_json FROM thread_realtime_items
                    WHERE thread_id=? AND item_type='transcript_segment' ORDER BY 2""", (tid, tid)).fetchall()
                history_key = "history:" + tid
                signature = hashlib.sha256(repr((meta.get(tid), rows)).encode()).hexdigest()
                if not changed(history_key, signature):
                    imported.add(tid)
                    continue
                items = []
                for key, order, created, raw in rows:
                    try:
                        value = dialogue(json.loads(raw))
                        if value:
                            items.append(dict(value, id=key, position=order, created=stamp(created)))
                    except (ValueError, TypeError, AttributeError):
                        report["malformed_records"] += 1
                save(tid, items, str(history) + "#" + tid)
                cache[history_key] = signature
        finally:
            db.close()
    # Rollouts are a fallback for conversations absent from the visible-message index.
    files = sorted({p for folder in (home / "sessions", home / "archived_sessions") if folder.is_dir()
                    for p in folder.rglob("*.jsonl")})
    for path in files:
        info = path.stat()
        key = "rollout:" + str(path)
        signature = [info.st_size, info.st_mtime_ns]
        if not changed(key, signature):
            continue
        tid, items = None, []
        with path.open(encoding="utf-8") as source:
            for index, line in enumerate(source):
                try:
                    record = json.loads(line)
                    payload = record.get("payload", {})
                    if record.get("type") == "session_meta":
                        tid = payload.get("id")
                        if tid in imported or tid in excluded:
                            break
                    if record.get("type") not in ("response_item", "realtime_item"):
                        continue
                    value = dialogue(payload)
                    if value:
                        items.append(dict(value, id=value["id"] or str(index), position=index, created=record.get("timestamp", "")))
                except (ValueError, TypeError, AttributeError):
                    report["malformed_records"] += 1
        if tid and tid not in imported and tid not in excluded:
            save(tid, items, str(path))
        cache[key] = signature
    report["unavailable_threads"] = len(set(meta) - imported - excluded)
    memory_root = home / "memories"
    documents = [memory_root / "MEMORY.md"]
    documents += sorted((memory_root / "rollout_summaries").glob("*.md"))
    documents += sorted((memory_root / "extensions" / "ad_hoc" / "notes").glob("*.md"))
    for path in documents:
        if not path.is_file():
            continue
        info = path.stat()
        document_key = "document:" + str(path)
        signature = [info.st_size, info.st_mtime_ns]
        if not changed(document_key, signature):
            continue
        text = path.read_text(encoding="utf-8")
        relative = str(path.relative_to(memory_root)).replace("\\", "/")
        key = "codex-memory:" + relative
        count = archive.put(key, "memory", relative, str(path), [
            {"id": "document", "role": "assistant_summary", "created": stamp(path.stat().st_mtime), "text": text}])
        report["memories"] += bool(count)
        report["passages"] += count
        cache[document_key] = signature
    return report


def import_chatgpt(archive, path):
    """Import only the selected conversation branch from conversations.json; keep originals."""
    path = Path(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise AuraError("Choose conversations.json from your ChatGPT export.")
    count, passages, memories = 0, 0, 0
    for conversation in data:
        mapping = conversation.get("mapping", {})
        node = conversation.get("current_node")
        if not isinstance(mapping, dict) or not node:
            continue
        selected, seen = [], set()
        while node in mapping and node not in seen:
            seen.add(node)
            value = mapping[node]
            selected.append(value.get("message"))
            node = value.get("parent")
        tid = conversation.get("id") or conversation.get("conversation_id") or hashlib.sha256(json.dumps(conversation, sort_keys=True).encode()).hexdigest()
        items = []
        for pos, message in enumerate(reversed(selected)):
            if not message or message.get("author", {}).get("role") not in ("user", "assistant"):
                continue
            if message.get("metadata", {}).get("is_visually_hidden_from_conversation"):
                continue
            content = message.get("content", {})
            # The export contains historical assistant-written memory updates.
            # Keep them labelled separately; they are not the account's current memory state.
            if (message.get("author", {}).get("role") == "assistant" and message.get("recipient") == "bio"
                    and content.get("content_type") == "text"):
                text = "\n".join(p for p in content.get("parts", []) if isinstance(p, str))
                key = message.get("id") or str(pos)
                added = archive.put("chatgpt-memory:" + tid + ":" + key, "memory",
                    "Historical memory note · " + (conversation.get("title") or "ChatGPT"),
                    str(path) + "#chatgpt:" + tid + "/message:" + key,
                    [{"id": key, "role": "assistant_summary", "text": text, "created": stamp(message.get("create_time"))}])
                memories += bool(added)
                passages += added
                continue
            if message.get("channel") not in (None, "final") or message.get("recipient") not in (None, "all"):
                continue
            if content.get("content_type") not in ("text", "multimodal_text"):
                continue
            # Voice export parts contain transcript text alongside audio pointers.
            # Import the transcript only, never the recording or image payload.
            parts = []
            for part in content.get("parts", []):
                if isinstance(part, str):
                    parts.append(part)
                elif isinstance(part, dict) and part.get("content_type") == "audio_transcription" and isinstance(part.get("text"), str):
                    parts.append(part["text"])
            text = "\n".join(parts)
            items.append({"id": message.get("id", str(pos)), "position": pos,
                          "role": message["author"]["role"], "created": stamp(message.get("create_time")), "text": text})
        added = archive.put("chatgpt:" + tid, "conversation", conversation.get("title") or "ChatGPT conversation", str(path), items)
        count += bool(added)
        passages += added
    return {"conversations": count, "memories": memories, "passages": passages}
