# Aura appearance

The approved direction is `aura/assets/approved-direction.png`: a stylized face,
violet eyes, black hair with violet ends, tattoos, and the far-right Stealth
Striker's black halter crop, shorts, straps and boots with violet details.
The assembled Ada MetaHuman is a temporary body, not a change
to that direction.

The illustrated rig's `aura/assets/aura-illustrated-rig/head.png` is also a visual
benchmark for the face and hair. That rig remains intact and selectable in the
2D model library. Native passes must be judged against the illustrated likeness
as well as animation checks; passing a technical check does not establish a
finished character design.

## Art and animation direction

The broader experience is a Cortana-esque GPT companion: voice-first,
expressive and attentive, with clear listening and speaking cues. The approved
Stealth Striker artwork remains Aura's identity and visual target. This direction
does not imply capabilities beyond the connected voice and companion systems.

The selected Outfit V11 retains V10's angular panels, raised crop, buckle
straps and faceted pendant. Its separate neck garment follows the original
face/neck weights, while the crop and other details retain the body rig.
The exposed abdomen uses the fitted body's skin geometry and UVs. The straps
follow the body rig; independent strap cloth is not added. See
[wardrobe](wardrobe.md) for authoring, preservation checks and rollback options.

On November 26 the user added **Kill la Kill** as inspiration for the project's
artwork and animation. The approved Stealth Striker image still defines Aura's
identity, violet palette and outfit. Use the
[official character reference](https://www.killlakill.com/character/) for studying
angular silhouettes, graphic contrast and expressive poses. Our interpretation
for Aura is an asymmetric swept fringe, distinct tapered hair sections, dark
roots, clear violet tips, simplified facial shading and readable expressions.

For future gesture authoring, use a brief anticipation, a decisive pose change,
a short readable hold and a controlled return. Reserve the larger movements for
deliberate gestures. Keep voice-driven mouth closure, quiet breathing, unequal
blinks, pause and disconnect behavior intact. This direction does not mean the
current runtime already has a new action-animation library or finished cel shading.

The user also chose Senketsu's dramatic changes of shape and form as inspiration
for apparel transitions. Treat an outfit change as a short transformation: an
anticipation pose, panels/straps that expand and sweep around the body, a decisive
new silhouette, then a settle. Violet seams and highlights provide continuity
between outfits. The face, voice-driven mouth and speech connection should stay
live throughout. The first working interpretation now transforms between Stealth
Striker and Violet Mantle using continuously curling fabric, a split coat, curved
shoulder armor and violet ribbon sweeps. V2 keeps cloth roots attached while free
edges unroll, twist, ripple and settle. The loose coat now adds gravity, inertia
and body collisions while preserving those authored transformations. The desktop outfit button drives it independently
of speech and idle. See `docs/wardrobe.md` for controls and current limits.

## Local face and solid hair study

`tools/unreal_build_stealth_face_hair.py` authors a separate local face and solid
hair mesh with UE Editor Python and GeometryScripting. Build the native editor
module first. The face duplicates the assembled mesh with its skeleton, DNA,
expression shapes, LODs and post-process animation class. `AuraStealthFace` adds a
restrained chin/lower-face taper and nose refinement. It is stored in each LOD's
mesh description so rebuilding/reloading does not discard the custom shape.
The original face is untouched; runtime loading checks its rig before switching.

The solid hair consists of layered tapered sections with an asymmetric fringe
and outward side tips. It follows the existing head bone without a dithered groom
shader. Hair V8 adds bounded secondary tip motion, described below. A quieter material highlight and
violet tips move it toward the illustrated direction; its silhouette and facial
proportions still need artist refinement.

The selected V15 paths are `SK_StealthFace_V11` and `SM_StealthHair_V14` under
`/Game/Aura/Appearance`. Native posed views and the final numerical regression
checks passed. The tested
V14 pair, `SK_StealthFace_V10` and `SM_StealthHair_V13`, remains available for rollback.
The November 29 appearance and motion refinements are described below.
Earlier V2 hair adds overlapping asymmetric fringe sections, fuller side layers
and broader violet tips (92 tapered locks). Author that older version with
`AURA_HAIR_VERSION=V2`; the earlier assets remain available.
`[Aura.Appearance]` uses `FaceMesh` and `IllustratedHair` to select them.
`-AuraIllustratedStudy` selects the first V1 pair for comparison;
`-AuraHairStudy=V14` overrides its hair selection. `-AuraPortrait`
provides a close inspection camera. `-AuraPreviewImage` writes an optional
transparent `appearance-preview.png` in that launch's data folder after warmup.
`-AuraOriginalFace` restores the assembled
face; `-AuraOriginalHair` restores the assembled groom. Remove `IllustratedHair`
to return to the configured messy bob. Missing assets retain the corresponding
fallback. `-AuraOriginalMaterials` bypasses the runtime tint adjustments.

The character blueprint creates dynamic materials, so face skin and eye styling
use stable material slots. The face and exposed-body skin share a tint parameter;
facial normal detail is reduced while expression controls remain active. The
optional `FaceSkin=/Game/Aura/Appearance/M_StealthSkin_V14` selects the matte skin
and graphic fill described below. Its rest-space neck mask
removes the baked pale undershirt without editing the source texture or face.
Rest height crosses the vertex/pixel boundary through a VertexInterpolator, and
the material explicitly supports morph targets. This shader omits animated wrinkle
textures and micro-normal detail; expression geometry, mouth, blinks and gaze
still use the original rig. V3 softens facial color variation, adds restrained
upper-lid definition and a small face-only fill so the far cheek remains readable
in the stage's hard light. The illustrated skin disables the original peach-fuzz groom,
whose cards otherwise form a dark stippled shell around the cheeks and reshaped
jaw in transparent captures. Eyelashes remain; the earlier skin versions also
retain the eyebrow groom.
V4 further softens baked color variation and sharpens the lid liner.
V5 adds the graphic brow/eye treatment described below.
`-AuraSkinStudy=V5` previews it; remove `FaceSkin` to
restore the original skin shader and tint. The
local eye instances use the original eye shader's procedural color controls,
because its baked iris branch bypasses those controls. Original iris materials
and gaze bones are preserved. Earlier studies leave eye geometry unchanged;
Faces V7 and V8 enlarge the eye region and surrounding lids together as described
below; Faces V9 through V11 retain V8's eye dimensions and pivots.
The original local report is
`Saved/Aura/stealth-face-hair-V2.json`. The copied face/DNA remain
Epic-derived assets, ignored by Git and outside the repository's MIT license.

### Face V2 and original tattoos

`tools/unreal_build_stealth_face_tattoos.py` authors a new face and two separate
skin materials using UE Editor Python. The V2 face tapers the jaw/chin, narrows
the nose and reduces lip fullness. Its single reversible style morph is saved in
every LOD mesh description. Eye sockets and the closing eyelids are protected
from displacement; the neck, bone hierarchy, reference pose, DNA, expression
controls and hair attachment are preserved. The runtime still validates the
face before replacing the assembled asset. `-AuraFaceStudy=V2` previews it.

`tools/stealth_tattoo_art.py` contains original tapered curves and crest shapes
for the left shoulder/upper arm and a small matching waist mark. The generated
SVG under `aura/assets/appearance/stealth-tattoo.svg` is a vector study;
white cuts denote skin showing through the ink. Edit the Python curve definitions
and rebuild to change the runtime ink; editing the SVG alone does not update it.
The material evaluates the same
curves on a cylindrical panel in the body's rest frame. It follows skinning and
only replaces exposed-skin material slots, so the ink cannot float above the arm
or project through a garment as a separate decal.

`BodySkin=/Game/Aura/Appearance/M_StrikerTattooSkin_V10` selects the refined tattoo
material; `-AuraTattooStudy=V10` previews it. The original `-AuraTattooStudy` flag
still selects V1. Remove `BodySkin` to restore the V6 plain skin.
The fitted V6 garments, transformations and cloth solver are unchanged. The
manifest is `Saved/Aura/stealth-face-tattoos-V1.json`. This remains an intermediate
interpretation of the approved face and ink, with further illustration and
side/back fit refinement still useful. Pose and speech checks use synthetic
input unless an active ChatGPT audio session is explicitly verified.

### Face, hair and ink refinement V3

`tools/unreal_build_stealth_refinement_v3.py` authors the previous separate assets.
The face adds a modest lower-face shortening, jaw taper and nose refinement to
V2, protecting the eyelids and neck with the same bounds. Its existing lid rig
adds a small resting eye opening that fades completely during a blink; no eye
globe or skeleton is resized. The V2 iris instances strengthen the violet color.
Mouth, gaze, expressions and quiet idle retain their existing controls.

Hair V3 replaces the earlier fringe with a sweep across the viewer's left eye,
an open temple on the tattoo side, overlapping crown spikes and fuller violet
underlayers around the ears. Its 74 solid tapered locks use near-black roots,
violet ends and subtle directional highlights. The head socket and absence of
independent hair physics are unchanged. Tattoo V2 adds eight finer contours and
sharper edges to the same original shoulder/arm drawing and waist crest. Its
rest-space mapping and exposed-skin material slots remain unchanged.

The authoring manifest is `Saved/Aura/stealth-refinement-V3.json`; the vector study
is `aura/assets/appearance/stealth-tattoo-v2.svg`. `-AuraFaceStudy=V3`,
`-AuraHairStudy=V3`, `-AuraSkinStudy=V4` and `-AuraTattooStudy=V2` preview the set.
`-AuraBlinkPreview` optionally captures the strongest closing blink after warmup
to `blink-preview.png` with its closure value in JSON, using the real renderer.
It is off in normal launches. This remains an intermediate interpretation: the
underlying MetaHuman proportions and realistic facial features still differ
from the illustration. Stealth Striker V6, outfit transformations, cloth physics
and the ChatGPT output-audio follower are preserved.

### Graphic face and layered hair refinement V4

`tools/unreal_build_stealth_refinement_v4.py` authors the earlier V4 set. Face V4
further narrows the nose and lip planes, refines the jaw point and slightly lifts
the mouth corners. The same two-centimeter displacement bound, eye/eyelid masks,
neck protection and source expression rig remain. The resting eye opening and
blink priority introduced in V3 are unchanged.

FaceSkin V5 uses smoother facial color, lower tapered drawn brows and a restrained
outer eyeliner wing, keeping added ink outside the folding lid. It replaces the
noisy eyebrow groom only when this skin is loaded;
the painted brows follow the face surface and expression bones. Eyelashes remain.
Earlier skin versions keep their eyebrow groom. Hair V4 removes the thin parallel
fringe accents, broadens overlapping clumps and adds unequal crown and temple
layers (81 locks, 14,760 vertices). It retains the dark roots, purple ends and
head attachment. Tattoo V3 gives the main ribbons more negative space and adds
ten outer contours plus three interior cuts, using the same rest-space skin map.
A radial bound keeps the arm projection from reaching the chest behind it.

The manifest is `Saved/Aura/stealth-refinement-V4.json`, and its original vector
study is `aura/assets/appearance/stealth-tattoo-v3.svg`. Preview with
`-AuraFaceStudy=V4 -AuraHairStudy=V4 -AuraSkinStudy=V5 -AuraTattooStudy=V3`.
All prior versions remain available. This is still an intermediate interpretation
of the illustration, with remaining differences in facial proportions, shading,
and hair silhouette. Outfit V6, the voice follower, mouth/idle controls,
transformations and cloth solver are unchanged.

### Volume and shading refinement V5

The earlier `tools/unreal_build_stealth_refinement_v5.py` keeps Face V4 and its
expression behavior. Hair V5 retains 81 locks, using rounder ten-sided sections,
slight roll and varying fullness (18,162 vertices). FaceSkin V6 softens baked
facial color and nose/lip shading while keeping the drawn brows and restrained
outer eye wing. TattooSkin V4 preserves the bounded shoulder drawing and adds
curling interior lines to a smaller waist crest. The SVG study now shows both.

Preview with `-AuraFaceStudy=V4 -AuraHairStudy=V5 -AuraSkinStudy=V6
-AuraTattooStudy=V4`. The manifest is `Saved/Aura/stealth-refinement-V5.json`.
See [the source checkpoint](stealth-striker-source.md) for a native render,
asset rebuild order, validation commands and distribution limits.

### Compact face and irregular hair refinement V6

`tools/unreal_build_stealth_refinement_v6.py` authors the earlier V6 set. Face V5
shortens the lower face with a smooth displacement field, reduces nose projection
and refines lip fullness. The same eye/eyelid and neck masks, two-centimeter
displacement bound, original bones, DNA and expression rig remain. FaceSkin V7
further softens nose/lip shading while retaining the graphic brows and outer wing.

Hair V6 broadens and flattens the crown clumps, sharpens their taper and staggers
the side tips in length and direction. Its 81 locks and 18,162 vertices retain
the asymmetric fringe, dark roots, violet ends and head socket attachment.
TattooSkin V5 thins the main shoulder ribbons, adds five finer curls and opens
three interior channels. The bounded arm mapping and smaller waist crest remain.
Its original vector study is `aura/assets/appearance/stealth-tattoo-v5.svg`.

Preview with `-AuraFaceStudy=V5 -AuraHairStudy=V6 -AuraSkinStudy=V7
-AuraTattooStudy=V5`. The manifest is `Saved/Aura/stealth-refinement-V6.json`.
The source MetaHuman eye size and facial proportions still differ from the
illustration. Voice following, mouth/idle controls, fitted outfit V6,
transformations and cloth behavior retain their existing implementation.

### Lifted crown, violet eyes and feathered ink V7

`tools/unreal_build_stealth_refinement_v7.py` retains Face V5 geometry and adds
five lifted crown clumps to Hair V7 (86 locks, 19,212 vertices). The darker roots
and violet tips remain. FaceSkin V8 softens lip/nose color and extends only the
outer eye wing. It selects separate V3 eye materials with a modest iris-scale
adjustment, clearer violet color and reduced vein/normal detail. Eye globes,
gaze, closing lids and expression controls remain in their original frame.

TattooSkin V6 adds seven short, tapered interior ribs to the shoulder curls.
The bounded arm mapping and waist crest remain; earlier tattoo versions still
generate exactly the same shader and SVG. Preview with `-AuraFaceStudy=V5
-AuraHairStudy=V7 -AuraSkinStudy=V8 -AuraTattooStudy=V6`. The manifest is
`Saved/Aura/stealth-refinement-V7.json`, and the original vector study is
`aura/assets/appearance/stealth-tattoo-v6.svg`. This remains an intermediate likeness.

### Bounded hair-tip motion V8

`tools/unreal_build_stealth_hair_motion.py` duplicates Hair V7 into a separate
CPU-readable Hair V8; it preserves the authored geometry and materials.
`UAuraHairDynamics` creates a matching procedural surface and drives a critically
damped response from actual head translation and rotation. The scalp and first
28 percent of each lock stay pinned. Tip displacement is capped at 0.65 cm.
Normals retain their imported smoothing at rest and update as the tips bend.

Pause holds the rendered hair. Resume clears stale velocity while retaining the
held shape; disconnect restores the authored rest shape. Reconnect, teleports
and long frame stalls reset the motion safely. The original static mesh remains
the fallback when the prepared asset is missing or incompatible.
`-AuraStaticHair` bypasses secondary motion for comparison. Earlier hair versions
remain static. This is restrained secondary animation, with no strand, scalp or
environment collision solver; it does not replace the garment cloth simulation.

`tools/unreal_hair_smoke.py` checks the real rendered mesh through nods, gaze,
pause, resume, disconnect and teleport. The Hair V8 run measured 22,860 runtime
vertices (including seam duplicates), 7,380 pinned vertices, zero root motion and
a 0.53 cm peak tip offset. `hair-status.json` reports bounds and update timing.
`-AuraHairPreview` optionally captures a short sequence after a nod for visual
inspection; normal launches do not record frames. Face, voice, mouth/idle,
transformations and garment cloth retain their existing implementation.

### Curved hair and softer facial contour

`tools/unreal_build_stealth_refinement_v8.py` authors Face V6, Hair V9,
FaceSkin V9 and TattooSkin V7. The new face shape narrows the full lip volume,
softens its projection and refines the central chin and nose. It retains the
original eye/neck protection, all reference bones and expression controls, and
the 2 cm authoring displacement limit. The quieter lip color and slightly angled
brows keep the existing V3 violet eyes and blink-priority behavior.

Hair V9 curves and flattens the forehead clumps, shortens the tattoo-side ends,
and brings purple farther into the underlayers. It retains 86 locks, the same
19,212 authored vertices, triangle layout and root-to-tip UVs. The scalp is
unchanged. CPU-readable data keeps the existing bounded secondary motion active;
its motion limits and pause/disconnect behavior are unchanged.

TattooSkin V7 replaces long outward prongs with unequal returning curls and a
curved waist crest. Its rest-space wrapping, arm-radius guard and exposed-skin
bounds stay unchanged. Versions 1–6 still generate the same shader and SVG.
The original vector study is `aura/assets/appearance/stealth-tattoo-v7.svg`.

Preview with `-AuraFaceStudy=V6 -AuraHairStudy=V9 -AuraSkinStudy=V9
-AuraTattooStudy=V7`. The authoring manifest is
`Saved/Aura/stealth-refinement-V8.json`. Prior versions remain available. This
remains an intermediate likeness to the approved artwork.

### Illustrated proportions, clumped hair and matte shading

`tools/unreal_build_stealth_refinement_v9.py` authors Face V7, Hair V10,
FaceSkin V10, Eye V4 and TattooSkin V8. The illustrated rig's head is an explicit
comparison target. Face V7 makes the lower face more compact and reduces nose
and lip projection. It also enlarges the eye surface and surrounding lids
together, by up to 18 percent horizontally and 13 percent vertically around
the original eye centers. Depth, gaze/lid pivots, skeleton and expression
controls remain unchanged. The new study has a 2.8 cm authoring displacement
limit; earlier studies retain their 2 cm limit. Because the eye shape changes,
native blink and off-center gaze inspection are required alongside curve tests.

Skin V10 combines a half-strength lit base with normal-based graphic emissive
fill at approximately 0.55 of the unscaled skin color before its tone bands.
It uses `DEFAULT_LIT`, roughness 0.92 and specular 0.04, retaining local form and
scene shadows while softening the photographic skin treatment. Lip/nose
contrast is deliberately retained. The original folding lids and lashes remain;
only the outer eye wing is painted. Eye V4 reduces iris/sclera detail and veins
while keeping the violet palette. TattooSkin V8 applies the same warm matte
treatment to the body and retains V7's original tattoo linework and mapping.

`tools/stealth_illustrated_hair.py` replaces the stacked thin locks with 56
broader curved clumps, a lifted asymmetric crown, shorter exposed-temple layers
and selected split ends. The main fringe stays dark with cool painted
highlights. Violet begins at 28 percent of the underlayer length and reaches
the brighter `(0.36, 0.045, 0.64)` tip color. The unchanged scalp and root-to-tip
UV convention preserve bounded hair dynamics. There are 17,952 authored
vertices, including 5,856 pinned vertices; runtime seam duplication can increase
those counts. The 0.65 cm motion cap and pause/disconnect behavior remain.

Preview with `-AuraFaceStudy=V7 -AuraHairStudy=V10 -AuraSkinStudy=V10
-AuraTattooStudy=V8`. The manifest is `Saved/Aura/stealth-refinement-V9.json` and
the native comparison image is `docs/images/stealth-striker-v11.png`. This is a
more distinct illustrated study, still an intermediate likeness rather than a
finished match to the artwork. Prior assets and the separate illustrated rig
remain available.

### Sharper face, split spikes and garment panels

`tools/unreal_build_stealth_refinement_v10.py` authors the previous Face V8,
Hair V11, FaceSkin V11 and TattooSkin V9, retaining Eye V4. Face V8 further
tapers the side jaw, reduces mouth width and lip thickness, narrows the nasal
base locally and raises the mouth corners by up to 0.24 cm. The eye region and
surrounding lids enlarge together by up to 26 percent horizontally and 23 percent
vertically, with a slight outer-eye tilt. Original eye depth, bone pivots, DNA,
expression controls and the protected neck remain; the total displacement guard
is still 2.8 cm. Native closed-blink, speaking and off-center gaze inspection is
required because geometric bounds alone cannot establish expression fit.

Skin V11 and TattooSkin V9 use a warmer shared palette and a higher graphic
shadow floor. They retain V10's matte `DEFAULT_LIT` base and restrained emissive
fill, with roughness 0.92 and specular 0.04. Only the outer eye wing is painted;
the folding lids retain their original surface and lashes. The tattoo linework
and rest-space wrapping are unchanged, as are the V4 eye materials.

`tools/stealth_illustrated_hair_v2.py` authors Hair V11 with 77 locks, including
full-length companion spikes. The shorter, unequal fringe exposes the eyes;
split ends, forward violet side layers and broken painted streaks move the
silhouette toward the illustrated head. It contains 24,252 authored vertices and
7,620 pinned vertices; runtime seam duplication may increase these counts. The
scalp is identical to V10, UV.y remains root-to-tip, and CPU-readable data keeps
the existing 0.65 cm bounded motion and pause/disconnect behavior. The previous
hair author and assets remain available.

`tools/unreal_build_stealth_garment_detail.py` authors outfit V8 after the V7
garment dependencies. New materials distinguish charcoal fabric, satin leather,
angular violet panel piping and strap edges. Saved LOD0 position/triangle hashes
match V7 exactly. That material pass did not shorten the crop hem or add the
illustration's hanging buckle straps; V9 addresses those shapes below. Voice,
mouth and idle, conversation gestures, outfit transformations and Mantle cloth
retain their existing behavior.

Preview with `-AuraFaceStudy=V8 -AuraHairStudy=V11 -AuraSkinStudy=V11
-AuraTattooStudy=V9 -AuraWardrobeStudy=V8`. The manifests are
`Saved/Aura/stealth-refinement-V10.json` and
`Saved/Aura/stealth-garment-detail-V8.json`; the native comparison image is
`docs/images/stealth-striker-v12.png`. This remains an intermediate likeness:
the face still has realistic proportions and the crown clumps remain smoother
than the target's tousled layers. The illustrated rig remains intact and is the
benchmark for further work.

### Pointed chin, tousled crown and shorter crop V13

`tools/unreal_build_stealth_refinement_v11.py` authors Face V9, Hair V12,
FaceSkin V12 and TattooSkin V10, retaining Eye V4. Face V9 narrows the central
chin tip and lip width while keeping chin height, V8's eye dimensions, gaze/lid
pivots, DNA and the original expression rig. The 2.8 cm displacement bound and
neck protection remain. Skin V12 firms the outer brow angle; the warm matte
palette, graphic shadow treatment and tattoo linework retain the V12 pass's
existing approach.

The source body texture contains baked undershirt colors, including warm edge
texels that escape its older chroma mask. TattooSkin V10 strengthens the existing
warm skin tint only over the newly exposed abdomen, with soft height and width
bounds. Original ink is applied after that blend; the UVs, arm tattoos and
normal-based shading remain. The corrected native bust shows the pale baked
hem line removed, with the waist tattoo retained.

`tools/stealth_illustrated_hair_v3.py` gives Hair V12 shorter overlapping crown
tufts and a more irregular upper fringe. The asymmetric partial-eye fringe,
forward violet side layers and fitted scalp remain. Its 89 locks contain 27,852
authored vertices. Full roots, root-to-tip UVs and CPU-readable mesh data retain
the existing bounded secondary motion; this is not a hair collision solver.

`tools/unreal_build_stealth_crop.py`, with `tools/stealth_crop_geometry.py`, authors
outfit V9 from the same fitted body and V8 details. It moves the crop's lower
boundary from 110.5 to 116 cm, exposing actual body skin and UVs below the new
hem. A fitted band at 116–118 cm and two short, slightly unequal buckle straps
replace the old lower band and buckle. All V8 material slots are reused.
The obsolete 110.5 cm mesh cut is removed to avoid splitting recomputed skin
normals across the newly exposed abdomen. The separate texture-color cleanup
above addresses the baked clothing edge that a geometry change alone retains.

The garment author checks the original 342-bone hierarchy and rest transforms,
saved topology counts, normalized waist-region weights and unchanged source
package hashes. Surface weights are interpolated from the exact fitted body;
existing neck, jewelry and boot details are retained. The new straps follow
body skinning and have no independent cloth simulation. Mantle V2, its cloth
solver, conversation gestures and the voice/mouth/idle systems are unchanged.

Preview with `-AuraFaceStudy=V9 -AuraHairStudy=V12 -AuraSkinStudy=V12
-AuraTattooStudy=V10 -AuraWardrobeStudy=V9`. Authoring manifests are
`Saved/Aura/stealth-refinement-V11.json` and `Saved/Aura/stealth-crop-V9.json`.
The V13 native bust is `docs/images/stealth-striker-v13.png`. The higher hem,
hanging straps and corrected abdomen were visually inspected, along with
speaking, closed blinks, gaze and an explanatory pose. The native build, 146
staged-source tests, 35 voice/conversation tests and all 82 native checks passed.
Outfit/cloth and conversation checks were repeated after the abdomen correction.
The broad fringe clumps and
realistic facial planes remain an intermediate interpretation of the illustrated
head; this sampled view does not establish all-pose fit. Earlier assets and the
illustrated rig remain available.

### Quieter facial planes, layered fringe and angular panels V14

`tools/unreal_build_stealth_refinement_v12.py` authors Face V10, Hair V13 and
FaceSkin V13 after the V11 appearance author. TattooSkin V10, including the
bounded abdomen cleanup and original ink, and Eye V4 are reused unchanged.
Face V10 modestly tapers the lower cheeks and reduces their forward projection
by a weighted 0.18 cm; a separate weighted 0.10 cm adjustment reduces lip
projection. The smooth masks retain the V9 chin, V8 eye fit, closing lids,
neck protection, DNA and original expression controls. The existing 2.8 cm
combined displacement bound remains.

Skin V13 reduces inherited photographic nose/lip contrast through the face-color
shader, retaining the brows, outer eye wing and warm graphic shading. The
simplified illustrated material has no normal-map input or `Normal Global
Strength` parameter; this pass adds no runtime normal-map override.

`tools/stealth_illustrated_hair_v4.py` replaces the broad foreground fringe with
narrower, staggered clumps and sharpens the forward violet layers while preserving
the fitted scalp and compact crown. Its 92 locks contain 28,752 authored vertices,
including 8,880 pinned vertices. The three material-section roles, root-to-tip
UVs, full roots and CPU-readable data retain the existing 0.65 cm bounded motion.
Runtime seam duplication may increase the reported vertex counts.

`tools/unreal_build_stealth_crop_detail.py` authors Outfit V10 from V9. Angular
violet panel outlines and quiet plum insets, layered band shading, violet strap
faces and a small faceted pendant refine the illustration's outfit details.
The fitted surface geometry, raised hem, clean abdomen, body rig, transformation
assets and Mantle cloth solver remain. See [wardrobe](wardrobe.md) for the exact
material slots, pendant geometry and preservation checks.

Preview with `-AuraFaceStudy=V10 -AuraHairStudy=V13 -AuraSkinStudy=V13
-AuraTattooStudy=V10 -AuraWardrobeStudy=V10`. Manifests are
`Saved/Aura/stealth-refinement-V12.json` and
`Saved/Aura/stealth-crop-detail-V10.json`. The V14 image path is
`docs/images/stealth-striker-v14.png`. The build, 146 staged-source tests,
35 voice/conversation tests and all 82 native checks passed. The native bust,
closed blink, speaking, smile, left/up gaze and explanatory pose were inspected
against the reference. An older jagged collar edge remains visible in angled
poses; a color-only trial did not fix it and was reverted to the validated skin.
Further collar fitting and facial likeness work remain. Voice transport, mouth amplitude, conversation
gestures and idle controls are unchanged. The tested V13 paths above and the
illustrated rig remain available for comparison and rollback.

### Confident face, broken fringe and face-driven collar V15

`tools/unreal_build_stealth_refinement_v13.py` authors Face V11, Hair V14 and
Skin V14, retaining TattooSkin V10 and Eye V4. Face V11 adds small unequal
mouth-corner lifts, a flatter lower-cheek transition and restrained nasal-base
narrowing. The original expression and speech controls remain additive; the
existing eye/neck masks and 2.8 cm combined displacement bound are retained.
Skin V14 replaces the diffuse lip patch with a narrower warm tint, softens baked
nasal contrast, adds a small soft under-nose color plane and straightens the
tapered brows. The earlier outer-wing shader block is unchanged; no new ink
crosses the folding lids and no normal-map override is added.

`tools/stealth_illustrated_hair_v5.py` changes 17 foreground locks to break up
the parallel fringe: one longer central sweep, shorter independent neighbors
and alternating outward layers. The fitted scalp, compact crown and violet
layers remain. The 92 locks retain 28,752 authored vertices, 8,880 pins, all
triangles/UVs, complete roots and the existing bounded secondary motion.

The older collar's geometry came from the face, but its weights had been
transferred to the 342-bone body mesh, whose recovered surface ends below the
neck. That transfer assigned neck fabric to nearby spine/clavicle influences
instead of retaining the source's facial neck weights. Changing the skin color
did not address this binding mismatch.

`tools/unreal_build_stealth_collar.py` authors Outfit V11 with body-driven
Surface/Details meshes and a separate `SK_StrikerNeck_V11` on the original
875-bone face rig. Its continuous fitted shell and band retain the original
face weights, with a fine violet top binding and a face-weighted buckle. The
runtime follows the already evaluated Face component and does not run another
facial animation instance on the collar. See [wardrobe](wardrobe.md) for the
two rig contracts and configuration. Body shape, crop, abdomen, pendant, straps,
transformations and Mantle cloth solver remain unchanged.

Preview with `-AuraFaceStudy=V11 -AuraHairStudy=V14 -AuraSkinStudy=V14
-AuraTattooStudy=V10 -AuraWardrobeStudy=V11`. The author manifests are
`Saved/Aura/stealth-refinement-V13.json` and `Saved/Aura/stealth-collar-V11.json`.
Collar authoring completed with saved topology, original rig/rest transforms,
normalized weights and source-package preservation checks. The native bust,
neutral, speaking, happy, closed blink, left/right/up/down gaze and explanatory
views were inspected; the previous exposed skin islands at the collar are absent
in those views. The accepted bust is `docs/images/stealth-striker-v15.png`.
The native build, 146 staged-source tests, 35 working-tree voice/conversation
tests and all 87 native checks passed. All 121 staged Python files still match
the tested snapshot. Native checks comprise 11 automation, 26 face/motion,
26 outfit/cloth, 11 hair and 13 conversation checks. Hair roots stayed fixed;
tip displacement peaked at 0.545958 cm, with 33,388 runtime vertices and 10,204
pins including seam duplicates. The 714-particle cloth had zero sampled
penetration against its 21 fitted body proxies.

The restored minimized voice host produced fresh advancing frames with voice
enabled, unpaused and in standby. Its log confirmed the selected face/hair/skin,
all three garments and the Face-driven 875-bone neck. A read-only device check
confirmed Voicemeeter B1 remains the unmuted default for all three capture roles,
with playback routing unchanged. These checks preserve the voice connection
setup; no live-call or microphone-recording test is claimed.
The face still has realistic planes and the collar remains tall and boxy;
further design work is needed to match the illustrated target. V14 assets and
captures remain available for rollback and comparison.

## First material pass

`AuraAppearance.cpp` applies a runtime palette to the assembled character: dark
hair with violet dye, violet iris multiplication, and charcoal/violet clothing
colors. It uses the existing materials' parameters, preserving the facial rig,
groom and clothing textures. It does not save or overwrite Epic assets. The same
palette is used in the stage and desktop host; restart the host after rebuilding.
Launch Unreal with `-AuraOriginalMaterials` to inspect the unmodified preset.

The parameter names were inspected on the locally assembled UE 5.6.1 asset.
Missing parameters emit warnings rather than substituting unrelated materials.
This is color direction only: baked iris texture affects the resulting tint, and
different groom LODs and lighting can change the apparent saturation. The fallback
messy bob uses near-black roots and stronger violet ends. Desktop rendering
uses its fitted cards with denser opacity because the transparent capture does
not accumulate temporal antialiasing. This remains an intermediate cut, not the
illustration's finished spiky silhouette.

## Mouth and quiet presence

The November 26 motion pass keeps the approved purple-haired Stealth Striker
artwork as the target and the assembled MetaHuman as a temporary body. The
renderer maps the existing audio-level signal to at most 58% jaw opening, with
a 35 ms attack and 65 ms release. Quiet gaps close smoothly; sustained silence
fully closes the mouth. Pause or a lost producer clears it immediately. The
ChatGPT audio follower and its stored opt-in are unchanged; this remains
volume-driven animation, not phoneme recognition.

`aura/conversation_presence.py` now decorates neutral desktop snapshots with
conversational posture, occasional nods, a restrained explanatory hand gesture,
small glances and brow movement. It uses actual connection/playback state;
it does not interpret conversation text or infer the user's emotions. A short
speech-gap hold avoids restarting the pose at every quiet syllable without
inventing mouth amplitude.

The standard ChatGPT output follower supplies speaking behavior. When the
optional local direct-chat host provides fresh call/microphone and task-state
signals, the same layer also supplies attentive listening and a thinking glance.
Wake-word standby does not count as active listening, and an output-only audio
connection cannot establish that the user is speaking. Explicit gestures,
expressions, posture and gaze take priority. Pause, stop, stale transport and
source changes clear or suspend the automatic cues. The existing voice transport,
audio amplitude, wardrobe requests and cloth solver remain independent.

A small additive upper-body layer uses a 4.8-second breathing cycle and head
offsets below one degree per axis. It leaves root, pelvis and leg transforms to
the existing authored clips, fades under walking and deliberate gestures, and
settles during speech. Pausing holds the body pose. Blinks use unequal quiet
intervals with a quick close and slower reopening.

`Aura.Presence` native automation tests check mouth response, frame-rate
independence and motion bounds. `tools/unreal_runtime_smoke.py --metahuman`
checks evaluated bones/curves, silence, pause, gaze and reconnect behavior;
`--offscreen` runs that stage without opening a window. These changes do not
complete the final face, spiky hair, outfit detailing or tattoos.

## Next asset work, in order

The [fitted wardrobe contract](wardrobe.md) describes importing full outfit parts
and enabling them on the existing animated body. The November 26 local V6 study
adds a fitted halter crop, shorts, thigh straps, gauntlets and platform boots with
violet trim, a closer neckline, layered jewelry and more visible belt hardware.
The original
Techwear remains available as a fallback. The complete
fitted body drives the new clothing without changing the mouth/idle layer or
ChatGPT audio follower. Face and tattoo studies are now present; final illustration
and texture polish remain unfinished.

### Fallback hairstyle: fitted messy bob

The configured fallback groom is Epic's `Hair_M_BobMessy`, fitted to Aura's existing
face. A local desktop check on 2026-09-15 showed a fuller outline and side-swept
fringe compared with the previous layered groom. It remains an intermediate
hairstyle: the illustrated spikes, violet tip definition and final shading are
not complete. No face geometry or rig was changed.

Prepare this optional local asset once:

```powershell
python tools/unreal_body.py prepare-hair --hair-style Hair_M_BobMessy
```

The provenance report is `Saved/Aura/messy-bob-hair-manifest.json`. Prepared styles
have separate asset and binding paths, so preparing the bob preserves the layered
groom. `[Aura.Appearance]` in `Config/DefaultGame.ini` selects `Groom` and
`GroomBinding`; always change both together. Restart the host to apply a selection.
Missing or incompatible pairs retain the assembled preset. To return to the
previous layered style, set both paths to `Hair_M_Layered` and
`Hair_M_Layered_Binding` under `/Game/Aura/Appearance`, or remove both settings.
`-AuraOriginalHair` bypasses this selection entirely.

### Preserved layered hair

After assembling the face, run `python tools/unreal_body.py prepare-hair` once,
then restart the desktop host after selecting that pair. This copies Epic's installed medium
layered groom and creates a binding from its reference head to Aura's face under
`/Game/Aura/Appearance`. The runtime uses this pair when compatible; missing assets
keep the assembled hair. `-AuraOriginalHair` explicitly selects the preset hair.
The local provenance report is `Saved/Aura/layered-hair-manifest.json`.

When replacing the assembled groom, the runtime clears its old material overrides
before applying the new groom and Aura palette. The locally assembled coiled hair
uses cards/strands/helmet slots, while the layered groom uses strands/cards/helmet.
Keeping overrides by index therefore applies the wrong material to the first two
slots. Each replacement must start from its own groom materials, not the previous
hairstyle's textures or slot order. The original-hair option retains the assembled
materials because it bypasses replacement.

The groom retains references to installed MetaHuman Creator content. Packaging
must migrate those dependencies before distributing a standalone build. The
generated files stay local and are not relicensed or committed as MIT assets.
This improves the silhouette; it does not finish the illustrated spiky cut or
establish final hair physics. Rebind and inspect after changing the face mesh.

1. Replace the short coiled preset hair with the approved layered silhouette and
   violet ends. Keep compatible groom bindings or a properly skinned hair mesh.
2. Refine the fitted Stealth Striker study, its straps, fabric detail and boots
   around the existing body proportions. Reuse its skeleton and animation library.
3. Refine facial proportions toward the illustration while retaining expression
   controls; then add the tattoo textures and accessories.

Use original or appropriately licensed assets. Record provenance before importing
third-party content. MIT source licensing does not relicense Epic binaries.
Do not treat recoloring the temporary preset as completion of these asset gates.

For appearance-only changes, build if native code changed and inspect the affected
materials in one live session. Repeat broader behavior tests only when animation,
speech, lifecycle or shared interfaces change; no new demo recording is required.
