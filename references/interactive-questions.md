# Interactive questions

The agent asks these questions in Codex after inspecting candidate input files. The user replies in natural language; the agent converts the answers into a resolved task configuration. Do not ask the user to write YAML. Do not read `requirement.txt` as a task instruction.

## Common questions

1. Which task should I run: `olink`, `kegg_bubble`, `volcano_label`, `kmeans_trend`, or `mfuzz_enrichment`?
2. Which input file(s) should I use when more than one candidate exists?
3. Where should I write `output/`? Default to a sibling `output/` directory beside the selected input folder.
4. Which output formats are needed: PNG, PDF, or both? Default to both.
5. Use the public publication visual theme by default? This includes readable fonts, semantic colors, collision-aware labels, 300-DPI PNG, vector PDF, and display-only scientific guide lines where applicable.

Before execution, summarize all answers and ask: “以上规则是否确认？确认后我才生成 output。”

## olink

Ask for:

- expression matrix file and sample metadata file;
- feature, sample, value, group, and group-order fields;
- features to display, or permission to select the most significant six;
- statistical test and correction method; default to two-sided Mann–Whitney U plus BH;
- alpha threshold; default `0.05`.

## kegg_bubble

Ask for:

- enrichment table file;
- pathway description and ID fields;
- GeneRatio field and whether values are numeric or `numerator/denominator` strings;
- Count field and adjusted-p-value field;
- top N; default `20`;
- ranking rule: adjusted p-value, Count, or GeneRatio; default adjusted p-value ascending.

## volcano_label

Ask for:

- differential result file;
- feature/gene, log2 fold-change, raw p-value, and adjusted p-value fields;
- label rule: explicit feature list, or the top N within Up and Down ranked by raw/adjusted p-value;
- whether to use the existing `Class` column exactly as provided, or recompute classes;
- if recomputing: raw or adjusted p-value, p-value threshold, and absolute log2 fold-change threshold;
- whether to display guide lines; default is `P value = 0.05` and `log2FC = -1/+1`, and these lines never change an existing `Class` column;
- output formats and destination.

Never silently replace an existing `Class` rule. If the user wants to reproduce an earlier figure, ask for the original rule explicitly.

## kmeans_trend

Ask for:

- trend table file;
- feature, group/time, value, and cluster fields;
- explicit group/time order;
- whether values are already standardized;
- output formats and destination.

## mfuzz_enrichment

Ask for:

- trend/membership file;
- gene-set file and background file;
- feature, group/time, value, cluster, membership, set-name, and gene fields;
- membership threshold; default `0.5`;
- species/database as metadata; v1 enrichment uses the supplied local gene sets and makes no network call;
- output formats and destination.
