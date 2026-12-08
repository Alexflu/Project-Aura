"""Offline sprite activities and bounded movement, independent of Tk and chat."""
from dataclasses import dataclass
import math
import random


@dataclass(frozen=True)
class SpritePose:
    state: str
    elapsed: float
    x: float
    y: float
    gaze: float = 0.0


class SpriteCompanion:
    """Short walks alternate with looking, inspection, thinking and play.

    Position and bounds belong to the caller: desktop window coordinates for
    the floating companion, canvas coordinates for Studio. No screen contents
    or input outside the companion are observed.
    """
    ACTIVITIES = ("walk", "look", "walk", "review", "jumping", "look", "walk", "running", "idle")
    CUES = {"wave": ("waving", .70), "inspect": ("review", 2.1),
            "jump": ("jumping", .84), "think": ("running", 2.0),
            "look": ("look", 2.2), "failed": ("failed", 1.22),
            "review": ("review", 2.1)}

    def __init__(self, rng=None):
        self.rng = rng or random.Random()
        self.state, self.elapsed = "idle", 0.0
        self.phase, self.remaining = "idle", 0.0
        self.target = None
        self.gaze = 0.0
        self.sequence = 0
        self.cue_state, self.cue_remaining = "waving", .70
        self.was_held = False

    def cue(self, name):
        if name not in self.CUES:
            return
        self.cue_state, self.cue_remaining = self.CUES[name]
        self.target = None
        self.remaining = 0
        self.elapsed = 0

    def _pose(self, state, dt, x, y):
        self.elapsed = self.elapsed + dt if state == self.state else 0.0
        self.state = state
        return SpritePose(state, self.elapsed, x, y, self.gaze)

    def update(self, dt, position, bounds, *, roaming=True, paused=False,
               reduced=False, held=False, activity=None, speed=75.0):
        dt = max(0.0, min(.1, float(dt))) if math.isfinite(dt) else 0.0
        x, y = position
        if paused:
            return SpritePose(self.state, self.elapsed, x, y, self.gaze)
        if reduced:
            self.target = None
            self.remaining = self.cue_remaining = 0
            self.state, self.elapsed = "idle", 0.0
            return self._pose("idle", 0, x, y)
        if held:
            self.target = None
            self.remaining = 0
            self.cue_remaining = 0
            self.was_held = True
            return self._pose("idle", dt, x, y)
        if self.was_held:
            self.was_held = False
            self.phase, self.remaining = "look", 2.5
            self.gaze = self.rng.choice((67.5, 90.0, 270.0, 292.5))

        left, top, right, bottom = bounds
        right, bottom = max(left, right), max(top, bottom)
        x, y = max(left, min(right, x)), max(top, min(bottom, y))
        # Real work/input has priority over discretionary activity and cues.
        if activity in ("waiting", "running", "review"):
            self.target = None
            self.remaining = self.cue_remaining = 0
            return self._pose(activity, dt, x, y)
        if self.cue_remaining > 0:
            self.cue_remaining = max(0, self.cue_remaining - dt)
            return self._pose(self.cue_state, dt, x, y)
        if not roaming:
            self.target = None
            self.remaining = 0
            return self._pose("idle", dt, x, y)

        if self.target is not None:
            self.target = max(left, min(right, self.target))
            dx = self.target - x
            if abs(dx) > .5:
                x += math.copysign(min(abs(dx), max(0, speed) * dt), dx)
                return self._pose("running-right" if dx > 0 else "running-left", dt, x, y)
            self.target = None
            self.phase, self.remaining = "look", self.rng.uniform(1.4, 2.8)
            self.gaze = self.rng.choice((45.0, 90.0, 270.0, 315.0))

        self.remaining -= dt
        if self.remaining <= 0:
            self.phase = self.ACTIVITIES[self.sequence % len(self.ACTIVITIES)]
            self.sequence += 1
            self.remaining = self.rng.uniform(1.4, 3.2)
            if self.phase == "walk":
                span = right - left
                if span > 8:
                    # A nearby destination avoids an endless cross-screen run.
                    distance = min(span * .6, self.rng.uniform(110, 260))
                    direction = 1 if x < (left + right) / 2 else -1
                    self.target = max(left, min(right, x + direction * distance))
                self.phase = "look"
                self.remaining = .5
            elif self.phase == "jumping":
                self.remaining = .84
            self.gaze = self.rng.choice((0.0, 45.0, 90.0, 135.0, 225.0, 270.0, 315.0))
        return self._pose(self.phase, dt, x, y)


def chat_activity(chat, speech_state="idle", pending=False, voice_level=0.0):
    """Use explicit local application signals; never infer activity from text."""
    if pending or getattr(chat, "dialogs", None):
        return "waiting"
    service = getattr(chat, "voice_service", None)
    live = bool(service and not getattr(service, "closed", True) and
                not getattr(service, "error", None) and getattr(service, "active", False))
    if (getattr(chat, "busy", False) or getattr(chat, "connecting", False) or
            speech_state == "preparing" or (live and getattr(service, "task_busy", False))):
        return "running"
    if speech_state == "playing" or (live and voice_level > .02):
        return "review"  # Attentive pose; this sheet has no speech/viseme frames.
    return None
