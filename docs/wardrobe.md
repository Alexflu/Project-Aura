# Fitted wardrobe assets

The current local installation contains only MetaHuman's basic shirt and shorts.
No tactical jacket, trousers or boots have been added yet. The runtime now accepts
up to eight fitted skeletal garment parts without changing the animation adapter.

## Asset contract

Create or fit the outfit around `SKM_AuraPrototype_Ada_BodyMesh`. Preserve its bone
names, parents and local rest transforms. Garments may omit unused branches, but
must keep the parent chain of each retained bone. Do not substitute an arbitrary
MetaHuman body size or assume matching bone names are enough.

The first target is a complete outfit matching the reference: fitted black top,
grey tactical trousers, substantial boots, straps and violet accents. Import the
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

Restart the desktop host. All parts must load and match the body rig before the
assembled `SkeletalMesh` outfit component is hidden. Failure retains the original
outfit and logs the rejected asset and reason. `-AuraOriginalOutfit` bypasses the
replacement. Clear the config array to return to the default permanently.

## Current limits

This is a complete-outfit replacement, not separate top/bottom switching. Parts
follow the body's pose through Unreal's leader-pose mechanism; extra cloth bones,
independent cloth simulation and automatic body masking are unsupported. Fit the
geometry to prevent skin clipping and inspect shoulders, hips and knees in motion
before enabling an outfit. Rig compatibility alone does not establish visual fit,
material quality, weight quality or readiness for distribution.

The focused native check `Aura.Wardrobe.RigCompatibility` covers a fitted rig and
rejects foreign bones, changed proportions, changed parents and empty skeletons.
A real imported tactical garment remains necessary for end-to-end outfit signoff.

## Vesper planning and contributor recruitment

The [Vesper wardrobe initiative](wardrobe/README.md) adds the approved four-outfit
concept sheet, Vesper specifications, customizable palette and contributor guide.
Vesper is the selected primary concept; new geometry construction is on hold.
This planning direction does not change the runtime contract above or replace
existing assets and animations. Modular authoring and runtime palette controls
are planned, not newly implemented by the documentation.

The [2026-12-12 body validation](wardrobe/body-validation.md) confirms an unchanged
export of the existing complete `SK_AuraFoundation_V8` with compatible hierarchy,
matching skin weights and topology, and passing basic pose checks. The export
remains local. Follow-up proportion and head/neck checks found up to 1.4539 cm of
chest difference from the current Surface V68; shared joints and seam weights align
in the three captured poses. The subsequent unobstructed seam inspection is complete:
the ~1 mm paired-vertex offset is mostly lateral displacement/overlap, with a ~0.27 mm
normal step and thin shading line. Minor cleanup is recommended before final acceptance
of an exposed neckline. No correction was made; cleanup requires the geometry hold
to be explicitly lifted first.
Before fitting, identify the exact torso source, agree the existing shader-profile
workflow and future seam-cleanup acceptance, and confirm contributor access. Unreal
round-trip and broader animation checks remain open. Existing assets and animations
are preserved, and Vesper geometry construction remains on hold.
