"""Local controls for inspecting, editing and forgetting task checkpoints."""
import tkinter as tk
from tkinter import ttk, messagebox
import uuid
from datetime import datetime

from .core import AuraError

ORIGIN_LABELS = {"user_statement": "User statement", "assistant_summary": "Assistant summary",
                 "tool_result": "Reported tool result", "uncertain": "Uncertain"}


class MemoryPanel:
    def __init__(self, owner):
        self.owner, self.memory = owner, owner.memory
        self.window = tk.Toplevel(owner.root)
        self.window.title("Aura · Task memory")
        self.window.geometry("820x780")
        self.window.minsize(700, 700)
        frame = ttk.Frame(self.window, padding=16)
        frame.pack(fill="both", expand=True)
        settings = self.memory.settings()
        self.enabled = tk.BooleanVar(value=settings["enabled"])
        self.sharing = tk.BooleanVar(value=settings["sharing"])
        ttk.Checkbutton(frame, text="Keep task checkpoints on this computer", variable=self.enabled).pack(anchor="w")
        ttk.Checkbutton(frame, text="Allow the connected AI to read and save checkpoints", variable=self.sharing).pack(anchor="w")
        ttk.Label(frame, text="Shared checkpoints are sent to your connected AI provider when it requests them.\nThis saves task notes; it does not record conversations automatically.", wraplength=740).pack(anchor="w", pady=6)
        ttk.Button(frame, text="Save memory settings", command=lambda: owner.safe(self.configure)).pack(anchor="w")
        self.identity = ttk.Label(frame, text="Saved checkpoints remain here when sharing is turned off.")
        self.identity.pack(anchor="w", pady=(6, 10))
        row = ttk.Frame(frame)
        row.pack(fill="x")
        self.selector = ttk.Combobox(row, state="readonly")
        self.selector.pack(side="left", fill="x", expand=True)
        self.selector.bind("<<ComboboxSelected>>", self.select)
        ttk.Button(row, text="Refresh", command=lambda: owner.safe(self.refresh)).pack(side="left", padx=6)
        ttk.Button(row, text="New task", command=self.new).pack(side="left")
        self.task_label = ttk.Label(frame)
        self.task_label.pack(anchor="w", pady=(8, 0))
        ttk.Label(frame, text="Task title").pack(anchor="w")
        self.title = ttk.Entry(frame)
        self.title.pack(fill="x", pady=(2, 6))
        self.summary = self.editor(frame, "Where we left off", 5)
        self.completed = self.editor(frame, "Completed steps (one per line)", 3)
        self.next_step = self.editor(frame, "Next step", 3)
        self.notes_view = self.editor(frame, "Notes and their reported sources", 3)
        self.notes_view.configure(state="disabled")
        self.done = tk.BooleanVar(value=False)
        ttk.Checkbutton(frame, text="This task is complete", variable=self.done).pack(anchor="w", pady=4)
        row = ttk.Frame(frame)
        row.pack(fill="x", pady=6)
        ttk.Button(row, text="Save checkpoint", command=lambda: owner.safe(self.save)).pack(side="left")
        ttk.Button(row, text="Forget this task", command=lambda: owner.safe(self.forget)).pack(side="left", padx=8)
        self.message = ttk.Label(frame, wraplength=740)
        self.message.pack(anchor="w", pady=4)
        self.latest = []
        self.new()
        self.refresh()

    @staticmethod
    def editor(parent, label, height):
        ttk.Label(parent, text=label).pack(anchor="w")
        row = ttk.Frame(parent)
        row.pack(fill="both", expand=True, pady=(2, 5))
        text = tk.Text(row, height=height, wrap="word", font=("Segoe UI", 10), undo=True)
        text.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(row, command=text.yview)
        scroll.pack(side="right", fill="y")
        text.configure(yscrollcommand=scroll.set)
        return text

    @staticmethod
    def put(widget, value):
        widget.delete("1.0", "end")
        widget.insert("1.0", value)

    def configure(self):
        self.memory.configure(self.enabled.get(), self.sharing.get())
        self.message.configure(text="Memory settings saved. Pausing Aura or disabling its connection also blocks AI memory access.")

    def new(self):
        self.task_id = "task-" + uuid.uuid4().hex[:12]
        self.revision = 0
        self.notes = []
        self.selector.set("")
        self.title.delete(0, "end")
        for widget in (self.summary, self.completed, self.next_step):
            self.put(widget, "")
        self.notes_view.configure(state="normal")
        self.put(self.notes_view, "No source notes yet. AI checkpoints can include reported sources.")
        self.notes_view.configure(state="disabled")
        self.done.set(False)
        self.task_label.configure(text="New task · " + self.task_id)

    def refresh(self, selected_id=None):
        latest = {}
        for item in self.memory.export()["checkpoints"]:
            latest[item["task_id"]] = item
        self.latest = sorted(latest.values(), key=lambda item: item["saved_at"], reverse=True)
        self.selector.configure(values=[f"{item['title']} · {item['status']}" for item in self.latest])
        if self.latest:
            selected_id = selected_id or self.task_id
            index = next((i for i, item in enumerate(self.latest) if item["task_id"] == selected_id), 0)
            self.selector.current(index)
            self.select()
        else:
            self.new()

    def select(self, event=None):
        index = self.selector.current()
        if index < 0:
            return
        item = self.latest[index]
        self.task_id, self.revision, self.notes = item["task_id"], item["revision"], item["notes"]
        source = "Assistant summary" if item["summary_origin"] == "assistant_summary" else "Local entry"
        saved = datetime.fromisoformat(item["saved_at"]).astimezone().strftime("%b %d, %Y at %I:%M %p")
        self.task_label.configure(text=f"Revision {self.revision} · {source} · {saved}")
        self.title.delete(0, "end")
        self.title.insert(0, item["title"])
        self.put(self.summary, item["summary"])
        self.put(self.completed, "\n".join(item["completed"]))
        self.put(self.next_step, item["next_step"])
        self.done.set(item["status"] == "completed")
        self.notes_view.configure(state="normal")
        self.put(self.notes_view, "\n\n".join(f"{ORIGIN_LABELS[n['origin']]} — {n['reference']}\n{n['text']}" for n in self.notes) or "No source notes saved.")
        self.notes_view.configure(state="disabled")

    def save(self):
        checkpoint = {"title": self.title.get(), "summary": self.summary.get("1.0", "end-1c"),
                      "completed": [line.strip() for line in self.completed.get("1.0", "end-1c").splitlines() if line.strip()],
                      "next_step": self.next_step.get("1.0", "end-1c"), "notes": self.notes,
                      "status": "completed" if self.done.get() else "active"}
        receipt = self.memory.save(self.task_id, checkpoint, self.revision, uuid.uuid4().hex)
        self.refresh(self.task_id)
        self.message.configure(text=f"Checkpoint saved as revision {receipt['revision']}. It will be available after a restart.")

    def forget(self):
        if self.revision == 0:
            raise AuraError("This task has not been saved yet.")
        if messagebox.askyesno("Forget this task", "Delete this task and its retained revisions? Exported copies are not removed.", parent=self.window):
            self.memory.forget_task(self.task_id)
            self.refresh()
            self.message.configure(text="Task and retained revisions deleted.")
