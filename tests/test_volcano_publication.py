import pandas as pd
import pytest

from scripts.volcano_plot import plot_volcano, prepare_volcano_data
from scripts.visual_theme import PUBLICATION_THEME


def make_prepared_volcano():
    rows = []
    for direction, sign in (("Up", 1), ("Down", -1)):
        for index in range(12):
            rows.append({
                "feature": f"{direction}{index:02d}",
                "log2_fc": sign * (index + 1) / 2,
                "pvalue": (index + 1) / 1000,
                "p_adjust": 0.9,
                "Class": direction,
            })
    rows.append({"feature": "Neutral", "log2_fc": 5, "pvalue": 1e-12, "p_adjust": 1e-12, "Class": "NoSignificant"})
    return prepare_volcano_data(
        pd.DataFrame(rows),
        classification_source="existing",
        class_column="Class",
        labels_per_class=10,
        label_rank_by="pvalue",
    )


@pytest.fixture
def prepared_volcano():
    return make_prepared_volcano()


def test_existing_class_is_preserved_and_top_ten_per_direction_are_labelled():
    result = make_prepared_volcano()
    assert result.loc[result.feature == "Neutral", "class"].item() == "Not significant"
    assert set(result.loc[result.label.ne(""), "class"]) == {"Up", "Down"}
    assert result.loc[result.label.ne("")].groupby("class").size().to_dict() == {"Down": 10, "Up": 10}


def test_plot_uses_public_title_and_semantic_legend(prepared_volcano):
    fig = plot_volcano(prepared_volcano)
    ax = fig.axes[0]
    assert ax.get_title(loc="left") == "Volcano plot"
    assert ax.get_xlabel() == r"$\log_{2}$(fold change)"
    assert ax.get_ylabel() == r"$-\log_{10}$(P value)"
    labels = [text.get_text() for text in ax.get_legend().get_texts()]
    assert labels[0].startswith("Up (n=")
    assert labels[1].startswith("Down (n=")
    assert labels[2].startswith("Not significant (n=")


def test_publication_theme_has_reproducible_export_and_type_settings():
    assert PUBLICATION_THEME["png_dpi"] == 300
    assert PUBLICATION_THEME["font_size"] == 10
    assert PUBLICATION_THEME["axes_labelsize"] == 11
    assert PUBLICATION_THEME["axes_titlesize"] == 13
    assert PUBLICATION_THEME["palette"]["Up"] == "#D55E00"
    assert PUBLICATION_THEME["palette"]["Down"] == "#0072B2"


def test_plot_draws_three_display_only_threshold_guides(prepared_volcano):
    fig = plot_volcano(prepared_volcano, display_alpha=0.05, display_fc_threshold=1.0)
    ax = fig.axes[0]
    guides = [line for line in ax.lines if line.get_linestyle() == "--"]
    assert len(guides) == 3
    verticals = [line for line in guides if line.get_xdata()[0] == line.get_xdata()[1]]
    horizontals = [line for line in guides if line.get_ydata()[0] == line.get_ydata()[1]]
    assert sorted(round(float(line.get_xdata()[0]), 6) for line in verticals) == [-1.0, 1.0]
    assert round(float(horizontals[0].get_ydata()[0]), 6) == round(-__import__("math").log10(0.05), 6)
