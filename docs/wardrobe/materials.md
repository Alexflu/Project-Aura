# Customizable materials and palette

The maintainer approved independently editable garment colors, with violet and restrained cyan as the default accent combination and subtle white as an option.

[palette.json](palette.json) is copied from the original Vesper palette preview's **Copy palette configuration** control. It records the five recovered defaults, rather than colors sampled from the shaded concept image.

| JSON key | Role | Preview value |
| --- | --- | --- |
| `base` | Black primary base | `#101015` |
| `fabric` | Charcoal secondary fabric | `#292830` |
| `metal` | Gunmetal / neutral hardware | `#96939e` |
| `primaryAccent` | Violet primary trim | `#963bd8` |
| `secondaryAccent` | Cyan secondary trim | `#36d9e8` |

These are web-preview hex color values, treated as sRGB for authoring. Preserve the source values and explicitly handle conversion when a future renderer expects linear color. The recovered default contains no separate fixed white value; white and custom colors remain optional choices.

## Planned parameter groups

| Group | Intended controls |
| --- | --- |
| Primary and secondary fabric | Independent colors. |
| Primary and secondary trim | Independent colors and glow intensity. |
| Metallic hardware | Color and reflectivity. |
| Leather / armor | Color and roughness. |
| Hair tips and eyes | Independent colors, while preserving character identity and existing rig behavior. |

Do not permanently bake palette choices into the garments. A proposed implementation would use material regions/masks and Unreal dynamic material instances so changing color does not require rebuilding meshes, restarting animations or generating replacement textures.

The JSON is a documentation/configuration seed, **not an installed runtime configuration or a file currently read by Unreal**. Mask layout, exact shader parameter names, UI/persistence, ranges and defaults for non-color parameters remain implementation work. Preserve existing appearance controls and fallback materials when proposing that work.

Future autonomous outfit/palette selection was discussed as a longer-term possibility; it is not implemented or enabled by this publication. Geometry construction remains on hold.
