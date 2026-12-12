# 03 — Vesper

Vesper is the selected primary outfit from the [approved four-panel concept](concepts/four_panel_concept_lineup_poster_of_the_same_char.png). The other three variants remain future wardrobe options.

## Garment specification

| Component | Approved direction |
| --- | --- |
| Upper body | Open sleeveless combat vest with the fitted underlayer and exposed neckline, shoulders and midriff shown in panel 03. |
| Lower body | Short fitted tactical bottoms with compact utility accents and exposed thighs. |
| Armor and hardware | Minimal, compact protection; small fasteners and tactical details integrated into the garment. Maximum mobility and an open silhouette. |
| Arms | Fingerless gloves, short bracers and largely exposed upper arms. Supporting detail, not the main focal point. |
| Footwear | Gothic combat boots, sculpted accents and substantial soles; balance their contrast against the torso and face. |
| Accessories | Separate choker and restrained straps/utility accents. No dangling earrings. |
| Materials and color | Layered fabric/leather/metal finishes, with independently adjustable base, fabric, metal and accent colors. |

Use the artwork for silhouette and detail relationships. It is a concept illustration, not a fitted mesh, measured pattern, complete turnaround or proof of animation compatibility. Rear construction, hidden seams, dimensions, thickness, LODs and performance budgets still require contributor proposals and review; they are not specified by unseen geometry.

The maintainer may revise the top or bottoms later. Preserve modularity so those changes can be reviewed without replacing the body, rig or animation library.

## Retained alternatives

| Concept | Direction |
| --- | --- |
| 01 — Phantom | Cropped off-shoulder jacket, fitted tactical shorts and light tactical hardware. |
| 02 — Revenant | Cropped jacket with accent armor, angled pleated miniskirt and integrated tactical details. |
| 04 — Eclipse | Relaxed off-shoulder jacket, tactical skort with skirt panels and layered violet accents. |

The sheet labels Phantom as the original baseline; Vesper was subsequently selected. Do not construct all four in parallel or use another variant as an unreviewed replacement for Vesper.

## Current gate

**Geometry construction remains on hold.** The existing full body export has passed [structural, skin-weight and basic pose validation](body-validation.md). The [follow-up checks](body-validation.md) found up to 1.4539 cm of chest difference from the current torso; shared head/neck joints and seam weights align in the sampled poses. The [unobstructed seam inspection](body-validation.md#unobstructed-upper-chest-seam-inspection) is complete: the ~1 mm vertex offset mainly describes lateral displacement/overlap, with a ~0.27 mm normal step and thin shading line. Minor cleanup is recommended before final acceptance of the exposed neckline. No correction has been made; cleanup must wait until the geometry hold is explicitly lifted. Before fitting, identify the exact torso source, agree how to reproduce the existing shader proportions, agree the future seam-cleanup scope and acceptance, and confirm contributor access and remaining reference import/motion checks. Preserve the current torso, assets and animations. No Vesper garment fitting, weight transfer, garment deformation acceptance or runtime integration is claimed.
