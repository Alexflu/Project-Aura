"""Local Windows wake-phrase recognition. No audio recording or network requests."""
import os
from pathlib import Path
import subprocess
import threading
import time


class WakeListener:
    def __init__(self, on_wake):
        self.on_wake = on_wake
        self.process = None
        self.listening = False
        self.error = ""
        self.lock = threading.RLock()
        self.level = 0.0
        self.level_at = 0.0

    def microphone_level(self):
        with self.lock:
            return self.level if self.listening and time.monotonic() - self.level_at < .8 else 0.0

    def start(self):
        with self.lock:
            if self.process is not None or self.error:
                return
            if os.name != "nt":
                self.error = "Local wake phrases currently require Windows."
                return
            try:
                script = Path(__file__).parent / "assets/wake_listener.ps1"
                self.process = subprocess.Popen(["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive",
                    "-ExecutionPolicy", "Bypass", "-File", str(script), "-ParentPid", str(os.getpid())],
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    text=True, encoding="utf-8-sig", creationflags=subprocess.CREATE_NO_WINDOW)
            except OSError as exc:
                self.error = "Local wake listener could not start: " + str(exc)
                return
            process = self.process
        def read():
            woke = False
            try:
                for line in process.stdout:
                    line = line.strip()
                    with self.lock:
                        if self.process is not process:
                            break
                        if line == "READY":
                            self.listening = True
                        elif line.startswith("LEVEL:"):
                            try:
                                level = float(line[6:])
                            except ValueError:
                                continue
                            if 0 <= level <= 1:
                                self.level, self.level_at = level, time.monotonic()
                        elif line == "WAKE":
                            woke = True
                            self.listening = False
                            self.on_wake()
                        elif line.startswith("ERROR:"):
                            self.error = line[6:]
                process.wait(timeout=3)
            except (OSError, subprocess.TimeoutExpired):
                if process.poll() is None:
                    process.kill()
                    process.wait()
            finally:
                process.stdout.close()
                with self.lock:
                    if self.process is process:
                        self.process = None
                        self.listening = False
                        if not woke and not self.error:
                            self.error = "Local listening stopped. Toggle wake phrases to try again."
        threading.Thread(target=read, name="Aura local wake listener", daemon=True).start()

    def stop(self):
        with self.lock:
            process, self.process = self.process, None
            self.listening = False
            self.level = self.level_at = 0.0
            if process and process.poll() is None:
                process.terminate()
