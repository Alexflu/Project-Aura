# Project Aura wardrobe — Vesper

**Vesper (03) is the selected primary outfit. New 3D geometry construction is on hold while potential contributors are consulted.**

This is the approved art direction and contributor handoff, published on `docs/vesper-wardrobe`. It adds documentation, palette data and the original concept sheet. It does not change the active avatar, existing assets, skeletons or animations.

![Original four-panel Aura apparel concept sheet: Phantom, Revenant, Vesper and Eclipse](concepts/four_panel_concept_lineup_poster_of_the_same_char.png)

## Start here

- [Art direction and visual hierarchy](art-direction.md)
- [Vesper garment specification](vesper.md)
- [Body export validation and remaining checks](body-validation.md)
- [Rigging, fitting and animation requirements](rigging.md)
- [Contributor guide and staged delivery](contributing.md)
- [Customizable materials and palette](materials.md) · [default palette JSON](palette.json)
- [Original artwork and provenance](concepts/README.md)

The existing [wardrobe contract](../wardrobe.md) and [appearance documentation](../appearance.md) remain authoritative for current runtime behavior.

## Decisions and status

| Workstream | Status |
| --- | --- |
| Artistic direction | Approved: scene/emo, gothic and cyberpunk styling with lightweight tactical apparel. |
| Primary outfit | 03 — Vesper. |
| Future alternatives | 01 — Phantom, 02 — Revenant and 04 — Eclipse retained. |
| Palette design | Black, charcoal and gunmetal with violet and restrained cyan; white optional. Independent customization approved in direction. |
| Original concept sheet | Recovered from the original generated-image message, inspected and included unchanged. |
| Contributor recruitment | Open in [issue #38](https://github.com/Alexflu/Project-Aura/issues/38) for introductions, review and planning. |
| Production garment geometry | On hold. |
| Body export and skinning | Existing `SK_AuraFoundation_V8` exported unchanged and structurally validated on 2026-12-12; armature, topology, weights and basic pose checks passed. Body binary remains local. [Results and limits](body-validation.md). |
| Body proportions | Checked: the exported foundation differs from the current chest by up to 1.4539 cm; existing shader proportion adjustments are not baked into the FBX. |
| Head/neck alignment | Shared joints and seam weights align in three captures. |
| Upper-chest seam | Unobstructed inspection complete: the ~1 mm vertex offset is mainly lateral displacement/overlap, with a ~0.27 mm normal step and thin shading line. Minor cleanup is recommended before exposed-neckline acceptance; no repair performed. [Findings and cleanup scope](body-validation.md#unobstructed-upper-chest-seam-inspection). |
| Final fitting target | Open: identify the exact torso source, agree the shader-preview workflow and future seam-cleanup acceptance, and confirm contributor access. [Findings and prerequisites](body-validation.md). |
| Garment fitting, full animation validation and Unreal integration | Future work; basic body pose checks do not establish garment readiness. |
| Runtime material controls | Design documented; this JSON is not connected to Unreal. |

Blender and other free tools are preferred. Contributions are voluntary. Project Aura remains free and open source with [voluntary support](../../README.md#free-software-voluntary-support).

## Preservation and review

Keep all existing artwork, models and animations as fallbacks. Future candidates belong in separate asset paths and focused reviewable changes. The geometry hold must be explicitly lifted before construction resumes, and activation requires a separate review of actual fit and motion evidence. This publication does not merge into `main`.

The concept sheet's original “Phantom (Baseline)” label records its earlier comparison role; the maintainer's later choice of **Vesper** governs the current priority. The approved direction allows later top/bottom revisions through review, not silent reinterpretation.
