"""One hosted voice call per running companion, across its audio clients."""
import threading

from .chat import ChatError


class CallLease:
    def __init__(self):
        self.lock = threading.Lock()
        self.owner = None

    def claim(self, owner):
        with self.lock:
            if self.owner is not None and self.owner is not owner:
                raise ChatError("Aura is already in a call. End that call before starting another.")
            self.owner = owner

    def release(self, owner):
        with self.lock:
            if self.owner is owner:
                self.owner = None

    def available(self, owner):
        with self.lock:
            return self.owner is None or self.owner is owner
