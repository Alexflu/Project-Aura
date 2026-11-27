"""Separate clothing channel; never owns speech or the behavior snapshot."""
import json
import time
import uuid
from pathlib import Path
from aura.embodiment import write_snapshot


class WardrobeClient:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.pending = ''
        self.sent_at = 0
        self.error = ''

    def status(self):
        path = self.folder / 'wardrobe-status.json'
        try:
            if time.time() - path.stat().st_mtime > 2:
                return None
            data = json.loads(path.read_text(encoding='utf-8-sig'))
            if (not isinstance(data, dict) or data.get('version') != 1 or
                    data.get('outfit') not in ('stealth', 'mantle') or
                    type(data.get('available')) is not bool or
                    type(data.get('transitioning')) is not bool):
                return None
        except (OSError, ValueError):
            return None  # A partial native status must never disrupt audio.
        if self.pending and data.get('request_id') == self.pending:
            self.pending = ''
            self.error = data.get('error', '')
        elif self.pending and time.monotonic()-self.sent_at > 3:
            self.pending = ''
            self.error = 'Outfit request timed out. Try again.'
        return data

    def request(self, target, session):
        if target not in ('stealth', 'mantle') or not isinstance(session, str) or not session:
            raise ValueError('A known outfit and active session are required.')
        status = self.status()
        if (self.pending or not status or not status['available'] or
                status['transitioning'] or status.get('paused')):
            return False
        request_id = uuid.uuid4().hex
        write_snapshot(self.folder / 'wardrobe-request.json',
                       dict(version=1, id=request_id, session=session, target=target))
        self.pending = request_id
        self.sent_at = time.monotonic()
        self.error = ''
        return True
