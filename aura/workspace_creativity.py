"""Persistent creative direction, local session admission and append-only revisions."""
from __future__ import annotations

import hashlib
import json
import time
import uuid

from .core import AuraError
from .continuity import _text
from .workspace import now
from .creative_character import ABILITIES, SKILLS, roll_attributes


DEFAULTS = dict(enabled=False, idle_minutes=5, interval_minutes=30, daily_limit=6,
                appearance_enabled=True, revision=0)
INTENTS = ("free", "personal", "shared")
PALETTES = ("midnight", "forest", "dusk", "amber")
OBJECTS = ("books", "plants", "stars", "music")
COLLECTION = {"books": ("Little library", 0), "plants": ("Moonleaf plant", 10),
              "stars": ("Star map", 15), "music": ("Listening corner", 20)}
STYLE_SEEDS = {
    "@original": "Gothic details, violet accents, cyberpunk cityscapes, expressive dark fashion",
    "@illustrated": "Dark fantasy, futuristic adventure, violet accents",
    "@catgirl": "Playful creature-inspired fantasy, curiosity, cozy spaces",
}


class CreativityStore:
    def __init__(self, workspace):
        self.workspace = workspace
        with workspace.connection() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS creativity_settings (id INTEGER PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS creative_interests (id TEXT PRIMARY KEY, topic TEXT NOT NULL,
                    origin TEXT NOT NULL, note TEXT NOT NULL, source TEXT NOT NULL, updated TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS creative_styles (model TEXT PRIMARY KEY, description TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS creative_feedback (project_id TEXT PRIMARY KEY, liked INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS creative_runs (id TEXT PRIMARY KEY, autonomous INTEGER NOT NULL,
                    intent TEXT NOT NULL, started REAL NOT NULL, expires REAL NOT NULL, status TEXT NOT NULL,
                    project_id TEXT NOT NULL, message TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS creative_room (id INTEGER PRIMARY KEY, palette TEXT NOT NULL,
                    object TEXT NOT NULL, note TEXT NOT NULL);
                INSERT OR IGNORE INTO creative_room VALUES(1,'midnight','books','A quiet corner for making things.');
                CREATE TABLE IF NOT EXISTS creative_wallet (id INTEGER PRIMARY KEY, xp INTEGER NOT NULL, coins INTEGER NOT NULL);
                INSERT OR IGNORE INTO creative_wallet VALUES(1,0,0);
                CREATE TABLE IF NOT EXISTS creative_collection (item TEXT PRIMARY KEY, acquired TEXT NOT NULL, source TEXT NOT NULL);
                INSERT OR IGNORE INTO creative_collection VALUES('books','','Starter studio');
                CREATE TABLE IF NOT EXISTS creative_skills (id TEXT PRIMARY KEY, name TEXT NOT NULL, points INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS creative_practice (run_id TEXT PRIMARY KEY, skill_id TEXT NOT NULL,
                    project_id TEXT NOT NULL, revision INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS creative_attributes (ability TEXT PRIMARY KEY, dice TEXT NOT NULL, score INTEGER NOT NULL);
            """)
            db.execute("BEGIN IMMEDIATE")
            run_columns = {r["name"] for r in db.execute("PRAGMA table_info(creative_runs)")}
            for name, definition in (("activity", "TEXT NOT NULL DEFAULT ''"), ("rest_until", "REAL NOT NULL DEFAULT 0")):
                if name not in run_columns:
                    db.execute(f"ALTER TABLE creative_runs ADD COLUMN {name} {definition}")
            if "ability" not in {r["name"] for r in db.execute("PRAGMA table_info(creative_skills)")}:
                db.execute("ALTER TABLE creative_skills ADD COLUMN ability TEXT NOT NULL DEFAULT 'Intelligence'")
            if not db.execute("SELECT 1 FROM creative_attributes").fetchone():
                for row in roll_attributes():
                    db.execute("INSERT INTO creative_attributes VALUES(?,?,?)", (row["ability"], json.dumps(row["dice"]), row["score"]))
                for ability, names in SKILLS.items():
                    for name in names:
                        self._skill(db, name, ability)
            db.execute("INSERT OR IGNORE INTO creativity_settings VALUES(1,?)", (json.dumps(DEFAULTS),))

    @staticmethod
    def _settings(db):
        return {**DEFAULTS, **json.loads(db.execute("SELECT value FROM creativity_settings WHERE id=1").fetchone()[0])}

    def settings(self):
        with self.workspace.connection() as db:
            return self._settings(db)

    def configure(self, enabled, idle_minutes=5, interval_minutes=30, daily_limit=6, appearance_enabled=True):
        if type(enabled) is not bool or type(appearance_enabled) is not bool:
            raise AuraError("Choose whether idle creativity and appearance seeds are enabled.")
        for value, low, high in ((idle_minutes, 1, 120), (interval_minutes, 5, 1440), (daily_limit, 1, 24)):
            if type(value) is not int or not low <= value <= high:
                raise AuraError("Use 1–120 idle minutes, 5–1440 minutes between sessions, and 1–24 sessions per day.")
        with self.workspace.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            options = self.workspace._settings(db)
            if enabled and (not options["enabled"] or not options["local_model"]):
                raise AuraError("Enable the workspace and choose an installed local model first.")
            value = dict(enabled=enabled, idle_minutes=idle_minutes, interval_minutes=interval_minutes,
                         daily_limit=daily_limit, appearance_enabled=appearance_enabled,
                         revision=self._settings(db)["revision"] + 1)
            db.execute("UPDATE creativity_settings SET value=? WHERE id=1", (json.dumps(value),))

    @staticmethod
    def _interest(db, topic, origin, note, source):
        topic = _text(topic, "Interest", 100)
        note = _text(note, "Interest note", 700, empty=True)
        source = _text(source, "Interest source", 300)
        if origin not in ("user", "aura", "seed"):
            raise AuraError("Choose user, Aura or a creative seed as the source.")
        key = hashlib.sha256((origin + ":" + topic.casefold()).encode()).hexdigest()[:24]
        old = db.execute("SELECT id FROM creative_interests WHERE id=?", (key,)).fetchone()
        if not old and db.execute("SELECT count(*) FROM creative_interests").fetchone()[0] >= 100:
            raise AuraError("The notebook has 100 interests. Remove an old one before adding another.")
        db.execute("INSERT OR REPLACE INTO creative_interests VALUES(?,?,?,?,?,?)",
                   (key, topic, origin, note, source, now()))
        return key

    def add_interest(self, topic, origin, note, source):
        with self.workspace.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            self.workspace._access(db, write=True)
            return self._interest(db, topic, origin, note, source)

    def interests(self):
        with self.workspace.connection() as db:
            return [dict(r) for r in db.execute("SELECT * FROM creative_interests ORDER BY updated DESC")]

    def remove_interest(self, interest_id):
        with self.workspace.connection() as db:
            db.execute("DELETE FROM creative_interests WHERE id=?", (interest_id,))

    def style(self):
        from .model_library import ModelLibrary
        library = ModelLibrary(self.workspace.profile)
        key = library.selected or "@classic"
        label = next((label for value, label in library.entries() if value == library.selected), key)
        with self.workspace.connection() as db:
            row = db.execute("SELECT description FROM creative_styles WHERE model=?", (key,)).fetchone()
        return dict(model=key, label=label, description=row[0] if row else STYLE_SEEDS.get(key, ""))

    def set_style(self, model, description):
        description = _text(description, "Visual themes", 700, empty=True)
        model = _text(model, "Model", 120)
        with self.workspace.connection() as db:
            db.execute("INSERT OR REPLACE INTO creative_styles VALUES(?,?)", (model, description))

    def feedback(self, project_id, liked):
        self.workspace.read_project(project_id)
        with self.workspace.connection() as db:
            db.execute("INSERT OR REPLACE INTO creative_feedback VALUES(?,?)", (project_id, bool(liked)))

    def claim(self, autonomous, timestamp=None):
        stamp = time.time() if timestamp is None else timestamp
        with self.workspace.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            self.workspace._access(db, write=True)
            options = self._settings(db)
            if db.execute("SELECT 1 FROM creative_runs WHERE status='running' AND expires>?", (stamp,)).fetchone():
                raise AuraError("A creative session is already running for this workspace.")
            db.execute("UPDATE creative_runs SET status='interrupted',message='The previous process ended.' WHERE status='running' AND expires<=?", (stamp,))
            intent = "invited"
            if autonomous:
                if not options["enabled"]:
                    raise AuraError("Idle creativity is turned off.")
                rows = db.execute("SELECT started FROM creative_runs WHERE autonomous=1 ORDER BY started DESC").fetchall()
                if rows and stamp - rows[0][0] < options["interval_minutes"] * 60:
                    raise AuraError("Resting between creative sessions.")
                if sum(r[0] > stamp - 86400 for r in rows) >= options["daily_limit"]:
                    raise AuraError("The local creative allowance for the last 24 hours is used.")
                intent = INTENTS[len(rows) % len(INTENTS)]
            run_id = uuid.uuid4().hex
            if autonomous and db.execute("SELECT 1 FROM creative_runs WHERE status='resting' AND rest_until>?", (stamp,)).fetchone():
                raise AuraError("Resting by choice before the next local studio session.")
            db.execute("INSERT INTO creative_runs(id,autonomous,intent,started,expires,status,project_id,message) VALUES(?,?,?,?,?,'running','','')",
                       (run_id, autonomous, intent, stamp, stamp + 600))
            return dict(id=run_id, intent=intent, revision=options["revision"], autonomous=autonomous)

    def finish(self, run_id, status, message=""):
        with self.workspace.connection() as db:
            db.execute("UPDATE creative_runs SET status=?,message=?,expires=0 WHERE id=? AND status='running'",
                       (status, str(message)[:700], run_id))

    def recent(self):
        with self.workspace.connection() as db:
            return [dict(r) for r in db.execute("SELECT * FROM creative_runs ORDER BY started DESC LIMIT 30")]

    def save_rest(self, run, note, minutes, cancel, cloud=False):
        """Commit a no-work decision with the same revocation checks as a draft."""
        from .core import Store
        owner = Store(self.workspace.profile)
        with owner.connection() as owner_db:
            owner_db.execute("BEGIN IMMEDIATE")
            if cancel.is_set() or owner._state(owner_db)["paused"]:
                raise AuraError("Stopped; the rest decision was not saved.")
            with self.workspace.connection() as db:
                db.execute("BEGIN IMMEDIATE")
                options, config = self.workspace._settings(db), self._settings(db)
                lease = db.execute("SELECT * FROM creative_runs WHERE id=?", (run["id"],)).fetchone()
                if not options["enabled"] or cloud and not options["sharing"]:
                    raise AuraError("Workspace access changed; the session stopped.")
                if not lease or lease["status"] != "running" or lease["expires"] <= time.time():
                    raise AuraError("The creative session expired or the workspace was reset.")
                if run["autonomous"] and (not config["enabled"] or config["revision"] != run["revision"]):
                    raise AuraError("Idle creativity settings changed; the session stopped.")
                db.execute("UPDATE creative_runs SET status='resting',activity='rest',message=?,rest_until=?,expires=0 WHERE id=?",
                           (note[:700], time.time() + minutes * 60, run["id"]))
        return None

    def context(self, intent):
        # A free session is genuinely unseeded: no tastes, appearance, liked work or old drafts.
        projects = self.workspace.projects()
        data = {"direction": intent, "existing_titles": [p["title"][:80] for p in projects[:20]],
                "recent_activity_types": [r.get("activity") or r["status"] for r in self.recent() if r["status"] != "running"][:5],
                "studio": self.inventory(),
                "practice_areas": [s for s in self.skills() if s["points"] or s["sessions"]][:10] if intent != "free" else [],
                "starting_attributes": self.attributes() if intent != "free" else [],
                "known_skill_names": [s["name"] for s in self.skills()],
                "freedom": "Preferences are suggestions, not requirements. Surprise us; different themes are welcome."}
        candidates = {}
        if intent != "free":
            origins = ("aura", "seed") if intent == "personal" else ("user",) if intent == "shared" else ("user", "aura", "seed")
            data["interests"] = [{"topic": i["topic"], "origin": i["origin"], "note": i["note"][:180]}
                                 for i in self.interests() if i["origin"] in origins][:6]
            with self.workspace.connection() as db:
                liked = {r[0] for r in db.execute("SELECT project_id FROM creative_feedback WHERE liked=1")}
            available = [p for p in projects if p["kind"] == "creative" and p["status"] in ("active", "idea")]
            if intent == "shared":
                available.sort(key=lambda p: p["id"] not in liked)
            snapshots = []
            for p in available[:2]:
                entries = self.workspace.read_project(p["id"])["entries"]
                latest = next((e for e in entries if e["kind"] == "draft"), None)
                candidates[p["id"]] = p
                snapshots.append({**{k: p[k][:200] for k in ("id", "title", "purpose", "next_step")},
                                  "latest_draft": latest["body"][:1800] if latest else "",
                                  "user_liked": p["id"] in liked if intent != "personal" else None})
            data["projects_to_continue_or_leave_alone"] = snapshots
            if self.settings()["appearance_enabled"] and intent != "shared":
                data["visual_inspiration"] = self.style()
                data["visual_inspiration_note"] = "Editable aesthetic seeds only, never evidence of anyone's personality, identity or sexuality."
        return data, candidates

    def save_draft(self, run, draft, candidates, provider, reference, cancel, cloud=False):
        from .core import Store
        owner = Store(self.workspace.profile)
        with owner.connection() as owner_db:
            owner_db.execute("BEGIN IMMEDIATE")
            if cancel.is_set() or owner._state(owner_db)["paused"]:
                raise AuraError("Stopped; the returned draft was not saved.")
            with self.workspace.connection() as db:
                db.execute("BEGIN IMMEDIATE")
                options = self.workspace._settings(db)
                config = self._settings(db)
                lease = db.execute("SELECT * FROM creative_runs WHERE id=?", (run["id"],)).fetchone()
                if not options["enabled"] or cloud and not options["sharing"]:
                    raise AuraError("Workspace access changed; the returned draft was not saved.")
                if not lease or lease["status"] != "running" or lease["expires"] <= time.time():
                    raise AuraError("The creative session expired or the workspace was reset.")
                if run["autonomous"] and (not config["enabled"] or config["revision"] != run["revision"]):
                    raise AuraError("Idle creativity settings changed; the session stopped.")
                project_id = draft.get("project_id", "")
                if project_id and project_id not in candidates:
                    raise AuraError("The model selected a project outside this session's context.")
                previous = db.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone() if project_id else None
                if project_id and (not previous or previous["revision"] != candidates[project_id]["revision"]):
                    raise AuraError("This project changed during generation; its saved work was preserved.")
                if not project_id:
                    if db.execute("SELECT count(*) FROM projects").fetchone()[0] >= 200:
                        raise AuraError("The workspace project limit has been reached.")
                    project_id = "creative-" + uuid.uuid4().hex[:16]
                if db.execute("SELECT count(*) FROM entries").fetchone()[0] > 9998:
                    raise AuraError("The workspace entry limit has been reached.")
                stamp, author = now(), "Aura via " + provider
                db.execute("INSERT OR REPLACE INTO projects VALUES(?,?,?,?,?,?,?,?,?,?)",
                    (project_id, previous["revision"] + 1 if previous else 1,
                     previous["title"] if previous else draft["title"], "creative",
                     previous["purpose"] if previous else draft["purpose"], draft["next_step"], "active", author,
                     previous["created"] if previous else stamp, stamp))
                note = ("Idle local session" if run["autonomous"] else "User-started creative session") + "; direction: " + run["intent"]
                note += ".\n" + draft.get("reflection", "") + "\nProvider receipt: " + reference
                for kind, title, body in (("draft", draft["draft_title"], draft["draft"]), ("journal", "Creative note", note)):
                    db.execute("INSERT INTO entries VALUES(?,?,?,?,?,?,?)",
                               (kind + "-" + uuid.uuid4().hex, project_id, kind, title, body, author, stamp))
                if draft.get("interest"):
                    self._interest(db, draft["interest"], "aura", draft.get("interest_reason", ""), "Project " + project_id)
                # Rewards are application-owned and awarded once in this commit, never model-supplied numbers.
                db.execute("UPDATE creative_wallet SET xp=xp+10,coins=coins+5 WHERE id=1")
                requested = draft.get("room_object")
                owned = {r[0] for r in db.execute("SELECT item FROM creative_collection")}
                if requested in COLLECTION and requested not in owned:
                    wallet = db.execute("SELECT xp,coins FROM creative_wallet WHERE id=1").fetchone()
                    _, price = COLLECTION[requested]
                    if wallet["coins"] >= price:
                        db.execute("UPDATE creative_wallet SET coins=coins-? WHERE id=1", (price,))
                        db.execute("INSERT INTO creative_collection VALUES(?,?,?)", (requested, stamp, "Creative session " + run["id"]))
                        owned.add(requested)
                area = draft.get("practice_area") or "Creative writing"
                skill_id = self._skill(db, area, draft.get("practice_ability") or "Charisma")
                db.execute("INSERT INTO creative_practice VALUES(?,?,?,?)",
                           (run["id"], skill_id, project_id, previous["revision"] + 1 if previous else 1))
                if draft.get("room_palette") in PALETTES and requested in owned:
                    db.execute("UPDATE creative_room SET palette=?,object=?,note=? WHERE id=1",
                               (draft["room_palette"], requested, draft.get("room_note", "")))
                db.execute("UPDATE creative_runs SET status='completed',project_id=?,message=?,activity=?,expires=0 WHERE id=?",
                           (project_id, draft.get("reflection", "")[:700], draft.get("activity", "revisit" if previous else "create"), run["id"]))
                return project_id

    def room(self):
        with self.workspace.connection() as db:
            return dict(db.execute("SELECT * FROM creative_room WHERE id=1").fetchone())

    def inventory(self):
        with self.workspace.connection() as db:
            wallet = dict(db.execute("SELECT xp,coins FROM creative_wallet WHERE id=1").fetchone())
            owned = [r[0] for r in db.execute("SELECT item FROM creative_collection")]
            spent = db.execute("SELECT coalesce(sum(points),0) FROM creative_skills").fetchone()[0]
        return {**wallet, "level": 1 + wallet["xp"] // 30, "owned": owned,
                "skill_points": wallet["xp"] // 30 - spent,
                "catalog": {key: {"name": v[0], "cost": v[1]} for key, v in COLLECTION.items()},
                "currency": "AuraCoin · local earned points, no monetary value", "reward": "10 XP and 5 AuraCoin per completed session"}

    @staticmethod
    def _skill(db, name, ability="Intelligence"):
        name = _text(name, "Practice area", 80)
        if ability not in ABILITIES:
            raise AuraError("Choose one of the six starting ability branches.")
        key = hashlib.sha256(name.casefold().encode()).hexdigest()[:24]
        if not db.execute("SELECT 1 FROM creative_skills WHERE id=?", (key,)).fetchone():
            if db.execute("SELECT count(*) FROM creative_skills").fetchone()[0] >= 64:
                raise AuraError("The notebook has 64 practice areas. Reuse an existing area.")
            db.execute("INSERT INTO creative_skills(id,name,points,ability) VALUES(?,?,0,?)", (key, name, ability))
        return key

    def skills(self):
        with self.workspace.connection() as db:
            return [dict(r) for r in db.execute("""SELECT s.id,s.name,s.points,s.ability,
                count(p.run_id) AS sessions, count(DISTINCT p.project_id) AS projects,
                coalesce(sum(p.revision>1),0) AS revisions,
                count(DISTINCT CASE WHEN f.liked=1 THEN p.project_id END) AS liked_projects
                FROM creative_skills s LEFT JOIN creative_practice p ON p.skill_id=s.id
                LEFT JOIN creative_feedback f ON f.project_id=p.project_id
                GROUP BY s.id ORDER BY s.points DESC, sessions DESC, s.name""")]

    def attributes(self):
        with self.workspace.connection() as db:
            rows = {r["ability"]: dict(r) for r in db.execute("SELECT * FROM creative_attributes")}
        return [dict(ability=a, dice=json.loads(rows[a]["dice"]), score=rows[a]["score"],
                     modifier=(rows[a]["score"] - 10) // 2) for a in ABILITIES if a in rows]

    def allocate(self, skill_id, delta=1):
        if delta not in (-1, 1):
            raise AuraError("Assign or return one skill point at a time.")
        with self.workspace.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT points FROM creative_skills WHERE id=?", (skill_id,)).fetchone()
            if row is None:
                raise AuraError("Choose a practice area from her saved work.")
            earned = db.execute("SELECT xp/30 FROM creative_wallet WHERE id=1").fetchone()[0]
            spent = db.execute("SELECT coalesce(sum(points),0) FROM creative_skills").fetchone()[0]
            if delta > 0 and spent >= earned:
                raise AuraError("There are no unspent skill points yet. Every 30 XP earns one.")
            if delta < 0 and row["points"] == 0:
                raise AuraError("No points are assigned to this area.")
            db.execute("UPDATE creative_skills SET points=points+? WHERE id=?", (delta, skill_id))

    def export(self, db=None):
        if db is not None:
            return {table: [dict(r) for r in db.execute("SELECT * FROM " + table)] for table in
                    ("creativity_settings", "creative_interests", "creative_styles", "creative_feedback", "creative_runs", "creative_room",
                     "creative_wallet", "creative_collection", "creative_skills", "creative_practice", "creative_attributes")}
        with self.workspace.connection() as db:
            db.execute("BEGIN")
            return self.export(db)

    @staticmethod
    def reset(db):
        for table in ("creative_interests", "creative_styles", "creative_feedback", "creative_runs", "creative_skills", "creative_practice", "creative_attributes"):
            db.execute("DELETE FROM " + table)
        db.execute("UPDATE creativity_settings SET value=? WHERE id=1", (json.dumps(DEFAULTS),))
        db.execute("UPDATE creative_room SET palette='midnight',object='books',note='A quiet corner for making things.' WHERE id=1")
        db.execute("UPDATE creative_wallet SET xp=0,coins=0 WHERE id=1")
        db.execute("DELETE FROM creative_collection")
        db.execute("INSERT INTO creative_collection VALUES('books','','Starter studio')")
