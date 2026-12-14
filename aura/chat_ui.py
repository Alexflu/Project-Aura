"""Shared direct-chat panel for Studio and the 3D desktop companion."""
from __future__ import annotations

import json
import queue
import threading
import tkinter as tk
from tkinter import ttk
import uuid

from .chat import ChatError, ChatHistory, RpcClient, conversation_items

BG, PANEL, TEXT, MUTED, ACCENT = "#151A29", "#20283B", "#F1EFFA", "#ADB5CC", "#BCA4FF"


class ChatPanel(tk.Frame):
    def __init__(self, parent, profile, speak=None, stop_speech=None, client_factory=RpcClient,
                 settings_parent=None, auto_connect=True, setup_callback=None):
        super().__init__(parent, bg=BG, padx=18, pady=16)
        self.profile, self.client_factory = profile, client_factory
        self.auto_connect = auto_connect
        self.speak, self.stop_speech = speak, stop_speech
        self.client = None
        self.opening_client = None
        self.history = None
        self.thread_id = self.turn_id = None
        self.closed = self.busy = self.connecting = self.stop_pending = False
        self.generation = 0
        self.completed_turns = set()
        self.companion_outcome = (0, "idle")
        self.results = queue.Queue()
        self.messages = []
        self.tool_items = {}
        self.dialogs = {}
        self.started = False
        self.last_reply = ""
        self.voice_service = None
        from .call_lease import CallLease
        self.call_lease = CallLease()
        self.phone_gateway = None
        self.phone_handoff = None
        self.phone_checked = False
        self.voice_closing = None
        self.voice_generation = 0
        self.settings_parent = settings_parent
        self.retry_job = None
        self.retry_attempt = 0
        self.recovering = False
        self.last_connection_error = None
        self.voice_settings_requested = False
        self.archive_panel = None
        self.workspace_panel = None
        self.status = tk.StringVar(value="Your own space to talk with Aura.")
        header = tk.Frame(self, bg=BG)
        header.pack(fill="x")
        from .chat_widgets import ConnectionButton
        self.connection_button = ConnectionButton(header, self.manual_reconnect)
        self.connection_button.pack(side="right")
        self.button(header, "Chats & memories", self.open_archive).pack(side="left")
        self.button(header, "Workspace", self.open_workspace).pack(side="left", padx=6)
        if setup_callback:
            self.button(header, "Setup", setup_callback).pack(side="left")
        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", pady=(10, 10))
        self.chats = ttk.Combobox(row, state="readonly")
        self.chats.pack(side="left", fill="x", expand=True)
        self.chats.bind("<<ComboboxSelected>>", self.choose_chat)
        self.new_button = self.button(row, "New chat", lambda: self.open_thread(None))
        self.new_button.pack(side="left", padx=(8, 0))
        transcript = tk.Frame(self, bg=PANEL)
        transcript.pack(fill="both", expand=True)
        self.transcript = tk.Text(transcript, wrap="word", bg=PANEL, fg=TEXT, relief="flat",
                                  padx=17, pady=15, font=("Segoe UI", 11), state="disabled",
                                  insertbackground=TEXT, width=40, height=12, cursor="arrow")
        scrollbar = ttk.Scrollbar(transcript, command=self.transcript.yview)
        self.transcript.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.transcript.pack(fill="both", expand=True)
        self.transcript.tag_configure("name", foreground=ACCENT, font=("Segoe UI", 10, "bold"), spacing1=10)
        self.transcript.tag_configure("body", spacing1=4, spacing3=12)
        self.transcript.tag_configure("note", foreground=MUTED)
        tk.Label(self, textvariable=self.status, bg=BG, fg=MUTED, anchor="w", wraplength=620,
                 font=("Segoe UI", 9)).pack(fill="x", pady=(10, 6))
        self.entry = tk.Text(self, height=3, wrap="word", bg=PANEL, fg=TEXT, insertbackground=TEXT,
                             relief="flat", padx=12, pady=10, font=("Segoe UI", 11), undo=True)
        self.entry.pack(fill="x")
        self.entry.bind("<Return>", self.on_enter)
        controls = tk.Frame(self, bg=BG)
        controls.pack(fill="x", pady=(9, 0))
        tk.Label(controls, text="Enter to send · Shift+Enter for a new line", bg=BG, fg=MUTED,
                 font=("Segoe UI", 9)).pack(side="left")
        self.send_button = self.button(controls, "Send", self.send_message, primary=True)
        self.send_button.pack(side="right")
        self.stop_button = self.button(controls, "Stop reply", self.stop_reply)
        self.make_voice_controls()
        self.scroll_to_latest = False
        self.scroll_job = None
        self.transcript.bind("<Map>", lambda _: self.schedule_latest_scroll()
                             if self.scroll_to_latest else None)
        self.bind("<Map>", self.on_map)
        self.job = self.after(50, self.poll)
        self.render()
        self.update_controls()

    def button(self, parent, text, command, primary=False):
        return tk.Button(parent, text=text, command=command, bg=ACCENT if primary else PANEL,
                         fg=BG if primary else TEXT, activebackground=ACCENT, activeforeground=BG,
                         relief="flat", padx=12, pady=7, font=("Segoe UI", 10), cursor="hand2")

    def make_voice_controls(self):
        from .core import Store
        self.voice_store = Store(self.profile)
        settings = self.voice_store.standby_settings()
        row = tk.Frame(self, bg=BG)
        row.pack(fill="x", pady=(10, 0))
        from .chat_widgets import CallButton
        self.voice_button = CallButton(row, self.toggle_call)
        self.voice_button.pack(side="left")
        from .voice_indicator import MicrophoneButton
        self.mute_button = MicrophoneButton(row, self.toggle_mute)
        self.mute_button.pack(side="left", padx=6)
        self.voice_status = tk.StringVar(value="Voice is off")
        self.voice_settings_window = None
        if self.settings_parent is None:
            self.button(row, "Voice settings", self.toggle_voice_settings).pack(side="right")
            self.voice_settings_window = tk.Toplevel(self, bg=BG)
            self.voice_settings_window.withdraw()
            self.voice_settings_window.title("Project Aura · Voice settings")
            self.voice_settings_window.transient(self.winfo_toplevel())
            self.voice_settings_window.resizable(True, False)
            self.voice_settings_window.minsize(540, 0)
            self.voice_settings_window.protocol("WM_DELETE_WINDOW", self.voice_settings_window.withdraw)
            self.voice_settings_window.bind("<Escape>", lambda _: self.voice_settings_window.withdraw())
        self.voice_settings = tk.Frame(self.settings_parent or self.voice_settings_window, bg=BG,
                                       padx=0 if self.settings_parent else 18,pady=12)
        self.voice_settings.pack(fill="x" if self.settings_parent else "both",expand=not bool(self.settings_parent))
        tk.Label(self.voice_settings, text="Voice settings", bg=BG, fg=TEXT,
                 font=("Segoe UI", 16, "bold")).pack(anchor="w", pady=(0, 10))
        self.wake_enabled = tk.BooleanVar(value=settings["enabled"])
        tk.Checkbutton(self.voice_settings, text='Listen locally for “Hey Aura” between calls',
                       variable=self.wake_enabled, command=self.set_wake, bg=BG, fg=TEXT,
                       selectcolor=PANEL, activebackground=BG, activeforeground=TEXT).pack(anchor="w")
        options = tk.Frame(self.voice_settings, bg=BG)
        options.pack(fill="x", pady=4)
        tk.Label(options, text="Call microphone", bg=BG, fg=MUTED).pack(side="left")
        self.microphones = ttk.Combobox(options, state="readonly", width=45,
                                       values=["Windows default microphone"])
        self.microphones.current(0)
        self.microphones.pack(side="left", fill="x", expand=True, padx=6)
        self.microphones.bind("<<ComboboxSelected>>", self.select_microphone)
        self.microphone_devices = [{"id": "", "label": "Windows default microphone"}]
        timeout_row = tk.Frame(self.voice_settings, bg=BG)
        timeout_row.pack(fill="x", pady=4)
        tk.Label(timeout_row, text="Silence timeout", bg=BG, fg=MUTED).pack(side="left")
        self.idle_values = {"30 seconds":30, "1 minute":60, "90 seconds":90, "3 minutes":180, "5 minutes":300, "Never":0}
        self.idle = ttk.Combobox(timeout_row, state="readonly", width=12, values=list(self.idle_values))
        self.idle.set(next(label for label, seconds in self.idle_values.items() if seconds == settings["idle_seconds"]))
        self.idle.pack(side="left", padx=6)
        self.idle.bind("<<ComboboxSelected>>", self.set_idle)
        speaker_row = tk.Frame(self.voice_settings, bg=BG)
        speaker_row.pack(fill="x", pady=4)
        tk.Label(speaker_row, text="Speaker output", bg=BG, fg=MUTED).pack(side="left")
        self.speakers = ttk.Combobox(speaker_row, state="readonly", width=58,
                                     values=["Windows default output"])
        self.speakers.set(self.voice_store.voice_output() or "Windows default output")
        self.speakers.pack(side="left", fill="x", expand=True, padx=6)
        self.speakers.bind("<<ComboboxSelected>>", self.select_speaker)
        tk.Label(self.voice_settings, text='Standby uses the Windows default microphone. Say “that’s all for now” to end a call.',
                 bg=BG, fg=MUTED, wraplength=500, font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 0))
        tk.Label(self.voice_settings, text="The mute button's microphone fills as input arrives. Change the call microphone between calls.",
                 bg=BG, fg=MUTED, wraplength=500, font=("Segoe UI", 9)).pack(anchor="w", pady=(6, 0))
        tk.Label(self.voice_settings, textvariable=self.voice_status, bg=BG, fg=MUTED,
                 wraplength=500, font=("Segoe UI", 9)).pack(anchor="w", pady=(8, 0))
        self.button(self.voice_settings, "Pair phone…", self.pair_phone).pack(anchor="w", pady=(10, 0))
        if self.voice_settings_window:
            self.button(self.voice_settings, "Done", self.voice_settings_window.withdraw).pack(anchor="e", pady=(10, 0))

    def toggle_voice_settings(self):
        if self.voice_settings_window is None:
            return
        self.voice_settings_window.deiconify()
        self.voice_settings_window.lift()
        self.microphones.focus_set()
        self.prepare_voice_settings()

    def prepare_voice_settings(self):
        # Enumerate devices even when local wake listening is disabled. Opening
        # the host alone does not start a call or capture the call microphone.
        self.voice_settings_requested = True
        if not self.started:
            self.start()
        if not self.voice_service:
            self.open_voice()
        self.refresh_voice_controls()

    def start_call(self):
        self.open_voice(start_call=True)

    def toggle_call(self):
        if self.phone_active():
            self.phone_gateway.request_stop("Call ended on PC")
            self.refresh_voice_controls()
            return
        commands = self.voice_service.commands if self.voice_service else []
        if any(c.get("action") == "end" for c in commands):
            return
        if self.voice_active() or any(c.get("action") == "start" for c in commands):
            self.voice_command("end")
        else:
            self.start_call()
        self.refresh_voice_controls()

    def voice_command(self, action, **values):
        if self.voice_service:
            try:
                self.voice_service.command(action, **values)
            except (ChatError, ValueError) as exc:
                self.status.set(str(exc))

    def toggle_mute(self):
        if self.phone_active():
            self.status.set("The current call is on your phone. End it here or use the phone's controls.")
            return
        store = self.voice_store
        muted = not store.standby_settings()["muted"]
        store.set_standby(muted=muted)
        if self.voice_service:
            if muted:
                self.voice_service.wake.stop()
            self.voice_command("preferences", value={"muted": muted})
        elif not muted and store.standby_settings()["enabled"]:
            self.open_voice()
        self.refresh_voice_controls()

    def set_wake(self):
        enabled = self.wake_enabled.get()
        self.voice_store.set_standby(enabled=enabled)
        if enabled and not self.voice_service:
            self.open_voice()
        self.voice_command("preferences", value={"enabled": enabled})

    def set_idle(self, _event=None):
        seconds = self.idle_values[self.idle.get()]
        self.voice_store.set_standby(idle_seconds=seconds)
        self.voice_command("preferences", value={"idle_seconds": seconds})

    def select_microphone(self, _event=None):
        index = self.microphones.current()
        if 0 <= index < len(self.microphone_devices):
            self.voice_command("device", value=self.microphone_devices[index]["id"])

    def select_speaker(self, _event=None):
        label = self.speakers.get()
        self.voice_store.set_voice_output("" if label == "Windows default output" else label)

    def refresh_voice_controls(self):
        from .voice_indicator import voice_state, STATES
        store = self.voice_store
        settings = store.standby_settings()
        service = self.voice_service
        paused = store.read()["paused"]
        state = voice_state(service, settings, paused)
        text = STATES[state][0]
        if service and service.browser_ready and not paused:
            text = service.audio_diagnostics.get("output_error") or service.error or service.wake.error or service.browser_status
        self.voice_status.set(text)
        if self.phone_active():
            self.voice_status.set("Call connected on your phone" if self.phone_gateway.call.phase == "active" else "Connecting your phone…")
        elif self.phone_gateway and self.phone_gateway.call and self.phone_gateway.call.stop_failures >= 3:
            self.voice_status.set(self.phone_gateway.call.reason)
        self.mute_button.configure(state="disabled" if self.phone_active() else "normal")
        level = service.microphone_level() if service and state in ("listening", "standby") else 0.0
        self.mute_button.show_input(state, level, settings["muted"])
        active = self.voice_active()
        commands = service.commands if service else []
        starting = any(c.get("action") == "start" for c in commands)
        ending = any(c.get("action") == "end" for c in commands)
        pending = bool(commands)
        ready = bool(self.client and self.thread_id and not self.connecting and not self.busy and not paused)
        self.voice_button.show_call(active or starting, ready, pending, ending)
        self.microphones.configure(state="disabled" if active else "readonly")
        self.wake_enabled.set(settings["enabled"])
        self.idle.set(next(label for label, seconds in self.idle_values.items() if seconds == settings["idle_seconds"]))
        if service and service.devices and not pending:
            if service.devices != self.microphone_devices:
                self.microphone_devices = list(service.devices)
                self.microphones.configure(values=[d["label"] for d in service.devices])
            selected = next((i for i, d in enumerate(service.devices) if d["id"] == service.selected_device), 0)
            self.microphones.current(selected)
        preferred = self.voice_store.voice_output()
        outputs = list(dict.fromkeys(["Windows default output"] + ([preferred] if preferred else []) + (service.outputs if service else [])))
        self.speakers.configure(values=outputs)
        self.speakers.set(preferred or "Windows default output")

    def open_archive(self):
        if self.archive_panel and self.archive_panel.window.winfo_exists():
            self.archive_panel.window.lift()
            return
        from .archive_ui import ArchivePanel
        self.archive_panel = ArchivePanel(self, self.profile)

    def open_workspace(self):
        from .presence import work_area
        area = work_area(self, active=True)
        if self.workspace_panel and self.workspace_panel.window.winfo_exists():
            self.workspace_panel.present(area=area)
            return
        from .workspace_ui import WorkspacePanel
        self.workspace_panel = WorkspacePanel(self, self.profile)
        self.workspace_panel.present(area=area)

    def record_chat(self):
        if not self.thread_id:
            return
        from .archive import record_messages
        try:
            record_messages(self.profile, self.thread_id, self.messages)
        except Exception as exc:
            self.status.set("Chat memory could not be saved: " + str(exc))

    def on_map(self, event):
        if event.widget is self:
            self.start()

    def start(self):
        """Also initialize when the host starts minimized and has not mapped this panel."""
        if not self.started:
            self.started = True
            if self.auto_connect:
                self.connect()
            else:
                self.status.set("Local features are ready. Open Setup to connect an account for conversation.")

    def work(self, operation, done):
        generation = self.generation
        def run():
            try:
                value = operation()
                self.results.put((generation, done, value, None))
            except Exception as exc:
                self.results.put((generation, done, None, str(exc)))
        threading.Thread(target=run, name="Aura chat request", daemon=True).start()

    def connect(self):
        if self.connecting or self.closed:
            return
        self.cancel_reconnect()
        self.close_voice()
        self.generation += 1
        self.dismiss_dialogs()
        previous, self.client = self.client, None
        self.thread_id = self.turn_id = None
        self.busy = False
        self.connecting = True
        self.status.set("Reconnecting to your conversation…" if self.recovering else "Connecting to Aura…")
        self.update_controls()
        generation = self.generation
        def operation():
            if previous:
                previous.close()
            history = ChatHistory(self.profile)
            client = self.client_factory(self.profile)
            self.opening_client = client
            try:
                client.initialize()
                if self.closed or generation != self.generation:
                    client.close()
                    return None
                return client, history
            except Exception:
                client.close()
                raise
        def connected(value):
            if value is None:
                return
            self.client, self.history = value
            self.opening_client = None
            self.connecting = False
            self.open_thread(self.history.data.get("selected"))
        self.work(operation, connected)

    def cancel_reconnect(self):
        if self.retry_job is not None:
            self.after_cancel(self.retry_job)
            self.retry_job = None

    def manual_reconnect(self):
        if not self.auto_connect:
            self.status.set("Open Setup to connect your account first.")
            return
        if self.connecting or self.closed or self.busy or self.voice_active():
            return
        self.cancel_reconnect()
        self.retry_attempt = 0
        self.recovering = True
        self.connect()

    def schedule_reconnect(self):
        if self.closed or self.retry_job is not None:
            return
        delay = (1000, 2000, 5000, 10000, 20000, 30000)[min(self.retry_attempt, 5)]
        self.retry_attempt += 1
        self.recovering = True
        def retry():
            self.retry_job = None
            if not self.closed:
                self.connect()
        self.retry_job = self.after(delay, retry)

    def open_thread(self, thread_id):
        if not self.client or self.busy or self.connecting:
            return
        self.close_voice()
        self.dismiss_dialogs()
        self.connecting = True
        self.thread_id = self.turn_id = None
        self.stop_pending = False
        self.completed_turns.clear()
        self.status.set("Opening your conversation…")
        self.update_controls()
        client = self.client
        def opened(result):
            thread = result["thread"]
            self.thread_id = thread["id"]
            # Persist even an empty new conversation so recovery resumes it.
            self.history.select(self.thread_id)
            self.messages = conversation_items(thread)
            self.record_chat()
            self.last_reply = next((m["text"] for m in reversed(self.messages) if m["role"] == "Aura"), "")
            self.connecting = False
            self.cancel_reconnect()
            self.retry_attempt = 0
            self.recovering = False
            self.last_connection_error = None
            self.refresh_chats()
            self.render(latest=True)
            self.status.set("Ready · " + result.get("model", "codexAura"))
            if self.winfo_ismapped():
                self.entry.focus_set()
            self.update_controls()
            if (self.voice_settings_requested or self.voice_store.standby_settings()["enabled"]) and not self.voice_store.read()["paused"]:
                self.open_voice()
        self.work(lambda: client.open_thread(thread_id), opened)

    def refresh_chats(self):
        rows = self.history.data["threads"]
        self.chats.configure(values=[row["title"] for row in rows])
        selected = next((i for i, row in enumerate(rows) if row["id"] == self.thread_id), None)
        if selected is not None:
            self.chats.current(selected)
        else:
            self.chats.set("New conversation")

    def choose_chat(self, _event=None):
        if self.history and self.chats.current() >= 0:
            self.open_thread(self.history.data["threads"][self.chats.current()]["id"])

    def on_enter(self, event):
        if event.state & 1:
            return None
        self.send_message()
        return "break"

    def send_message(self):
        text = self.entry.get("1.0", "end-1c").strip()
        if not text or not self.thread_id or self.busy or self.connecting:
            return
        self.busy, self.stop_pending = True, False
        self.turn_id = None
        self.messages.append({"id": str(uuid.uuid4()), "role": "You", "text": text})
        self.entry.delete("1.0", "end")
        self.render()
        self.status.set("Aura is thinking…")
        self.update_controls()
        try:
            self.history.select(self.thread_id, text)
            self.refresh_chats()
        except OSError as exc:
            self.fail(str(exc))
            self.entry.insert("1.0", text)
            return
        client, thread_id = self.client, self.thread_id
        def sent(result):
            turn = result["turn"]
            if turn["id"] not in self.completed_turns:
                self.turn_id = turn["id"]
                if self.stop_pending:
                    self.interrupt()
        self.work(lambda: client.call("turn/start", {"threadId": thread_id,
                  "input": [{"type": "text", "text": text, "text_elements": []}]}), sent)

    def interrupt(self):
        if self.client and self.turn_id:
            client, tid, turn = self.client, self.thread_id, self.turn_id
            self.work(lambda: client.call("turn/interrupt", {"threadId": tid, "turnId": turn}), lambda _: None)

    def stop(self):
        self.close_voice()
        if self.stop_speech:
            self.stop_speech()
        self.stop_reply()

    def stop_reply(self):
        """Interrupt text generation without ending a separate live call."""
        if self.busy:
            self.stop_pending = True
            self.status.set("Stopping this reply…")
            self.dismiss_dialogs()
            self.interrupt()

    def open_voice(self, minimized=False, start_call=False):
        if self.closed or not self.client or not self.thread_id or self.busy or self.connecting:
            return
        if self.voice_closing and self.voice_closing.is_alive():
            # Chrome must finish with its isolated profile before it is reused.
            generation = self.voice_generation
            self.after(100, lambda: self.open_voice(start_call=start_call)
                       if generation == self.voice_generation and not self.closed else None)
            return
        try:
            from .core import Store
            if Store(self.profile).read()["paused"]:
                raise ChatError("Resume Aura before starting voice chat.")
            if self.voice_service:
                if start_call:
                    self.voice_command("start")
                return
            from .live_voice import VoiceService
            self.voice_service = VoiceService(self.client, self.thread_id, self.profile, lease=self.call_lease)
            self.voice_service.open(background=True)
            if start_call:
                self.voice_command("start")
            self.status.set("Voice controls are ready.")
        except Exception as exc:
            self.close_voice()
            self.status.set(str(exc))
        self.update_controls()

    def voice_active(self):
        return bool(self.voice_service and (self.voice_service.active or self.voice_service.starting)) or self.phone_active()

    def phone_active(self):
        gateway = getattr(self, "phone_gateway", None)
        return bool(gateway and gateway.call and gateway.call.phase != "standby")

    def ensure_phone_gateway(self):
        if not self.phone_gateway:
            import os
            from pathlib import Path
            from .phone_handoff import DesktopConversation, SharedConversation
            from .phone_voice import PhoneGateway
            def context():
                if self.closed or self.connecting or not self.thread_id:
                    return None, None
                if self.busy:
                    raise ChatError("Aura is finishing a reply on the PC. Try again in a moment.")
                return self.client, self.thread_id
            codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
            source = DesktopConversation(self.history.path, codex_home / "state_5.sqlite")
            self.phone_handoff = SharedConversation(source)
            self.phone_handoff.publish(self)
            self.phone_gateway = PhoneGateway(self.profile, context, self.call_lease,
                                              handoff=self.phone_handoff)
        return self.phone_gateway

    def pair_phone(self):
        try:
            from .phone_ui import show_pairing
            show_pairing(self, self.ensure_phone_gateway())
        except Exception as error:
            self.status.set("Phone connection: " + str(error))

    def voice_level(self):
        return self.voice_service.mouth_level() if self.voice_service else 0.0

    def close_voice(self, stop_phone=True):
        if stop_phone and getattr(self, "phone_gateway", None):
            self.phone_gateway.request_stop("Conversation changed on PC")
        self.voice_generation += 1
        service, self.voice_service = self.voice_service, None
        if service:
            self.voice_closing = threading.Thread(target=service.close, name="Aura voice shutdown", daemon=False)
            self.voice_closing.start()

    def render(self, latest=False):
        bottom = latest or self.scroll_to_latest or self.transcript.yview()[1] >= .98
        position = self.transcript.index("@0,0")
        self.transcript.configure(state="normal")
        self.transcript.delete("1.0", "end")
        if not self.messages:
            self.transcript.insert("end", "Say hello, pick up a project, or just talk.\n\nYour chats are saved on this computer and reopen here.", "note")
        for message in self.messages:
            self.transcript.insert("end", message["role"] + "\n", "name")
            self.transcript.insert("end", message["text"] + "\n\n", "body")
        self.transcript.configure(state="disabled")
        if bottom:
            self.scroll_to_latest = True
            self.transcript.see("end")
            # Wrapped text and hidden tabs may not have their final layout yet.
            self.schedule_latest_scroll()
        else:
            self.transcript.yview(position)

    def schedule_latest_scroll(self):
        if not self.closed and self.scroll_job is None:
            self.scroll_job = self.after_idle(self.finish_scroll_to_latest)

    def finish_scroll_to_latest(self):
        self.scroll_job = None
        if not self.closed and self.transcript.winfo_ismapped():
            self.transcript.see("end")
            self.scroll_to_latest = False

    def update_controls(self):
        ready = bool(self.thread_id and self.client and not self.busy and not self.connecting)
        self.send_button.configure(state="normal" if ready else "disabled")
        self.stop_button.configure(state="normal" if self.busy and not self.stop_pending else "disabled")
        if self.busy:
            self.stop_button.pack(side="right", padx=8)
        else:
            self.stop_button.pack_forget()
        self.refresh_voice_controls()
        can_switch = bool(self.client and not self.busy and not self.connecting)
        self.new_button.configure(state="normal" if can_switch else "disabled")
        self.chats.configure(state="readonly" if can_switch else "disabled")
        self.update_connection_indicator()

    def update_connection_indicator(self):
        state = "connecting" if self.connecting else "connected" if self.client and self.thread_id else "offline"
        self.connection_button.show_connection(state, self.recovering)
        self.connection_button.configure(state="disabled" if self.connecting or self.busy or self.voice_active() else "normal")

    def fail(self, error, retry=False):
        self.companion_outcome = (getattr(self, "companion_outcome", (0, "idle"))[0] + 1, "failed")
        opening = self.connecting
        self.busy = self.connecting = False
        text = str(error).lower()
        transport_lost = retry or any(s in text for s in ("disconnected", "not running", "did not finish", "connection lost"))
        blocked = any(s in text for s in ("sign in", "sign-in", "unauthorized", "authentication", "not found", "unsupported", "could not be read"))
        if transport_lost:
            self.close_voice()
            self.thread_id = None
        self.status.set(error)
        if error != self.last_connection_error:
            self.messages.append({"id": str(uuid.uuid4()), "role": "Notice", "text": error})
            self.last_connection_error = error
        if not blocked and (transport_lost or opening):
            self.schedule_reconnect()
        else:
            self.recovering = False
            self.cancel_reconnect()
        self.render()
        self.update_controls()

    def poll(self):
        if self.closed:
            return
        if not self.phone_checked and self.client and self.thread_id and not self.connecting:
            self.phone_checked = True
            from .phone_voice import PhoneIdentity
            if PhoneIdentity.enabled(self.profile):
                try:
                    self.ensure_phone_gateway()
                except Exception as error:
                    self.status.set("Phone connection: " + str(error))
        if self.voice_service:
            self.voice_service.check()
            if self.voice_service.browser and not self.voice_service.browser_running():
                self.close_voice(stop_phone=False)
                self.status.set("Voice stopped. Choose Start call to reconnect.")
                self.update_controls()
        self.refresh_voice_controls()
        self.update_connection_indicator()
        dirty = False
        try:
            while True:
                generation, done, value, error = self.results.get_nowait()
                if generation != self.generation:
                    continue
                if error:
                    self.fail(error)
                else:
                    try:
                        done(value)
                    except Exception as exc:
                        self.fail(str(exc))
        except queue.Empty:
            pass
        if self.client:
            try:
                for _ in range(300):
                    dirty = self.handle(self.client.events.get_nowait()) or dirty
            except queue.Empty:
                pass
            except Exception as exc:
                self.fail(str(exc))
        if dirty:
            self.render()
        if self.phone_handoff:
            self.phone_handoff.publish(self)
        self.job = self.after(50, self.poll)

    def handle(self, message):
        method, params = message.get("method", ""), message.get("params", {})
        if "id" in message:
            self.request(message)
            return False
        if method == "aura/disconnected":
            self.close_voice()
            self.thread_id = None
            self.dismiss_dialogs()
            self.fail("Connection lost. Aura will reconnect to your saved conversation automatically.", retry=True)
            return False
        if params.get("threadId") and params["threadId"] != self.thread_id:
            return False
        if self.phone_gateway:
            self.phone_gateway.handle_queued(message)
        if self.voice_service and method in ("turn/started", "turn/completed"):
            self.voice_service.handle(message)
        if method.startswith("thread/realtime/"):
            if self.voice_service:
                self.voice_service.handle(message)
            if method in ("thread/realtime/item/started", "thread/realtime/item/completed"):
                item = params.get("item", {})
                if item.get("type") == "transcriptSegment":
                    entry = next((m for m in self.messages if m["id"] == item["id"]), None)
                    if entry is None:
                        entry = {"id": item["id"], "role": "You" if item["role"] == "user" else "Aura", "text": ""}
                        self.messages.append(entry)
                    entry["text"] = item.get("text", "")
                    if item.get("text"):
                        self.history.select(self.thread_id, item["text"] if item["role"] == "user" else None)
                        self.refresh_chats()
                    if method == "thread/realtime/item/completed":
                        self.record_chat()
                    return True
            elif method == "thread/realtime/item/transcript/delta":
                entry = next((m for m in self.messages if m["id"] == params["itemId"]), None)
                if entry:
                    entry["text"] += params["delta"]
                    return True
            elif method == "thread/realtime/error":
                self.status.set(params.get("message", "Voice connection failed."))
            return False
        if method == "turn/started":
            self.turn_id = params["turn"]["id"]
            self.busy = True
            if self.stop_pending:
                self.interrupt()
        elif method == "item/agentMessage/delta":
            key = params["itemId"]
            entry = next((m for m in self.messages if m["id"] == key), None)
            if entry is None:
                entry = {"id": key, "role": "Aura", "text": ""}
                self.messages.append(entry)
            entry["text"] += params["delta"]
            self.status.set("Aura is replying…")
            return True
        elif method in ("item/started", "item/completed"):
            item = params.get("item", {})
            self.tool_items[item.get("id")] = item
            if item.get("type") == "userMessage":
                text = "\n".join(c.get("text", "") for c in item.get("content", []) if c.get("type") == "text")
                entry = next((m for m in reversed(self.messages) if m["role"] == "You" and m["text"] == text), None)
                if entry:
                    entry["id"] = item["id"]
            if item.get("type") == "agentMessage" and method == "item/completed":
                entry = next((m for m in self.messages if m["id"] == item["id"]), None)
                if entry is None:
                    entry = {"id": item["id"], "role": "Aura"}
                    self.messages.append(entry)
                entry["text"] = item.get("text", "")
                self.last_reply = entry["text"]
                return True
            if method == "item/started" and item.get("type") in ("mcpToolCall", "commandExecution", "fileChange"):
                self.status.set("Aura is working… " + item.get("tool", ""))
        elif method == "turn/completed":
            turn = params["turn"]
            self.completed_turns.add(turn["id"])
            self.turn_id = None
            self.busy = self.stop_pending = False
            self.dismiss_dialogs()
            error = turn.get("error")
            if error:
                self.fail(error.get("message", "The reply could not be completed."))
            else:
                self.status.set("Stopped. You can keep chatting." if turn.get("status") == "interrupted" else "Ready")
                self.companion_outcome = (getattr(self, "companion_outcome", (0, "idle"))[0] + 1,
                                          "idle" if turn.get("status") == "interrupted" else "review")
            self.record_chat()
        elif method == "error":
            error = params.get("error", {})
            if params.get("willRetry"):
                self.status.set("Connection interrupted. Aura is retrying…")
            else:
                self.fail(error.get("message", "The reply could not be completed."))
        self.update_controls()
        return False

    def request(self, message):
        method, params, request_id = message["method"], message.get("params", {}), message["id"]
        client = self.client
        if params.get("threadId") and params["threadId"] != self.thread_id:
            client.send({"id": request_id, "error": {"code": -32601, "message": "This conversation is not open."}})
            return
        approval = method in ("item/commandExecution/requestApproval", "item/fileChange/requestApproval")
        questions = params.get("questions", []) if method == "item/tool/requestUserInput" else []
        if not approval and not questions:
            if method == "item/permissions/requestApproval":
                client.send({"id": request_id, "result": {"permissions": {}, "scope": "turn"}})
            else:
                client.send({"id": request_id, "error": {"code": -32601, "message": "This request is not supported in Aura chat."}})
            self.status.set("Aura needs an action this chat does not support. Ask her for another way to continue.")
            return
        # A hidden conversation must not hide a required local review dialog.
        self.winfo_toplevel().deiconify()
        self.winfo_toplevel().lift()
        window = tk.Toplevel(self)
        window.title("Aura needs your input")
        window.geometry("660x480")
        window.transient(self.winfo_toplevel())
        body = ttk.Frame(window, padding=18)
        body.pack(fill="both", expand=True)
        answers = {}
        if approval:
            ttk.Label(body, text=params.get("reason") or "Allow this action?", wraplength=600).pack(anchor="w", pady=(0, 10))
            details = tk.Text(body, wrap="word", height=12)
            details.pack(fill="both", expand=True)
            item = self.tool_items.get(params.get("itemId"), {})
            details.insert("end", json.dumps({"request": params, "action": item}, ensure_ascii=False, indent=2))
            details.configure(state="disabled")
        else:
            for question in questions:
                ttk.Label(body, text=question["question"], wraplength=600).pack(anchor="w", pady=(8, 4))
                options = question.get("options") or []
                if options:
                    ttk.Label(body, text="\n".join(o["label"] + ": " + o.get("description", "") for o in options), wraplength=600).pack(anchor="w")
                answer = ttk.Entry(body, show="*" if question.get("isSecret") else "")
                answer.pack(fill="x", pady=5)
                answers[question["id"]] = answer
        def respond(result):
            if request_id not in self.dialogs:
                return
            self.dialogs.pop(request_id)
            window.destroy()
            try:
                client.send({"id": request_id, "result": result})
            except ChatError as exc:
                self.fail(str(exc))
        cancel = lambda: respond({"decision": "cancel"} if approval else {"answers": {}})
        self.dialogs[request_id] = cancel
        window.protocol("WM_DELETE_WINDOW", cancel)
        row = ttk.Frame(body)
        row.pack(fill="x", pady=(14, 0))
        if approval:
            decisions = params.get("availableDecisions") or ["accept", "decline", "cancel"]
            if "accept" in decisions:
                ttk.Button(row, text="Allow once", command=lambda: respond({"decision": "accept"})).pack(side="right")
            ttk.Button(row, text="Decline", command=lambda: respond({"decision": "decline"})).pack(side="left")
        else:
            ttk.Button(row, text="Submit", command=lambda: respond({"answers": {key: {"answers": [entry.get()]} for key, entry in answers.items()}})).pack(side="right")
            ttk.Button(row, text="Cancel", command=cancel).pack(side="left")
        self.status.set("Waiting for your input…")

    def dismiss_dialogs(self):
        for cancel in list(self.dialogs.values()):
            cancel()

    def close(self):
        if self.workspace_panel and self.workspace_panel.window.winfo_exists():
            self.workspace_panel.close()
        if self.closed:
            return
        self.closed = True
        self.cancel_reconnect()
        if self.scroll_job is not None:
            self.after_cancel(self.scroll_job)
            self.scroll_job = None
        self.close_voice()
        if self.phone_gateway:
            gateway, self.phone_gateway = self.phone_gateway, None
            threading.Thread(target=gateway.close, name="Aura phone shutdown", daemon=False).start()
        self.generation += 1
        self.after_cancel(self.job)
        if self.voice_settings_window:
            self.voice_settings_window.destroy()
        else:
            self.voice_settings.destroy()
        self.dismiss_dialogs()
        client, self.client = self.client, None
        if client:
            threading.Thread(target=client.close, name="Aura chat shutdown", daemon=False).start()
        opening, self.opening_client = self.opening_client, None
        if opening and opening is not client:
            threading.Thread(target=opening.close, name="Aura chat startup shutdown", daemon=False).start()
