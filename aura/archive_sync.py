"""Keep Aura's archive current from visible local app history, without changing originals."""
import json
import os
from pathlib import Path
import threading

from .archive import ArchiveStore, now
from .archive_import import import_codex
from .core import Store, AuraError


class ArchiveSync:
    def __init__(self, profile, home=None):
        self.store = Store(profile)
        self.archive = ArchiveStore(profile)
        self.home = Path(home or os.environ.get("CODEX_HOME", Path.home() / ".codex"))
        self.stopped = threading.Event()
        self.thread = None

    def settings(self):
        with self.archive.connection() as db:
            row = db.execute("SELECT enabled,last_success,error FROM sync_state WHERE id=1").fetchone()
            return {"enabled": bool(row[0]), "last_success": row[1], "error": row[2]}

    def configure(self, enabled):
        if type(enabled) is not bool:
            raise AuraError("Choose whether to sync local history.")
        with self.store.connection() as profile:
            profile.execute("BEGIN IMMEDIATE")
            with self.archive.connection() as db:
                if enabled:
                    self.archive._allow(db)
                db.execute("UPDATE sync_state SET enabled=?,error='' WHERE id=1", (enabled,))

    def check(self):
        if self.stopped.is_set() or self.store.read()["paused"] or not self.settings()["enabled"] or not self.archive.settings()["enabled"]:
            raise AuraError("Local history sync is paused or off.")

    def run_once(self):
        self.check()
        with self.archive.connection() as db:
            cache = json.loads(db.execute("SELECT fingerprints FROM sync_state WHERE id=1").fetchone()[0])
        owner = self
        class GuardedArchive:
            def put(self, *args, **kwargs):
                # Hold the profile lock only for each short write so Pause can interrupt imports.
                with owner.store.connection() as profile:
                    profile.execute("BEGIN IMMEDIATE")
                    if owner.stopped.is_set() or owner.store._state(profile)["paused"] or not owner.settings()["enabled"]:
                        raise AuraError("Local history sync is paused or off.")
                    return owner.archive.put(*args, **kwargs)
        result = import_codex(GuardedArchive(), self.home, fingerprints=cache, check=self.check)
        self.check()
        with self.archive.connection() as db:
            db.execute("UPDATE sync_state SET fingerprints=?,last_success=?,error='' WHERE id=1", (json.dumps(cache), now()))
        return result

    def start(self, interval=60):
        if self.thread and self.thread.is_alive():
            return
        def run():
            while not self.stopped.is_set():
                try:
                    self.check()
                except AuraError:
                    pass
                else:
                    try:
                        self.run_once()
                    except Exception as exc:
                        try:
                            self.check()
                            with self.archive.connection() as db:
                                db.execute("UPDATE sync_state SET error=? WHERE id=1", (str(exc)[:300],))
                        except Exception:
                            pass
                if self.stopped.wait(interval):
                    break
        self.thread = threading.Thread(target=run, name="Aura local history sync", daemon=True)
        self.thread.start()

    def close(self):
        self.stopped.set()
