"""Native feedback editor, preview and export; submission remains in the browser."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import webbrowser

from .chat_ui import BG, PANEL, TEXT, MUTED, ACCENT
from .feedback import make_report, report_text, issue_draft_url


class FeedbackDialog:
    def __init__(self, parent):
        self.window = tk.Toplevel(parent, bg=BG)
        self.window.title("Project Aura · Feedback")
        self.window.geometry("720x670")
        self.window.minsize(600, 570)
        frame = tk.Frame(self.window, bg=BG, padx=20, pady=18)
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="Help shape Aura", bg=BG, fg=TEXT,
                 font=("Segoe UI", 19, "bold")).pack(anchor="w")
        self.kind = tk.StringVar(value="Bug report")
        ttk.Combobox(frame, textvariable=self.kind, values=("Bug report", "Suggestion"),
                     state="readonly").pack(anchor="w", pady=(10, 8))
        tk.Label(frame, text="Short title", bg=BG, fg=MUTED).pack(anchor="w")
        self.title = tk.Entry(frame, bg=PANEL, fg=TEXT, insertbackground=TEXT, font=("Segoe UI", 11))
        self.title.pack(fill="x", pady=(4, 10), ipady=5)
        self.tabs = ttk.Notebook(frame)
        self.tabs.pack(fill="both", expand=True)
        editor = tk.Frame(self.tabs, bg=BG)
        preview = tk.Frame(self.tabs, bg=BG)
        self.tabs.add(editor, text="Describe it")
        self.tabs.add(preview, text="Report preview")
        tk.Label(editor, text="For bugs: what happened, what you expected, and steps to repeat it.\n"
                 "For ideas: what you want to do and how it would help.",
                 bg=BG, fg=MUTED, justify="left").pack(anchor="w", pady=8)
        self.body = self.text(editor)
        self.preview_text = self.text(preview)
        self.preview_text.configure(state="disabled")
        self.include_system = tk.BooleanVar(value=True)
        tk.Checkbutton(frame, text="Include Windows version, architecture and build type",
                       variable=self.include_system, bg=BG, fg=TEXT, selectcolor=PANEL,
                       activebackground=BG, activeforeground=TEXT).pack(anchor="w", pady=(8, 0))
        tk.Label(frame, text="Only your report and the details shown in Preview are shared. "
                 "No chats, logs, screenshots or account data are attached.\n"
                 "GitHub reports are public and require a GitHub account. "
                 "You review and submit there, or save a file to share privately.",
                 bg=BG, fg=MUTED, wraplength=660, justify="left", font=("Segoe UI", 9)).pack(
                     fill="x", pady=8)
        actions = tk.Frame(frame, bg=BG)
        actions.pack(fill="x")
        for label, action in (("Preview", self.preview), ("Copy", self.copy),
                              ("Save file", self.save), ("Open GitHub draft", self.github)):
            tk.Button(actions, text=label, command=lambda f=action: self.safe(f), bg=PANEL, fg=TEXT,
                      activebackground=ACCENT, relief="flat", padx=10, pady=9).pack(side="left", padx=(0, 6))
        self.status = tk.StringVar(value="Nothing has been sent.")
        tk.Label(frame, textvariable=self.status, bg=BG, fg=ACCENT,
                 wraplength=660, justify="left").pack(anchor="w", pady=(8, 0))
        self.tabs.bind("<<NotebookTabChanged>>", self.tab_changed)

    def text(self, parent):
        wrap = tk.Frame(parent, bg=BG)
        wrap.pack(fill="both", expand=True)
        text = tk.Text(wrap, wrap="word", bg=PANEL, fg=TEXT, insertbackground=TEXT,
                       font=("Segoe UI", 11), padx=10, pady=10, width=40, height=8, undo=True)
        scroll = ttk.Scrollbar(wrap, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        text.pack(fill="both", expand=True)
        return text

    def safe(self, action):
        try:
            action()
        except (ValueError, OSError, tk.TclError, webbrowser.Error) as exc:
            self.status.set(str(exc))

    def report(self):
        return make_report(self.kind.get(), self.title.get(), self.body.get("1.0", "end-1c"),
                           self.include_system.get())

    def tab_changed(self, event):
        if self.tabs.index("current") == 1:
            self.safe(self.preview)

    def preview(self):
        report = self.report()
        self.preview_text.configure(state="normal")
        self.preview_text.delete("1.0", "end")
        self.preview_text.insert("1.0", report_text(report))
        self.preview_text.configure(state="disabled")
        self.tabs.select(1)
        return report

    def copy(self):
        report = self.preview()
        self.window.clipboard_clear()
        self.window.clipboard_append(report_text(report))
        self.status.set("Report copied. Nothing has been sent.")

    def save(self):
        report = self.preview()
        path = filedialog.asksaveasfilename(parent=self.window, title="Save feedback",
                   initialfile="aura-feedback.txt", defaultextension=".txt",
                   filetypes=(("Text report", "*.txt"),))
        if path:
            from pathlib import Path
            Path(path).write_text(report_text(report), encoding="utf-8")
            self.status.set("Report saved. You can share that file with the project owner.")

    def github(self):
        report = self.preview()
        url, needs_paste = issue_draft_url(report)
        if needs_paste:
            self.copy()
        opened = webbrowser.open(url)
        if not opened:
            self.status.set("The browser could not open. Save or copy the report to share it.")
        elif needs_paste:
            self.status.set("Draft opened. Paste the copied report into GitHub, review it, then submit.")
        else:
            self.status.set("Draft opened in your browser. Review it there and choose Submit when ready.")
