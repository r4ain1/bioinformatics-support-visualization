from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def write_yaml(path: Path, data: dict) -> None:
    import yaml
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def generate(root: Path, seed: int = 7) -> None:
    rng = np.random.default_rng(seed)
    root.mkdir(parents=True, exist_ok=True)
    for name in ["olink", "kegg_bubble", "volcano_label", "kmeans_trend", "mfuzz_enrichment"]:
        (root / name / "data").mkdir(parents=True, exist_ok=True)

    samples = [f"A{i}" for i in range(1, 6)] + [f"B{i}" for i in range(1, 6)]
    metadata = pd.DataFrame({"sample": samples, "group": ["Control"] * 5 + ["Treatment"] * 5})
    features = ["CXCL10", "IL6", "TNFSF11", "CD274", "SLAMF1", "IL13"]
    rows = []
    for feature in features:
        shift = rng.normal(0.8, 0.2) if feature in {"IL6", "CD274"} else 0
        for sample, group in zip(samples, metadata.group):
            rows.append({"feature": feature, "sample": sample, "value": round(float(rng.normal(5 + (shift if group == "Treatment" else 0), 0.45)), 4)})
    olink = root / "olink"; pd.DataFrame(rows).to_csv(olink / "data" / "expression.csv", index=False); metadata.to_csv(olink / "data" / "metadata.csv", index=False)
    write_yaml(olink / "task.yaml", {"task_type": "olink", "input_files": {"expression": "data/expression.csv", "metadata": "data/metadata.csv"}, "parameters": {"group_order": ["Treatment", "Control"], "features": features}})

    kegg = pd.DataFrame({"description": [f"Synthetic pathway {i:02d}" for i in range(1, 31)], "id": [f"syn:{i:05d}" for i in range(1, 31)], "gene_ratio": rng.uniform(0.04, 0.35, 30), "count": rng.integers(3, 25, 30), "p_adjust": np.sort(rng.uniform(0.0001, 0.2, 30))})
    kegg_root = root / "kegg_bubble"; kegg.to_csv(kegg_root / "data" / "pathways.csv", index=False); write_yaml(kegg_root / "task.yaml", {"task_type": "kegg_bubble", "input_file": "data/pathways.csv", "parameters": {"rank_by": "p_adjust", "top_n": 20}})

    volcano_root = root / "volcano_label"; n = 180; genes = [f"Gene{i:03d}" for i in range(n)]; fc = rng.normal(0, 1.3, n); p = np.clip(10 ** (-rng.uniform(0.2, 5, n)), 1e-8, 1); volcano = pd.DataFrame({"feature": genes, "log2_fc": fc, "pvalue": p, "p_adjust": np.minimum(1, p * 2)}); volcano.to_csv(volcano_root / "data" / "results.csv", index=False); write_yaml(volcano_root / "task.yaml", {"task_type": "volcano_label", "input_file": "data/results.csv", "parameters": {"labels": ["Gene010", "Gene020"]}})

    kmeans_root = root / "kmeans_trend"; groups = ["T0", "T1", "T2", "T3", "T4"]; trend = []
    for cluster in range(1, 5):
        for feature_id in range(12):
            base = rng.normal(0, 0.12); slope = (cluster - 2.5) * 0.2
            for index, group in enumerate(groups): trend.append({"feature": f"Metabolite_{cluster}_{feature_id:02d}", "group": group, "value": base + slope * index + rng.normal(0, 0.08), "cluster": cluster})
    pd.DataFrame(trend).to_csv(kmeans_root / "data" / "trends.csv", index=False); write_yaml(kmeans_root / "task.yaml", {"task_type": "kmeans_trend", "input_file": "data/trends.csv", "parameters": {"group_order": groups}})

    mfuzz_root = root / "mfuzz_enrichment"; genes = [f"Protein_{i:03d}" for i in range(1, 41)]; groups = ["T0", "T1", "T2", "T3", "T4"]; trend = []
    for index, gene in enumerate(genes):
        cluster = 1 + index % 3; membership = 0.65 + rng.random() * 0.35
        for time, group in enumerate(groups): trend.append({"feature": gene, "group": group, "value": np.sin((time + cluster) / 2) + rng.normal(0, 0.08), "cluster": cluster, "membership": membership})
    pd.DataFrame(trend).to_csv(mfuzz_root / "data" / "trend.csv", index=False); pd.DataFrame({"gene": genes}).to_csv(mfuzz_root / "data" / "background.csv", index=False)
    sets = []
    for name, members in {"Synthetic process A": genes[:18], "Synthetic process B": genes[10:30], "Synthetic process C": genes[25:]}.items(): sets.extend({"set_name": name, "gene": gene} for gene in members)
    pd.DataFrame(sets).to_csv(mfuzz_root / "data" / "gene_sets.csv", index=False); write_yaml(mfuzz_root / "task.yaml", {"task_type": "mfuzz_enrichment", "input_files": {"trend": "data/trend.csv", "gene_sets": "data/gene_sets.csv", "background": "data/background.csv"}, "parameters": {"membership_threshold": 0.5, "species": "synthetic", "database": "local_example"}})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("output", type=Path); parser.add_argument("--seed", type=int, default=7); args = parser.parse_args(); generate(args.output, args.seed)
