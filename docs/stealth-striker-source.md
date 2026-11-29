# Stealth Striker source checkpoint

The local 3D study follows `aura/assets/approved-direction.png` and the illustrated
rig's `aura/assets/aura-illustrated-rig/head.png`, using the far-right Stealth
Striker outfit. The selected V15 pass uses Face V11, Hair V14, FaceSkin V14, Eye V4,
TattooSkin V10 and fitted Outfit V11, including a separate face-driven Neck V11.
Mantle V2 is unchanged. It is an
intermediate likeness, with further facial proportion, hair silhouette and
garment-shape work remaining.

![V15 native Stealth Striker render](images/stealth-striker-v15.png)

V15 adds a small unequal mouth-corner lift, flatter cheek transition and modest
nasal-base narrowing while retaining the tested eye dimensions, closing lids,
neck and original expression rig. Skin V14 adds a narrower warm lip tint, a soft
under-nose color plane and straighter tapered brows; the earlier outer wing is
unchanged and no new ink crosses the folding lids. Hair V14 reshapes 17 foreground
locks into a less parallel sweep, preserving the compact crown, scalp and violet
layers. Its 92 locks retain 28,752 authored vertices, 8,880 pins and all prior
topology/UVs for the unchanged bounded motion.

Outfit V11 retains V10's angular panels, raised crop, violet straps, pendant and
clean abdomen. Its body garments keep the 342-bone rig. The old neck geometry had
been copied from the face but transferred to nearby body spine/clavicle weights,
losing its facial neck influences. New `SK_StrikerNeck_V11` retains the original
875-bone face rig and weights, with a continuous fitted shell/band, violet top
binding and buckle. It follows the already evaluated Face component rather than
running another facial animation instance. TattooSkin V10 and Eye V4 are reused;
there is no new neck or strap cloth simulation.

The V15 image above is the accepted native bust, copied directly from the
renderer. Neutral, speaking, happy, closed blink, left/right/up/down gaze and
explanatory views were also inspected; the previous collar skin islands are
absent in those views. Final source and native regression checks passed as
recorded below. The
illustrated rig remains selectable and is the visual benchmark. Technical checks
alone do not establish a finished likeness.

The tested V14 pass remains the immediate rollback set: Face V10, Hair/Skin V13,
TattooSkin V10, Eye V4 and Outfit V10. Its
[native bust](images/stealth-striker-v14.png) and validation results below are
retained, including its known angled-collar limitation. V13 and its
[native bust](images/stealth-striker-v13.png) also remain available. V13 raised
the crop by 5.5 cm and removed
the obsolete lower-hem mesh cut; its bounded body-color cleanup removed the
baked pale undershirt edge while preserving the waist tattoo. V15 retains that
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
15. Run `unreal_build_stealth_refinement_v13.py` for Face V11 and Hair/Skin V14,
    reusing TattooSkin V10 and Eye V4. Its hair helper is
    `stealth_illustrated_hair_v5.py`; the manifest is
    `Saved/Aura/stealth-refinement-V13.json`.
16. Run `unreal_build_stealth_collar.py` after Outfit V10. It creates V11 body
    Surface/Details on the 342-bone body rig and separate Neck V11 on the original
    875-bone face rig, preserving their corresponding rest transforms. The
    manifest is `Saved/Aura/stealth-collar-V11.json`.
17. Validate the V15 set before selecting its paths in `DefaultGame.ini`, including
    the matching neck under `FaceGarments` as described in [wardrobe](wardrobe.md).
    Then launch `Launch Aura Desktop.cmd`. The tested V14 asset set above remains
    available for rollback.

Scripts preserve existing versioned assets instead of overwriting local edits.
Close the desktop renderer when authoring materials. Each authoring step writes
a provenance manifest under `unreal/AuraBody/Saved/Aura`. Missing or incompatible
assets retain the assembled fallback, so a fallback is not a completed art check.

## Validation

V15 collar authoring completed with saved topology and weight checks: the body
surface's geometry hash is unchanged, body Details retain 11,954 triangles and
342-bone rest transforms, and the separate Neck has 2,789 vertices/4,203 triangles
with the original 875-bone face rest transforms. All neck vertex weights are
normalized; 2,388 vertices retain facial influences. Source package hashes are
unchanged. The native build passed. Bust, neutral, speaking, happy, closed blink,
left/right/up/down gaze and explanatory views were inspected, with no collar
skin islands in those samples. The face still has realistic planes and the
collar remains tall and boxy; visual acceptance of this correction does not
establish final likeness or all-pose clearance.

The native build, 146 tests against the staged Python source and all 35
working-tree voice/conversation tests passed. All 121 staged Python files were
verified to still match the tested snapshot. All 87 final native checks passed:
11 automation, 26 face/motion, 26 outfit/cloth, 11 hair and 13 conversation.
Hair roots had zero drift, with 0.545958 cm peak tip displacement and 33,388
runtime vertices/10,204 pins, including seam duplicates. The 714-particle cloth
had zero sampled penetration against its 21 fitted body proxies.

The final conversation run, `Saved/Aura/ConversationSmoke/a50f46b6f5`, evaluated
53.598 seconds of synthetic connection/speaker input through the normal desktop
snapshot path. The local `artifacts/striker-v15/conversation-motion.gif` assembles
28 original native frames (`060` through `087`) into exactly six seconds without
interpolating or generating motion. This is not a live conversation recording.

The normal minimized voice host was restored and verified in
`Saved/Aura/Desktop/af47b77ba2`: fresh presented frames advanced from 117 to 175,
voice remained enabled/unpaused in standby with zero audio sessions, hair roots
stayed fixed, and cloth reported 714 particles/21 proxies. Its log confirmed
Face V11, Hair/Skin V14 and three garments, including Neck V11 following the
875-bone Face and the authored CollarLeather V11 material. Read-only checks
confirmed Voicemeeter B1 is the default for console, multimedia and communications
capture, unmuted at volume 1.0, with playback routing unchanged. This confirms
the restored connection setup; no live-call or microphone-recording test is claimed.

Selection handling requires Neck V11 whenever split V11 body parts are selected,
including alongside custom face pieces. Earlier built-in body paths discard only
the built-in Neck V11 during saved rollback; mixing V11 and earlier built-in body
parts is rejected. A late garment setup failure restores the original Body mesh,
forced LOD and animation wiring. See [wardrobe](wardrobe.md) for configuration.
Material diagnostics now unwrap only runtime dynamic instances to their authored
parents and retain the active-instance name. Exact material-slot assertions
remain unchanged; this logging correction does not alter the material treatment.

The previous V14 pass completed the native build, 146 tests against the staged
Python source,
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

V14 retained the older jagged collar edge in angled poses. A bounded skin-color
trial did not resolve it; its exact previously validated shader was restored.
The V15 diagnosis and separate face-weighted neck above address the underlying
binding mismatch, and the inspected V15 poses no longer show those skin islands.
Neither pass is a claim of finished likeness or clearance at every garment edge.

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
python tools/unreal_runtime_smoke.py --engine-root "$engine" --metahuman --offscreen --face-study V11 --hair-study V14 --skin-study V14 --tattoo-version V10 --wardrobe-study V11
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
