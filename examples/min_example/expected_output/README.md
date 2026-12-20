# 示意输出 (expected_output) — 示例，非正式案例结果

本目录是 `examples/min_example/input`（合成 24 行，2 个图请求）在本地运行
`scripts/pipeline.py run` 后得到的**精简示意输出**，**仅用于说明接口与字段结构**：

- 绝对路径已替换为 `<OUT>` / `<WORK>` 占位；
- 数值来自合成示例数据，不是任何正式案例结果；
- 只收录 2 张图中的 F1 的 spec/analysis/lineage 及 QA 汇总；完整输出见运行后 `--out` 目录。

| 文件 | 内容 |
|---|---|
| `result.json` | 主交付的形状：`case_id`、`skill`、逐键回填的 `output_contract` 字段、`status`、`evidence_map.qa`、`baseline_comparison`、`run_log` |
| `figure_F1_spec.json` | 请求/路由/panel/venue/格式 |
| `figure_F1_analysis.json` | 统计量 + 图注 `caption.standalone_text` |
| `figure_F1_lineage.json` | 行级血缘（n_rows_used / excluded / duplicates） |
| `figure_checks.json` | 独立纯 Python 数值复核结果（`all_pass: true`） |
| `audit.json` | PNG 边距/空白 + 色板 CIE L*/Machado CVD 审计（`summary.all_pass: true`） |

复现本示例：

```bash
python3 -B scripts/pipeline.py run \
  --input examples/min_example/input --task examples/min_example/input/task.md \
  --work /tmp/sciviz-demo-work --out /tmp/sciviz-demo-out
```
