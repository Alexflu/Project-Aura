"""Local room choreography. Labels distinguish real sessions from ambient motion."""
import math
import random

from .sprite_behavior import SpriteCompanion


def session_activity(recent, now):
    active = next((r for r in recent if r["status"] == "running" and r["expires"] > now), None)
    if active:
        return "working", "Choosing an activity or making a draft", "desk"
    latest = recent[0] if recent else None
    if latest and latest["status"] == "resting" and latest.get("rest_until", 0) > now:
        return "rest", "Resting by choice · " + (latest["message"] or "A quiet pause"), "rug"
    if latest and latest["status"] == "completed" and now - latest["started"] < 300:
        activity = latest.get("activity", "create")
        label = {"revisit": "Looking over a new revision", "explore": "Reflecting on a new experiment",
                 "practice": "Looking over today's practice"}.get(activity, "Looking over a saved draft")
        return "review", label, "window" if activity == "explore" else "desk"
    return "free", "A little time in her own space", "window"


class StudioMotion(SpriteCompanion):
    def __init__(self, rng=None):
        super().__init__(rng or random.Random())
        self.station = "window"
        self.stay = 0
        self.label = "A little time in her own space"

    def step(self, dt, position, size, activity, paused=False, reduced=False):
        dt = max(0, min(.1, dt)) if math.isfinite(dt) else 0
        w, h = size
        x, y = position
        left, right = 55, max(55, w - 190)
        ground = h - 202
        if paused:
            return self._pose(self.state, 0, x, y)
        if reduced:
            return self._pose("idle", 0, max(left, min(right, x)), ground)
        mode, label, station = activity
        if mode == "free":
            self.stay -= dt
            if self.stay <= 0:
                self.station = self.rng.choice([s for s in ("desk", "window", "rug") if s != self.station])
                self.stay = self.rng.uniform(16, 26)
            station = self.station
            label = {"desk": "Browsing her little corner", "window": "Watching the imaginary skyline",
                     "rug": "Taking a quiet moment"}[station]
        target = {"desk": 120, "window": right, "rug": w * .56 - 77}[station]
        target = max(left, min(right, target))
        x = max(left, min(right, x))
        dx = target - x
        self.label = label
        if abs(dx) > .5:
            x += math.copysign(min(abs(dx), dt * 70), dx)
            return self._pose("running-right" if dx > 0 else "running-left", dt, x, ground)
        self.gaze = 90 if station == "window" else 270 if station == "desk" else 0
        state = "running" if mode == "working" else "idle" if mode == "rest" or station == "rug" else "review" if station == "desk" else "look"
        return self._pose(state, dt, x, ground)
