# Bioinformatics Support Visualization

公开 Codex Skill：把 `task.yaml + 标准化数据文件` 转换为可复现的生物信息学图形、结果表、参数和运行日志。

示例数据全部为合成数据，不包含真实项目数据。

## Interactive use in Codex

不需要手写 `task.yaml`。把 Excel/CSV 放在工作目录后，在 Codex 中发送：

```text
请使用 bioinformatics-support-visualization Skill。
先让我选择任务类型（olink、kegg_bubble、volcano_label、kmeans_trend、mfuzz_enrichment），
再根据任务类型逐项询问所需参数。不要读取 requirement.txt，也不要猜测统计规则。
请先汇总最终规则并等待我确认，确认后再生成 output/。
```

Skill 会根据你选择的任务继续提问。例如选择 `volcano_label` 后，会询问：

- 标注哪些指标
- 使用原始 P 值还是校正 P 值
- 是否沿用输入表已有的 `Class`
- Fold change 阈值
- 输出格式和目录

确认后，Skill 才会执行并生成图形、结果表、参数和运行日志。完整问题清单见 [references/interactive-questions.md](references/interactive-questions.md)。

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

## Codex prompt

将标准化任务放在工作目录中：

```text
input/
├── task.yaml
└── data/
```

然后在 Codex 中发送以下提示词：

```text
请使用 bioinformatics-support-visualization Skill。
读取当前工作目录的 input/task.yaml 和 input/data/，先按 references/input-schema.md 校验输入，再执行任务。
请将所有结果写入 output/，包括 PNG/PDF 图形、结果表、parameters.yaml 和 run_log.json。
如果缺少字段、参数或文件，请停止执行并生成清晰的 validation_report，不要根据文件名或列名前缀猜测科学含义。
完成后简要说明任务类型、生成的文件和任何警告。
```

指定任务或参数时，可在提示词中补充：

```text
请使用当前 input/task.yaml 运行 volcano_label，并检查 output/ 中的图形和结果表是否生成。
不要修改原始 input 数据。
```

也可以直接在仓库目录中运行：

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

## Public-data policy

不要提交患者/样本身份信息、内部项目名称、绝对路径、未授权实验数据或带有本地元数据的图形。公开示例应使用合成数据或经过正式审查的授权数据。
