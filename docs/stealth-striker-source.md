# Stealth Striker source checkpoint

The local 3D study follows `aura/assets/approved-direction.png` and the illustrated
rig's `aura/assets/aura-illustrated-rig/head.png`, using the far-right Stealth
Striker outfit. It currently selects Face V8, Hair V11, FaceSkin V11, Eye V4,
TattooSkin V9 and fitted outfit V8. It is an intermediate likeness, with further
facial proportion, hair silhouette and garment-shape work remaining.

![Native Stealth Striker render](images/stealth-striker-v12.png)

This pass further tapers the jaw, reduces the mouth and nasal base, and enlarges
the eye region and closing lids together while retaining the original rig.
Hair V11 uses 77 split locks with shorter asymmetric fringe, fuller violet sides
and broken painted highlights. FaceSkin V11 and TattooSkin V9 warm the shared
palette and lift the graphic shadow floor while preserving matte scene lighting
and the original ink. Outfit V8 adds angular purple panels and clearer fabric,
leather and strap treatment to unchanged fitted geometry. The crop hem remains
longer than the illustration, and the face and hair still need further likeness
work. The illustrated rig remains selectable; its visual quality is a benchmark
for this 3D work. Technical checks alone do not establish a finished likeness.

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
9. Run `unreal_build_stealth_refinement_v10.py` for Face V8, Hair/Skin V11 and
   TattooSkin V9, retaining Eye V4. Its split-lock helper is
   `stealth_illustrated_hair_v2.py`; Hair V11 includes CPU-readable motion data.
10. Run `unreal_build_stealth_garment_detail.py` after the V7 garment dependencies
    for outfit V8's material treatment. Its manifest records identical saved
    LOD0 position/triangle hashes before and after the change.
11. Launch `Launch Aura Desktop.cmd`. `DefaultGame.ini` selects the current set.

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

For the previous illustrated V11 study, 144 tests passed against the exact staged
Python source, alongside both GUI checks. Its 82 native checks include 10 automation
tests, 25 face/motion checks, 25 outfit/material/cloth checks, 10 hair checks and
12 conversation integration checks. The conversation test uses the regular
desktop snapshot path with synthetic connection and speaker signals, and checks
actual evaluated head, eye, brow, jaw and wrist movement. It also transforms
both outfits during speech and verifies pause and producer recovery. This is
not a live microphone or ChatGPT-call test.

That previous pass's native portraits were inspected with closed blinks, speaking
and left/right/up gaze after its eye-region change. These sampled views do not
establish fit for every possible expression or extreme pose.

The V12 set passed the native build, 146 tests against the exact staged Python
source, and 35 working-tree voice/conversation tests. All 82 native checks passed:
10 automation, 25 face/motion, 25 outfit/cloth, 10 hair and 12 conversation checks.
Native captures were inspected with speaking, fully closed blinks and left/right/up
gaze. Sampled cloth vertices had zero body-proxy penetration; moving hair kept
its roots fixed and peaked at 0.603 cm of tip displacement. The checks use
synthetic activity/audio signals, not a live ChatGPT call.

A Windows sharing race initially interrupted the telemetry reader. It now retries
briefly while the renderer appends a sample, then raises persistent errors.
Regression tests cover both recovery and failure; the affected native suite was
rerun successfully. Appearance and voice behavior were not changed by this fix.

Run `python -m unittest discover -s tests -v` with the desktop and MCP requirements
installed. `tools/continuity_smoke.py` checks the task-memory widgets and restart
flow using a temporary profile. In Unreal, the `Aura.Presence` and `Aura.Wardrobe`
automation groups check mouth/idle bounds, rig compatibility, cloth and transitions.

The native integration checks are:

```powershell
python tools/unreal_runtime_smoke.py --engine-root "$engine" --metahuman --offscreen --face-study V8 --hair-study V11 --skin-study V11 --tattoo-version V9 --wardrobe-study V8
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
