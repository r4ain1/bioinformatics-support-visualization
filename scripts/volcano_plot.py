from __future__ import annotations

from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from adjustText import adjust_text
from matplotlib.lines import Line2D

try:
    from .visual_theme import PUBLICATION_THEME, configure_publication_theme
except ImportError:
    from visual_theme import PUBLICATION_THEME, configure_publication_theme


CLASS_ALIASES = {
    "Up": "Up",
    "Down": "Down",
    "No": "Not significant",
    "NoSignificant": "Not significant",
    "Not significant": "Not significant",
}
CLASS_ORDER = ["Up", "Down", "Not significant"]


def prepare_volcano_data(
    data: pd.DataFrame,
    *,
    classification_source: str = "recompute",
    class_column: str = "Class",
    labels_per_class: int = 0,
    label_rank_by: str = "pvalue",
    alpha: float = 0.05,
    fc_threshold: float = 1.0,
) -> pd.DataFrame:
    required = {"feature", "log2_fc", "pvalue", "p_adjust"}
    missing = sorted(required.difference(data.columns))
    if missing:
        raise ValueError(f"volcano table is missing required columns: {missing}")
    if classification_source not in {"existing", "recompute"}:
        raise ValueError("classification_source must be existing or recompute")
    if label_rank_by not in {"pvalue", "p_adjust"}:
        raise ValueError("label_rank_by must be pvalue or p_adjust")
    if labels_per_class < 0:
        raise ValueError("labels_per_class must be non-negative")

    result = data.copy()
    result["feature"] = result["feature"].astype("string")
    for column in ("log2_fc", "pvalue", "p_adjust"):
        result[column] = pd.to_numeric(result[column], errors="coerce")
    result = result.dropna(subset=["feature", "log2_fc", "pvalue"]).copy()
    result = result[result["feature"].str.len() > 0].copy()
    if result.empty:
        raise ValueError("volcano table has no valid numeric rows")

    if classification_source == "existing":
        if class_column not in result.columns:
            raise ValueError(f"volcano table is missing existing class column: {class_column}")
        result["class"] = result[class_column].astype("string").map(CLASS_ALIASES)
        result["class"] = result["class"].fillna("Not significant")
    else:
        significant = result["p_adjust"] <= alpha
        result["class"] = np.select(
            [significant & (result["log2_fc"] >= fc_threshold), significant & (result["log2_fc"] <= -fc_threshold)],
            ["Up", "Down"],
            default="Not significant",
        )

    result["label"] = ""
    for class_name in ("Up", "Down"):
        selected = result[result["class"] == class_name].sort_values([label_rank_by, "feature"], kind="mergesort").head(labels_per_class)
        result.loc[selected.index, "label"] = selected["feature"]
    result["neg_log10_pvalue"] = -np.log10(result["pvalue"].clip(lower=1e-300))
    return result.reset_index(drop=True)


def plot_volcano(
    data: pd.DataFrame,
    *,
    title: str = "Volcano plot",
    display_alpha: float | None = 0.05,
    display_fc_threshold: float | None = 1.0,
) -> plt.Figure:
    configure_publication_theme()
    fig, ax = plt.subplots(figsize=(7.6, 5.6), layout="constrained")
    palette = PUBLICATION_THEME["palette"]
    for class_name in reversed(CLASS_ORDER):
        part = data[data["class"] == class_name]
        if part.empty:
            continue
        ax.scatter(
            part["log2_fc"],
            part["neg_log10_pvalue"],
            s=10 if class_name == "Not significant" else 18,
            color=palette[class_name],
            alpha=0.48 if class_name == "Not significant" else 0.82,
            linewidth=0,
            zorder=2 if class_name == "Not significant" else 3,
        )

    texts = []
    for _, row in data[data["label"] != ""].iterrows():
        texts.append(
            ax.text(
                row["log2_fc"],
                row["neg_log10_pvalue"],
                row["label"],
                fontsize=8.5,
                color="#111827",
                zorder=5,
            )
        )
    if texts:
        adjust_text(
            texts,
            ax=ax,
            x=data["log2_fc"].to_numpy(),
            y=data["neg_log10_pvalue"].to_numpy(),
            avoid_self=False,
            expand=(1.35, 1.6),
            force_text=(1.0, 1.4),
            force_static=(0.8, 1.0),
            force_pull=(0.02, 0.04),
            force_explode=(1.0, 1.5),
            max_move=(30, 30),
            iter_lim=1000,
            arrowprops={"arrowstyle": "-", "color": "#6B7280", "lw": 0.6, "alpha": 0.8},
        )

    x_values = data["log2_fc"]
    y_values = data["neg_log10_pvalue"]
    x_span = max(float(x_values.max() - x_values.min()), 1.0)
    y_span = max(float(y_values.max() - y_values.min()), 1.0)
    ax.set_xlim(float(x_values.min() - 0.08 * x_span), float(x_values.max() + 0.08 * x_span))
    ax.set_ylim(0, float(y_values.max() + 0.10 * y_span))
    guide_style = {"color": "#6B7280", "linestyle": "--", "linewidth": 0.8, "alpha": 0.8, "zorder": 1}
    if display_fc_threshold is not None:
        ax.axvline(-float(display_fc_threshold), **guide_style)
        ax.axvline(float(display_fc_threshold), **guide_style)
    if display_alpha is not None:
        ax.axhline(-np.log10(float(display_alpha)), **guide_style)
    ax.set_xlabel(r"$\log_{2}$(fold change)")
    ax.set_ylabel(r"$-\log_{10}$(P value)")
    ax.set_title(title, loc="left", pad=12)
    ax.grid(axis="y", zorder=0)
    ax.spines[["top", "right"]].set_visible(False)

    handles = []
    for class_name in CLASS_ORDER:
        count = int((data["class"] == class_name).sum())
        handles.append(Line2D([0], [0], marker="o", color="none", markerfacecolor=palette[class_name], markeredgecolor="none", markersize=5.5, label=f"{class_name} (n={count})"))
    ax.legend(handles=handles, title=None, loc="upper left", bbox_to_anchor=(1.01, 1.0), borderaxespad=0)
    return fig
