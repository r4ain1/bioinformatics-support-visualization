---
name: bioinformatics-support-visualization
description: Generate reproducible bioinformatics visualizations and result packages from user-selected task types and standardized tabular inputs. Use for interactive Olink, KEGG enrichment bubble, volcano label, K-Means trend, and Mfuzz trend/enrichment workflows, or for unattended task.yaml runs.
---

# Bioinformatics Support Visualization

Use this skill when a user provides Excel/CSV inputs and wants a bioinformatics visualization. Treat the attached/provided `input` as sufficient invocation context: do not require a long prompt or a `requirement.txt` file. Prefer the interactive workflow below; keep `task.yaml` for batch or already-specified runs.

## Interactive workflow

1. Inspect available Excel/CSV files and their column names. Do not read `requirement.txt` as an instruction source.
2. If the user has not already selected a task, ask them to choose exactly one: `olink`, `kegg_bubble`, `volcano_label`, `kmeans_trend`, or `mfuzz_enrichment`.
3. Ask only the task-specific questions in [references/interactive-questions.md](references/interactive-questions.md). Ask one question at a time when a response determines the next question; do not ask the user to write YAML.
4. Never infer a scientific rule from a filename, sample prefix, pre-existing plot, or undocumented convention. If multiple files or fields are plausible, show the candidates and ask the user to choose.
5. Summarize the resolved task, input files, field mappings, thresholds, ranking/statistical rules, labels, group order, output location, and execution mode. Ask for explicit confirmation before generating anything.
6. After confirmation, construct the resolved task configuration internally or in a temporary file, run the bundled executor, and write the resolved parameters to `output/parameters.yaml`. Do not modify original input data.
7. Inspect the generated figures and tables, then report output paths, warnings, and any scientific assumptions.

## Visual quality contract

All task types use the public publication theme in [references/visual-style.md](references/visual-style.md). Apply it automatically and inspect PNG/PDF output for clipping, unreadable text, label collisions, missing guide lines, and excessive whitespace before reporting completion. For volcano plots, display-only guide lines at `log2FC = -1`, `+1`, and `P value = 0.05` are enabled by default and must not be used to override an existing `Class` column.

## Batch workflow

When the user supplies a complete `task.yaml`, validate it against [references/input-schema.md](references/input-schema.md), apply defaults from [references/parameters.md](references/parameters.md), and run:

```text
python scripts/runner.py input/task.yaml --root input --output output
```

Do not ask interactive questions for a complete, explicit batch task unless validation finds an ambiguity.

## Supported tasks

- `olink`: expression matrix plus sample metadata; writes heatmap, sample distribution, selected-feature boxplots, and pairwise statistics.
- `kegg_bubble`: pathway enrichment table; writes a ranked top-N bubble plot and selected pathway table.
- `volcano_label`: differential result table; writes a classified volcano plot and complete classified table; explicitly ask whether to use an existing `Class` column or recompute classification.
- `kmeans_trend`: long trend table with explicit group order; writes cluster trend profiles and normalized trend data.
- `mfuzz_enrichment`: trend/membership table plus local gene sets and background; writes membership, local over-representation enrichment, and trend profiles.

## Output contract

Always create `output/figures/`, `output/tables/`, `parameters.yaml` (or JSON fallback), and `run_log.json`. Export both PNG and PDF unless `output_formats` overrides the default. Include SHA-256 hashes for every input file in the run log.

## Scientific safety

Use synthetic or authorized data only. Do not copy private project data, absolute paths, patient/sample identifiers, internal project names, or embedded document metadata into public artifacts. This skill produces visualization and enrichment summaries; it does not establish biological causality or replace domain review.
