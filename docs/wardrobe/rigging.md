# Rigging, fitting and animation requirements

**New garment geometry is on hold.** This document records existing constraints and future acceptance work.

## Existing runtime contract

Reviewed against repository commit `0691f1c6a65e2e9d9b98073f8bc1d1782209d4db`; see the [wardrobe guide](../wardrobe.md), [loader source](../../unreal/AuraBody/Source/AuraBody/AuraWardrobe.cpp) and [native compatibility test](../../unreal/AuraBody/Source/AuraBody/AuraWardrobeTests.cpp).

- Preserve the skeleton contract of `SKM_AuraPrototype_Ada_BodyMesh`, not an arbitrary MetaHuman size. The local audit validated `SK_AuraFoundation_V8` as a complete rig/weight donor; the current Surface V68 chest differs from that export, so exact torso fitting requires the source decision below.
- Preserve retained bone names, parent relationships and local rest transforms, including every retained bone's parent chain.
- The loader accepts up to eight local skeletal garment parts and validates all parts before hiding the assembled outfit.
- Parts follow the body's pose through Unreal's leader-pose mechanism.
- Extra cloth bones, independent cloth simulation and automatic body masking are unsupported by the current contract.
- Replacement covers the complete assembled outfit; independent top/bottom switching is not implemented.
- Missing or incompatible parts retain the preset. `-AuraOriginalOutfit` bypasses the replacement.

Modular authoring and independent customization are the desired Vesper design. They must not be represented as already implemented runtime switching. Any required contract expansion needs its own scoped proposal.

## Body export validation and remaining prerequisites

The 2026-12-12 [body validation](body-validation.md) found and exported the existing `/Game/Aura/Body/SK_AuraFoundation_V8` unchanged. Its native 342-node hierarchy matches the local runtime leader `SK_FittedBodyReference`; Blender represents the root as the armature object plus 341 bones. All 32,334 exported vertices retain valid normalized weights, topology matches the source, and basic arm, thigh and spine pose checks passed.

The older `Surface.fbx` also passes structural and skinning checks against `SK_StrikerSurface_V68`, but omits feet and lower legs. In the existing Blender files, use the hidden rigged originals for inspection; the visible editing copies have no armature modifier.

The [proportion and head/neck follow-up](body-validation.md) measured up to 1.4539 cm of chest difference between the complete foundation and current Surface V68. All 32 shared body/face joints and the 92 paired boundary vertices' weights align in three captures. The subsequent [unobstructed seam inspection](body-validation.md#unobstructed-upper-chest-seam-inspection) distinguishes the ~1 mm paired-vertex offset from the actual small lip: the affected front edges mostly overlap, with a ~0.27 mm normal step and a thin shading line in the isolated neutral-material replay. No correction was made.

Before garment fitting, identify the exact torso source while preserving the current skin, agree how the existing shader profile will be previewed without double application, agree the recommended seam-cleanup scope and final exposed-neckline acceptance, and confirm permitted contributor access and export checksum. P1 changes rendered vertex heights by up to 13 cm; head scale 1.12 and head-profile value 0.90 are separate controls, and the latter is not uniform scaling. An isolated Unreal round trip and broader existing-animation checks remain open. The body binary and detailed local logs are not published here. Construction still requires the maintainer to lift the geometry hold.

Use separate candidate paths and preserve the existing body, face, hair, garments and animation clips. Do not rename/reparent bones, alter rest transforms or replace existing animations to make a garment pass.

## Recommended seam cleanup

Inspection is complete; minor cleanup is recommended before final acceptance of an outfit exposing the join. After the maintainer lifts the geometry hold, align existing boundary positions and reconcile normals/tangents in a separate candidate while retaining the established rig, skin weights, torso shape and animation behavior. Preserve the separate Face and Surface roles; do not assume a mesh merge is appropriate. Validate the result in Unreal with actual materials, close/oblique views and the relevant existing animations before integration. This recommendation does not authorize edits during the hold.

## Future acceptance evidence

After the maintainer lifts the geometry hold:

1. Compare garment shape and proportions with panel 03, including the central visual hierarchy.
2. Validate skeleton compatibility separately from skin-weight and visual-fit quality.
3. Inspect shoulders, waist, hips, knees and other contact areas under existing idle, gesture and movement poses; report clipping, stretching and clearance failures.
4. Check materials, seams, layering, intended LODs and performance using the actual imported candidate.
5. Demonstrate preservation of the existing animations and a working fallback before requesting activation.
6. Record tested engine/tool versions, source assets, actual results and untested cases.

The existing `Aura.Wardrobe.RigCompatibility` test covers the skeleton contract, not visual fit, material quality or Vesper readiness. The body inspection and basic pose checks are recorded separately; no Vesper garment, full animation-suite or Unreal round-trip acceptance is claimed.
