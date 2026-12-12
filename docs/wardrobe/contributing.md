# Contributing to the Vesper wardrobe

Project Aura welcomes voluntary contributions in original garment modeling, skeletal fitting and weight painting, hair styling, materials, animation/deformation testing, and Blender automation.

**Geometry production is temporarily on hold while potential contributors are consulted.** Introductions, design/rig review, tooling proposals and delivery planning are welcome now. Blender and other free development tools are preferred; no new paid tool is required for this planning stage.

## Getting started

Read the [art direction](art-direction.md), [Vesper specification](vesper.md), [body validation and remaining checks](body-validation.md), [rigging contract](rigging.md), [material plan](materials.md) and [original artwork](concepts/README.md). Introduce your tools and experience in the [Vesper recruitment issue #38](https://github.com/Alexflu/Project-Aura/issues/38), choose a contribution area, and propose a small reviewable first task with its dependencies and expected evidence.

The existing full body foundation has now passed structural, skin-weight and basic pose checks. Its binary remains local; coordinate permitted access through issue #38 and verify the documented checksum before use. The follow-up measured up to 1.4539 cm of chest difference from the current Surface V68. Shared head/neck joints and seam weights align in three captures. The subsequent unobstructed seam inspection found a small overlapping lip and thin shading line: the ~1 mm paired-vertex offset is not a 1 mm open crack, and the measured normal step is ~0.27 mm. Minor cleanup is recommended before final acceptance of an outfit exposing the join; no repair has been made. Exact torso-source selection, the shader-preview workflow, future seam-cleanup acceptance, Unreal round-trip and broader motion checks remain open. Suitable first tasks during the hold are reviewing the measured source differences, proposing the fitting/profile workflow and reviewing the recommended seam-cleanup scope, and confirming handoff/provenance requirements. A prior design discussion mentioned a Blender fitting prototype, but this publication has not recovered or validated that tool and does not ship it.

## Proposed delivery sequence

| Stage | Deliverable | Gate |
| --- | --- | --- |
| Coordinate | Contributor scope, tools and fit-target review | Agree the task; construction remains on hold. |
| Prepare inputs | Structural validation, sampled proportions/alignment and unobstructed seam inspection complete; fitting readiness remains open | Identify the exact torso source, agree shader-preview and future seam-cleanup acceptance, confirm checksum/access, and complete remaining reference import/motion checks. |
| Correct the existing seam | Separate candidate aligning the boundary and normals/tangents while retaining the rig, weights and torso shape | Maintainer explicitly lifts the geometry hold and agrees scope; validate actual materials and existing motion before acceptance. |
| Construct a candidate | Editable garment source in separate paths | Maintainer explicitly lifts the geometry hold first. |
| Fit and texture | Weights, UV/material regions and export settings | Preserve the skeleton and existing animations; match the approved direction. |
| Validate | Actual imported appearance, deformation and performance evidence | Separate visual acceptance from skeleton compatibility. |
| Integrate | Focused import/config proposal and rollback instructions | Review before activation; retain the existing character as fallback. |

## Submission requirements

- Keep candidates separate; do not overwrite original assets, rigs or animation clips.
- Include editable source and export settings where redistribution permits.
- Record creator, source, license, redistribution permissions, modifications and checksums for each asset.
- Include screenshots or recordings of the actual candidate and distinguish proposed, implemented and tested behavior.
- List clipping, weight, material, LOD and performance limitations honestly.
- Follow [CONTRIBUTING.md](../../CONTRIBUTING.md) for repository changes and required checks.

Project contributions follow the [repository license](../../LICENSE). Its source license does not grant permission to redistribute third-party art or Epic assets. Do not include third-party moodboard images, private body exports with restricted redistribution, credentials or personal chat exports.

Project Aura's official features and creations remain free, with voluntary support and no paid feature gates.
