# Anthropomorphic Aura in the 2D Studio

Formerly named Catgirl Aura, this model now has the broader display name
**Anthropomorphic Aura**. Its artwork, saved selection and animations are retained.

Open `Launch Aura 2D Studio.cmd` (or `python run_aura.py --studio`), then choose
**Models > Anthropomorphic Aura · 2D companion > Use selected model** in the
2D Studio. **Float on desktop** opens her roaming window. Selection survives a
restart. Original Aura is the default; Classic Aura, the reference rig, illustrated rig, imported models,
and separate Unreal companion remain available.

She takes short horizontal walks within her current monitor's work area,
looks around, inspects, thinks, and occasionally jumps. Studio previews use
the same controller within their canvas. Drag her to choose another position
or monitor; a short settling pause precedes the next activity. Movement stops
for Pause, Reduce motion, dragging, and open controls. The **Let animated Aura
roam and explore** switch is saved alongside tray preferences; turning it off
keeps activity reactions and manual motions available.

[Original Aura](original-aura.md) is the default animated model using the
original Stealth Striker design. Both bodies share these movement controls;
Anthropomorphic Aura's artwork remains unchanged.

Actual Studio chat activity overrides roaming: work/connection preparation
uses the thinking animation, pending approval/input requests use the waiting
animation, successful completion plays review, and errors play a brief failure
reaction. An interrupted turn does not trigger a completion celebration.
Local speech and active voice output use an attentive pose; a quiet connected
call still allows roaming. Explicitly recorded
interests trigger a short wave, jump, or inspection. No unrelated applications,
browser contents, or system input are inspected to guess what the user is doing.

Wave, Inspect, Jump, Look and Think buttons preview supported actions. Draw,
Bow, equipment attachment and mouth preview remain unavailable for this body.

The implementation is in `aura/model_library.py`, `aura/sprite_model.py`, and
`aura/sprite_behavior.py`, using existing Pillow and Tk dependencies. It does
not require ChatGPT's pet runtime or give the renderer computer permissions.
This is frame animation with fixed clothing, not a 3D rig or lip-sync system.

The PNG under `aura/assets/catgirl-aura/` is the existing generated image,
unchanged: RGBA, 1536x2288, an 8x11 grid of 192x208 cells, with 57 animation
frames and 16 look directions. `model.json` pins its checksum;
`provenance.json` records generation/reference provenance; `LICENSE.txt`
provides the MIT grant for the contributor's rights in the artwork.
No proprietary plugin scripts or desktop app code are bundled.

Validation uses `python -m unittest discover -s tests -v`, the existing
`tools/gui_smoke.py` and `tools/model_library_smoke.py`, and
`python tools/catgirl_smoke.py --screenshots artifacts/catgirl-aura/ui`.
The smoke uses disposable profiles and actual Tk rendering/window placement,
with simulated chat events and no provider connection. The test suite also
checks negative monitor coordinates, resize bounds, pause/reduced motion,
activity priority, frame timing, corrupted artwork, and selection persistence.
