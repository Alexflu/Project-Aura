"""First-run guide and browser sign-in, with a usable local-only path."""
import queue
import threading
import tkinter as tk
from tkinter import messagebox
import webbrowser

from .chat_ui import BG, PANEL, TEXT, MUTED, ACCENT
from .tester_setup import AccountSetup, account_ready, save_setup


class SetupDialog:
    def __init__(self, parent, profile, on_complete=lambda mode: None, session_factory=AccountSetup):
        self.profile, self.on_complete = profile, on_complete
        self.session = session_factory(profile)
        self.closed = self.busy = False
        self.results = queue.Queue()
        self.url = None
        self.verify_pending = False
        self.window = tk.Toplevel(parent, bg=BG)
        self.window.title("Welcome to Project Aura · Setup")
        self.window.geometry("640x500")
        self.window.minsize(600, 490)
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        frame = tk.Frame(self.window, bg=BG, padx=24, pady=20)
        frame.pack(fill="both", expand=True)
        tk.Label(frame, text="Make yourself at home.", bg=BG, fg=TEXT,
                 font=("Segoe UI", 21, "bold")).pack(anchor="w")
        tk.Label(frame, text="Aura's avatar, appearance tools, Studio and saved projects work without an AI account.\n\n"
                 "For conversation, connect your own ChatGPT account. Sign-in happens in your browser; "
                 "Aura never asks for your password. An existing Codex sign-in can be reused. "
                 "Availability and usage limits depend on your account.\n\n"
                 "Voice also needs a microphone and Microsoft Edge or Chrome. Start a call when you are ready.",
                 bg=BG, fg=MUTED, font=("Segoe UI", 11), wraplength=570, justify="left").pack(
                     anchor="w", pady=(14, 16))
        row = tk.Frame(frame, bg=BG)
        row.pack(fill="x")
        self.sign_in = self.button(row, "Sign in with ChatGPT", self.login)
        self.sign_in.pack(side="left")
        self.check_button = self.button(row, "Check existing sign-in", self.check)
        self.check_button.pack(side="left", padx=8)
        self.status = tk.StringVar(value="Choose how you want to start. Nothing is sent automatically.")
        tk.Label(frame, textvariable=self.status, bg=BG, fg=ACCENT, wraplength=570,
                 justify="left", font=("Segoe UI", 10)).pack(anchor="w", pady=14)
        self.reopen = self.button(frame, "Open sign-in page again", self.open_browser)
        self.continue_button = self.button(frame, "Continue to chat", lambda: self.finish("chatgpt"))
        self.button(frame, "Try without an account", lambda: self.finish("local")).pack(
            side="bottom", anchor="w", pady=(10, 0))
        self.job = self.window.after(100, self.poll)

    def button(self, parent, text, command):
        return tk.Button(parent, text=text, command=command, bg=PANEL, fg=TEXT,
                         activebackground=ACCENT, activeforeground=BG, relief="flat",
                         padx=12, pady=10, font=("Segoe UI", 10), cursor="hand2")

    def run(self, operation, done):
        if self.busy or self.closed:
            return
        self.busy = True
        self.sign_in.configure(state="disabled")
        self.check_button.configure(state="disabled")
        def work():
            try:
                self.results.put((done, operation(), None))
            except Exception as exc:
                self.results.put((done, None, str(exc)))
        threading.Thread(target=work, name="Aura account setup", daemon=True).start()

    def check(self):
        self.status.set("Checking your account connection…")
        self.run(self.session.check, self.checked)

    def checked(self, result):
        if account_ready(result):
            account = result.get("account")
            if isinstance(account, dict) and account.get("type") == "apiKey":
                self.status.set("An API key is connected. API use is billed separately from ChatGPT. "
                                "Continue only if you want to use that configured account.")
            else:
                self.status.set("Your account connection is ready. Continue to chat when you choose.")
            self.reopen.pack_forget()
            self.continue_button.pack(anchor="w")
        else:
            self.continue_button.pack_forget()
            self.status.set("No account is connected yet. Sign in, or explore the local features.")

    def login(self):
        self.status.set("Preparing browser sign-in…")
        self.run(self.session.login, self.login_started)

    def login_started(self, result):
        if result.get("ready"):
            self.checked(result["account_status"])
            return
        self.url = result["url"]
        self.reopen.pack(anchor="w")
        self.open_browser()

    def open_browser(self):
        try:
            opened = webbrowser.open(self.url)
            self.status.set("Finish signing in in your browser. You can check the connection afterward."
                            if opened else "The browser could not open. Try Open sign-in page again.")
        except (OSError, webbrowser.Error):
            self.status.set("The browser could not open. Try Open sign-in page again.")

    def poll(self):
        if self.closed:
            return
        try:
            done, value, error = self.results.get_nowait()
            self.busy = False
            self.sign_in.configure(state="normal")
            self.check_button.configure(state="normal")
            if error:
                self.status.set(error)
            else:
                done(value)
        except queue.Empty:
            pass
        client = self.session.client
        if client:
            try:
                for _ in range(50):
                    event = client.events.get_nowait()
                    params = event.get("params", {})
                    if (event.get("method") == "account/login/completed"
                            and params.get("loginId") == self.session.login_id):
                        if params.get("success"):
                            self.verify_pending = True
                        else:
                            self.status.set("Sign-in did not complete. Try again or continue without an account.")
                    elif event.get("method") == "aura/disconnected":
                        self.status.set("The connection closed. Close Setup and open it again to retry.")
            except queue.Empty:
                pass
        if self.verify_pending and not self.busy:
            self.verify_pending = False
            self.check()
        self.job = self.window.after(100, self.poll)

    def finish(self, mode):
        try:
            save_setup(self.profile, mode)
        except OSError as exc:
            messagebox.showerror("Could not save setup", str(exc), parent=self.window)
            return
        self.close()
        self.on_complete(mode)

    def close(self):
        if self.closed:
            return
        self.closed = True
        self.window.after_cancel(self.job)
        self.window.destroy()
        threading.Thread(target=self.session.close, name="Aura setup cleanup", daemon=True).start()
