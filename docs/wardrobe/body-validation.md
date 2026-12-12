# Existing Aura body export: validation and remaining work

Validated 2026-12-12 using Unreal Engine 5.6.1 and Blender Python 5.3.0.

**Structural and skinning checks passed. New Vesper geometry remains on hold.**
This was inspection and export of existing Aura assets, with no geometry construction or edits to source assets and animations. It does not establish garment fit or production animation readiness.

## Validated source and export

The existing `/Game/Aura/Body/SK_AuraFoundation_V8` was exported unchanged as `SK_AuraFoundation_V8.fbx`. It contains feet, legs, torso, arms and hands through the lower neck. The head/face uses a separate rig and is not included.

| Check | Result |
| --- | --- |
| Native geometry | 30,455 vertices; 60,816 triangles. |
| FBX readback | 32,334 vertices; 60,816 triangles. Additional vertices are seam splits. |
| Armature | Native 342-node hierarchy; Blender imports 341 bones plus the `root` armature object. No missing deform bones or parent errors. |
| Target rig | Bone names, parents and local rest transforms match the inspected local `SK_FittedBodyReference` exactly; compatible with the base body skeleton. |
| Skin weights | All 32,334 exported vertices weighted; zero invalid or unmapped positive weights. Up to 12 positive influences per vertex across 285 used bones. |
| Weight preservation | Maximum source-to-export weight difference: 0.0. Maximum weight-sum error: 4.5868e-8. |
| Geometry preservation | All exported vertices matched the native mesh; triangle topology matched exactly. Maximum position difference: 0.000015736 cm. |
| Basic deformation | Independent 12-degree rotations of `upperarm_l`, `thigh_l` and `spine_03` moved vertices, produced finite positions and returned exactly to rest. |
| UV presence | One UV layer present; no texture or UV-quality acceptance implied. |
| Preservation | All eight inspected original source/configuration files remained byte-for-byte unchanged. |

Blender import used `automatic_bone_orientation=False` and `use_anim=False`. Comparison converted Blender world metres to Unreal centimetres as `(100*x, -100*y, 100*z)`. Do not rename or reparent the root to compensate for the importer's representation.

The export is **2,829,024 bytes**. SHA-256:

```text
340bcfc61c6ec45db4eeff36caf5ff04fc5690468c02f338f50d5207cad56ba5
```

Source `SK_AuraFoundation_V8.uasset` SHA-256:

```text
af6449d1c1c919478740c7199f58b36945f3982a5e070a71c15dac1bf191b1f2
```

The body binary and detailed audit files remain local with the maintainer. This page publishes the results and identity checks, not a downloadable body asset. Arrange access and confirm redistribution permissions through [issue #38](https://github.com/Alexflu/Project-Aura/issues/38) before a contributor handoff; the repository's source-code license does not establish body-asset distribution rights.

## Existing partial export and Blender copies

`Surface.fbx` also passed topology, hierarchy, weight and basic pose checks against the existing `SK_StrikerSurface_V68`. It has 24,406 exported vertices and 46,016 triangles, with source weights preserved exactly. It is a partial exposed-skin mesh: it begins 31 cm above ground and excludes feet and lower legs covered by the outfit.

Both `Aura - editable.blend` and `Aura - edit.blend` retain the rigged Surface originals in the hidden collection `Original export - rig and shape keys (hidden)`. Their visible `Aura - edit these parts` copies are static and have no armature modifier. Use the hidden originals for rig inspection; use the complete foundation when feet/lower legs are needed.

## Still needed

The export-validation prerequisite is complete; the final fitting target and production acceptance are not.

| Remaining work | Required evidence / gate |
| --- | --- |
| Contributor coordination and access | Agree a small task, confirm provenance/sharing permissions, provide the permitted local export and verify its checksum. Review and planning are welcome during the hold. |
| Final proportions | Compare the rest-space foundation with Aura's shader-adjusted rendered silhouette. Shader-based proportion adjustments are not baked into this FBX. |
| Head/body relationship | Review the separate head/face rig and neck alignment; do not assume a combined rig or validated seam. |
| Unreal round trip | Validate an isolated reimport with preserved hierarchy, transforms and weights; leave original assets and configuration intact. No round trip has been tested here. |
| Existing animation coverage | Exercise the actual idle, gesture and movement clips and inspect contact areas, stretching and clipping. Three bounded pose checks are not full animation acceptance. |
| Vesper construction and fitting | **Maintainer must explicitly lift the geometry hold first.** Then construct a separate candidate, transfer/review garment weights and validate fit. No Vesper garment exists from this work. |
| Materials and runtime integration | Implement the planned material controls separately; validate actual garment materials, LODs, performance, fallback and activation before integration. |
| Production distribution | Confirm licensing and redistribution for each production asset before publication. |

The [rigging requirements](rigging.md) and [contributor delivery sequence](contributing.md) define the later acceptance process. Main, existing assets and animations remain preserved. These results do not lift the geometry hold.
