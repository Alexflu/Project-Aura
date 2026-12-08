"""Private creative studio, saved work, interests and a user-directed character sheet."""
from __future__ import annotations

import time
import tkinter as tk
from tkinter import ttk

from PIL import Image, ImageTk

from .core import Store, AuraError
from .creative_character import ABILITIES
from .model_library import ModelLibrary
from .studio_activity import StudioMotion, session_activity
from .workspace_gallery import history, read_draft
from .workspace_creativity import CreativityStore, COLLECTION


class StudioRoom(tk.Canvas):
    COLORS = {"midnight": ("#141526", "#242138", "#b49be3"),
              "forest": ("#142323", "#233a32", "#93c5a7"),
              "dusk": ("#292035", "#493249", "#e6a7b4"),
              "amber": ("#292222", "#453730", "#e3bd83")}

    def __init__(self, parent, profile):
        super().__init__(parent, height=275, highlightthickness=0, bg="#141526")
        self.profile = profile
        self.companion = StudioMotion()
        self.activity = ("free", "A little time in her own space", "window")
        self.position = None
        self.key = self.scene_key = self.photo_key = None
        self.model = None
        self.fallback = None
        self.room = dict(palette="midnight", object="books", note="A quiet corner for making things.")
        self.paused = self.reduced = self.working = False
        self.last = time.monotonic()
        self.job = self.after(100, self.animate)
        self.bind("<Destroy>", self.close)

    def update_state(self, room, working, activity=None):
        self.room, self.working = room, working
        self.activity = activity or (("working", "Choosing an activity or making a draft", "desk") if working else
                                     ("free", "A little time in her own space", "window"))
        state = Store(self.profile).read()
        self.paused, self.reduced = state["paused"], state["reduced_motion"]
        library = ModelLibrary(self.profile)
        if self.key != (library.selected or "@classic") or self.model is None:
            self.model = library.restore()
            self.key = library.selected or "@classic"
            if self.fallback:
                self.fallback.model = self.model
            self.photo_key = None
        if self.fallback:
            self.fallback.paused, self.fallback.reduced = self.paused, self.reduced

    def draw_room(self, w, h):
        wall, floor, accent = self.COLORS[self.room["palette"]]
        self.configure(bg=wall)
        self.delete("scene")
        ground = h - 35
        self.create_rectangle(0, ground, w, h, fill=floor, outline="", tags="scene")
        self.create_line(0, ground, w, ground, fill=accent, tags="scene")
        # A tall window, a moon and distant rooftops.
        x = w - 145
        self.create_rectangle(x, 26, w - 24, ground - 50, outline=accent, width=2, tags="scene")
        self.create_oval(x + 58, 44, x + 89, 75, fill=accent, outline="", tags="scene")
        for i, height in enumerate((38, 66, 44, 80, 49)):
            self.create_rectangle(x + 6 + i * 21, ground - 55 - height, x + 23 + i * 21, ground - 53,
                                  fill=floor, outline="", tags="scene")
        self.create_line(x + 60, 26, x + 60, ground - 50, fill=accent, tags="scene")
        self.create_oval(180, ground - 12, max(230, w - 185), ground + 14, fill=floor, outline=accent, tags="scene")
        self.create_oval(w * .56 - 65, ground - 18, w * .56 + 65, ground + 3,
                         fill=floor, outline=accent, width=2, tags="scene")
        # Desk and the currently chosen collection item.
        self.create_rectangle(23, ground - 55, 164, ground - 46, fill=accent, outline="", tags="scene")
        for leg in (32, 148):
            self.create_rectangle(leg, ground - 46, leg + 5, ground, fill=accent, outline="", tags="scene")
        item = self.room["object"]
        if item == "books":
            for i, color in enumerate((accent, "#7b91b6", "#c2ac86")):
                self.create_rectangle(38 + i * 29, ground - 88 - i * 4, 61 + i * 29, ground - 56,
                                      fill=color, outline="", tags="scene")
        elif item == "plants":
            self.create_polygon(64, ground - 77, 112, ground - 77, 104, ground - 56, 73, ground - 56,
                                fill=accent, tags="scene")
            for dx, dy in ((-15, -110), (10, -119), (0, -98)):
                self.create_line(88, ground - 77, 88 + dx, ground + dy, fill="#87b89b", width=3, tags="scene")
                self.create_oval(71 + dx, ground + dy - 9, 95 + dx, ground + dy + 5,
                                 fill="#87b89b", outline="", tags="scene")
        elif item == "stars":
            self.create_rectangle(43, ground - 137, 139, ground - 63, fill=floor, outline=accent, tags="scene")
            dots = ((54, -118), (79, -92), (107, -125), (126, -79))
            self.create_line(*[v for dx, dy in dots for v in (dx, ground + dy)], fill=accent, tags="scene")
            for dx, dy in dots:
                self.create_oval(dx-3, ground+dy-3, dx+3, ground+dy+3, fill=accent, outline="", tags="scene")
        else:
            self.create_rectangle(40, ground - 100, 139, ground - 57, fill=floor, outline=accent, tags="scene")
            self.create_oval(69, ground - 95, 106, ground - 60, outline=accent, width=2, tags="scene")
            self.create_line(128, ground - 94, 100, ground - 80, fill=accent, width=3, tags="scene")
        self.create_text(22, 20, anchor="nw", text="AURA'S STUDIO", fill=accent, font=("Segoe UI", 10, "bold"), tags="scene")
        self.tag_lower("scene")

    def animate(self):
        if not self.winfo_exists():
            return
        now = time.monotonic()
        dt, self.last = min(.1, now - self.last), now
        if self.winfo_viewable():
            w, h = self.winfo_width(), self.winfo_height()
            scene = (w, h, self.room["palette"], self.room["object"])
            if scene != self.scene_key:
                self.draw_room(w, h)
                self.scene_key = scene
            if getattr(self.model, "sprite", False):
                if self.fallback:
                    self.fallback.destroy()
                    self.fallback = None
                pose = self.companion.step(dt, self.position or (w / 2 - 65, h - 202),
                    (w, h), self.activity, paused=self.paused, reduced=self.reduced)
                self.position = (pose.x, pose.y)
                frame_key, frame = self.model.frame(pose.state, pose.elapsed, pose.gaze)
                key = (self.key, frame_key)
                if key != self.photo_key:
                    self.photo = ImageTk.PhotoImage(frame.resize((154, 167), Image.Resampling.LANCZOS), master=self)
                    self.photo_key = key
                if not self.find_withtag("character"):
                    self.create_image(0, 0, anchor="nw", tags="character")
                self.itemconfigure("character", image=self.photo)
                self.coords("character", pose.x, pose.y)
                self.tag_raise("character")
            elif self.model is not None or self.key == "@classic":
                self.delete("character")
                if not self.fallback:
                    from .shell import Avatar
                    self.fallback = Avatar(self, Store(self.profile).read()["look"], width=180, height=210)
                    self.fallback.model = self.model
                    self.create_window(w / 2, h - 35, window=self.fallback, anchor="s", tags="fallback")
            label = "Paused" if self.paused else (self.companion.label if getattr(self.model, "sprite", False) else self.activity[1])
            self.delete("caption")
            self.create_text(w / 2, h - 14, text=label[:150], fill="#ece5f4", font=("Segoe UI", 10), tags="caption")
        self.job = self.after(80 if self.paused or self.reduced else 50, self.animate)

    def close(self, event=None):
        if event is not None and event.widget is not self:
            return
        if self.job:
            self.after_cancel(self.job)
            self.job = None


class ShowcaseView(ttk.Frame):
    def __init__(self, parent, panel):
        super().__init__(parent, padding=12)
        self.panel, self.store = panel, CreativityStore(panel.store)
        self.signature = None
        self.room = StudioRoom(self, panel.profile)
        self.room.pack(fill="x")
        self.caption = ttk.Label(self, wraplength=870)
        self.caption.pack(anchor="w", pady=(6, 8))
        body = ttk.Panedwindow(self, orient="horizontal")
        body.pack(fill="both", expand=True)
        left, right = ttk.Frame(body), ttk.Frame(body)
        body.add(left, weight=1)
        body.add(right, weight=3)
        ttk.Label(left, text="PROJECT GALLERY", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 5))
        self.search = tk.StringVar()
        ttk.Entry(left, textvariable=self.search).pack(fill="x", pady=(0, 5))
        self.search.trace_add("write", lambda *_: self.filter_changed())
        self.filter = ttk.Combobox(left, state="readonly", values=("All projects", "Active", "Resting", "Favorites"))
        self.filter.set("All projects")
        self.filter.pack(fill="x", pady=(0, 5))
        self.filter.bind("<<ComboboxSelected>>", lambda _: self.filter_changed())
        self.projects = ttk.Treeview(left, show="tree", height=7, selectmode="browse")
        scroll = ttk.Scrollbar(left, command=self.projects.yview)
        self.projects.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.projects.pack(fill="both", expand=True)
        self.projects.bind("<<TreeviewSelect>>", lambda _: self.read())
        self.detail = ttk.Label(right, wraplength=650, font=("Segoe UI", 10))
        self.detail.pack(anchor="w", pady=(0, 6), padx=8)
        controls = ttk.Frame(right)
        controls.pack(fill="x", padx=8)
        self.versions = ttk.Combobox(controls, state="readonly")
        self.versions.pack(side="left", fill="x", expand=True)
        self.versions.bind("<<ComboboxSelected>>", lambda _: self.show_draft())
        self.compare = tk.BooleanVar(value=False)
        ttk.Checkbutton(controls, text="Compare with earlier draft", variable=self.compare, command=self.show_draft).pack(side="left")
        self.draft_rows = []
        self.read_id = None
        self.draft = panel.editor(right, "Saved draft", 10)
        row = ttk.Frame(self)
        row.pack(fill="x", pady=(8, 0))
        for label, action in (("Keep exploring this", self.like), ("Let this rest", self.rest), ("Resume project", self.resume), ("Open journal", self.open)):
            ttk.Button(row, text=label, command=lambda f=action: panel.safe(f)).pack(side="left", padx=(0, 6))
        self.summary = ttk.Label(self)
        self.summary.pack(anchor="w", pady=(6, 0))

    def selected(self):
        chosen = self.projects.selection()
        if not chosen:
            raise AuraError("Choose a saved project first.")
        return chosen[0]

    def read(self):
        if not self.projects.selection():
            return
        data = self.panel.store.read_project(self.selected())
        p = data["project"]
        previous = self.versions.current()
        previous_id = self.draft_rows[previous]["id"] if 0 <= previous < len(self.draft_rows) else None
        self.draft_rows = history(self.panel.store, p["id"])
        self.detail.configure(text=p["title"] + " · " + p["status"] + "\n" + p["purpose"][:220] +
                              ("\nNext possibility: " + p["next_step"][:180] if p["next_step"] else ""))
        count = len(self.draft_rows)
        self.versions.configure(values=[f"Draft {count-i} · {r['created'][:16].replace('T', ' ')} · {r['title']}" for i, r in enumerate(self.draft_rows)])
        if count:
            selected = next((i for i, r in enumerate(self.draft_rows) if r["id"] == previous_id), 0) if self.read_id == p["id"] and previous > 0 else 0
            self.versions.current(selected)
        else:
            self.versions.set("")
        self.read_id = p["id"]
        self.show_draft()

    def show_draft(self):
        index = self.versions.current()
        text = read_draft(self.panel.store, self.selected(), self.draft_rows[index]["id"], self.compare.get()) if 0 <= index < len(self.draft_rows) else "No saved draft yet. Ideas and creative notes are in the journal."
        self.panel.put(self.draft, text, readonly=True)

    def filter_changed(self):
        self.signature = None
        self.refresh()

    def like(self):
        self.store.feedback(self.selected(), True)
        self.refresh()
        self.panel.message.set("Kept as something you like. It can inspire her shared sessions; she still has room to explore.")

    def rest(self):
        p = self.panel.store.read_project(self.selected())["project"]
        self.panel.store.save_project(p["id"], p["title"], p["kind"], p["purpose"], p["next_step"], "resting", p["revision"])
        self.panel.message.set("This project is resting. Its drafts are kept and it will not be selected for continuation.")
        self.refresh()

    def open(self):
        self.panel.refresh_projects(self.selected())
        self.panel.tabs.select(self.panel.shelf)

    def resume(self):
        p = self.panel.store.read_project(self.selected())["project"]
        self.panel.store.save_project(p["id"], p["title"], p["kind"], p["purpose"], p["next_step"], "active", p["revision"])
        self.panel.message.set("Available for future sessions again. She can choose to revisit it or do something else.")
        self.refresh()

    def refresh(self):
        rows = self.panel.store.projects()
        with self.panel.store.connection() as db:
            entries = tuple(db.execute("SELECT count(*),max(created) FROM entries").fetchone())
            liked = {r[0] for r in db.execute("SELECT project_id FROM creative_feedback WHERE liked=1")}
            counts = dict(db.execute("SELECT project_id,count(*) FROM entries WHERE kind='draft' GROUP BY project_id"))
        query, mode = self.search.get().casefold().strip(), self.filter.get()
        rows = [p for p in rows if (not query or query in (p["title"] + " " + p["purpose"]).casefold()) and
                (mode == "All projects" or mode == "Favorites" and p["id"] in liked or
                 mode == "Resting" and p["status"] == "resting" or mode == "Active" and p["status"] in ("active", "idea"))]
        signature = (tuple((p["id"], p["revision"], p["updated"]) for p in rows), entries, frozenset(liked))
        if signature != self.signature:
            chosen = self.projects.selection()
            self.projects.delete(*self.projects.get_children())
            for p in rows:
                self.projects.insert("", "end", iid=p["id"], text=("♥ " if p["id"] in liked else "") + p["title"] +
                                     f" · {counts.get(p['id'], 0)} drafts" + (" · resting" if p["status"] == "resting" else ""))
            selected = chosen[0] if chosen and chosen[0] in {p["id"] for p in rows} else rows[0]["id"] if rows else None
            if selected:
                self.projects.selection_set(selected)
                self.read()
            else:
                self.detail.configure(text="No projects match this view.")
                self.draft_rows = []
                self.versions.configure(values=())
                self.versions.set("")
                self.panel.put(self.draft, "Her saved experiments will appear here. Try All projects or clear the search.", readonly=True)
            self.signature = signature
        room, recent = self.store.room(), self.store.recent()
        working = any(r["status"] == "running" and r["expires"] > time.time() for r in recent)
        activity = session_activity(recent, time.time())
        self.room.update_state(room, working, activity)
        inventory = self.store.inventory()
        self.caption.configure(text=(recent[0]["message"] if recent and recent[0]["status"] == "resting" else room["note"]))
        owned = ", ".join(COLLECTION[key][0] for key in inventory["owned"] if key in COLLECTION)
        self.summary.configure(text=f"Level {inventory['level']} · {inventory['xp']} XP · {inventory['skill_points']} unspent skill points · {inventory['coins']} AuraCoin\nCollection: {owned}")


class CreativeNotebook(ttk.Frame):
    def __init__(self, parent, panel):
        super().__init__(parent, padding=12)
        self.panel, self.store = panel, CreativityStore(panel.store)
        tabs = ttk.Notebook(self)
        tabs.pack(fill="both", expand=True)
        self.skills_page, self.tastes_page, self.idle_page = [ttk.Frame(tabs, padding=12) for _ in range(3)]
        for name, page in (("Character & practice", self.skills_page), ("Interests & inspiration", self.tastes_page), ("Idle sessions", self.idle_page)):
            tabs.add(page, text=name)
        self.build_skills()
        self.build_tastes()
        self.build_idle()
        self.last_signature = None

    def build_skills(self):
        self.progress = ttk.Label(self.skills_page, font=("Segoe UI", 12, "bold"))
        self.progress.pack(anchor="w", pady=(0, 8))
        self.rolls = ttk.Label(self.skills_page, wraplength=830)
        self.rolls.pack(anchor="w", pady=(0, 8))
        self.skill_tree = ttk.Treeview(self.skills_page, columns=("points", "work", "revisions", "liked"), height=13)
        self.skill_tree.heading("#0", text="Ability branches & emerging specialties")
        self.skill_tree.column("#0", width=290)
        for key, label in (("points", "Focus points"), ("work", "Sessions"), ("revisions", "Revisions"), ("liked", "Liked projects")):
            self.skill_tree.heading(key, text=label)
            self.skill_tree.column(key, width=95, anchor="center")
        self.skill_tree.pack(fill="both", expand=True)
        row = ttk.Frame(self.skills_page)
        row.pack(fill="x", pady=8)
        for label, delta in (("Spend a skill point", 1), ("Return a skill point", -1)):
            ttk.Button(row, text=label, command=lambda d=delta: self.panel.safe(lambda: self.allocate(d))).pack(side="left", padx=(0, 8))
        ttk.Label(self.skills_page, text="You choose where points go. They guide practice; the work and your feedback show how it develops.\nStarting rolls are character flavor. Untested starting skills have no demonstrated practice yet.\nAuraCoin is earned studio currency for decorations, with no monetary value.", wraplength=850).pack(anchor="w")

    def allocate(self, delta):
        selected = self.skill_tree.selection()
        if not selected or selected[0] in ABILITIES:
            raise AuraError("Choose a skill beneath an ability branch.")
        self.store.allocate(selected[0], delta)
        self.refresh(force=True)

    def build_tastes(self):
        ttk.Label(self.tastes_page, text="Her interests, your interests, and visual inspiration stay distinct.", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 8))
        self.interests = ttk.Treeview(self.tastes_page, columns=("origin", "note"), height=7)
        for key, label in (("#0", "Theme"), ("origin", "Whose / source"), ("note", "Creative note")):
            self.interests.heading(key, text=label)
        self.interests.column("#0", width=180)
        self.interests.column("origin", width=100)
        self.interests.column("note", width=440)
        self.interests.pack(fill="both", expand=True)
        row = ttk.Frame(self.tastes_page)
        row.pack(fill="x", pady=8)
        self.topic = ttk.Entry(row)
        self.topic.pack(side="left", fill="x", expand=True)
        self.origin = ttk.Combobox(row, state="readonly", values=("Something I like", "A seed for Aura"), width=20)
        self.origin.current(0)
        self.origin.pack(side="left", padx=6)
        ttk.Button(row, text="Keep interest", command=lambda: self.panel.safe(self.add_interest)).pack(side="left")
        ttk.Button(self.tastes_page, text="Forget selected interest", command=lambda: self.panel.safe(self.forget_interest)).pack(anchor="w")
        self.style_model = self.store.style()
        ttk.Label(self.tastes_page, text="Visual starting themes · " + self.style_model["label"], wraplength=850).pack(anchor="w", pady=(18, 4))
        self.style = panel_editor = self.panel.editor(self.tastes_page, "Aesthetic cues she can use or depart from", 3)
        self.panel.put(panel_editor, self.style_model["description"])
        ttk.Button(self.tastes_page, text="Save visual themes", command=lambda: self.panel.safe(self.save_style)).pack(anchor="w", pady=6)
        ttk.Label(self.tastes_page, text="These describe an artistic direction, not what someone's clothing proves about their personality.", wraplength=850).pack(anchor="w")

    def add_interest(self):
        self.store.add_interest(self.topic.get(), "user" if self.origin.current() == 0 else "seed", "", "Added in the private notebook")
        self.topic.delete(0, "end")
        self.refresh(force=True)

    def forget_interest(self):
        selected = self.interests.selection()
        if selected:
            self.store.remove_interest(selected[0])
            self.refresh(force=True)

    def save_style(self):
        self.store.set_style(self.style_model["model"], self.style.get("1.0", "end-1c"))
        self.panel.message.set("Visual starting themes saved. Open exploration still ignores them.")

    def build_idle(self):
        options = self.store.settings()
        self.enabled = tk.BooleanVar(value=options["enabled"])
        self.appearance = tk.BooleanVar(value=options["appearance_enabled"])
        ttk.Checkbutton(self.idle_page, text="Let Aura make little projects locally while idle", variable=self.enabled).pack(anchor="w", pady=8)
        ttk.Label(self.idle_page, text="A repeating mix: open exploration → her interests → inspiration from yours.\nOne in three sessions leaves preferences and appearance seeds out. Any session can surprise you.", wraplength=850).pack(anchor="w", pady=8)
        self.numbers = {}
        for key, label, low, high in (("idle_minutes", "Begin after this many quiet minutes", 1, 120),
                                     ("interval_minutes", "Minutes between attempts", 5, 1440),
                                     ("daily_limit", "Maximum attempts in any 24 hours", 1, 24)):
            row = ttk.Frame(self.idle_page)
            row.pack(fill="x", pady=6)
            ttk.Label(row, text=label, width=42).pack(side="left")
            entry = ttk.Spinbox(row, from_=low, to=high, width=7)
            entry.set(options[key]); entry.pack(side="left")
            self.numbers[key] = entry
        ttk.Checkbutton(self.idle_page, text="Offer editable appearance themes in seeded sessions", variable=self.appearance).pack(anchor="w", pady=10)
        ttk.Button(self.idle_page, text="Save idle settings", command=lambda: self.panel.safe(self.configure)).pack(anchor="w", pady=8)
        ttk.Label(self.idle_page, text="Runs while Aura is open, using the installed local model. Chat, calls, activity, battery power and Pause take priority.\nEach session makes one short draft. Originals stay in the journal. Nothing is published.\nA stopped local request may finish computation before its connection closes; cancelled output is not saved.", wraplength=850).pack(anchor="w", pady=10)
        self.activity = self.panel.editor(self.idle_page, "Recent creative activity", 7)

    def configure(self):
        self.store.configure(self.enabled.get(), **{k: int(v.get()) for k, v in self.numbers.items()}, appearance_enabled=self.appearance.get())
        self.panel.message.set("Idle creativity settings saved. Autonomous sessions use only the local model.")

    def refresh(self, force=False):
        inventory, skills, interests, recent = self.store.inventory(), self.store.skills(), self.store.interests(), self.store.recent()
        signature = repr((inventory, skills, interests, recent))
        if signature == self.last_signature and not force:
            return
        self.last_signature = signature
        self.progress.configure(text=f"Level {inventory['level']} · {inventory['xp']} XP · {inventory['skill_points']} skill points to spend · {inventory['coins']} AuraCoin")
        rows = self.store.attributes()
        self.rolls.configure(text="Starting rolls · 4d6, lowest dropped\n" + "   |   ".join(f"{r['ability'][:3]} {r['score']} ({','.join(map(str,r['dice']))})" for r in rows))
        chosen = self.skill_tree.selection()
        expanded = {key for key in self.skill_tree.get_children() if self.skill_tree.item(key, "open")}
        self.skill_tree.delete(*self.skill_tree.get_children())
        for ability in ABILITIES:
            row = next((r for r in rows if r["ability"] == ability), None)
            self.skill_tree.insert("", "end", iid=ability, text=f"{ability} · {row['score']} ({row['modifier']:+d})" if row else ability,
                                   open=ability in expanded or (not expanded and ability in ("Intelligence", "Charisma")))
        for skill in skills:
            self.skill_tree.insert(skill["ability"], "end", iid=skill["id"], text=skill["name"],
                                  values=(skill["points"], skill["sessions"], skill["revisions"], skill["liked_projects"]))
        if chosen and self.skill_tree.exists(chosen[0]):
            self.skill_tree.selection_set(chosen[0])
        chosen = self.interests.selection()
        self.interests.delete(*self.interests.get_children())
        for interest in interests:
            self.interests.insert("", "end", iid=interest["id"], text=interest["topic"], values=(interest["origin"], interest["note"]))
        if chosen and self.interests.exists(chosen[0]):
            self.interests.selection_set(chosen[0])
        self.panel.put(self.activity, "\n\n".join(f"{r['intent']} · {r['status']}\n{r['message']}" for r in recent[:10]) or "No sessions yet.", readonly=True)
