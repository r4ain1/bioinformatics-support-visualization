# Public publication visual style

All five task types use the same publication-style foundation. The executor applies these settings automatically; task-specific options may refine layout but may not silently remove required scientific semantics.

## Shared requirements

- White background, restrained light-gray grid lines, no decorative effects.
- Font fallback: Arial, Microsoft YaHei, Noto Sans CJK SC, Liberation Sans, then DejaVu Sans.
- Base text 10 pt; axis labels 11 pt; titles 13 pt semibold; legends 9.5 pt; required labels never below 8 pt.
- PNG export at 300 DPI; PDF remains vector-based with embedded TrueType-compatible fonts.
- Use color-blind-friendly colors and do not encode a category only by color.
- Remove top/right spines on ordinary Cartesian panels; keep panel boundaries where they clarify heatmap or facet grouping.
- Wrap long pathway and cluster labels; prevent clipping and material label overlap before export.
- Do not put file names, local paths, internal processing notes, or prompt instructions in visible titles.
- Write resolved visual parameters, font choice, export DPI, and guide-line settings to `parameters.yaml`.

## Olink

- Heatmap uses a centered diverging scale, readable feature/sample labels, and a visible group annotation strip.
- Sample distribution and selected-feature boxplots use consistent group colors, medians, raw observations, and a legend.
- Feature panels use stable facet sizing and show statistical brackets only when a comparison was actually tested.

## KEGG bubble

- Sort pathways deterministically according to `rank_by` and display the best-ranked pathway at the top.
- x position is GeneRatio, bubble area is Count, and color is `-log10(adjusted P value)`.
- Long pathway names are wrapped instead of truncated. Each legend has an explicit quantity title.

## Volcano

- Draw all valid rows; plot non-significant points first and signal points afterward.
- Semantic colors: Up `#D55E00`, Down `#0072B2`, Not significant `#B8BEC7`.
- When `classification_source=existing`, preserve the supplied class values and do not infer scientific thresholds.
- Display-only guide lines are enabled by default at `log2FC = -1`, `+1`, and `P value = 0.05`. They do not change class assignments.
- Labels are selected only by the explicit rule in `parameters.yaml`, placed with collision avoidance, and connected to their points.
- The visible title is `Volcano plot`; classification and label-selection details belong in parameters and result tables.

## K-Means and Mfuzz trends

- Preserve the confirmed group/time order on every panel.
- Individual trajectories are low-opacity; cluster means are dark, thick, and marked.
- Facet titles include cluster ID and retained member count.
- Mfuzz adds a membership-filtered trend figure and an enrichment bubble figure using the KEGG grammar.
