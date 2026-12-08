"""Local review, search, import, export and forgetting for chats and personal notes."""
import json
import os
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import uuid

from .archive import ArchiveStore
from .archive_import import import_codex, import_chatgpt


class ArchivePanel:
    def __init__(self, parent, profile, on_settings=None):
        self.archive = ArchiveStore(profile)
        from .archive_sync import ArchiveSync
        self.sync = ArchiveSync(profile)
        self.on_settings = on_settings
        self.window = tk.Toplevel(parent)
        self.window.title("Aura · Chats & memories")
        self.window.geometry("900x800")
        self.window.minsize(760, 650)
        frame = ttk.Frame(self.window, padding=16)
        frame.pack(fill="both", expand=True)
        settings = self.archive.settings()
        self.enabled = tk.BooleanVar(value=settings["enabled"])
        self.sharing = tk.BooleanVar(value=settings["sharing"])
        self.sync_enabled = tk.BooleanVar(value=self.sync.settings()["enabled"])
        ttk.Checkbutton(frame, text="Keep Aura text and voice transcripts on this computer", variable=self.enabled).pack(anchor="w")
        ttk.Checkbutton(frame, text="Let Aura recall saved chats and memories", variable=self.sharing).pack(anchor="w")
        ttk.Checkbutton(frame, text="Automatically sync local ChatGPT / Codex history while Aura is open", variable=self.sync_enabled).pack(anchor="w")
        ttk.Label(frame, text="Pinned notes and requested excerpts go to the connected AI when recall is on. No raw audio is saved.\nTurning recall off stops new access; start a new chat to clear context already shared.", wraplength=850).pack(anchor="w", pady=6)
        ttk.Button(frame, text="Save settings", command=lambda: self.safe(self.configure)).pack(anchor="w")
        self.status = tk.StringVar()
        ttk.Label(frame, textvariable=self.status, wraplength=850).pack(anchor="w", pady=8)
        row = ttk.Frame(frame)
        row.pack(fill="x")
        self.query = ttk.Entry(row)
        self.query.pack(side="left", fill="x", expand=True)
        self.query.bind("<Return>", lambda _: self.safe(self.search))
        ttk.Button(row, text="Search", command=lambda: self.safe(self.search)).pack(side="left", padx=6)
        ttk.Button(row, text="Show all", command=lambda: self.safe(self.refresh)).pack(side="left")
        self.selector = ttk.Combobox(frame, state="readonly")
        self.selector.pack(fill="x", pady=8)
        self.selector.bind("<<ComboboxSelected>>", lambda _: self.safe(self.select))
        self.reference = tk.StringVar()
        ttk.Label(frame, textvariable=self.reference, wraplength=850).pack(anchor="w")
        self.title = ttk.Entry(frame)
        self.title.pack(fill="x", pady=6)
        editor = ttk.Frame(frame)
        editor.pack(fill="both", expand=True)
        self.text = tk.Text(editor, wrap="word", height=17, font=("Segoe UI", 10), undo=True)
        scroll = ttk.Scrollbar(editor, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)
        self.pinned = tk.BooleanVar()
        ttk.Checkbutton(frame, text="Include this personal note at the start of new chats and calls", variable=self.pinned).pack(anchor="w", pady=6)
        row = ttk.Frame(frame)
        row.pack(fill="x")
        ttk.Button(row, text="New personal note", command=self.new).pack(side="left")
        self.save_button = ttk.Button(row, text="Save note", command=lambda: self.safe(self.save))
        self.save_button.pack(side="left", padx=6)
        ttk.Button(row, text="Forget selected", command=lambda: self.safe(self.forget)).pack(side="left")
        self.more = ttk.Button(row, text="Next passages", command=lambda: self.safe(self.next_page))
        self.more.pack(side="right")
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=(12, 0))
        ttk.Button(row, text="Import local Codex history", command=lambda: self.background(
            lambda: import_codex(self.archive, Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))))).pack(side="left")
        ttk.Button(row, text="Import ChatGPT export…", command=self.import_export).pack(side="left", padx=6)
        ttk.Button(row, text="Export archive…", command=lambda: self.safe(self.export)).pack(side="left")
        ttk.Label(frame, text="Forgetting removes Aura's copy and blocks that source from being imported again.\nOriginal Codex/ChatGPT history, exports, and data already sent to a provider are separate.", wraplength=850).pack(anchor="w", pady=8)
        self.results = queue.Queue()
        self.working = False
        self.source_id = None
        self.offset = 0
        self.safe(self.refresh)
        self.window.after(150, self.poll)

    def safe(self, fn):
        try:
            return fn()
        except Exception as exc:
            messagebox.showerror("Aura chat memory", str(exc), parent=self.window)

    def configure(self):
        self.archive.configure(self.enabled.get(), self.sharing.get())
        self.sync.configure(self.sync_enabled.get() and self.enabled.get())
        self.sync_enabled.set(self.sync.settings()["enabled"])
        self.status.set("Saved. New context loads when you reconnect or start a call.")
        if self.on_settings:
            self.on_settings()

    def refresh(self):
        self.rows = self.archive.sources()
        self.selector.configure(values=[r["title"] + " · " + r["kind"] for r in self.rows])
        stats = self.archive.stats()
        self.status.set(f"Stored locally: {stats['conversations']} conversations, {stats['memories']} memory sources, {stats['passages']} passages.")
        sync = self.sync.settings()
        if sync["enabled"]:
            self.status.set(self.status.get() + "\nLocal history sync: " + (sync["error"] or sync["last_success"] or "waiting for first sync") + ". Cloud-only chats still need an export.")
        if self.rows:
            self.selector.current(0)
            self.select()
        else:
            self.new()

    def search(self):
        result = self.archive.search(self.query.get(), 12)
        keys = {r["source_id"] for r in result["results"]}
        self.rows = [r for r in self.archive.sources() if r["id"] in keys]
        self.selector.configure(values=[r["title"] + " · " + r["kind"] for r in self.rows])
        self.selector.set("")
        self.source_id = None
        self.title.configure(state="normal")
        self.title.delete(0, "end")
        self.title.insert(0, "Search results")
        self.reference.set("Select a source above to read surrounding passages.")
        self.show_text("\n\n".join(f"{r['title']}\n{r['created']} · {r['speaker']}\n{r['excerpt']}" for r in result["results"]) or "No matching passages.")
        self.save_button.configure(state="disabled")
        self.more.configure(state="disabled")

    def show_text(self, text, editable=False):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", text)
        self.text.configure(state="normal" if editable else "disabled")

    def select(self):
        if self.selector.current() < 0:
            return
        self.source_id = self.rows[self.selector.current()]["id"]
        self.offset = 0
        self.load()

    def load(self):
        data = self.archive.read(self.source_id, self.offset)
        source = data["source"]
        self.title.configure(state="normal")
        self.title.delete(0, "end")
        self.title.insert(0, source["title"])
        self.reference.set(source["reference"])
        self.pinned.set(bool(source["pinned"]))
        editable = source["kind"] == "note"
        text = data["passages"][0]["body"] if editable else "\n\n".join(
            f"{p['created']} · {p['speaker']}\n{p['body']}" for p in data["passages"])
        self.show_text(text, editable)
        self.save_button.configure(state="normal" if editable else "disabled")
        self.next_offset = data["next_offset"]
        self.more.configure(state="normal" if self.next_offset is not None else "disabled")

    def next_page(self):
        self.offset = self.next_offset
        self.load()

    def new(self):
        self.source_id = "note:" + uuid.uuid4().hex
        self.selector.set("")
        self.title.configure(state="normal")
        self.title.delete(0, "end")
        self.reference.set("Personal note entered locally")
        self.pinned.set(True)
        self.show_text("", True)
        self.save_button.configure(state="normal")
        self.more.configure(state="disabled")

    def save(self):
        self.archive.save_note(self.source_id.removeprefix("note:"), self.title.get(), self.text.get("1.0", "end-1c"),
                               self.reference.get(), pinned=self.pinned.get())
        self.refresh()
        self.status.set("Personal note saved. New chats and calls receive pinned notes.")

    def forget(self):
        if self.source_id and messagebox.askyesno("Forget this source", "Remove this source from Aura's archive? Your original history remains intact.", parent=self.window):
            self.archive.forget(self.source_id)
            self.refresh()

    def background(self, fn):
        if self.working:
            return
        self.working = True
        self.status.set("Importing available conversations and notes…")
        def run():
            try:
                self.results.put((fn(), None))
            except Exception as exc:
                self.results.put((None, str(exc)))
        threading.Thread(target=run, name="Aura memory import", daemon=True).start()

    def poll(self):
        if not self.window.winfo_exists():
            return
        try:
            result, error = self.results.get_nowait()
            self.working = False
            self.safe(self.refresh)
            self.status.set(error or f"Import complete: {result.get('conversations', 0)} conversations and {result.get('memories', 0)} memory sources processed. Repeat imports do not add duplicate entries.")
        except queue.Empty:
            pass
        self.window.after(150, self.poll)

    def import_export(self):
        path = filedialog.askopenfilename(parent=self.window, title="Choose conversations.json from a ChatGPT export", filetypes=[("JSON", "*.json")])
        if path:
            self.background(lambda: import_chatgpt(self.archive, path))

    def export(self):
        path = filedialog.asksaveasfilename(parent=self.window, title="Export chat archive", initialfile="aura-chat-memory.json", defaultextension=".json", filetypes=[("JSON", "*.json")])
        if path:
            target = Path(path).resolve()
            # Protect every sibling profile data file, not just this archive.
            if target.parent == self.archive.path.parent and target.name.startswith(self.archive.profile.name):
                raise ValueError("Choose an export filename different from Aura's profile files.")
            target.write_text(json.dumps(self.archive.export(), ensure_ascii=False, indent=2), encoding="utf-8")
            self.status.set("Archive exported. This file contains personal conversations.")
