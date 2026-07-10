from __future__ import annotations

import hashlib
import json
import math
import platform
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import hypergeom, mannwhitneyu


TASK_TYPES = {"olink", "kegg_bubble", "volcano_label", "kmeans_trend", "mfuzz_enrichment"}
DEFAULTS = {
    "alpha": 0.05,
    "correction": "BH",
    "top_n": 20,
    "fc_threshold": 1.0,
    "membership_threshold": 0.5,
    "theme": "public_default",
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
    output.mkdir(parents=True, exist_ok=True)
    for fmt in formats:
        if fmt not in {"png", "pdf"}:
            raise ValidationError("output_formats may contain only png and pdf")
        fig.savefig(output / f"{stem}.{fmt}", dpi=180, bbox_inches="tight", metadata={"Creator": "Bioinformatics Support Visualization"})
    plt.close(fig)


def _theme() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.facecolor": "#F7F8FA",
        "figure.facecolor": "white",
        "axes.edgecolor": "#4B5563",
        "axes.labelcolor": "#111827",
        "xtick.color": "#374151",
        "ytick.color": "#374151",
        "grid.color": "#D1D5DB",
        "grid.alpha": 0.55,
    })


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
    matrix = data[data.feature.isin(selected)].pivot(index="feature", columns="sample", values="value")
    z = matrix.sub(matrix.mean(axis=1), axis=0).div(matrix.std(axis=1).replace(0, 1), axis=0)
    fig, ax = plt.subplots(figsize=(max(6, len(matrix.columns) * 0.45), max(3, len(selected) * 0.35)))
    im = ax.imshow(z.fillna(0), aspect="auto", cmap="vlag" if "vlag" in plt.colormaps() else "coolwarm")
    ax.set(yticks=range(len(z.index)), yticklabels=z.index, xticks=range(len(z.columns)), xticklabels=z.columns, title="Olink feature heatmap")
    ax.tick_params(axis="x", rotation=60)
    fig.colorbar(im, ax=ax, label="row z-score")
    _save_figure(fig, output / "figures", "olink_heatmap", task["parameters"]["output_formats"])
    fig, ax = plt.subplots(figsize=(max(6, len(data["sample"].unique()) * 0.45), 4))
    data.boxplot(column="value", by="sample", ax=ax, grid=True, rot=60)
    ax.set_title("Olink sample distribution"); fig.suptitle(""); ax.set_ylabel("value")
    _save_figure(fig, output / "figures", "olink_sample_distribution", task["parameters"]["output_formats"])
    fig, axes = plt.subplots(math.ceil(max(1, len(selected)) / 3), 3, figsize=(10, 3.2 * math.ceil(max(1, len(selected)) / 3)), squeeze=False)
    for ax, feature in zip(axes.flat, selected):
        part = data[data.feature == feature]
        part.boxplot(column="value", by="group", ax=ax, grid=True)
        ax.set_title(str(feature)); ax.set_xlabel(""); ax.set_ylabel("value")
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
    _theme(); fig, ax = plt.subplots(figsize=(9, max(5, len(selected) * 0.28)))
    selected = selected.iloc[::-1]
    scatter = ax.scatter(selected.gene_ratio, selected.description, s=selected["count"] * 18 + 20, c=-np.log10(selected.p_adjust.clip(lower=1e-300)), cmap="viridis", edgecolor="white", linewidth=0.5)
    ax.set(xlabel="Gene ratio", ylabel="KEGG pathway", title=f"Top {len(selected)} KEGG pathways"); fig.colorbar(scatter, ax=ax, label="-log10 adjusted p-value")
    _save_figure(fig, output / "figures", "kegg_bubble", task["parameters"]["output_formats"])
    return ["kegg_top_pathways.csv"]


def _run_volcano(task: dict[str, Any], output: Path) -> list[str]:
    data = _read_task_table(task).rename(columns={"Gene": "feature", "log2(foldchange)": "log2_fc", "P_value": "pvalue", "P_value_adjust": "p_adjust"})
    _require_columns(data, REQUIRED["volcano_label"]["input"], "volcano table")
    data[["log2_fc", "pvalue", "p_adjust"]] = data[["log2_fc", "pvalue", "p_adjust"]].apply(pd.to_numeric)
    alpha = float(task["parameters"]["alpha"]); threshold = float(task["parameters"]["fc_threshold"])
    data["class"] = np.select([(data.p_adjust <= alpha) & (data.log2_fc >= threshold), (data.p_adjust <= alpha) & (data.log2_fc <= -threshold)], ["Up", "Down"], default="No")
    labels = task["parameters"].get("labels") or []
    data["label"] = data.feature.where(data.feature.isin(labels), "")
    data.to_csv(output / "tables" / "volcano_results.csv", index=False)
    _theme(); colors = {"Up": "#D55E00", "Down": "#0072B2", "No": "#9CA3AF"}; fig, ax = plt.subplots(figsize=(9, 6))
    for cls, part in data.groupby("class"):
        ax.scatter(part.log2_fc, -np.log10(part.pvalue.clip(lower=1e-300)), label=cls, c=colors[cls], s=18, alpha=0.75)
    for _, row in data[data.label != ""].iterrows(): ax.annotate(row.feature, (row.log2_fc, -np.log10(row.pvalue)), xytext=(4, 4), textcoords="offset points", fontsize=9)
    ax.axvline(threshold, color="#6B7280", ls="--", lw=0.8); ax.axvline(-threshold, color="#6B7280", ls="--", lw=0.8); ax.axhline(-np.log10(alpha), color="#6B7280", ls="--", lw=0.8)
    ax.set(xlabel="log2 fold change", ylabel="-log10(p-value)", title="Volcano plot"); ax.legend(title="class")
    _save_figure(fig, output / "figures", "volcano", task["parameters"]["output_formats"])
    return ["volcano_results.csv"]


def _run_kmeans(task: dict[str, Any], output: Path) -> list[str]:
    data = _read_task_table(task); _require_columns(data, REQUIRED["kmeans_trend"]["input"], "K-Means table")
    order = task["parameters"].get("group_order") or list(dict.fromkeys(data.group.tolist()))
    data["group"] = pd.Categorical(data["group"], categories=order, ordered=True); data = data.sort_values(["cluster", "feature", "group"])
    data.to_csv(output / "tables" / "kmeans_trend_data.csv", index=False)
    _theme(); clusters = sorted(data.cluster.unique()); cols = 3; rows = math.ceil(len(clusters) / cols); fig, axes = plt.subplots(rows, cols, figsize=(12, 3.2 * rows), squeeze=False)
    for ax, cluster in zip(axes.flat, clusters):
        part = data[data.cluster == cluster]
        for _, row in part.groupby("feature"):
            ax.plot(row.group.cat.codes, row.value, color="#0072B2", alpha=0.08, lw=0.7)
        means = part.groupby("group", observed=True).value.mean(); ax.plot(range(len(means)), means, color="#D55E00", lw=2.5); ax.set_title(f"Cluster {cluster} ({part.feature.nunique()} features)"); ax.set_xticks(range(len(order))); ax.set_xticklabels(order, rotation=45)
    for ax in axes.flat[len(clusters):]: ax.axis("off")
    fig.suptitle("K-Means trend profiles"); fig.tight_layout(); _save_figure(fig, output / "figures", "kmeans_trend", task["parameters"]["output_formats"])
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
    _theme(); clusters = sorted(trend.cluster.unique()); cols = 3; rows = math.ceil(len(clusters) / cols); fig, axes = plt.subplots(rows, cols, figsize=(12, 3.2 * rows), squeeze=False); order = list(dict.fromkeys(trend.group.tolist()))
    for ax, cluster in zip(axes.flat, clusters):
        part = trend[(trend.cluster == cluster) & (trend.membership >= threshold)]
        for _, row in part.groupby("feature"):
            row = row.set_index("group").reindex(order); ax.plot(range(len(order)), row.value, color="#0072B2", alpha=0.18, lw=0.8)
        ax.set_title(f"Cluster {cluster} ({part.feature.nunique()} members)"); ax.set_xticks(range(len(order))); ax.set_xticklabels(order, rotation=45)
    for ax in axes.flat[len(clusters):]: ax.axis("off")
    fig.suptitle("Mfuzz trend profiles"); fig.tight_layout(); _save_figure(fig, output / "figures", "mfuzz_trends", task["parameters"]["output_formats"])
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
