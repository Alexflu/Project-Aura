"""Resume the explicitly selected desktop conversation; never discover or create one."""
from __future__ import annotations

import json
from contextlib import closing
from pathlib import Path
import re
import sqlite3
import threading
import time

from .chat import ChatError


class DesktopConversation:
    def __init__(self, history, index, clock=time.monotonic):
        self.history, self.index = Path(history), Path(index)
        self.clock = clock
        self.path = None
        self.offset = 0
        self.turn = None
        self.voice = False
        self.revision = 0
        self.changed = 0

    def inspect(self):
        try:
            selected = json.loads(self.history.read_text(encoding="utf-8")).get("selected")
            if not isinstance(selected, str) or not re.fullmatch(r"[a-f0-9-]{36}", selected):
                raise ChatError("Select Aura's conversation on the PC before using the phone.")
            with closing(sqlite3.connect(self.index.as_uri() + "?mode=ro", uri=True)) as db:
                db.execute("PRAGMA query_only=ON")
                row = db.execute("SELECT rollout_path FROM threads WHERE id=? AND archived=0", (selected,)).fetchone()
            if not row:
                raise ChatError("Aura's selected conversation has not been saved yet.")
            path = Path(row[0])
            if path != self.path or path.stat().st_size < self.offset:
                self.path, self.offset, self.turn, self.voice, self.revision = path, 0, None, False, 0
                self.changed = self.clock()
            incomplete = False
            with path.open("rb") as stream:
                stream.seek(self.offset)
                while True:
                    line = stream.readline()
                    if not line:
                        break
                    if not line.endswith(b"\n"):
                        incomplete = True
                        break
                    try:
                        record = json.loads(line)
                    except (ValueError, UnicodeError):
                        raise ChatError("Aura's conversation has an incomplete saved record. Leave it intact and check the PC.") from None
                    self.offset = stream.tell()
                    payload = record.get("payload", {})
                    kind = payload.get("type")
                    relevant = False
                    if record.get("type") == "event_msg":
                        if kind == "task_started":
                            self.turn = payload.get("turn_id") or "pending"
                            relevant = True
                        elif kind in ("task_complete", "task_completed", "turn_aborted"):
                            if not payload.get("turn_id") or payload.get("turn_id") == self.turn:
                                self.turn = None
                            relevant = True
                    elif record.get("type") == "realtime_item":
                        if kind == "realtime_session_started":
                            self.voice = True
                        elif kind == "realtime_session_closed":
                            self.voice = False
                        relevant = kind in ("realtime_session_started", "realtime_session_closed", "transcript_segment")
                    elif record.get("type") == "response_item" and kind == "message":
                        relevant = payload.get("role") in ("user", "assistant") and payload.get("channel") not in ("analysis", "summary")
                    if relevant:
                        self.revision = self.offset
                        self.changed = self.clock()
            waiting = bool(self.turn or self.voice or incomplete or self.clock() - self.changed < .8)
            reason = "Waiting for Aura to finish on the PC…" if self.turn else (
                "Waiting for the desktop voice call to finish…" if self.voice else
                "Waiting for Aura's reply to finish saving…")
            return {"thread_id": selected, "revision": self.revision,
                    "ready": not waiting, "status": reason if waiting else "Conversation ready"}
        except (OSError, ValueError, sqlite3.Error) as error:
            raise ChatError("Cannot read Aura's active conversation on the PC: " + str(error)) from error


class SharedConversation:
    def __init__(self, source, clock=time.monotonic):
        self.source, self.clock = source, clock
        self.lock = threading.RLock()
        self.client = self.thread_id = None
        self.busy = True
        self.request = self.target = None
        self.expires = 0

    def publish(self, panel):
        # Only the UI thread reads the panel. HTTP workers read this snapshot.
        with self.lock:
            self.client, self.thread_id = panel.client, panel.thread_id
            desktop_voice = getattr(panel, 'voice_service', None)
            self.busy = bool(panel.closed or panel.connecting or panel.busy
                             or getattr(panel, 'pending_inputs', None) or getattr(panel, 'sending_input', False)
                             or (desktop_voice and (desktop_voice.active or desktop_voice.starting)))

    def state(self):
        with self.lock:
            state = self.source.inspect()
            if (self.busy or self.client is None or self.thread_id != state['thread_id']
                    or getattr(self.client, 'closed', False)):
                state.update(ready=False, status='Waiting for Aura to finish on the PC…')
            return state

    def prepare(self, device, request_id):
        with self.lock:
            key = device, request_id
            if self.request != key:
                if self.request and self.clock() < self.expires:
                    raise ChatError('Another phone is already waiting for this conversation.')
                self.request, self.target = key, None
            self.expires = self.clock() + 15
            state = self.state()
            self.target = (self.client, state['thread_id'], state['revision']) if state['ready'] else None
            return {'ready': state['ready'], 'status': state['status']}

    def take(self, device, request_id):
        with self.lock:
            if self.request != (device, request_id) or self.clock() >= self.expires:
                raise ChatError('Prepare the current conversation before starting the phone call.')
            state = self.state()
            if not state['ready'] or self.target != (self.client, state['thread_id'], state['revision']):
                return None
            self.expires = self.clock() + 75
            return self.client, self.thread_id

    def cancel(self, device, request_id):
        with self.lock:
            if self.request == (device, request_id):
                self.request = self.target = None
