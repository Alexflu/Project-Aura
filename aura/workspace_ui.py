"""Local workspace UI. Opening this window never starts an inference request."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import uuid

from .core import AuraError, Store, data_path
from .workspace import WorkspaceStore, location_file


class WorkspacePanel:
    def __init__(self, parent, profile):
        self.profile = Path(profile)
        self.store = WorkspaceStore(profile)
        self.window = tk.Toplevel(parent)
        self.window.title("Aura · Private workspace")
        self.window.geometry("1040x860")
        self.window.minsize(900, 760)
        self.closed = False
        self.cancel = threading.Event()
        self.results = queue.Queue()
        self.worker = None
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        outer = ttk.Frame(self.window, padding=18)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="A space for ideas, little projects, and things worth keeping.",
                  font=("Segoe UI", 15, "bold")).pack(anchor="w", pady=(0, 5))
        ttk.Label(outer, text=str(self.store.root), wraplength=880).pack(anchor="w", pady=(0, 12))
        self.tabs = ttk.Notebook(outer)
        self.tabs.pack(fill="both", expand=True)
        self.shelf = ttk.Frame(self.tabs, padding=12)
        self.usage_page = ttk.Frame(self.tabs, padding=12)
        self.settings_page = ttk.Frame(self.tabs, padding=12)
        for name, page in (("Projects & journal", self.shelf), ("Usage", self.usage_page), ("Settings", self.settings_page)):
            self.tabs.add(page, text=name)
        self.message = tk.StringVar(value="Her projects, creative notebook and studio are private and available offline.")
        ttk.Label(outer, textvariable=self.message, wraplength=880).pack(fill="x", pady=(10, 0))
        self.build_shelf()
        self.build_settings()
        from .workspace_showcase import ShowcaseView, CreativeNotebook
        self.showcase = ShowcaseView(self.tabs, self)
        self.notebook = CreativeNotebook(self.tabs, self)
        self.tabs.insert(0, self.showcase, text="Her studio")
        self.tabs.insert(2, self.notebook, text="Character & interests")
        self.tabs.select(self.showcase)
        self.usage_text = self.editor(self.usage_page, "Observed activity and allowance", 20)
        ttk.Button(self.usage_page, text="Refresh usage", command=lambda: self.safe(self.refresh_usage)).pack(anchor="w", pady=6)
        self.refresh_projects()
        self.refresh_usage()
        self.showcase.refresh()
        self.notebook.refresh()
        self.next_live_refresh = time.monotonic() + 2
        self.job = self.window.after(200, self.poll)

    def present(self, *, area=None):
        from .presence import present
        present(self.window, area=area)

    def safe(self, operation):
        try:
            return operation()
        except (AuraError, OSError, ValueError) as exc:
            self.message.set(str(exc))
            return None

    @staticmethod
    def editor(parent, title, height):
        ttk.Label(parent, text=title).pack(anchor="w")
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, pady=(3, 7))
        widget = tk.Text(frame, height=height, wrap="word", undo=True, font=("Segoe UI", 10))
        widget.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(frame, command=widget.yview)
        scroll.pack(side="right", fill="y")
        widget.configure(yscrollcommand=scroll.set)
        return widget

    @staticmethod
    def put(widget, value, readonly=False):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", value)
        if readonly:
            widget.configure(state="disabled")

    def build_shelf(self):
        row = ttk.Frame(self.shelf)
        row.pack(fill="x")
        self.selector = ttk.Combobox(row, state="readonly")
        self.selector.pack(side="left", fill="x", expand=True)
        self.selector.bind("<<ComboboxSelected>>", self.select_project)
        ttk.Button(row, text="Refresh", command=lambda: self.safe(self.refresh_projects)).pack(side="left", padx=6)
        ttk.Button(row, text="New project", command=self.new_project).pack(side="left")
        row = ttk.Frame(self.shelf)
        row.pack(fill="x", pady=8)
        ttk.Label(row, text="Title").pack(side="left")
        self.title = ttk.Entry(row)
        self.title.pack(side="left", fill="x", expand=True, padx=6)
        self.kind = ttk.Combobox(row, state="readonly", width=13, values=("creative", "learning", "development", "personal"))
        self.kind.pack(side="left", padx=3)
        self.state = ttk.Combobox(row, state="readonly", width=11, values=("idea", "active", "resting", "completed"))
        self.state.pack(side="left")
        self.purpose = self.editor(self.shelf, "What this project is for", 2)
        self.next_step = self.editor(self.shelf, "A possible next step", 2)
        ttk.Button(self.shelf, text="Save project", command=lambda: self.safe(self.save_project)).pack(anchor="w")
        self.entries = self.editor(self.shelf, "Journal & drafts · latest 20 entries", 5)
        self.entry = self.editor(self.shelf, "Add a journal entry or draft", 3)
        row = ttk.Frame(self.shelf)
        row.pack(fill="x")
        self.entry_kind = ttk.Combobox(row, state="readonly", width=10, values=("journal", "draft", "idea"))
        self.entry_kind.set("journal")
        self.entry_kind.pack(side="left")
        ttk.Button(row, text="Keep this entry", command=lambda: self.safe(self.add_entry)).pack(side="left", padx=6)
        self.provider = ttk.Combobox(row, state="readonly", width=17, values=("GPT / Codex", "Local Ollama"))
        self.provider.set("Local Ollama" if self.store.settings()["local_model"] else "GPT / Codex")
        self.provider.pack(side="left", padx=8)
        self.create_button = ttk.Button(row, text="Let Aura choose a project", command=lambda: self.safe(self.start_creative))
        self.create_button.pack(side="left")
        self.stop_button = ttk.Button(row, text="Stop", command=self.stop, state="disabled")
        self.stop_button.pack(side="left", padx=4)
        self.new_project()

    def build_settings(self):
        options = self.store.settings()
        self.enabled = tk.BooleanVar(value=options["enabled"])
        self.sharing = tk.BooleanVar(value=options["sharing"])
        self.tracking = tk.BooleanVar(value=options["tracking"])
        for label, variable in (("Keep a workspace on this computer", self.enabled),
                                ("Allow connected AI tools to read and write this workspace", self.sharing),
                                ("Record usage reported by Aura's AI connections", self.tracking)):
            ttk.Checkbutton(self.settings_page, text=label, variable=variable).pack(anchor="w", pady=5)
        ttk.Label(self.settings_page, text="Storage is local. When sharing is on, requested workspace content may be sent to your AI provider.\nGPT creative sessions send your invitation and recent project titles. Local Ollama uses a model you have installed.",
                  wraplength=820).pack(anchor="w", pady=10)
        row = ttk.Frame(self.settings_page)
        row.pack(fill="x", pady=8)
        ttk.Label(row, text="Weekly initiative target (%)").pack(side="left")
        self.target = ttk.Spinbox(row, from_=0, to=100, width=6)
        self.target.set(str(options["target_percent"]))
        self.target.pack(side="left", padx=10)
        ttk.Label(self.settings_page, text="Target only: an exact subscription cap is not enforced yet. Idle sessions use the local model only;\nthere is no unattended cloud worker or automatic credit purchase.", wraplength=820).pack(anchor="w")
        row = ttk.Frame(self.settings_page)
        row.pack(fill="x", pady=14)
        ttk.Label(row, text="Installed Ollama model").pack(side="left")
        self.local_model = ttk.Entry(row, width=34)
        self.local_model.insert(0, options["local_model"])
        self.local_model.pack(side="left", padx=10)
        ttk.Label(self.settings_page, text="Optional: a locally installed model served on 127.0.0.1:11434. Aura does not download models.\nWithout a local model you can still read, write and organize your saved projects offline.",
                  wraplength=820).pack(anchor="w")
        ttk.Button(self.settings_page, text="Save settings", command=lambda: self.safe(self.configure)).pack(anchor="w", pady=15)
        ttk.Button(self.settings_page, text="Export workspace / backup…", command=lambda: self.safe(self.export)).pack(anchor="w", pady=6)
        ttk.Label(self.settings_page, text="Exports include projects, drafts and usage receipts. Keep them private.\nThe workspace uses your Windows account's file access; it is not separately encrypted.",
                  wraplength=820).pack(anchor="w", pady=8)

    def configure(self):
        self.store.configure(self.enabled.get(), self.sharing.get(), self.tracking.get(),
                             int(self.target.get()), self.local_model.get())
        if not self.enabled.get() or not self.sharing.get():
            self.cancel.set()
        self.refresh_usage()
        self.message.set("Workspace settings saved.")

    def new_project(self):
        self.project_id, self.revision = "project-" + uuid.uuid4().hex[:16], 0
        self.selector.set("")
        self.title.delete(0, "end")
        self.kind.set("creative")
        self.state.set("idea")
        for widget in (self.purpose, self.next_step, self.entry):
            self.put(widget, "")
        self.put(self.entries, "A new page for something worth making.", readonly=True)

    def refresh_projects(self, selected_id=None):
        self.projects = self.store.projects()
        self.selector.configure(values=[p["title"] + " · " + p["kind"] for p in self.projects])
        if self.projects:
            selected = selected_id or self.project_id
            index = next((i for i, p in enumerate(self.projects) if p["id"] == selected), 0)
            self.selector.current(index)
            self.select_project()
        else:
            self.new_project()

    def select_project(self, event=None):
        index = self.selector.current()
        if index < 0:
            return
        data = self.store.read_project(self.projects[index]["id"])
        project = data["project"]
        self.project_id, self.revision = project["id"], project["revision"]
        self.title.delete(0, "end")
        self.title.insert(0, project["title"])
        self.kind.set(project["kind"])
        self.state.set(project["status"])
        self.put(self.purpose, project["purpose"])
        self.put(self.next_step, project["next_step"])
        self.put(self.entries, "\n\n".join(f"{e['title']} · {e['kind']} · {e['author']}\n{e['body']}"
                 for e in reversed(data["entries"])) or "No entries yet.", readonly=True)

    def save_project(self):
        saved = self.store.save_project(self.project_id, self.title.get(), self.kind.get(),
            self.purpose.get("1.0", "end-1c"), self.next_step.get("1.0", "end-1c"), self.state.get(), self.revision)
        self.revision = saved["revision"]
        self.refresh_projects(self.project_id)
        self.message.set("Project saved locally.")

    def add_entry(self):
        if not self.revision:
            raise AuraError("Save the project before adding a journal entry.")
        body = self.entry.get("1.0", "end-1c")
        title = body.strip().splitlines()[0][:100] if body.strip() else "Entry"
        self.store.add_entry("entry-" + uuid.uuid4().hex, self.project_id, self.entry_kind.get(), title, body)
        self.put(self.entry, "")
        self.refresh_projects(self.project_id)
        self.message.set("Entry saved on this computer.")

    def refresh_usage(self):
        report = self.store.usage_report()
        lines = [f"Weekly initiative target: {report['target_percent']}% · cap not yet enforced", "",
                 report["notice"], "", "Tokens observed since tracking began (not weekly billing):"]
        for provider, totals in report["totals"].items():
            lines.append(f"  {provider}: {totals['total']:,} total · {totals['input']:,} input · {totals['output']:,} output")
        if not report["totals"]:
            lines.append("  No measured usage yet. Unknown usage is never presented as zero.")
        lines += ["", "Last reported account allowance:"]
        for quota in report["quotas"]:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(quota["observed"])).total_seconds()
            for window in quota["snapshot"].values():
                duration = window["minutes"]
                label = "weekly" if duration == 10080 else f"{duration} minute window" if duration else "unspecified window"
                reset = datetime.fromtimestamp(window["resets_at"]).astimezone().strftime("%b %d %H:%M") if window["resets_at"] else "unknown"
                lines.append(f"  {quota['limit_id']} · {label}: {window['used_percent']}% used across the account · reset {reset}")
            lines.append(f"  Observed {quota['observed']}" + (" · stale; reconnect to refresh" if age > 300 else ""))
        if not report["quotas"]:
            lines.append("  Unavailable. Connect GPT with tracking enabled to request a provider snapshot.")
        lines += ["", "Recent activity:"]
        for row in report["recent"][:25]:
            amount = str(row["tokens"].get("total", "unknown")) + " tokens" if row["tokens"] else "usage unknown"
            lines.append(f"  {row['started'][:19]} · {row['provider']} · {row['kind']} · {row['status']} · {amount} ({row['coverage']})")
        self.put(self.usage_text, "\n".join(lines), readonly=True)

    def start_creative(self):
        if self.worker and self.worker.is_alive():
            raise AuraError("A creative session is already running in this window.")
        from .workspace_runner import creative_session
        provider = "ollama" if self.provider.get() == "Local Ollama" else "codex"
        self.cancel.clear()
        invitation = self.entry.get("1.0", "end-1c").strip()
        self.message.set("Aura is choosing a small creative project… " + ("Using the installed local model." if provider == "ollama" else "This session uses your GPT allowance."))
        self.create_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        def work():
            try:
                self.results.put((True, creative_session(self.profile, provider, invitation, self.cancel)))
            except Exception as exc:
                self.results.put((False, str(exc)))
        self.worker = threading.Thread(target=work, name="Aura creative session", daemon=True)
        self.worker.start()

    def stop(self):
        self.cancel.set()
        self.message.set("Stopping. A local model may finish its current request before releasing the connection.")

    def poll(self):
        if self.closed:
            return
        if time.monotonic() >= self.next_live_refresh:
            self.next_live_refresh = time.monotonic() + 2
            self.safe(self.showcase.refresh)
            self.safe(self.notebook.refresh)
        try:
            success, result = self.results.get_nowait()
        except queue.Empty:
            pass
        else:
            self.create_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            self.safe(self.refresh_usage)
            if success:
                self.refresh_projects(result)
                self.put(self.entry, "")
                self.message.set("Her creative draft and note are saved locally. Earlier drafts are kept." if result else
                                 "She chose to rest. Her note is in the studio; no project or rewards were created.")
            else:
                self.message.set(result)
        self.job = self.window.after(200, self.poll)

    def export(self):
        options = json.loads(location_file(self.profile).read_text(encoding="utf-8")) if location_file(self.profile).exists() else {}
        backup = options.get("backup_directory")
        if backup:
            Path(backup).mkdir(parents=True, exist_ok=True)
        path = filedialog.asksaveasfilename(parent=self.window, title="Private workspace backup", initialdir=backup or str(self.store.root),
            initialfile="aura-workspace-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".json",
            defaultextension=".json", filetypes=[("Workspace JSON backup", "*.json")])
        if path:
            destination = Path(path).resolve()
            if destination.suffix.lower() != ".json" or destination == location_file(self.profile):
                raise AuraError("Choose a new JSON backup file, not a live settings or database file.")
            destination.write_text(json.dumps(self.store.export(), ensure_ascii=False, indent=2), encoding="utf-8")
            self.message.set("Private backup saved: " + str(destination))

    def close(self):
        self.closed = True
        self.cancel.set()
        self.window.after_cancel(self.job)
        self.window.destroy()


def run(profile=None):
    root = tk.Tk()
    root.withdraw()
    try:
        panel = WorkspacePanel(root, profile or data_path())
        panel.window.bind("<Destroy>", lambda event: root.quit() if event.widget == panel.window else None)
        root.mainloop()
    finally:
        root.destroy()
