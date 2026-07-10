# Bioinformatics Support Visualization

公开 Codex Skill：把 `task.yaml + 标准化数据文件` 转换为可复现的生物信息学图形、结果表、参数和运行日志。

示例数据全部为合成数据，不包含真实项目数据。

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
