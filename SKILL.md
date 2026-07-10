---
name: bioinformatics-support-visualization
description: Generate reproducible bioinformatics visualizations and result packages from a task.yaml plus standardized tabular inputs. Use for Olink expression plots, KEGG enrichment bubble plots, volcano plots with selected labels, K-Means trend plots, and Mfuzz trend/enrichment analysis.
---

# Bioinformatics Support Visualization

Use this skill when a user provides a standardized `task.yaml` and data files and expects an `output/` directory containing plots, result tables, resolved parameters, and a run log.

## Execute

1. Read `task.yaml`; do not infer scientific meaning from filenames or sample-name prefixes.
2. Load the task-specific schema from [references/input-schema.md](references/input-schema.md).
3. Validate required columns, data types, duplicates, missing values, group order, and referenced files. Stop with a validation report when the contract is not met.
4. Apply defaults from [references/parameters.md](references/parameters.md), then apply explicit values in `task.yaml`.
5. Run the bundled executor:

   ```text
   python scripts/runner.py input/task.yaml --root input --output output
   ```

6. Inspect the generated figures and result tables. Report warnings and any scientific assumptions; never silently guess a target feature, group, threshold, or ranking rule.

## Supported tasks

- `olink`: expression matrix plus sample metadata; writes heatmap, sample distribution, selected-feature boxplots, and pairwise statistics.
- `kegg_bubble`: pathway enrichment table; writes a ranked top-N bubble plot and selected pathway table.
- `volcano_label`: differential result table; writes a classified volcano plot and complete classified table.
- `kmeans_trend`: long trend table with explicit group order; writes cluster trend profiles and normalized trend data.
- `mfuzz_enrichment`: trend/membership table plus local gene sets and background; writes membership, local over-representation enrichment, and trend profiles.

## Output contract

Always create `output/figures/`, `output/tables/`, `parameters.yaml` (or JSON fallback), and `run_log.json`. Export both PNG and PDF unless `output_formats` overrides the default. Include SHA-256 hashes for every input file in the run log.

## Scientific safety

Use synthetic or authorized data only. Do not copy private project data, absolute paths, patient/sample identifiers, internal project names, or embedded document metadata into public artifacts. This skill produces visualization and enrichment summaries; it does not establish biological causality or replace domain review.
