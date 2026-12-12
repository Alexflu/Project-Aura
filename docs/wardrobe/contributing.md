# Contributing to the Vesper wardrobe

Project Aura welcomes voluntary contributions in original garment modeling, skeletal fitting and weight painting, hair styling, materials, animation/deformation testing, and Blender automation.

**Geometry production is temporarily on hold while potential contributors are consulted.** Introductions, design/rig review, tooling proposals and delivery planning are welcome now. Blender and other free development tools are preferred; no new paid tool is required for this planning stage.

## Getting started

Read the [art direction](art-direction.md), [Vesper specification](vesper.md), [rigging contract](rigging.md), [material plan](materials.md) and [original artwork](concepts/README.md). Introduce your tools and experience in the [Vesper recruitment issue #38](https://github.com/Alexflu/Project-Aura/issues/38), choose a contribution area, and propose a small reviewable first task with its dependencies and expected evidence.

The current body export must be validated before any fitting. A prior design discussion mentioned a Blender fitting prototype, but this publication has not recovered or validated that tool and does not ship it.

## Proposed delivery sequence

| Stage | Deliverable | Gate |
| --- | --- | --- |
| Coordinate | Contributor scope, tools and fit-target review | Agree the task; construction remains on hold. |
| Prepare inputs | Verified body/armature/skin-weight export and asset provenance | Confirm compatibility and sharing limits. |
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
