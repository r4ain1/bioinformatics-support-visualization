from __future__ import annotations

import hashlib
import json
import math
import platform
import shutil
import sys
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd
from scipy.stats import hypergeom, mannwhitneyu

try:
    from scripts.volcano_plot import plot_volcano, prepare_volcano_data
    from scripts.visual_theme import configure_publication_theme, save_publication_figure
except ModuleNotFoundError:
    from volcano_plot import plot_volcano, prepare_volcano_data
    from visual_theme import configure_publication_theme, save_publication_figure


TASK_TYPES = {"olink", "kegg_bubble", "volcano_label", "kmeans_trend", "mfuzz_enrichment"}
DEFAULTS = {
    "alpha": 0.05,
    "correction": "BH",
    "top_n": 20,
    "fc_threshold": 1.0,
    "classification_source": "recompute",
    "class_column": "Class",
    "labels_per_class": 0,
    "label_rank_by": "pvalue",
    "display_threshold_lines": True,
    "display_alpha": 0.05,
    "display_fc_threshold": 1.0,
    "membership_threshold": 0.5,
    "theme": "publication_default",
    "output_formats": ["png", "pdf"],
}
REQUIRED = {
    "olink": {"expression": ["feature", "sample", "value"], "metadata": ["sample", "group"]},
    "kegg_bubble": {"input": ["description", "id", "gene_ratio", "count", "p_adjust"]},
    "volcano_label": {"input": ["feature", "log2_fc", "pvalue", "p_adjust"]},
    "kmeans_trend": {"input": ["feature", "group", "value", "cluster"]},
    "mfuzz_enrichment": {
        "trend": ["feature", "group", "value", "cluster", "membership"],
        "gene_sets": ["set_name", "gene"],
        "background": ["gene"],
    },
}


class ValidationError(ValueError):
    """Raised when a task or its input data violates the public contract."""


def load_task(task: dict[str, Any] | str | Path, root: str | Path = ".") -> dict[str, Any]:
    if isinstance(task, (str, Path)):
        path = Path(task)
        try:
            import yaml
        except ImportError as exc:
            raise ValidationError("PyYAML is required to read task.yaml") from exc
        with path.open("r", encoding="utf-8") as handle:
            task = yaml.safe_load(handle) or {}
    if not isinstance(task, dict):
        raise ValidationError("task.yaml must contain a mapping")
    task = json.loads(json.dumps(task))
    task_type = task.get("task_type")
    if task_type not in TASK_TYPES:
        raise ValidationError(f"task_type must be one of {sorted(TASK_TYPES)}")
    for key in ("input_file", "input_files"):
        value = task.get(key)
        if isinstance(value, str) and "Unnamed:" in value:
            raise ValidationError("Unnamed columns are not valid public schema fields")
    schema_values = task.get("columns") or {}
    if any("Unnamed:" in str(value) for value in schema_values.values()):
        raise ValidationError("Unnamed columns are not valid public schema fields")
    parameters = dict(DEFAULTS)
    parameters.update(task.get("parameters") or {})
    if parameters["correction"] != "BH":
        raise ValidationError("Only BH multiple-testing correction is supported in v1")
    if not 0 < float(parameters["alpha"]) < 1:
        raise ValidationError("alpha must be between 0 and 1")
    task["parameters"] = parameters
    task["root"] = str(Path(root).resolve())
    return task


def _read_table(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise ValidationError(f"Input file does not exist: {path}")
    if path.suffix.lower() in {".xlsx", ".xls"}:
        return pd.read_excel(path)
    return pd.read_csv(path)


def _path(root: Path, value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def _require_columns(df: pd.DataFrame, names: list[str], label: str) -> None:
    forbidden = [c for c in df.columns if str(c).startswith("Unnamed:")]
    if forbidden:
        raise ValidationError(f"{label} contains unnamed columns: {forbidden}")
    missing = [name for name in names if name not in df.columns]
    if missing:
        raise ValidationError(f"{label} is missing required columns: {missing}")
    if df.empty:
        raise ValidationError(f"{label} is empty")


def _bh(values: pd.Series) -> pd.Series:
    p = pd.to_numeric(values, errors="coerce").fillna(1.0).clip(0, 1).to_numpy()
    order = np.argsort(p)
    ranked = p[order] * len(p) / np.arange(1, len(p) + 1)
    adjusted = np.minimum.accumulate(ranked[::-1])[::-1].clip(0, 1)
    output = np.empty_like(adjusted)
    output[order] = adjusted
    return pd.Series(output, index=values.index)


def _save_figure(fig: plt.Figure, output: Path, stem: str, formats: list[str]) -> None:
    try:
        save_publication_figure(fig, output, stem, formats)
    except ValueError as exc:
        raise ValidationError(str(exc)) from exc


def _theme() -> None:
    configure_publication_theme()


def _group_colors(groups: list[str]) -> dict[str, str]:
    palette = ["#E69F00", "#009E73", "#56B4E9", "#CC79A7", "#F0E442", "#0072B2"]
    return {str(group): palette[index % len(palette)] for index, group in enumerate(groups)}


def _read_task_table(task: dict[str, Any], key: str = "input_file") -> pd.DataFrame:
    root = Path(task["root"])
    value = task.get(key)
    if not value:
        raise ValidationError(f"{key} is required for {task['task_type']}")
    return _read_table(_path(root, value))


def _run_olink(task: dict[str, Any], output: Path) -> list[str]:
    files = task.get("input_files") or {}
    if not files.get("expression") or not files.get("metadata"):
        raise ValidationError("olink requires input_files.expression and input_files.metadata")
    expression = _read_table(_path(Path(task["root"]), files["expression"]))
    metadata = _read_table(_path(Path(task["root"]), files["metadata"]))
    _require_columns(expression, REQUIRED["olink"]["expression"], "expression")
    _require_columns(metadata, REQUIRED["olink"]["metadata"], "metadata")
    data = expression.merge(metadata, on="sample", how="inner", validate="many_to_one")
    if data.empty or data["group"].nunique() != 2:
        raise ValidationError("olink requires exactly two non-empty groups")
    groups = list(task.get("parameters", {}).get("group_order") or sorted(data["group"].unique()))
    if set(groups) != set(data["group"].unique()):
        raise ValidationError("group_order must contain exactly the observed groups")
    rows = []
    for feature, part in data.groupby("feature", sort=True):
        arrays = [part.loc[part.group == group, "value"].astype(float).dropna() for group in groups]
        if any(len(x) == 0 for x in arrays):
            continue
        stat = mannwhitneyu(arrays[0], arrays[1], alternative="two-sided").pvalue
        rows.append({"feature": feature, "group_a": groups[0], "group_b": groups[1], "pvalue": stat, "mean_a": arrays[0].mean(), "mean_b": arrays[1].mean()})
    stats = pd.DataFrame(rows)
    stats["p_adjust"] = _bh(stats["pvalue"])
    stats.to_csv(output / "tables" / "olink_statistics.csv", index=False)
    selected = task.get("parameters", {}).get("features") or stats.nsmallest(6, "p_adjust")["feature"].tolist()
    selected = [x for x in selected if x in set(data.feature)]
    _theme()
    group_colors = _group_colors(groups)
    matrix = data[data.feature.isin(selected)].pivot(index="feature", columns="sample", values="value")
    z = matrix.sub(matrix.mean(axis=1), axis=0).div(matrix.std(axis=1).replace(0, 1), axis=0)
    sample_groups = data.drop_duplicates("sample").set_index("sample")["group"].reindex(z.columns)
    fig, ax = plt.subplots(figsize=(max(7, len(matrix.columns) * 0.52), max(3.8, len(selected) * 0.4)))
    im = ax.imshow(z.fillna(0), aspect="auto", cmap="RdBu_r", vmin=-2.5, vmax=2.5)
    ax.set(yticks=range(len(z.index)), yticklabels=z.index, xticks=range(len(z.columns)), xticklabels=z.columns, title="Olink feature heatmap")
    ax.tick_params(axis="x", rotation=55, labelsize=9)
    for index, group in enumerate(sample_groups):
        ax.axvspan(index - 0.5, index + 0.5, ymin=1.01, ymax=1.055, color=group_colors[str(group)], clip_on=False)
    for group in groups:
        indexes = np.flatnonzero(sample_groups.to_numpy() == group)
        if len(indexes):
            center = float(indexes.mean())
            ax.text(center, 1.07, str(group), transform=ax.get_xaxis_transform(), ha="center", va="bottom", fontsize=9, color=group_colors[str(group)])
    ax.set_xlabel("Samples")
    ax.set_ylabel("Feature")
    fig.colorbar(im, ax=ax, label="row z-score", fraction=0.035, pad=0.03)
    ax.spines[["top", "right"]].set_visible(False)
    _save_figure(fig, output / "figures", "olink_heatmap", task["parameters"]["output_formats"])
    samples = list(dict.fromkeys(data["sample"].tolist()))
    fig, ax = plt.subplots(figsize=(max(7, len(samples) * 0.52), 4.5))
    values = [data.loc[data["sample"] == sample, "value"].astype(float).dropna().to_numpy() for sample in samples]
    box = ax.boxplot(values, positions=np.arange(len(samples)), patch_artist=True, widths=0.62, showfliers=True)
    for patch, sample in zip(box["boxes"], samples):
        patch.set_facecolor(group_colors[str(sample_groups.get(sample))]); patch.set_alpha(0.85); patch.set_edgecolor("#374151"); patch.set_linewidth(0.8)
    ax.set_xticks(np.arange(len(samples)), samples, rotation=55)
    ax.set_title("Olink sample distribution", loc="left"); ax.set_ylabel("NPX / value"); ax.set_xlabel("Sample")
    ax.grid(axis="y")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(handles=[Line2D([0], [0], marker="s", color="none", markerfacecolor=group_colors[str(group)], markeredgecolor="#374151", label=str(group), markersize=7) for group in groups], loc="upper left", bbox_to_anchor=(1.01, 1), frameon=False)
    _save_figure(fig, output / "figures", "olink_sample_distribution", task["parameters"]["output_formats"])
    fig, axes = plt.subplots(math.ceil(max(1, len(selected)) / 3), 3, figsize=(11, 3.5 * math.ceil(max(1, len(selected)) / 3)), squeeze=False)
    for ax, feature in zip(axes.flat, selected):
        part = data[data.feature == feature]
        group_values = [part.loc[part["group"] == group, "value"].astype(float).dropna().to_numpy() for group in groups]
        box = ax.boxplot(group_values, positions=np.arange(len(groups)), patch_artist=True, widths=0.58, showfliers=True)
        for patch, group in zip(box["boxes"], groups):
            patch.set_facecolor(group_colors[str(group)]); patch.set_alpha(0.85); patch.set_edgecolor("#374151"); patch.set_linewidth(0.8)
        jitter = np.random.default_rng(0).normal(0, 0.045, sum(len(values) for values in group_values))
        cursor = 0
        for position, values in enumerate(group_values):
            ax.scatter(np.full(len(values), position) + jitter[cursor:cursor + len(values)], values, s=10, color="#374151", alpha=0.45, zorder=3)
            cursor += len(values)
        ax.set_title(str(feature), fontsize=10, pad=6); ax.set_xticks(np.arange(len(groups)), groups); ax.set_xlabel(""); ax.set_ylabel("value"); ax.grid(axis="y"); ax.spines[["top", "right"]].set_visible(False)
    for ax in axes.flat[len(selected):]: ax.axis("off")
    fig.suptitle("Olink selected features"); fig.tight_layout()
    _save_figure(fig, output / "figures", "olink_selected_features", task["parameters"]["output_formats"])
    return ["olink_statistics.csv"]


def _run_kegg(task: dict[str, Any], output: Path) -> list[str]:
    data = _read_task_table(task)
    data = data.rename(columns={"Description": "description", "ID": "id", "GeneRatio": "gene_ratio", "Count": "count", "p.adjust": "p_adjust"})
    _require_columns(data, REQUIRED["kegg_bubble"]["input"], "KEGG table")
    data["gene_ratio"] = data["gene_ratio"].map(lambda x: float(x.split("/")[0]) / float(x.split("/")[1]) if isinstance(x, str) and "/" in x else float(x))
    data["p_adjust"] = pd.to_numeric(data["p_adjust"])
    rank = task["parameters"].get("rank_by", "p_adjust")
    if rank not in {"p_adjust", "count", "gene_ratio"}:
        raise ValidationError("rank_by must be p_adjust, count, or gene_ratio")
    ascending = rank == "p_adjust"
    selected = data.sort_values(rank, ascending=ascending).head(int(task["parameters"]["top_n"]))
    selected.to_csv(output / "tables" / "kegg_top_pathways.csv", index=False)
    _theme(); fig, ax = plt.subplots(figsize=(10.5, max(5.2, len(selected) * 0.32)), layout="constrained")
    selected = selected.iloc[::-1]
    selected["plot_description"] = selected["description"].astype(str).map(lambda value: textwrap.fill(value, width=38))
    scatter = ax.scatter(selected.gene_ratio, selected.plot_description, s=selected["count"] * 22 + 35, c=-np.log10(selected.p_adjust.clip(lower=1e-300)), cmap="plasma_r", edgecolor="white", linewidth=0.7, alpha=0.9)
    ax.set(xlabel="Gene ratio", ylabel="KEGG pathway", title=f"Top {len(selected)} KEGG pathways")
    ax.grid(axis="x"); ax.spines[["top", "right"]].set_visible(False)
    fig.colorbar(scatter, ax=ax, label=r"$-\log_{10}$(adjusted P value)", fraction=0.035, pad=0.03)
    _save_figure(fig, output / "figures", "kegg_bubble", task["parameters"]["output_formats"])
    return ["kegg_top_pathways.csv"]


def _run_volcano(task: dict[str, Any], output: Path) -> list[str]:
    mapping = task.get("columns") or {"feature": "Gene", "log2_fc": "log2(foldchange)", "pvalue": "P_value", "p_adjust": "P_value_adjust"}
    rename = {source: canonical for canonical, source in mapping.items()}
    data = _read_task_table(task).rename(columns=rename)
    _require_columns(data, REQUIRED["volcano_label"]["input"], "volcano table")
    parameters = task["parameters"]
    prepared = prepare_volcano_data(
        data,
        classification_source=parameters.get("classification_source", "recompute"),
        class_column=parameters.get("class_column", "Class"),
        labels_per_class=int(parameters.get("labels_per_class", 0)),
        label_rank_by=parameters.get("label_rank_by", "pvalue"),
        alpha=float(parameters["alpha"]),
        fc_threshold=float(parameters["fc_threshold"]),
    )
    prepared.to_csv(output / "tables" / "volcano_results.csv", index=False)
    prepared[prepared["label"] != ""].to_csv(output / "tables" / "volcano_labels.csv", index=False)
    fig = plot_volcano(
        prepared,
        display_alpha=float(parameters["display_alpha"]) if parameters.get("display_threshold_lines", True) else None,
        display_fc_threshold=float(parameters["display_fc_threshold"]) if parameters.get("display_threshold_lines", True) else None,
    )
    save_publication_figure(fig, output / "figures", "volcano", parameters["output_formats"])
    return ["volcano_results.csv", "volcano_labels.csv"]


def _run_kmeans(task: dict[str, Any], output: Path) -> list[str]:
    data = _read_task_table(task); _require_columns(data, REQUIRED["kmeans_trend"]["input"], "K-Means table")
    order = task["parameters"].get("group_order") or list(dict.fromkeys(data.group.tolist()))
    data["group"] = pd.Categorical(data["group"], categories=order, ordered=True); data = data.sort_values(["cluster", "feature", "group"])
    data.to_csv(output / "tables" / "kmeans_trend_data.csv", index=False)
    _theme(); clusters = sorted(data.cluster.unique()); cols = 3; rows = math.ceil(len(clusters) / cols); fig, axes = plt.subplots(rows, cols, figsize=(12, 3.45 * rows), squeeze=False, sharex=True)
    cluster_colors = {cluster: plt.get_cmap("tab10")(index % 10) for index, cluster in enumerate(clusters)}
    for ax, cluster in zip(axes.flat, clusters):
        part = data[data.cluster == cluster]
        for _, row in part.groupby("feature"):
            ax.plot(row.group.cat.codes, row.value, color=cluster_colors[cluster], alpha=0.12, lw=0.7)
        means = part.groupby("group", observed=True).value.mean(); ax.plot(range(len(means)), means, color="#111827", lw=2.5, marker="o", markersize=3.5, zorder=4); ax.axhline(0, color="#9CA3AF", lw=0.6, zorder=0); ax.set_title(f"Cluster {cluster} · {part.feature.nunique()} features", color="#111827", pad=7); ax.set_xticks(range(len(order))); ax.set_xticklabels(order, rotation=45); ax.grid(axis="y"); ax.spines[["top", "right"]].set_visible(False)
    for ax in axes.flat[len(clusters):]: ax.axis("off")
    fig.suptitle("K-Means trend profiles", x=0.02, ha="left", fontsize=13, fontweight="semibold"); fig.supxlabel("Group / time order"); fig.supylabel("Scaled value"); fig.tight_layout(rect=(0.03, 0.04, 1, 0.96)); _save_figure(fig, output / "figures", "kmeans_trend", task["parameters"]["output_formats"])
    return ["kmeans_trend_data.csv"]


def _run_mfuzz(task: dict[str, Any], output: Path) -> list[str]:
    files = task.get("input_files") or {}; root = Path(task["root"])
    for key in ("trend", "gene_sets", "background"):
        if not files.get(key): raise ValidationError(f"mfuzz_enrichment requires input_files.{key}")
    trend = _read_table(_path(root, files["trend"])); sets = _read_table(_path(root, files["gene_sets"])); background = _read_table(_path(root, files["background"]))
    _require_columns(trend, REQUIRED["mfuzz_enrichment"]["trend"], "Mfuzz trend table"); _require_columns(sets, REQUIRED["mfuzz_enrichment"]["gene_sets"], "gene sets"); _require_columns(background, REQUIRED["mfuzz_enrichment"]["background"], "background")
    threshold = float(task["parameters"]["membership_threshold"]); members = trend[trend.membership >= threshold].copy(); members.to_csv(output / "tables" / "mfuzz_members.csv", index=False)
    bg = set(background.gene.astype(str)); results = []
    for cluster, part in members.groupby("cluster"):
        genes = set(part.feature.astype(str)) & bg; N = len(bg); n = len(genes)
        for name, gs in sets.groupby("set_name"):
            pathway = set(gs.gene.astype(str)) & bg; K = len(pathway); overlap = len(genes & pathway); p = hypergeom.sf(overlap - 1, N, K, n) if n and K else 1.0
            results.append({"cluster": cluster, "set_name": name, "overlap": overlap, "cluster_size": n, "set_size": K, "pvalue": p})
    enrich = pd.DataFrame(results); enrich["p_adjust"] = enrich.groupby("cluster")["pvalue"].transform(_bh); enrich.to_csv(output / "tables" / "mfuzz_enrichment.csv", index=False)
    _theme(); clusters = sorted(trend.cluster.unique()); cols = 3; rows = math.ceil(len(clusters) / cols); fig, axes = plt.subplots(rows, cols, figsize=(12, 3.45 * rows), squeeze=False, sharex=True); order = list(dict.fromkeys(trend.group.tolist()))
    cluster_colors = {cluster: plt.get_cmap("tab10")(index % 10) for index, cluster in enumerate(clusters)}
    for ax, cluster in zip(axes.flat, clusters):
        part = trend[(trend.cluster == cluster) & (trend.membership >= threshold)]
        for _, row in part.groupby("feature"):
            row = row.set_index("group").reindex(order); ax.plot(range(len(order)), row.value, color=cluster_colors[cluster], alpha=0.12, lw=0.8)
        means = part.groupby("group", observed=True).value.mean().reindex(order); ax.plot(range(len(order)), means, color="#111827", lw=2.5, marker="o", markersize=3.5, zorder=4); ax.set_title(f"Cluster {cluster} · {part.feature.nunique()} members", color="#111827", pad=7); ax.set_xticks(range(len(order))); ax.set_xticklabels(order, rotation=45); ax.grid(axis="y"); ax.spines[["top", "right"]].set_visible(False)
    for ax in axes.flat[len(clusters):]: ax.axis("off")
    fig.suptitle("Mfuzz trend profiles", x=0.02, ha="left", fontsize=13, fontweight="semibold"); fig.supxlabel("Group / time order"); fig.supylabel("Trend value"); fig.tight_layout(rect=(0.03, 0.04, 1, 0.96)); _save_figure(fig, output / "figures", "mfuzz_trends", task["parameters"]["output_formats"])
    top = enrich.sort_values(["cluster", "p_adjust", "set_name"], kind="mergesort").groupby("cluster", sort=False).head(5).copy()
    if not top.empty:
        top["plot_label"] = top.apply(lambda row: f"C{row['cluster']}: {textwrap.fill(str(row['set_name']), width=38)}", axis=1)
        top["score"] = -np.log10(top["p_adjust"].clip(lower=1e-300))
        top = top.iloc[::-1]
        fig, ax = plt.subplots(figsize=(10, max(4.5, len(top) * 0.28)), layout="constrained")
        scatter = ax.scatter(top["score"], top["plot_label"], s=top["overlap"].clip(lower=0) * 35 + 30, c=pd.Categorical(top["cluster"]).codes, cmap="tab10", edgecolor="white", linewidth=0.7)
        ax.set(xlabel=r"$-\log_{10}$(adjusted P value)", ylabel="Cluster: enriched set", title="Mfuzz enrichment")
        ax.grid(axis="x"); ax.spines[["top", "right"]].set_visible(False)
        _save_figure(fig, output / "figures", "mfuzz_enrichment", task["parameters"]["output_formats"])
    return ["mfuzz_members.csv", "mfuzz_enrichment.csv"]


def run_task(task: dict[str, Any] | str | Path, root: str | Path = ".", output_dir: str | Path = "output") -> Path:
    normalized = load_task(task, root); output = Path(output_dir); output.mkdir(parents=True, exist_ok=True); (output / "figures").mkdir(exist_ok=True); (output / "tables").mkdir(exist_ok=True)
    _theme(); task_type = normalized["task_type"]
    handlers = {"olink": _run_olink, "kegg_bubble": _run_kegg, "volcano_label": _run_volcano, "kmeans_trend": _run_kmeans, "mfuzz_enrichment": _run_mfuzz}
    files = []
    try:
        files = handlers[task_type](normalized, output)
        status = "success"; error = None
    except Exception as exc:
        status = "error"; error = str(exc); (output / "validation_report.json").write_text(json.dumps({"status": status, "error": error}, indent=2), encoding="utf-8"); raise
    params = dict(normalized); params.pop("root", None)
    try:
        import yaml
        (output / "parameters.yaml").write_text(yaml.safe_dump(params, sort_keys=False, allow_unicode=True), encoding="utf-8")
    except ImportError:
        (output / "parameters.json").write_text(json.dumps(params, indent=2, default=str), encoding="utf-8")
    input_values = normalized.get("input_files") or {"input": normalized.get("input_file")}
    hashes = {}
    for name, value in input_values.items():
        path = _path(Path(normalized["root"]), value)
        if path.exists(): hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    log = {"status": status, "task_type": task_type, "generated_at": datetime.now(timezone.utc).isoformat(), "input_sha256": hashes, "output_tables": files, "python": sys.version, "platform": platform.platform(), "warnings": [], "error": error}
    (output / "run_log.json").write_text(json.dumps(log, indent=2, default=str), encoding="utf-8")
    return output


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Run a standardized bioinformatics visualization task")
    parser.add_argument("task", help="path to task.yaml")
    parser.add_argument("--root", default=".", help="base directory for relative input paths")
    parser.add_argument("--output", default="output")
    args = parser.parse_args()
    try:
        run_task(args.task, args.root, args.output)
    except ValidationError as exc:
        print(f"Validation error: {exc}", file=sys.stderr); return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
