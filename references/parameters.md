# Parameters

Defaults are applied when omitted and are written to `output/parameters.yaml`.

| Parameter | Default | Applies to |
|---|---:|---|
| `alpha` | `0.05` | Olink, volcano, enrichment |
| `correction` | `BH` | Multiple testing |
| `top_n` | `20` | KEGG |
| `rank_by` | `p_adjust` | KEGG |
| `fc_threshold` | `1.0` | Volcano |
| `membership_threshold` | `0.5` | Mfuzz |
| `output_formats` | `[png, pdf]` | All |
| `theme` | `publication_default` | All |
| `classification_source` | `recompute` | Volcano |
| `class_column` | `Class` | Volcano with existing classification |
| `labels_per_class` | `0` | Volcano |
| `label_rank_by` | `pvalue` | Volcano |
| `display_threshold_lines` | `true` | Volcano |
| `display_alpha` | `0.05` | Volcano guide line only |
| `display_fc_threshold` | `1.0` | Volcano guide line only |

Visual defaults are defined in [visual-style.md](visual-style.md). `display_alpha` and `display_fc_threshold` draw reference lines only; they never reclassify rows when `classification_source: existing`.

Olink uses a two-sided Mann–Whitney U test for the two declared groups, followed by BH correction. Mfuzz enrichment uses a hypergeometric over-representation test within each cluster, followed by BH correction within cluster. These are defaults, not causal or clinical claims.
