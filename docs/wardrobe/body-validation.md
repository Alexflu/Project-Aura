# Existing Aura body export: validation and remaining work

Validated 2026-12-12 using Unreal Engine 5.6.1 and Blender Python 5.3.0.

**Structural and skinning checks passed. New Vesper geometry remains on hold.**
This was inspection and export of existing Aura assets, with no geometry construction or edits to source assets and animations. Follow-up proportion and head/neck checks found a chest-shape difference of up to 1.4539 cm and an existing upper-chest seam mismatch of about 1 mm. The rig/weight validation remains valid; exact fitting and production animation acceptance remain open.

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

## Body proportions

The follow-up compared the existing assets and saved material graphs, then inspected three fresh capture-only views of the configured Face V44, Surface V68 and Hair V41: front/full body, side, and turned/upward gaze. These checks measured existing behavior without constructing or correcting geometry.

### Torso source differences

| Existing asset | Role and measured limitation |
| --- | --- |
| `SK_AuraFoundation_V8` | Complete exported rig/weight donor; its chest is not an exact match for the current torso. |
| `SK_StrikerSurface_V68` | Current visible skin and the relevant existing torso reference; partial mesh without feet/lower legs. |
| `SK_FittedBodyReference` | Hidden pose leader. Its shape is also distinct from Foundation V8, despite compatible rigging. Do not substitute it as the displayed skin. |

Every one of Surface V68's 23,133 native vertices was compared with the closest triangle on Foundation V8 in rest space. **1,158 vertices differ by more than 0.001 cm**, confined to the chest/upper-torso band at source heights **119.58–133.72 cm**. The maximum closest-surface distance is **1.4539 cm at the front chest**. This is an unsigned comparison between existing surfaces, not a garment-clearance recommendation. Outside that band, the measured distance is at most 0.001 cm.

Foundation V8 and the hidden runtime reference share indexed topology, but 11,423 corresponding vertices differ by more than 0.0001 cm, with a maximum displacement of 2.8535 cm. Skeleton compatibility alone does not establish shape equivalence.

The prior FBX remains valid for rig and weight reference. Before fitting, identify and document the exact torso target using the current skin measurements; preserve the existing torso instead of silently replacing it with either complete-body reference. No merged or reshaped fitting mesh was produced.

### Existing appearance profile

Saved skin material readback confirmed the existing P1 height profile. It offsets rendered vertices upward by up to **13 cm at actor-relative height 94 cm**, with zero offset below 35 cm and above 148 cm. Its minimum height derivative is 0.638889, so this height map remains monotonic.

For example, the surface-height plane at the reference pelvis height of 94.077 cm maps to 107.077 cm. **The shader moves rendered vertices, not the skeleton's bone locations.** This existing profile is not baked into the raw FBX.

Both captured head transforms use uniform scale **1.12**, applied once. The head-profile value **0.90** selects sculpt strength, not a uniform 10% shrink; it corresponds to two-thirds strength and approximately 1.94 cm of upper-head translation along the scaled head frame. The lower attachment region remains outside that sculpt.

A fitting workflow must account for the existing rest-space shape and runtime profile without applying the adjustment twice or altering shared rest transforms. No new silhouette or garment fit is approved by these measurements.

## Head/neck alignment

### Rig and skin-weight results

Across all three captured poses, **32 shared body/face bones**, including `spine_05`, `neck_01`, `neck_02` and `head`, align within numerical precision. Maximum shared world-origin discrepancy was 2.36e-14 cm, rotation discrepancy 0.00000171 degrees, and scale discrepancy zero. No shifted neck attachment or doubled head scale was found.

The upper body and lower face-skin boundaries each have **92 vertices** after coincident vertices are merged within each mesh for measurement. Nearest boundary pairing was one-to-one, and paired native skin weights match exactly by bone name.

### Existing seam mismatch and limits

The maximum paired boundary separation is **1.0135 mm in rest space** and **1.0055 mm after captured skinning and P1**, across the three sampled poses. Thirty pairs exceed 0.2 mm. The largest differences are lateral offsets near the front upper chest, around source X = ±7.1 cm, Y = 7.43 cm, Z = 135.49 cm. This is the upper-chest/shoulder join between body and face meshes, not the jawline.

The measured join stays below the head sculpt's 152.2 cm identity boundary in the common head frame, even in the turned gaze; orbital relief starts higher. The mismatch is already present in the existing mesh boundaries and is not introduced by the head shader.

Visual inspection showed no obvious detached neck or open neck break. Clothing and the choker obscure portions of the join. **A paired-vertex mismatch measurement is not proof that uncovered skin is watertight or invisible at every angle.** No seam correction was made, and these three captures do not establish full animation acceptance.

## Before fitting and later acceptance

The export-validation and sampled proportion/alignment checks are complete. Exact fitting readiness remains open.

| Remaining work | Required evidence / gate |
| --- | --- |
| Exact torso target | Identify the fitting source using the current Surface V68 chest measurements and document how the partial surface and full-body reference will be used. Preserve the current torso; no silent replacement or geometry changes. |
| Proportion workflow | Agree how to preview the existing P1/head profile from rest space without double application or altered rig rest transforms. |
| Exposed seam review | Inspect the approximately 1 mm upper-chest mismatch unobstructed and agree its acceptance or a separately scoped correction. No repair is authorized by this report. |
| Contributor handoff | Agree a small task, confirm provenance/sharing permissions, provide the permitted local export and verify its checksum. Review and planning are welcome during the hold. |
| Reference import and motion | Validate an isolated Unreal round trip and broader neck/head motion with the actual existing animation clips. Keep originals and configuration intact; these checks remain unperformed. |
| Vesper construction and fitting | **Maintainer must explicitly lift the geometry hold first.** Then construct a separate candidate and validate garment weights, fit and deformation against the agreed target/profile. |
| Materials and runtime integration | Implement planned material controls separately; validate actual garment materials, LODs, performance, fallback and activation before integration. |
| Production distribution | Confirm licensing and redistribution for each production asset before publication. |

The follow-up preserved the sizes and modification timestamps of all 1,863 Content files; SHA-256 checks confirmed all 96 inspected source/configuration/material/binary files remained byte-identical. Detailed captures, pose packets and body binaries remain local with the maintainer. Only findings and handoff documentation are published here.

The [rigging requirements](rigging.md) and [contributor delivery sequence](contributing.md) define the later acceptance process. Main, existing assets and animations remain preserved. These results do not lift the geometry hold.
