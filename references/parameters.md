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
| `theme` | `public_default` | All |

Olink uses a two-sided Mann–Whitney U test for the two declared groups, followed by BH correction. Mfuzz enrichment uses a hypergeometric over-representation test within each cluster, followed by BH correction within cluster. These are defaults, not causal or clinical claims.
