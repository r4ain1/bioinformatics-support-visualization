# Bioinformatics Support Visualization

公开 Codex Skill：把 `task.yaml + 标准化数据文件` 转换为可复现的生物信息学图形、结果表、参数和运行日志。

示例数据全部为合成数据，不包含真实项目数据。

## Interactive use in Codex

只需要提供 `input/`，然后调用这个 Skill；不需要手写 `task.yaml`，也不需要填写长提示词。

### Minimal prompt

```text
请使用这个 Skill 处理我提供的 input，先让我 select a task type，然后逐项询问参数。
```

如果是通过 `$bioinformatics-support-visualization` 直接调用，甚至不需要额外提示词。Skill 会自动让你选择任务类型，再根据选择继续提问，最后汇总规则并等待确认。

完整问题清单见 [references/interactive-questions.md](references/interactive-questions.md)。

## Install in Codex

### Windows PowerShell

```powershell
$skillRoot = if ($env:CODEX_HOME) { Join-Path $env:CODEX_HOME "skills" } else { Join-Path $HOME ".codex\skills" }
New-Item -ItemType Directory -Force (Split-Path (Join-Path $skillRoot "bioinformatics-support-visualization")) | Out-Null
git clone https://github.com/r4ain1/bioinformatics-support-visualization.git (Join-Path $skillRoot "bioinformatics-support-visualization")
python -m pip install -r (Join-Path $skillRoot "bioinformatics-support-visualization\requirements.txt")
```

### macOS / Linux

```bash
SKILL_ROOT="${CODEX_HOME:-$HOME/.codex}/skills"
git clone https://github.com/r4ain1/bioinformatics-support-visualization.git "$SKILL_ROOT/bioinformatics-support-visualization"
python3 -m pip install -r "$SKILL_ROOT/bioinformatics-support-visualization/requirements.txt"
```

安装后重新打开 Codex，或新建一个任务，让 Codex 重新加载本地 Skills。

## Direct batch execution

如果已经有完整的 `task.yaml`，也可以直接在仓库目录中运行：

```powershell
python scripts/runner.py input/task.yaml --root input --output output
```

## Quick start

```powershell
python -m pip install -r requirements.txt
python scripts/runner.py examples/volcano_label/task.yaml `
  --root examples/volcano_label `
  --output examples/volcano_label/output
```

也可以一次生成全部合成示例：

```powershell
python scripts/generate_examples.py examples
```

## Supported tasks

`olink`, `kegg_bubble`, `volcano_label`, `kmeans_trend`, `mfuzz_enrichment`。

输入字段契约见 [references/input-schema.md](references/input-schema.md)，默认参数见 [references/parameters.md](references/parameters.md)。

## Output

每次运行生成：

- `figures/`：PNG 和 PDF
- `tables/`：筛选、分类、统计或富集结果
- `parameters.yaml`：实际使用的参数
- `run_log.json`：状态、输入 SHA-256、运行环境和警告

## Visual quality

All five task types use a unified publication-style theme: readable font fallbacks, white background, color-blind-friendly semantic colors, 300-DPI PNG, vector PDF, wrapped long labels, and collision-aware annotations. Volcano plots also include display-only guide lines at `log2FC = -1`, `+1`, and `P value = 0.05`; these lines do not override an existing `Class` column. Full rules are documented in [references/visual-style.md](references/visual-style.md).

## Public-data policy

不要提交患者/样本身份信息、内部项目名称、绝对路径、未授权实验数据或带有本地元数据的图形。公开示例应使用合成数据或经过正式审查的授权数据。
