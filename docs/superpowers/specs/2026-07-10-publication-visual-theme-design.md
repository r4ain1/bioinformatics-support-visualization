# Publication Visual Theme Design

## Goal

Replace the generic plotting defaults with a reproducible publication-style visual contract. The first acceptance artifact is a volcano plot generated from the supplied workbook. After visual approval, the same contract is applied to Olink, KEGG, K-Means, and Mfuzz outputs.

## Visual direction

- White scientific-publication background with restrained light-gray grid lines.
- English font preference: Arial, then Liberation Sans, then DejaVu Sans.
- Chinese font preference: Microsoft YaHei, then Noto Sans CJK SC, then SimHei.
- Base text 10 pt, axis labels 11 pt, plot title 13 pt semibold, legend 9.5 pt.
- Minimum readable text in exported figures: 8 pt.
- Color-blind-friendly semantic palette shared by all tasks.
- PDF remains vector-based; PNG exports at 300 DPI.
- No internal processing notes, file names, thresholds, or ranking instructions in the visible title unless explicitly requested.

## Shared layout contract

- Use consistent margins, axis line weights, tick lengths, legend spacing, and title alignment.
- Remove top and right spines for ordinary Cartesian plots; keep a complete border only for heatmap panels when it improves grouping.
- Use subtle horizontal grids only when they improve value comparison.
- Keep legends outside dense plotting regions and preserve at least 4 mm visual separation from the panel.
- Wrap long biological labels at semantic boundaries and size the canvas from label count and maximum label length.
- Prevent clipping and overlap before export. A figure with overlapping required labels fails visual validation.
- Record the resolved font family, canvas size, DPI, palette, and task-specific style parameters in `parameters.yaml`.

## Volcano pilot

The pilot uses the workbook supplied on 2026-07-10.

- Classification source: existing `Class` column; do not recompute.
- Label selection: ten smallest raw `P_value` rows within `Up` and ten within `Down`.
- Plot all valid rows; missing feature labels remain unlabelled but their points remain visible.
- Up: vermilion `#D55E00`; Down: blue `#0072B2`; non-significant: neutral gray `#B8BEC7`.
- Draw non-significant points first, then significant points so signal is not hidden.
- Use smaller neutral points and slightly larger significant points, with controlled transparency.
- Use label repulsion with connector lines. Labels may not be drawn directly on top of other labels.
- Axis labels use mathematical typography: `log₂(fold change)` and `−log₁₀(P value)`.
- Visible title: `Volcano plot`. The classification and ranking rules belong in parameters and tables, not the title.
- The legend order is Up, Down, Not significant and includes counts.

## Task-specific extensions

### Olink

- Heatmaps include sample-group annotation, centered diverging scale, readable row/column labels, and dendrograms only when clustering is enabled.
- Distribution and feature boxplots use consistent group colors, jittered observations, median emphasis, sample counts, and significance brackets only when a tested comparison exists.
- Multi-feature boxplots use facet strips and task-aware panel sizing.

### KEGG bubble

- Pathways are sorted deterministically and displayed from lowest to highest rank from bottom to top.
- GeneRatio is the x-axis, Count controls bubble area, and adjusted p-value controls color.
- Long pathway names wrap without truncating biological meaning; legends have explicit titles and readable breaks.

### K-Means trend

- Cluster panels use a fixed user-confirmed group order.
- Individual feature trajectories are low-opacity; the cluster mean is a high-contrast thick line.
- Each facet strip shows cluster number and member count. Cluster colors are distinct but not used as the sole identifier.
- Shared axis labels are used instead of repeating labels in every panel.

### Mfuzz

- Trend panels follow the K-Means layout and additionally encode membership through opacity or line weight.
- Each cluster reports the retained member count at the configured membership threshold.
- GO/KEGG enrichment uses the same bubble-plot grammar as KEGG, with separate panels or files for database and cluster when needed.

## Validation

- Automated tests verify theme defaults, palette, font fallbacks, output DPI, visible titles, legend order, label count, and the absence of internal workflow text in titles.
- The volcano pilot must contain all valid input rows and exactly the resolved Up/Down labels when enough rows exist.
- Rendered PNG and PDF previews are inspected for clipping, overlap, unreadable text, and excessive whitespace.
- Existing data, local paths, and document metadata are never copied into the public repository.

## Delivery sequence

1. Generate and visually review the volcano pilot.
2. Adjust the shared visual contract from that review without changing scientific rules.
3. Apply the approved contract to the other four task families.
4. Run all tests, regenerate synthetic examples, update the Skill references and README, then sync GitHub and the local Codex installation.
