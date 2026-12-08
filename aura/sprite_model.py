"""Sprite playback for Aura's bundled, generated companion artwork."""
from io import BytesIO
import hashlib
import json
import re
from pathlib import Path
import time

from PIL import Image, ImageTk

from .core import AuraError
from .sprite_behavior import SpriteCompanion

MANIFEST = Path(__file__).with_name("assets") / "catgirl-aura" / "model.json"
ORIGINAL_MANIFEST = MANIFEST.parent.parent / "original-aura" / "model.json"
CELL = (192, 208)
STATES = ("idle", "running-right", "running-left", "waving", "jumping",
          "failed", "waiting", "running", "review")
TIMINGS = ((280, 110, 110, 140, 140, 320), (120,) * 7 + (220,),
           (120,) * 7 + (220,), (140,) * 3 + (280,), (140,) * 4 + (280,),
           (140,) * 7 + (240,), (150,) * 5 + (260,),
           (120,) * 5 + (220,), (150,) * 5 + (280,))


class SpriteModel:
    sprite = True
    capabilities = ("wave", "inspect", "jump", "look", "think")

    def __init__(self, data, atlas):
        self.data = data
        self.frames = {}
        for row, state in enumerate(STATES):
            self.frames[state] = tuple(atlas.crop((col * 192, row * 208,
                (col + 1) * 192, (row + 1) * 208)) for col in range(len(TIMINGS[row])))
        self.frames["look"] = tuple(atlas.crop((col * 192, row * 208,
            (col + 1) * 192, (row + 1) * 208)) for row in (9, 10) for col in range(8))

    def frame(self, state, elapsed, gaze=0):
        if state == "look":
            index = int((gaze % 360 + 11.25) // 22.5) % 16
        else:
            if state not in STATES:
                state = "idle"
            durations = TIMINGS[STATES.index(state)]
            ms = max(0, elapsed) * 1000 % sum(durations)
            index = len(durations) - 1
            for i, duration in enumerate(durations):
                if ms < duration:
                    index = i
                    break
                ms -= duration
        return (state, index), self.frames[state][index]


def load_catgirl():
    return load_bundled_sprite(MANIFEST, "aura.catgirl.v1", "Anthropomorphic Aura")


def load_original():
    return load_bundled_sprite(ORIGINAL_MANIFEST, "aura.original.v1", "Original Aura")


def load_bundled_sprite(manifest, expected_id, label):
    model, _ = load_sprite_pack(manifest)
    if model.data["id"] != expected_id:
        raise AuraError(f"{label}'s bundled artwork has an invalid identity.")
    return model


def load_sprite_pack(manifest):
    """Validate a data-only companion pack; return exactly the bytes we checked."""
    manifest = Path(manifest).resolve()
    try:
        if manifest.stat().st_size > 4096:
            raise ValueError("Manifest too large")
        data = json.loads(manifest.read_text(encoding="utf-8"))
        expected = {"schema", "id", "name", "author", "license", "sockets", "spritesheet",
                    "sha256", "size", "cell", "columns", "rows"}
        if not isinstance(data, dict) or set(data) != expected:
            raise ValueError("Invalid sprite metadata")
        if (data["schema"] != "aura-sprite-1" or data["spritesheet"] != "spritesheet.png" or
                not isinstance(data["id"], str) or not re.fullmatch(r"[a-z][a-z0-9_.-]{2,63}", data["id"]) or data["size"] != [1536, 2288] or
                data["cell"] != [192, 208] or data["columns"] != 8 or data["rows"] != 11 or data["sockets"] != {}):
            raise ValueError("Invalid sprite manifest")
        for field in ("name", "author", "license"):
            if not isinstance(data[field], str) or not 1 <= len(data[field]) <= 100 or not data[field].isprintable():
                raise ValueError("Invalid sprite attribution")
        path = manifest.with_name("spritesheet.png")
        if path.resolve().parent != manifest.parent:
            raise ValueError("Sprite must stay inside its model folder")
        if path.stat().st_size > 4_000_000:
            raise ValueError("Sprite too large")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != data["sha256"]:
            raise ValueError("Sprite checksum mismatch")
        with Image.open(BytesIO(raw)) as source:
            if source.format != "PNG" or source.size != (1536, 2288) or source.mode != "RGBA":
                raise ValueError("Expected a transparent 8 by 11 companion sheet")
            model = SpriteModel(data, source)
            for frames in model.frames.values():
                for frame in frames:
                    low, high = frame.getchannel("A").getextrema()
                    if low != 0 or high == 0:
                        raise ValueError("Each used cell needs transparent space and visible artwork")
        raw = {"spritesheet.png": raw}
        for name in ("LICENSE.txt", "provenance.json"):
            notice = manifest.with_name(name)
            if notice.exists():
                if notice.resolve().parent != manifest.parent or notice.stat().st_size > 65536:
                    raise ValueError("Invalid model notice")
                content = notice.read_bytes()
                text = content.decode("utf-8")
                if name.endswith(".json") and not isinstance(json.loads(text), dict):
                    raise ValueError("Provenance must be a JSON object")
                raw[name] = content
        return model, raw
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise AuraError("Sprite pack is missing or invalid: " + str(exc)) from exc


def draw(canvas, dt):
    """Animate inside Studio, or move only Aura's own floating window."""
    model = canvas.model
    w, h = canvas.winfo_width(), canvas.winfo_height()
    desktop = getattr(canvas, "desktop_mode", False)
    if getattr(canvas, "sprite_model", None) is not model:
        canvas.sprite_model = model
        canvas.sprite_companion = SpriteCompanion()
        canvas.sprite_position = None
        canvas.sprite_photo_key = None
    companion = canvas.sprite_companion
    cue = getattr(canvas, "sprite_pending_cue", None)
    if cue:
        companion.cue(cue)
        canvas.sprite_pending_cue = None
    scale = min((w - 24) / 192, (h - 36) / 208)
    if not desktop:
        scale = min(scale, 1.0)  # Leave room to explore the Studio preview.
    size = (max(1, round(192 * scale)), max(1, round(208 * scale)))
    held = bool(getattr(canvas, "sprite_dragging", False) or
                getattr(canvas, "sprite_menu_open", False) or
                getattr(getattr(canvas, "control_wheel", None), "key", None) is not None)
    if desktop:
        window = canvas.winfo_toplevel()
        from .presence import work_area, move
        position = (window.winfo_x(), window.winfo_y())
        now = time.monotonic()
        if now >= getattr(canvas, "sprite_area_refresh", 0):
            canvas.sprite_area = work_area(window)
            canvas.sprite_area_refresh = now + 1
        left, top, right, bottom = canvas.sprite_area
        bounds = (left, top, right - window.winfo_width(), bottom - window.winfo_height())
        # Keep fractional movement between integer window placements.
        previous = canvas.sprite_position
        if previous and tuple(round(v) for v in previous) == position:
            position = previous
    else:
        bounds = (12, 18, max(12, w - size[0] - 12), max(18, h - size[1] - 12))
        position = canvas.sprite_position or ((w - size[0]) / 2, bounds[3])

    pose = companion.update(dt, position, bounds,
        roaming=getattr(canvas, "sprite_roaming", True), paused=canvas.paused,
        reduced=canvas.reduced, held=held, activity=getattr(canvas, "sprite_activity", None),
        speed=75 if desktop else 40)
    canvas.sprite_position = (pose.x, pose.y)
    canvas.sprite_state = pose.state
    if desktop and not canvas.paused and not canvas.reduced and not held:
        desired = (round(pose.x), round(pose.y))
        if desired != (window.winfo_x(), window.winfo_y()):
            move(window, *desired)
    frame_key, frame = model.frame(pose.state, pose.elapsed, pose.gaze)
    photo_key = (id(model), frame_key, size)
    if photo_key != canvas.sprite_photo_key:
        canvas.model_photo = ImageTk.PhotoImage(frame.resize(size, Image.Resampling.LANCZOS), master=canvas)
        canvas.sprite_photo_key = photo_key
    stage_key = ("sprite", id(model), w, h)
    if getattr(canvas, "stage_key", None) != stage_key:
        canvas.delete("all")
        canvas.stage_key = stage_key
        canvas.body_id = canvas.create_image(0, 0, anchor="nw", image=canvas.model_photo, tags="body")
    else:
        canvas.itemconfigure(canvas.body_id, image=canvas.model_photo)
    canvas.coords(canvas.body_id, (w - size[0]) / 2 if desktop else pose.x,
                  h - size[1] - 12 if desktop else pose.y)
