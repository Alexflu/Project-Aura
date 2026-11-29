# Stealth Striker source checkpoint

The local 3D study follows `aura/assets/approved-direction.png` and the illustrated
rig's `aura/assets/aura-illustrated-rig/head.png`, using the far-right Stealth
Striker outfit. It currently selects Face V7, Hair V10, FaceSkin V10, Eye V4,
TattooSkin V8 and fitted outfit V7. It is an intermediate likeness,
with further facial proportion, shading and hair silhouette work remaining.

![Native Stealth Striker render](images/stealth-striker-v11.png)

This pass makes the face more compact, enlarges the eye region and closing lids
together, and combines matte lighting with restrained graphic fill. Hair V10
uses 56 broader curved clumps, a coherent dark fringe and violet underlayers.
TattooSkin V8 keeps the existing ink in the new warm skin treatment. The
illustrated rig remains selectable; its visual quality is a benchmark for this
3D work. Technical checks alone do not establish a finished likeness.

The image is an actual transparent native-renderer capture. The repository
contains the original authoring code and tattoo vectors, not the copied
MetaHuman face, DNA, textures, fitted body, Unreal binaries or personal profiles.
Those local assets retain Epic's terms; the repository's MIT license does not
relicense them. See [appearance](appearance.md) and [wardrobe](wardrobe.md).

## Working behavior

- Opt-in Windows ChatGPT output-level following, reconnecting when audio sessions
  change. No microphone capture, transcript access or phoneme recognition.
- A bounded speaking mouth, silence closure, blinks, gaze, expressions and quiet
  grounded idle, with pause and producer-disconnect handling.
- Conversational posture, sparse nods and explanatory hand gestures, glances and
  brow movement driven by playback state. The optional local direct-chat host
  also provides listening/thinking signals; the output follower alone does not
  know microphone or conversation state. Explicit cues take priority and mouth
  amplitude is preserved. No user-emotion inference or voice-transport change.
- A reversible Stealth Striker/Violet Mantle transformation with staged unfolding
  and settling. Clothing requests are separate from voice and behavior input.
- Mantle cloth with 714 particles and 21 fitted body collision proxies. It has no
  self-collision, environment collision or all-poses no-clipping guarantee.
- Opt-in local task checkpoints, with separate AI sharing controls and revision
  checks. No personal checkpoints are committed.

## Rebuilding local appearance assets

First complete the installed UE 5.6 and MetaHuman assembly workflow in
[Skeleton Zero](skeleton-zero.md) and [wardrobe fitting](wardrobe.md), and compile
the Aura editor module. The scripts require the existing Ada face/body at their
documented `/Game/MetaHumans/AuraPrototype_Ada` paths; they do not download those
assets or create a replacement body preset.

Run author scripts inside UE Editor Python with GeometryScripting enabled. For
example, substitute your installed engine and checkout paths:

```powershell
& "$engine/Engine/Binaries/Win64/UnrealEditor-Cmd.exe" "$repo/unreal/AuraBody/AuraBody.uproject" -run=pythonscript "-script=$repo/tools/unreal_build_stealth_striker.py" -EnablePlugins=GeometryScripting -Unattended -NullRHI
```

On a new local assembly, author in this order:

1. Set `AURA_STRIKER_VERSION=V6`, then run `unreal_build_stealth_striker.py` for the
   fitted reference, base garments, details and exposed-skin material.
2. Set `AURA_HAIR_VERSION=V2`, then run `unreal_build_stealth_face_hair.py` for the
   first face morph, simplified skin and violet iris materials.
3. Run `unreal_build_stealth_face_tattoos.py`, then
   `unreal_build_stealth_refinement_v3.py`, `unreal_build_stealth_refinement_v4.py`,
   `unreal_build_stealth_refinement_v5.py`, `unreal_build_stealth_refinement_v6.py`
   and `unreal_build_stealth_refinement_v7.py` for their versioned dependencies.
4. Run `unreal_build_mantle_v2.py` for the subdivided transformation garments.
   Its shared helpers live in `unreal_build_mantle.py`.
5. Run `unreal_build_stealth_hair_motion.py` for the separate CPU-readable Hair V8.
6. Run `unreal_build_stealth_seams.py` for the refined V7 garment materials.
7. Run `unreal_build_stealth_refinement_v8.py` for Face V6, Hair/Skin V9 and
   TattooSkin V7. Hair V9 includes the CPU-readable data needed for tip motion.
8. Run `unreal_build_stealth_refinement_v9.py` for Face V7, Hair/Skin V10,
   Eye V4 and TattooSkin V8. Its original clump geometry and materials live in
   `stealth_illustrated_hair.py`; Hair V10 includes CPU-readable motion data.
9. Launch `Launch Aura Desktop.cmd`. `DefaultGame.ini` selects the current set.

Scripts preserve existing versioned assets instead of overwriting local edits.
Close the desktop renderer when authoring materials. Each authoring step writes
a provenance manifest under `unreal/AuraBody/Saved/Aura`. Missing or incompatible
assets retain the assembled fallback, so a fallback is not a completed art check.

## Validation

The previous V10 checkpoint passed 131 Python tests (including
the real MCP subprocess checks), the task-memory/restart GUI smoke, and the
standard GUI smoke on the Windows development host. The native editor build,
ten `Aura.Presence`/`Aura.Wardrobe` automation tests, 25 face/motion checks,
25 outfit/material/cloth checks and 10 hair-motion checks passed. Sampled cloth vertices had zero
penetration against the fitted body proxies. This is not a clean-machine package
test or proof of collision-free motion in every pose.

For the illustrated V11 study, 144 tests passed against the exact staged Python
source, alongside both GUI checks. Native verification includes 10 automation
tests, 25 face/motion checks, 25 outfit/material/cloth checks, 10 hair checks and
12 conversation integration checks. The conversation test uses the regular
desktop snapshot path with synthetic connection and speaker signals, and checks
actual evaluated head, eye, brow, jaw and wrist movement. It also transforms
both outfits during speech and verifies pause and producer recovery. This is
not a live microphone or ChatGPT-call test.

Native portraits were inspected with closed blinks, speaking and left/right/up
gaze after the eye-region change. These sampled views do not establish fit for
every possible expression or extreme pose.

Run `python -m unittest discover -s tests -v` with the desktop and MCP requirements
installed. `tools/continuity_smoke.py` checks the task-memory widgets and restart
flow using a temporary profile. In Unreal, the `Aura.Presence` and `Aura.Wardrobe`
automation groups check mouth/idle bounds, rig compatibility, cloth and transitions.

The native integration checks are:

```powershell
python tools/unreal_runtime_smoke.py --engine-root "$engine" --metahuman --offscreen --face-study V7 --hair-study V10 --skin-study V10 --tattoo-version V8 --wardrobe-study V7
python tools/unreal_outfit_smoke.py
python tools/unreal_hair_smoke.py
python tools/unreal_conversation_smoke.py --preview
```

They use synthetic mouth input and inspect actual evaluated bones, material
loading, transformation state and cloth contacts. A live ChatGPT audio call must
be verified separately. Appearance captures use `-AuraPreviewImage`, optionally
`-AuraPortrait`, `-AuraBust`, `-AuraTattooCloseup` or `-AuraBlinkPreview`.
`-AuraConversationPreview` optionally captures up to 240 native frames for
visual inspection; normal desktop launches do not record them.
