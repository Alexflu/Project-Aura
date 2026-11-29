# Fitted wardrobe assets

The November 26 local Stealth Striker study replaces the Techwear silhouette with
a black halter crop, fitted shorts, thigh straps, fingerless gauntlets and platform
boots, with violet seams and metal buckles. It follows the far-right character in
`aura/assets/approved-direction.png`. It is a fitted design study, not final art.

## Stealth Striker study

`tools/unreal_build_stealth_striker.py` builds two local skeletal meshes under
`/Game/Aura/Wardrobe/StealthStriker`. Run it inside UE 5.6 Editor Python with the
GeometryScripting plugin enabled, after compiling the Aura editor module. The
default output version is V4; select V6 with `AURA_STRIKER_VERSION=V6`. It refuses
existing meshes to preserve local edits. V5 joins the adjacent loft rings before
computing normals, smoothing the collar/yoke, straps and boots, and uses a darker
fabric with restrained highlights. V6 replaces the broad shoulder yoke with a
fitted halter, slices its diagonal armholes for clean edges, and adds layered
chains, a forward-facing violet pendant, waist hardware, hip clasps and boot
laces. The neck section follows the original face surface and transfers its
weights to the fitted body. Use the matching V2-or-later face skin material to remove
the baked neck undershirt; V6 body skin also clears the warm pale armhole texels.
V4 and V5 remain available.
Close the desktop renderer before updating material assets it has loaded.

The optional `BodySkin` appearance selection adds original shoulder/upper-arm
and waist tattoos to the V6 exposed-skin slots. It does not replace the garment
meshes or alter their weights, transformations or cloth physics. See
`docs/appearance.md` for the separate face and ink authoring workflow.

The script recovers the complete body from the assembled character's fitted DNA;
it does not apply another body preset or refit the character. The assembled body
had clothing-hidden triangles stripped, so merely hiding Techwear exposed holes.
`SK_FittedBodyReference` retains the same bone names, parents and rest proportions.
The runtime validates the reference and every garment before switching. The
complete reference drives the existing animation at LOD0 while its rendered
surface is hidden; the fitted surface supplies clothing and exposed skin.

The separate skin material masks neutral grey underwear in the original texture
without editing that texture. Horizontal clothing boundaries split mesh triangles
at their hems. Details receive weights from the fitted body. The local provenance
report is `Saved/Aura/stealth-striker-V6.json`; generated assets remain under Epic's
terms and are ignored by Git. They are not included under the source MIT license.
The source script alone is insufficient without the installed MetaHuman assets.

The selected V11 set uses `ReplacesBodySurface=True`. `-AuraOriginalOutfit`
restores the assembled Techwear for comparison. Missing or incompatible assets
retain the original outfit. `-AuraWardrobeStudy=V11` previews the local set before
saving a selection. Keep the fitted reference alongside both garment assets.

### Continuous violet seams V7

`tools/unreal_build_stealth_seams.py` creates separate copies of the V6 surface
and details, preserving geometry, skin weights, skin, straps and hardware.
The surface's fabric and former violet-triangle slots use one material that
evaluates a narrow antialiased line in the mesh's rest frame. This removes the
large jagged color patches along the crop and thigh-high seams while letting
the trim follow every pose. The detail mesh keeps its original violet accents.
The author script checks the source slot layout and verifies material assignment;
runtime tests verify that both intended slots load the new shader.

Run it after authoring outfit V6. Its manifest is `Saved/Aura/stealth-seams-V7.json`.
The fitted reference, tattoos, transformations, cloth proxies and coat solver are
unchanged. The earlier V6 pair remains available with `-AuraWardrobeStudy=V6`.

### Illustrated panels and finishes V8

`tools/unreal_build_stealth_garment_detail.py` duplicates the V7 pair and adds
charcoal fabric, satin leather side panels, angular violet piping, strap edges,
subtle pocket/fly seams and subdued metal. All eight changed material slots are
checked in the native outfit and conversation tests. The author compares saved
LOD0 position/triangle hashes against V7 and preserves the skin slot and skeleton.
Its manifest is `Saved/Aura/stealth-garment-detail-V8.json`.

V8's hem and hardware geometry remain the V7 shape. Its material pass does not
paint exposed skin over fabric; V9 adds the shorter crop and hanging straps below.
Roll back from V8 with
`-AuraWardrobeStudy=V7`, or select both V7 garment paths in `DefaultGame.ini`.
The transformation garments and cloth solver are shared across these versions.

### Shorter fitted crop and buckle straps V9

`tools/unreal_build_stealth_crop.py` authors `SK_StrikerSurface_V9` and
`SK_StrikerDetails_V9` under `/Game/Aura/Wardrobe/StealthStriker`. Run it after
V8; its pure coverage and strap geometry helpers are in
`tools/stealth_crop_geometry.py`. Existing V8 assets are preserved.

The surface is rebuilt from `/Game/Aura/Wardrobe/SK_FittedBodyReference`, using
the established body proportions, UVs and clothing offsets. Its crop hem rises
from 110.5 to 116 cm, exposing 5.5 cm more actual abdomen. The new region uses
skin slot 0, including the normal runtime tattoo-material override. No painted
skin layer covers fabric. The obsolete cut at 110.5 cm is removed to avoid a
normal discontinuity across skin that is now visible; the lower-body clothing
boundaries remain.

The underlying body texture also contains a baked undershirt edge. Warm edge
texels can escape the older chroma mask and remain faintly visible through the
illustrated skin blend. The companion TattooSkin V10 author strengthens that
blend only within the exposed abdomen before applying the original tattoo ink.
UVs and normal-based shading are retained. The corrected native bust confirms
that the pale baked hem line is gone and the waist tattoo remains. The obsolete
mesh cut and the underlying texture edge are handled separately.

The details retain the V8 neck, jewelry, shorts hardware and boots. Only the old
lower crop band and its small buckle are removed (180 triangles). A new band
follows the actual body surface from 116 to 118 cm, with a narrow violet hem.
Two closed leather straps, 1.8 cm wide, hang to 108.2 and 107.6 cm, each with a
small metal buckle and rivet. Their weights follow the fitted body. They do not
have independent cloth simulation; Mantle V2's existing 714-particle coat solver
and transformation assets are untouched.

V9 reuses these V8 material slots; no new material assets are needed:

| Slot | Surface | Details |
| --- | --- | --- |
| 0 | Existing skin, with runtime tattoo override | Existing skin |
| 1 | `M_StrikerPanelFabric_V8` | `M_StrikerPanelFabric_V8` |
| 2 | `M_StrikerLeather_V8` | `M_StrikerLeather_V8` |
| 3 | `M_StrikerPanelFabric_V8` | `M_StrikerVioletTrim_V8` |
| 4 | `M_StrikerBrushedMetal_V8` | `M_StrikerBrushedMetal_V8` |

The author refuses unexpected material slots, existing V9 output assets and
source garments containing artist-added morph targets. It checks the original
342-bone hierarchy and rest transforms, saved triangle counts, normalized
weights throughout the changed waist region and sampled extremities, and
unchanged source package hashes. Rebuilt surface weights are interpolated from
the exact fitted reference; existing detail weights are carried through and
new detail weights use the same reference. The manifest is
`Saved/Aura/stealth-crop-V9.json`, including source asset and helper hashes.

Preview with `-AuraWardrobeStudy=V9`; use `-AuraWardrobeStudy=V8` for the previous
longer crop. The raised hem, hanging straps and clean abdomen were inspected in
the native bust and explanatory pose. All 25 outfit/cloth checks and 12
conversation checks passed again after the abdomen correction, including both
outfit transitions during speech and zero sampled body-proxy penetration.
These sampled views and the construction checks do not establish all-pose
clearance or final artwork quality.

### Angular panels, violet straps and faceted pendant V10

`tools/unreal_build_stealth_crop_detail.py` authors `SK_StrikerSurface_V10` and
`SK_StrikerDetails_V10` under `/Game/Aura/Wardrobe/StealthStriker`, after the
accepted V9 pair. The original geometry helpers are in
`tools/stealth_crop_detail_geometry.py`. Existing V9 assets remain available.

The fabric shader adds four-sided violet outlines and restrained plum insets
inside the fitted halter, with seams leading toward the raised hem. A new
leather shader aligns the layered dark edge, satin center and upper welt with
the 116–118 cm band. The hanging straps gain violet faces with black borders;
their buckles and rivets remain separate metal geometry.

The surface mesh is an exact geometry duplicate of V9. The detail edit removes
only the old pendant's six triangles, replacing them with a small closed kite
(16 triangles), flat facet normals and a thin metal setting (32 triangles).
The replacement is confined to the sternum region. The chain and its attachment,
crop band, straps, neck and remaining hardware stay intact. New pendant vertices
receive weights from the same fitted body. The 342-bone hierarchy and rest
transforms, skin slot and TattooSkin V10 abdomen cleanup are retained.

The V10 material slots are:

| Slot | Surface | Details |
| --- | --- | --- |
| 0 | Existing skin, with runtime tattoo override | Existing skin |
| 1 | `M_StrikerAngularPanels_V10` | `M_StrikerAngularPanels_V10` |
| 2 | `M_StrikerCropLeather_V10` | `M_StrikerCropLeather_V10` |
| 3 | `M_StrikerAngularPanels_V10` | `M_StrikerVioletTrim_V8` |
| 4 | `M_StrikerBrushedMetal_V8` | `M_StrikerBrushedMetal_V8` |

The author refuses existing destinations and unexpected source material layouts.
It checks unchanged surface geometry, the bounded pendant replacement, saved
detail topology, fitted bone rest transforms, normalized weights and source
package hashes. The manifest is `Saved/Aura/stealth-crop-detail-V10.json`, with
author/helper hashes and the material-slot mapping.

Preview with `-AuraWardrobeStudy=V10`; use `-AuraWardrobeStudy=V9` for the tested
previous crop, or restore both V9 garment paths in `DefaultGame.ini`. The native
bust was inspected for panel placement, band/strap finishes and the pendant.
All 25 outfit/cloth and 12 conversation checks passed, including both outfit
transitions during speech and zero sampled body-proxy penetration. Mantle V2 and its
714-particle cloth solver remain unchanged; the fitted straps still follow body
skinning rather than an independent strap simulation.

### Fitted collar on the original face rig V11

`tools/unreal_build_stealth_collar.py` authors `SK_StrikerSurface_V11`,
`SK_StrikerDetails_V11` and `SK_StrikerNeck_V11` after Outfit V10. The first two
retain the original 342-bone body rig; the separate neck garment retains the
original 875-bone face rig and its facial neck weights.

The older neck panel had been cut from the face geometry, then transferred to
the nearest body skin weights. The recovered body surface stops below the neck,
so nearby spine/clavicle influences replaced the source facial neck weighting.
The jagged edge seen in V14's angled poses therefore needed a geometry/pose
binding correction; the earlier skin-color trial did not fix it.

The V11 surface is an unchanged duplicate of V10. The body details remove only
the old neck panel, ellipse band and buckle: 1,633, 120 and 60 triangles,
respectively. The new collar is cut from the original face surface, retaining
its interpolated face weights. A fitted shell continues into a band beginning
at 145.5 cm and ending at 148.6 cm, with 0.55 cm rest clearance. Coincident cut
vertices share their offset to avoid a seam split. A fine violet binding follows
the actual top boundary, and the small buckle is fitted to the original neck.
Both additions use the same face weight source.

The saved neck has 2,789 vertices and 4,203 triangles on the 875-bone rig; 2,388
vertices retain facial bone influences. Its weights are normalized. Body details
retain 11,954 triangles and the original 342-bone rest transforms. The author
checks saved topology, both rig signatures and unchanged source packages in
`Saved/Aura/stealth-collar-V11.json`. The native bust, neutral, speaking, happy,
closed blink, left/right/up/down gaze and explanatory views were inspected.
The previous collar skin islands are absent in those views. The collar remains
tall and boxy as a design, and sampled views do not establish all-pose clearance.
All 26 outfit/cloth and 13 conversation checks passed, including both outfit
transitions during speech and the separate Face-driven neck binding. The
714-particle cloth had zero sampled penetration against 21 body proxies.

Surface and body Details retain the V10 material slots above. Neck uses the same
five-slot layout as Details, with `M_StrikerCollarLeather_V11` in slot 2; violet
trim and metal remain V8. No body-skin or face-color adjustment is used to hide
the collar edge. The raised crop, clean abdomen, straps, panels, pendant, chains
and lower hardware remain unchanged.

Material logging resolves runtime dynamic material instances back to their
authored parents while also reporting the active instance. Ordinary authored
material instances retain their own identity. This makes the intended collar
material visible in diagnostics without relaxing exact material-slot assertions
or changing the shaders.

The runtime validates each garment against its actual pose source before hiding
the assembled outfit. Body parts follow Body; the neck follows the evaluated
Face component, with a tick dependency and no separate animation or post-process
instance. A missing or incompatible face garment retains the assembled fallback.
If setup fails after the body reference was prepared, the runtime restores the
original body mesh, forced LOD and animation wiring and removes partial garment
components before continuing with the original outfit.
`-AuraWardrobeStudy=V11` selects all three parts. Saved V11 body paths always add
the matching Neck V11 once, even when `FaceGarments` already contains custom
pieces. Mixing V11 body parts with earlier built-in Stealth Striker parts is
rejected rather than combining their incompatible collar layouts.
An explicit saved configuration is:

```ini
[Aura.Wardrobe]
+Garments=/Game/Aura/Wardrobe/StealthStriker/SK_StrikerSurface_V11
+Garments=/Game/Aura/Wardrobe/StealthStriker/SK_StrikerDetails_V11
+FaceGarments=/Game/Aura/Wardrobe/StealthStriker/SK_StrikerNeck_V11
ReplacesBodySurface=True
```

Use `-AuraWardrobeStudy=V10` for the previous complete outfit. An explicit study
overrides saved body and face selections together. For a saved rollback, restore
both V10 body paths: the loader drops the built-in Neck V11 entry while retaining
unrelated custom face pieces. Removing the obsolete entry from the configuration
also keeps the saved selection clear. The separate neck is a fitted skinned garment,
not a new cloth simulation. Mantle V2 and the 714-particle solver are unchanged;
their native motion and transformation checks passed with the new neck attachment.

## Optional fitting reference: Epic Techwear

[Epic's MetaHuman Techwear Outfit](https://www.fab.com/listings/9e04c752-1979-4723-b78f-6d24afc532bc)
is a free parametric jacket, pants and shoes set with customizable materials. It
resizes in MetaHuman Creator. The user does not favor its appearance; it is only
an optional fitting reference, not the approved wardrobe direction. Prefer
separate customizable pieces matching the approved illustration.

On 2026-09-13, Fab in the installed Epic Games Launcher added the free asset to
its library and exposed Download only. The download then failed with
`FAB-FAB001` / `Unknown Error`. No usable package was obtained or imported.
Later that day, after updating and restarting Windows, the user downloaded
`oa_techwearoutfit.mhpkg` and `techwearbodypresets.zip` successfully using Chrome.
This removes the package-download blocker; it does not establish Windows Update
as the cause of the earlier failures. Do not repeat download troubleshooting.
The body-presets archive contains example G/H bodies, not required outfit parts;
do not apply those presets to Aura merely to use the outfit.

Download its `.mhpkg` from Fab, then run:

```powershell
python tools/unreal_import_techwear.py "C:\Users\Alexf\Downloads\oa_techwearoutfit.mhpkg"
```

The helper opens a full editor import session and targets
`/Game/Outfits/techwearOutfit`, the location required by the listing's texture
instructions. It refuses a populated destination. Inspect Unreal's import report;
successful discovery of the wardrobe item writes `Saved/Aura/techwear-import.json`
with the package checksum and source. Import is not a claim of successful fitting.

For a fresh character, drag `WI_OA_techwearOutfit` from the Content Drawer into
Hair & Clothing > Outfit Clothing, select it and click Wear. Select
`WI_DefaultGarment` and click Remove: wearing both causes the old shirt to
intersect the jacket. Save and assemble the same body proportions. Save the
generated character folder **and `/Game/MetaHumans/Common`** before launching
the host: assembly also creates shared groom textures and eyelash/fuzz materials.
Saving only the character folder leaves missing dependencies on a fresh launch.
Do not change facial geometry or body size just to match the outfit. Check the
assembled materials, shoulders/hips/knees and body masking before enabling the
new look. This parametric route does not require entries in `[Aura.Wardrobe]`.

Keep the package, imported assets and assembly local under their Epic/Fab terms;
they are not MIT source assets. On 2026-09-13, the full-editor import completed
with no messages in Unreal's Import Summary. It discovered
`WI_OA_techwearOutfit` at the required destination and wrote the local provenance
report. The downloaded package SHA-256 is
`3a552f031ef9430ed5fae643bde5a18b5545b71ed6f36dbccf19bb1bd08c4028`.
The local fitting and assembly completed on 2026-09-13; the generated assets were
saved and checked on 2026-09-14. The old garment was removed, clearing the visible
jacket overlap in Creator. No G/H body preset was applied and the rig was retained.
The previous authoring and assembled assets are backed up locally under
`Saved/Aura/Backups/pre-techwear`.

After assembly, run `py D:/Programs/Project-Aura/tools/unreal_audit_techwear.py`
in Unreal's console. It instantiates a temporary actor, checks the body/face and
jacket/pants/shoes materials, rejects a retained default garment, and writes
`Saved/Aura/techwear-assembly-audit.json`. The local actor passed with 342 body,
875 face and 342 outfit bones. This checks construction, not motion or visual fit.
The outfit exposes the existing charcoal/violet runtime palette parameters.
The desktop host was then launched with the saved assembly: it bound the layered
hair, applied the palette to 19 material slots and produced a live transparent
desktop surface. A clean relaunch after saving shared assets reported no missing
packages. The visible standing fit had no recurrence of the old-shirt overlap.
This is a limited local check; extreme poses, cloth dynamics, all LODs and the
approved final silhouette remain unfinished.
See also Epic's [outfit workflow](https://dev.epicgames.com/documentation/metahuman/building-an-outfit-asset-in-unreal-engine).

## Asset contract

Create or fit body garments around `SKM_AuraPrototype_Ada_BodyMesh`. Preserve its bone
names, parents and local rest transforms. Garments may omit unused branches, but
must keep the parent chain of each retained bone. Do not substitute an arbitrary
MetaHuman body size or assume matching bone names are enough.

For face-derived neck pieces, retain the original face skeleton and facial neck
weights, list them under `FaceGarments`, and validate against the evaluated Face
component. Do not transfer those weights to the nearest body surface. The V11
collar above is the first local garment using this separate pose-source contract.

The target is the approved Stealth Striker: fitted black halter crop and shorts,
thigh straps, substantial boots and violet accents. Import the
parts as skeletal meshes under `/Game/Aura/Wardrobe` with their materials. Record
the creator, source, license and any redistribution limits beside the local asset
manifest. The source code's MIT license does not cover third-party art.

Add this to the local project's `Config/DefaultGame.ini` only after importing the
actual assets (the following paths are examples, not shipped assets):

```ini
[Aura.Wardrobe]
+Garments=/Game/Aura/Wardrobe/SK_Top.SK_Top
+Garments=/Game/Aura/Wardrobe/SK_Trousers.SK_Trousers
+Garments=/Game/Aura/Wardrobe/SK_Boots.SK_Boots
```

Restart the desktop host. All parts must load and match their body or face rig before the
assembled `SkeletalMesh` outfit component is hidden. Failure retains the original
outfit and logs the rejected asset and reason. `-AuraOriginalOutfit` bypasses the
replacement. Clear the config array to return to the default permanently.

## Violet Mantle transformation study

The desktop controls now include **Transform to Violet Mantle** and **Return to
Stealth Striker**. A 3.2 second sequence charges violet ribbons, curls and unfurls
seven clothing modules, reveals the new silhouette, then settles. V2 adds curved
layered shoulder shells, tapered lapels, narrow violet piping and shaped split
coat hems. The fabric rolls out from the waist and twists around the hips; its
attachment edge stays pinned. The original Stealth Striker stays underneath.
The sequence uses a smooth acceleration/deceleration curve and ends with subtle
free-edge flutter, independently of the character's existing idle motion.

`tools/unreal_build_mantle_v2.py` creates subdivided meshes and materials in
`/Game/Aura/Wardrobe/MantleV2/`, refusing to overwrite existing meshes. V1 assets
and their authoring script are preserved. Run it in Unreal Editor Python with
GeometryScripting after building the native module. Generated assets remain local.
Root-to-hem UV coordinates guide deformation of 4,295 garment vertices at runtime.
The enabled ProceduralMeshComponent plugin supplies mutable mesh sections;
`UAuraWardrobeTransform` attaches them to the fitted bones and owns their animation
clock. `AuraGarmentDeform.h` defines the authored curls, twists, shoulder folding,
traveling ripples. Normals are rebuilt in linear time as surfaces bend.
This does not change the body/face mesh, expression curves,
audio follower or the 17-field behavior snapshot. Normal launches start in Stealth
Striker; selecting an outfit is not persisted yet.

### Cloth physics and body contact

`AuraClothPhysics.h` adds a position-based cloth solver to the two loose coat
panels. Its 714 particles have velocity, gravity, damping, low ambient air force,
stretch/shear/bend constraints and maximum-distance limits. The waist rows stay
attached. Simulation occurs in world space so the fabric reacts to movement and
keeps momentum; rendered vertices interpolate physical offsets from the lattice.
The earlier imposed idle flutter is disabled when physics is available.

The 3.2 second transformation remains the guide surface. Constraints follow its
changing lengths and stronger guide influence during the reveal preserves the
dramatic curls without discarding physical secondary motion. Steps are subdivided
to at most 1/120 second, with a bounded six-substep budget and capped catch-up time.
Pause freezes both the transformation and physical vertex positions. Disconnect
and reconnect reset momentum, and large teleports reset the cloth near its current
guide rather than stretching it across the scene.

Body collision uses the original assembled character's fitted physics asset,
`PHYS_AuraPrototype_Ada`, with 21 bone-following sphere/capsule shapes and an extra
0.8 cm clearance. Moving collision shapes are interpolated across substeps.
Both simulated particles and the actual mantle render vertices are projected
outside the proxies, including attached collar/shoulder/waist pieces during a
transformation. Bounding-box rejection avoids expensive checks against distant
body parts. If opposing joint normals trap sequential projection, a bounded
direction search verifies an exit outside the union of the nearby shapes.

The status file reports physics availability, particles, colliders, contacts,
remaining proxy penetration, physical offsets, mean speed, resets and substeps.
If the fitted physics asset or cloth lattice is unavailable, the authored
transformation remains available and `cloth_physics` reports false; that fallback
does not count as a successful physics verification.

Pause freezes an active transformation. Disconnect cancels it and returns to the
last completed outfit. Duplicate requests are ignored, concurrent requests are
rejected without resetting the clock, and requests from another behavior session
are rejected. Startup requests left on disk are ignored. Missing assets or the
original-outfit fallback disable the control while leaving the avatar available.

The separate `wardrobe-request.json` channel contains `version: 1`, a unique `id`,
the active behavior `session`, and `target: "stealth" | "mantle"`. The native
`wardrobe-status.json` reports availability, phase, progress, current/target
outfits and the request outcome. A partial or missing wardrobe status cannot
interrupt audio. The controls serialize clicks while a request is pending.

Validation: `Aura.Wardrobe.Transformation` checks clock boundaries, pause,
disconnect, reverse and independent mouth response. `Aura.Wardrobe.ContinuousFabric`
checks pinned roots, continuous vertex movement and the finished fit bounds.
`tools/unreal_outfit_smoke.py`
exercises the real rendered character, including session/duplicate guards, mouth
bones, quiet idle, blinking, both outfit directions, actual deformation signatures,
physical drape, body contacts during walking/waving, recovery from a stage
teleport, and frozen fabric on pause. `Aura.Wardrobe.ClothDynamics` and
`Aura.Wardrobe.ClothBodyCollision` test gravity, frame-rate stability, pinning,
pause, teleport recovery and moving-body collision. Its optional frame capture
uses the actual transparent overlay pixels. `-AuraTransformationPreview` records
each transition; `-AuraClothPreview` also captures the later motion exercise;
`-AuraCaptureOnly` keeps that test overlay hidden.

## Current limits

Violet Mantle combines authored transformation motion with physical coat panels
and body collision. Collision uses fitted proxies rather than every skin triangle;
cloth self-collision, collisions with arbitrary desktop objects and extreme-pose
fit guarantees remain unsupported. No transformation body pose or automatic outfit
persistence is added. Voice
tests use synthetic levels unless a live ChatGPT audio session is explicitly
reported; this feature does not add microphone capture or phoneme-based lip sync.

This is a complete-outfit replacement, not separate top/bottom switching. Body
garments follow the body's pose through Unreal's leader-pose mechanism; the V11
neck follows the original face pose. The mantle uses attached procedural surfaces and its own coat solver;
extra cloth bones and automatic body masking are unsupported. Fit the
geometry to prevent skin clipping and inspect shoulders, hips and knees in motion
before enabling an outfit. Rig compatibility alone does not establish visual fit,
material quality, weight quality or readiness for distribution.

The focused native check `Aura.Wardrobe.RigCompatibility` covers a fitted rig and
rejects foreign bones, changed proportions, changed parents and empty skeletons.
The local procedural study still needs artist refinement, side/back and extreme
pose inspection, and finished texture detail before final outfit signoff.
