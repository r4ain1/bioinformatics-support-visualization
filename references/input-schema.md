# Input schema

All paths are relative to the directory containing `task.yaml` unless absolute paths are explicitly required by a local workflow. Use lowercase canonical columns. `Unnamed: 0` is forbidden.

## Olink

```yaml
task_type: olink
input_files:
  expression: data/expression.csv
  metadata: data/metadata.csv
parameters:
  group_order: [Treatment, Control]
  features: [IL6, CD274]
```

Expression columns: `feature`, `sample`, `value`.

Metadata columns: `sample`, `group`. Each sample must occur once and exactly two groups must be present.

## KEGG bubble

`input_file` must contain `description`, `id`, `gene_ratio`, `count`, and `p_adjust`. `gene_ratio` accepts a numeric ratio or a string such as `17/117`.

## Volcano label

`input_file` must contain `feature`, `log2_fc`, `pvalue`, and `p_adjust`. Set `parameters.labels_per_class` and `parameters.label_rank_by` when labels are required. To preserve a source classification, set `parameters.classification_source: existing` and map `parameters.class_column` to the existing class field; this does not trigger threshold-based reclassification.

## K-Means trend

`input_file` must contain `feature`, `group`, `value`, and `cluster`. Set `parameters.group_order` explicitly for a reproducible x-axis.

## Mfuzz enrichment

```yaml
input_files:
  trend: data/trend.csv
  gene_sets: data/gene_sets.csv
  background: data/background.csv
```

Trend columns: `feature`, `group`, `value`, `cluster`, `membership`.

Gene-set columns: `set_name`, `gene`. Background column: `gene`. The v1 implementation performs deterministic local over-representation analysis; `species` and `database` are recorded metadata and do not trigger network calls.
