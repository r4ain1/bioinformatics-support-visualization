from __future__ import annotations

from pathlib import Path
from typing import Iterable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager


PUBLICATION_THEME = {
    "png_dpi": 300,
    "font_size": 10,
    "axes_labelsize": 11,
    "axes_titlesize": 13,
    "legend_fontsize": 9.5,
    "palette": {
        "Up": "#D55E00",
        "Down": "#0072B2",
        "Not significant": "#B8BEC7",
    },
    "group_palette": ["#E69F00", "#009E73", "#56B4E9", "#CC79A7", "#F0E442", "#0072B2"],
}


def resolve_font_family() -> list[str]:
    return [
        "Arial",
        "Microsoft YaHei",
        "Noto Sans CJK SC",
        "Liberation Sans",
        "DejaVu Sans",
    ]


def installed_font_family() -> str:
    for family in resolve_font_family():
        path = font_manager.findfont(family, fallback_to_default=False)
        if Path(path).exists():
            return family
    return "DejaVu Sans"


def configure_publication_theme() -> str:
    family = installed_font_family()
    plt.rcParams.update(
        {
            "font.family": family,
            "font.size": PUBLICATION_THEME["font_size"],
            "axes.titlesize": PUBLICATION_THEME["axes_titlesize"],
            "axes.titleweight": "semibold",
            "axes.labelsize": PUBLICATION_THEME["axes_labelsize"],
            "axes.labelweight": "regular",
            "axes.facecolor": "white",
            "figure.facecolor": "white",
            "savefig.facecolor": "white",
            "axes.edgecolor": "#374151",
            "axes.linewidth": 0.8,
            "axes.labelcolor": "#111827",
            "xtick.color": "#374151",
            "ytick.color": "#374151",
            "xtick.major.width": 0.8,
            "ytick.major.width": 0.8,
            "xtick.major.size": 3.5,
            "ytick.major.size": 3.5,
            "grid.color": "#E5E7EB",
            "grid.alpha": 0.8,
            "grid.linewidth": 0.55,
            "legend.frameon": False,
            "legend.fontsize": PUBLICATION_THEME["legend_fontsize"],
            "mathtext.fontset": "stixsans",
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )
    return family


def save_publication_figure(fig: plt.Figure, output: Path, stem: str, formats: Iterable[str]) -> None:
    output.mkdir(parents=True, exist_ok=True)
    for fmt in formats:
        if fmt not in {"png", "pdf"}:
            raise ValueError("output_formats may contain only png and pdf")
        metadata = {"Creator": "Bioinformatics Support Visualization", "Title": stem}
        fig.savefig(
            output / f"{stem}.{fmt}",
            dpi=PUBLICATION_THEME["png_dpi"],
            bbox_inches="tight",
            metadata=metadata,
        )
    plt.close(fig)
