# Volcano Publication Pilot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate a publication-style volcano pilot from the supplied workbook while preserving its existing `Class` values and labelling the ten lowest raw `P_value` rows in each of the Up and Down classes.

**Architecture:** Extract shared visual settings into `scripts/visual_theme.py` and volcano-specific preparation/rendering into `scripts/volcano_plot.py`. Keep `scripts/runner.py` as the orchestration layer. Tests use synthetic data only; the private workbook is used only for local acceptance rendering and is never copied into the repository.

**Tech Stack:** Python 3, pandas, NumPy, Matplotlib, adjustText, pytest, PyYAML, openpyxl.

---

### Task 1: Lock the volcano visual contract with failing tests

**Files:**
- Create: `tests/test_volcano_publication.py`

- [ ] **Step 1: Write tests for existing-class preservation and label selection**

```python
import pandas as pd

from scripts.volcano_plot import prepare_volcano_data


def test_existing_class_is_preserved_and_top_ten_per_direction_are_labelled():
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

    result = prepare_volcano_data(
        pd.DataFrame(rows),
        classification_source="existing",
        class_column="Class",
        labels_per_class=10,
        label_rank_by="pvalue",
    )

    assert result.loc[result.feature == "Neutral", "class"].item() == "Not significant"
    assert set(result.loc[result.label.ne(""), "class"]) == {"Up", "Down"}
    assert result.loc[result.label.ne("")].groupby("class").size().to_dict() == {"Down": 10, "Up": 10}
```

- [ ] **Step 2: Write a test for the visible title and legend contract**

```python
from scripts.volcano_plot import plot_volcano


def test_plot_uses_public_title_and_semantic_legend(prepared_volcano):
    fig = plot_volcano(prepared_volcano)
    ax = fig.axes[0]
    assert ax.get_title() == "Volcano plot"
    assert ax.get_xlabel() == "log₂(fold change)"
    assert ax.get_ylabel() == "−log₁₀(P value)"
    labels = [text.get_text() for text in ax.get_legend().get_texts()]
    assert labels[0].startswith("Up (n=")
    assert labels[1].startswith("Down (n=")
    assert labels[2].startswith("Not significant (n=")
```

- [ ] **Step 3: Run the tests and verify RED**

Run: `python -m pytest tests/test_volcano_publication.py -q`

Expected: collection fails because `scripts.volcano_plot` does not exist.

- [ ] **Step 4: Commit the failing tests**

```text
git add tests/test_volcano_publication.py
git commit -m "test: define volcano publication contract"
```

### Task 2: Add the shared publication theme

**Files:**
- Create: `scripts/visual_theme.py`
- Modify: `requirements.txt`
- Test: `tests/test_volcano_publication.py`

- [ ] **Step 1: Add a failing test for shared theme constants**

```python
from scripts.visual_theme import PUBLICATION_THEME


def test_publication_theme_has_reproducible_export_and_type_settings():
    assert PUBLICATION_THEME["png_dpi"] == 300
    assert PUBLICATION_THEME["font_size"] == 10
    assert PUBLICATION_THEME["axes_labelsize"] == 11
    assert PUBLICATION_THEME["axes_titlesize"] == 13
    assert PUBLICATION_THEME["palette"]["Up"] == "#D55E00"
    assert PUBLICATION_THEME["palette"]["Down"] == "#0072B2"
```

- [ ] **Step 2: Run the new test and verify RED**

Run: `python -m pytest tests/test_volcano_publication.py::test_publication_theme_has_reproducible_export_and_type_settings -q`

Expected: FAIL because `scripts.visual_theme` does not exist.

- [ ] **Step 3: Implement the shared theme and font fallback**

```python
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
}


def resolve_font_family() -> list[str]:
    return [
        "Arial",
        "Microsoft YaHei",
        "Noto Sans CJK SC",
        "Liberation Sans",
        "DejaVu Sans",
    ]
```

Configure white backgrounds, restrained `#E5E7EB` y-grid lines, 0.8 pt axis lines, outward ticks, PDF TrueType embedding (`pdf.fonttype = 42`), and SVG text preservation. Add `adjustText>=1.3` to `requirements.txt`.

- [ ] **Step 4: Run the focused theme test and verify GREEN**

Run: `python -m pytest tests/test_volcano_publication.py::test_publication_theme_has_reproducible_export_and_type_settings -q`

Expected: PASS.

- [ ] **Step 5: Commit the theme**

```text
git add scripts/visual_theme.py requirements.txt tests/test_volcano_publication.py
git commit -m "feat: add publication visual theme"
```

### Task 3: Implement deterministic volcano preparation and rendering

**Files:**
- Create: `scripts/volcano_plot.py`
- Modify: `scripts/runner.py`
- Test: `tests/test_volcano_publication.py`

- [ ] **Step 1: Implement data preparation**

Create `prepare_volcano_data()` with these rules:

```python
CLASS_ALIASES = {
    "Up": "Up",
    "Down": "Down",
    "No": "Not significant",
    "NoSignificant": "Not significant",
    "Not significant": "Not significant",
}
```

For `classification_source="existing"`, validate the requested class column, map aliases, retain every valid numeric point, and choose labels by stable sorting on `(label_rank_by, feature)` within Up and Down. For `classification_source="recompute"`, preserve the existing adjusted-p-value and fold-change behavior.

- [ ] **Step 2: Implement the plot**

Create a 7.6 x 5.6 inch constrained-layout figure. Draw Not significant first at 10 pt² and alpha 0.48, then Up and Down at 18 pt² and alpha 0.82. Use `adjust_text()` separately on the left and right label groups with 8.5 pt text and 0.6 pt connector lines. Keep labels inside the axes and add 8% x/y padding.

- [ ] **Step 3: Wire the runner to the new module**

Read these task parameters with the shown defaults:

```yaml
classification_source: recompute
class_column: Class
labels_per_class: 0
label_rank_by: pvalue
```

Pass prepared data to `plot_volcano()`, write the full classified table and a separate `volcano_labels.csv`, and save PNG at 300 DPI plus vector PDF with sanitized metadata.

- [ ] **Step 4: Run the focused tests and verify GREEN**

Run: `python -m pytest tests/test_volcano_publication.py -q`

Expected: all volcano publication tests pass.

- [ ] **Step 5: Run the complete suite**

Run: `python -m pytest -q`

Expected: all existing and new tests pass.

- [ ] **Step 6: Commit the volcano implementation**

```text
git add scripts/volcano_plot.py scripts/runner.py tests/test_volcano_publication.py
git commit -m "feat: render publication-style volcano plots"
```

### Task 4: Generate the private acceptance pilot

**Files:**
- Create locally only: `D:/华为家庭存储/001_Work/018AI/2026-05-29AI自动化/2026-06-30技术支持场景/output_publication_test/`
- Do not add the private workbook, generated figures, or private parameters to Git.

- [ ] **Step 1: Build a temporary resolved task**

Use the supplied workbook and these confirmed rules:

```yaml
task_type: volcano_label
parameters:
  classification_source: existing
  class_column: Class
  labels_per_class: 10
  label_rank_by: pvalue
  output_formats: [png, pdf]
```

Map `Gene`, `log2(foldchange)`, `P_value`, and `P_value_adjust` to the canonical fields without modifying the workbook.

- [ ] **Step 2: Generate into the isolated test output**

Run the bundled runner with the temporary resolved task and write only to `output_publication_test`.

Expected: `figures/volcano.png`, `figures/volcano.pdf`, `tables/volcano_results.csv`, `tables/volcano_labels.csv`, `parameters.yaml`, and `run_log.json`.

- [ ] **Step 3: Verify data and label integrity**

Assert that output row count equals the count of valid input rows, class counts match the source workbook after alias normalization, and the label table contains ten Up plus ten Down rows.

- [ ] **Step 4: Render and inspect both formats**

Render the PDF first page and inspect the PNG at original resolution. Fail the pilot if required labels overlap materially, any label or legend is clipped, text is below 8 pt, or large unused margins reduce the panel excessively.

- [ ] **Step 5: Report the pilot paths for user review**

Provide clickable local links to the PNG and PDF and display the PNG in the Codex response.

### Task 5: Document the pilot parameters

**Files:**
- Modify: `references/parameters.md`
- Modify: `references/interactive-questions.md`

- [ ] **Step 1: Add the explicit volcano style and classification parameters**

Document `classification_source`, `class_column`, `labels_per_class`, `label_rank_by`, the publication theme, 300 DPI PNG export, font fallback, and the rule that processing details do not appear in visible titles.

- [ ] **Step 2: Run documentation contract tests**

Run: `python -m pytest tests/test_interactive_contract.py -q`

Expected: PASS.

- [ ] **Step 3: Commit the documentation**

```text
git add references/parameters.md references/interactive-questions.md
git commit -m "docs: document volcano publication settings"
```

