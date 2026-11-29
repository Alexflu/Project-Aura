# Stealth Striker source checkpoint

The local 3D study follows `aura/assets/approved-direction.png` and the illustrated
rig's `aura/assets/aura-illustrated-rig/head.png`, using the far-right Stealth
Striker outfit. The selected V14 pass uses Face V10, Hair V13, FaceSkin V13, Eye V4,
TattooSkin V10 and fitted outfit V10, with Mantle V2 unchanged. It is an
intermediate likeness, with further facial proportion, hair silhouette and
garment-shape work remaining.

![V14 native Stealth Striker render](images/stealth-striker-v14.png)

V14 modestly tapers the lower cheeks and reduces cheek/lip projection while
retaining V9's chin, V8's eye dimensions, closing lids and original rig. Skin V13
softens baked nose/lip color contrast through the face-color shader; it adds no
normal-map override. Hair V13 has 92 locks with narrower staggered foreground
clumps, sharpened violet layers and the preserved compact crown and fitted scalp.
Its 28,752 authored vertices include 8,880 pins for the unchanged bounded motion.

Outfit V10 adds angular violet/plum panel insets, a clearer layered band, violet
strap faces and a small faceted pendant with a thin metal setting. Its surface
geometry remains identical to V9; only the pendant geometry changes in the
details. The 116 cm hem, clean abdomen, 342-bone body hierarchy/rest proportions,
chain, other hardware and body-skinned strap fit remain. TattooSkin V10 and Eye
V4 are unchanged. There is no new independent strap cloth simulation.

The V14 native capture above is the accepted bust; source, motion and cloth
checks passed as recorded below. The
illustrated rig remains selectable and is the visual benchmark. Technical checks
alone do not establish a finished likeness.

The tested V13 pass remains the rollback set: Face V9, Hair/Skin V12, TattooSkin
V10, Eye V4 and Outfit V9. Its [native bust](images/stealth-striker-v13.png) and
validation results below are retained. V13 raised the crop by 5.5 cm and removed
the obsolete lower-hem mesh cut; its bounded body-color cleanup removed the
baked pale undershirt edge while preserving the waist tattoo. V14 retains that
accepted body material and crop geometry.

Checkpoint images use actual transparent native-renderer captures. The repository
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
11. Run `unreal_build_stealth_refinement_v11.py` for Face V9, Hair/Skin V12 and
    TattooSkin V10, retaining Eye V4. Its crown helper is
    `stealth_illustrated_hair_v3.py`; Hair V12 retains CPU-readable motion data.
12. Run `unreal_build_stealth_crop.py` for outfit V9, using the fitted reference,
    V8 garments and V8 materials. `stealth_crop_geometry.py` defines the raised
    hem and closed strap solids. The manifest records source package/helper
    hashes, saved topology, the 342-bone hierarchy/rest poses and weight checks.
13. Run `unreal_build_stealth_refinement_v12.py` for Face V10 and Hair/Skin V13,
    reusing TattooSkin V10 and Eye V4. Its layered-fringe helper is
    `stealth_illustrated_hair_v4.py`; Hair V13 retains CPU-readable motion data.
    The manifest is `Saved/Aura/stealth-refinement-V12.json`.
14. Run `unreal_build_stealth_crop_detail.py` for Outfit V10, after the V9 crop.
    `stealth_crop_detail_geometry.py` defines the bounded faceted pendant and
    setting. The author preserves the surface geometry, rig and skin slots,
    assigns the new angular-panel/leather materials, and records the result in
    `Saved/Aura/stealth-crop-detail-V10.json`.
15. Validate the V14 set before selecting its paths in `DefaultGame.ini`, then
    launch `Launch Aura Desktop.cmd`. The tested
    V13 asset set above remains available for rollback.

Scripts preserve existing versioned assets instead of overwriting local edits.
Close the desktop renderer when authoring materials. Each authoring step writes
a provenance manifest under `unreal/AuraBody/Saved/Aura`. Missing or incompatible
assets retain the assembled fallback, so a fallback is not a completed art check.

## Validation

V14 passed the native build, 146 tests against the staged Python source,
35 working-tree voice/conversation tests and all 82 native checks: 10 automation,
25 face/motion, 25 outfit/cloth, 10 hair and 12 conversation. Native bust,
closed blink, speaking, smile, left/up gaze and explanatory views were inspected
against the illustrated target. Hair roots stayed
fixed with a peak tip offset of 0.608 cm; sampled cloth had zero penetration
against its 21 fitted body proxies. These are synthetic activity/audio inputs,
not a live-call test or a guarantee of clearance in every pose. Both original
author manifests match the final source hashes; the fitted body surface is
unchanged and all 342 bone rest transforms are retained. Earlier successful
checkpoints below are historical evidence.

The older jagged collar edge remains in angled poses. A bounded skin-color trial
did not resolve it; its exact previously validated shader was restored. A later
pass should inspect the fitted neck detail and weights. This is not a claim of
finished likeness or clearance at every garment edge.

The previous V13 pass completed the native build, 146 tests against the staged
Python source and 35 working-tree voice/conversation tests. All 82 native checks
passed: 10 automation,
25 face/motion, 25 outfit/cloth, 10 hair and 12 conversation checks. Outfit and
conversation suites were repeated after the final abdomen correction. Sampled
cloth had zero body-proxy penetration; hair roots stayed fixed and tip movement
peaked at 0.5845 cm. The corrected bust, speaking, closed blink, left/right/up
gaze and full-body explanatory pose were visually inspected.

Authoring checks cover the original 342-bone hierarchy and rest transforms,
saved garment topology, normalized skin weights and source preservation. The
motion checks use synthetic connection and speaker signals, not a live call.
The successful runs below describe earlier checkpoints.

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

The previous V12 set passed the native build, 146 tests against the exact staged
Python source, and 35 working-tree voice/conversation tests. All 82 native checks passed:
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
python tools/unreal_runtime_smoke.py --engine-root "$engine" --metahuman --offscreen --face-study V10 --hair-study V13 --skin-study V13 --tattoo-version V10 --wardrobe-study V10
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
