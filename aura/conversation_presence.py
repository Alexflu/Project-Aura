"""Small conversational gestures from connection and playback state, not text.

This layer never opens devices, changes speech timing, or infers the user's
emotion. It only decorates otherwise neutral behavior snapshots. Native blending
and the existing pause/disconnect handling still own the rendered pose.
"""
import math
import time


class ConversationPresence:
    SPEECH_GAP = .65
    NOD_SECONDS = .42
    EXPLAIN_SECONDS = 1.2
    GESTURE_INTERVALS = (10.5, 13.2, 9.4)
    DEFAULT_GAZE = (200.0, 0.0, 160.0)

    def __init__(self):
        self.reset()

    def reset(self, suspended=False):
        self.state = "idle"
        self.clock = self.age = self.speech_gap = 0.0
        self.next_gesture = 2.6
        self.gesture_until = 0.0
        self.gesture = "none"
        self.gestures = 0
        self.gaze = list(self.DEFAULT_GAZE)
        self.session = None
        self.input_source = None
        self.suspended = suspended

    @staticmethod
    def explicit(snapshot):
        """An authored/manual pose has priority over conversational decoration."""
        return (snapshot.get("gesture", "none") != "none" or
                snapshot.get("expression", "neutral") != "neutral" or
                snapshot.get("posture", "neutral") != "neutral" or
                snapshot.get("moving", False) or snapshot.get("mode") == "listening" or
                any(abs(snapshot.get(k, default)-default) > .001 for k, default in
                    zip(("gaze_x", "gaze_y", "gaze_z"), ConversationPresence.DEFAULT_GAZE)))

    def apply(self, snapshot, dt, *, listening=False, thinking=False,
              connecting=False, available=True, playback=False):
        result = dict(snapshot)
        if not math.isfinite(dt) or dt < 0:
            raise ValueError("Presence step must be finite and nonnegative")
        # A stalled UI must not advance several missed nods on its return.
        dt = min(dt, .25)
        session = snapshot.get("session")
        if self.session is not None and self.session != session:
            self.reset()
        self.session = session
        if snapshot.get("paused") or not available or self.explicit(snapshot):
            self.reset(suspended=self.suspended and available and not snapshot.get("paused"))
            self.session = session
            return result
        voiced = snapshot.get("mode") == "speaking" and snapshot.get("mouth_open", 0) > 0
        active = voiced or playback or listening or thinking or connecting
        if self.suspended:
            # Stop does not re-trigger a gesture from the same ongoing call.
            # A new quiet/off state (or an explicit local Speak) rearms it.
            if not active:
                self.suspended = False
            return result
        self.clock += dt
        self.speech_gap = self.SPEECH_GAP if voiced or playback else max(0, self.speech_gap-dt)
        state = ("speaking" if self.speech_gap > 0 else "thinking" if thinking else
                 "listening" if listening else "connecting" if connecting else "idle")
        if state != self.state:
            self.state, self.age = state, 0.0
        self.age += dt
        if state == "idle":
            self.gesture_until = 0
            self.next_gesture = max(self.next_gesture, self.clock+2.6)
            target = self.DEFAULT_GAZE
            result["posture"] = "relaxed"
        else:
            result["posture"] = "attentive"
            # Thinking is a small glance aside, never an assertion of an emotion.
            if state == "thinking":
                side = 1 if int(self.age/6.7) % 2 == 0 else -1
                target = (200.0, side*20.0, 170.0)
                intensity = .30
            elif state == "connecting":
                target, intensity = self.DEFAULT_GAZE, .16
            else:
                # Short, unequal glances punctuate sustained attention. Most
                # of a turn stays directed toward the same conversational target.
                phase = self.clock % 15.7
                glance = math.sin((phase-11.8)*math.pi/1.5) if 11.8 < phase < 13.3 else 0
                side = -1 if int(self.clock/15.7) % 2 else 1
                target = (200.0, side*14.0*glance, 160.0+3.0*glance)
                intensity = (.23 if state == "listening" else .19) + .055*math.sin(self.age*.8)
                if self.clock >= self.next_gesture:
                    explain = state == "speaking" and self.age >= 3 and self.gestures % 2 == 1
                    self.gesture = "explain" if explain else "nod"
                    self.gesture_until = self.clock+(self.EXPLAIN_SECONDS if explain else self.NOD_SECONDS)
                    self.next_gesture = self.clock+self.GESTURE_INTERVALS[self.gestures % len(self.GESTURE_INTERVALS)]
                    self.gestures += 1
            result["expression"] = "curious"
            result["expression_intensity"] = intensity
            if state == "listening":
                result["mode"] = "listening"
            elif state == "speaking":
                result["mode"] = "speaking"
            if state in ("speaking", "listening") and self.clock < self.gesture_until:
                # A speaking hand pose never carries into the listening turn.
                if self.gesture != "explain" or state == "speaking":
                    result["gesture"] = self.gesture
        blend = 1-math.exp(-5*dt)
        self.gaze = [old+(new-old)*blend for old, new in zip(self.gaze, target)]
        result.update(zip(("gaze_x", "gaze_y", "gaze_z"), self.gaze))
        # In particular, never fill quiet speech gaps with an invented mouth level.
        return result


def decorate_desktop_snapshot(host, snapshot, dt):
    """Adapt existing optional host signals without depending on the voice stack."""
    presence = getattr(host, "conversation_presence", None)
    if presence is None:
        presence = host.conversation_presence = ConversationPresence()
    chat = getattr(host, "chat", None)
    service = getattr(chat, "voice_service", None)
    indicator = getattr(host, "indicator_state", "off")
    local = getattr(host.bridge.speech, "state", "idle")
    playback = local == "playing"
    ready = bool(getattr(host, "ready", False))
    # The status badge already distinguishes a live microphone from wake-word
    # standby. Recheck transport freshness so its 150 ms refresh cannot leave a
    # listening pose on a closed/disconnected call.
    direct = bool(service and not getattr(service, "closed", True) and
                  not getattr(service, "error", None) and
                  not getattr(service, "wake_connection_lost", False) and
                  time.monotonic()-getattr(service, "heartbeat", 0) <= 3)
    listening = bool(direct and getattr(service, "active", False) and
                     getattr(service, "browser_connected", False) and
                     getattr(service, "browser_mic", False) and indicator == "listening")
    connecting = bool((direct and getattr(service, "starting", False)) or
                      (chat and getattr(chat, "connecting", False)) or local == "preparing")
    thinking = bool(chat and getattr(chat, "client", None) and getattr(chat, "thread_id", None) and
                    (getattr(chat, "busy", False) or (direct and getattr(service, "task_busy", False))))
    follows = bool(host.follow_voice.get() and not getattr(host.voice_follow, "error", ""))
    call = bool(service and (getattr(service, "active", False) or getattr(service, "starting", False)))
    connected_call = bool(direct and (getattr(service, "starting", False) or
                                     getattr(service, "browser_connected", False)))
    # A source change ends the old turn immediately. In particular, an enabled
    # follower or wake listener must not hold a closed direct call's speech pose.
    source = ("local" if playback or local == "preparing" else
              "direct" if connected_call and call else "lost-call" if call else
              "chat" if thinking or connecting else "follower" if follows else "none")
    if source != presence.input_source:
        presence.reset(suspended=presence.suspended)
        presence.input_source = source
    if source == "lost-call":
        listening = thinking = connecting = False
    return presence.apply(snapshot, dt, listening=listening, thinking=thinking,
                          connecting=connecting, available=ready and source not in ("none", "lost-call"), playback=playback)
