# 输出字段字典 (OUTPUT_SCHEMA)

本文件定义 `pipeline.py run` 写到 `--out` 目录的每个文件与主要字段的含义，供复核者/下游脚本直接引用。

## 1. 文件清单

| 文件 | 内容 |
|---|---|
| `result.json` | 主交付：`case_id` + **逐键回填 `output_contract`** 的字段 + `status`/`uncertainty`/`baseline_comparison`/`run_log` |
| `figure_<ID>.pdf` / `.png` / `.svg` | 三格式图件：PDF(Type42 字体嵌入) + PNG(默认 600 dpi, ≥300) + SVG(文本可编辑) |
| `figure_<ID>.tsv` / `.csv` | 该图实际绘图数据（清洗后行，制表符/逗号分隔） |
| `figure_<ID>_spec.json` | 请求回显、venue、路由结果、拒绝理由、面板编号、格式缺口、notes |
| `figure_<ID>_analysis.json` | 正式统计量（`stats`）、显著性说明、字体与基础字号 |
| `figure_<ID>_lineage.json` | 行级血缘（用了几行/排除几行/排除原因/重复计数） |
| `figure_checks.json` | **run 自动生成**：独立纯 Python 数值复核（不 import numpy）与文件级检查 |
| `audit.json` | **run 自动生成**：PNG 边距/空白、色板 CIE L*/CVD 审计 |
| `run_plan.json` | 输入路径、快照 SHA-256、规则文件哈希、复现命令、schema 归一化备注 |
| `data_quality.json` | 缺失计数、排除行（含原行号与原因）、重复行、列映射 |
| `dependencies.json` | Python/numpy/matplotlib/pandas/scipy 版本与可用性、缺口 |
| `reproducibility_compare.json` | 仅 `rerun` 生成：第二次全链运行的逐文件哈希对照 |

## 2. `result.json`

| 字段 | 类型 | 含义 |
|---|---|---|
| `case_id` | str | 与输入 `case.json.case_id` 一致 |
| `skill` | `{name, version}` | 技能名与版本（当前 5.0.0） |
| `generated_at` | ISO datetime | 生成本次结果的本地时间（复现对照时忽略） |
| `<output_contract 的每个键>` | any | **逐键存在且有真实内容**：`figures` / `data_to_visual_map` / `evidence_map` / `状态说明` 有预置回填；未知键给 `{contract_description, note}` 并记入 `status.unmet` |
| `status` | `{overall, completed, unmet, notes}` | `overall ∈ {complete, partial, error}`；`complete` 仅当全部请求图均 delivered 且无 unmet；`error` 仅当 run 致命失败（见 `error`） |
| `error` | str | 仅致命异常兜底(最小 result.json)时出现：异常类型 + 消息 |
| `uncertainty` | list | 证据无法覆盖的事项（如视觉语义复核） |
| `baseline_comparison` | `{claim, dimensions[]}` | 与基础 Agent 典型行为的定性对照；**不虚构基线分数** |
| `run_log` | list | 运行步骤摘要 |

### 2.1 `figures`

```
figures = { n_requested: int, n_delivered: int, figures: [figure_entry, ...] }
```

`figure_entry` 字段：

| 字段 | 含义 |
|---|---|
| `figure_id` | 请求的图号（缺省 `F1`,`F2`…） |
| `status` | `delivered` 或 `error`（单图失败不影响其他图） |
| `purpose` | 归一化后的用途：comparison / correlation / correlation_heatmap / trend / distribution / composition / category_count |
| `request` | 原请求逐键回显（含 `panel`、`error_bar`、`significance` 等） |
| `venue` | 生效的版面参数（width_mm / height_mm / min_font_pt / raster_dpi） |
| `chart_type` | 路由到的 chart 名（如 `comparison_auto`） |
| `route_ok` | 请求 `purpose` 与数据形状是否一致；`false` 时已按实际形状降级（见 `route_notes` 与 `status.unmet`） |
| `actual_chart_type` | 实际渲染的 chart 名（如 `violin_with_box_and_points`） |
| `selection_rationale` | 选择该图型的理由 |
| `rejected_alternatives` | 被拒绝的图型与理由（如 `pie(...)`） |
| `route_notes` | 路由备注（如未知 purpose 的自动推断说明） |
| `mapping` | 数据列 → 视觉通道映射（x/y/group/variables） |
| `analysis` | `{stats, significance_notes, font_family, base_font_pt}` |
| `caption` | `{standalone_text}` —— 可独立于正文读懂的图注 |
| `files` | `{pdf, png, svg: {path, bytes, sha256, dpi}, tsv, csv}` |
| `format_gaps` | 不支持的导出格式（如 `emf`）与原因 |
| `layout_adjustment` | 版面调整记录（如热图增高画布） |
| `notes` | 渲染备注（含缺列提示「请求列不存在: …」等） |
| `lineage` | `{n_rows_used, n_rows_excluded, excluded, duplicates_reported, plotted_file}` |
| `panel` | 请求给出 panel 时，实际渲染的面板编号 |
| `error` | 仅 status=error 时出现（单图渲染异常等；写明原因）。请求列不存在不判 error：写入 `notes` + `status.unmet` 后照常降级渲染 |

### 2.2 `analysis.stats` 主要键（随图型）

| 键 | 图型 | 含义 |
|---|---|---|
| `per_group` | comparison / distribution(group) | 每组 `{n, mean, median, sd, se, ci95}`；`n=1` 时 `sd/se/ci95=null` |
| `error_bar` | comparison | 误差线口径（sd/se/ci95 或 null） |
| `pearson` / `spearman` | correlation | `{r, p, n}` / `{rho, p, n}`；零方差列 → `r=null` |
| `ols` | correlation | `{slope, intercept, se_slope, r, p, n, df, t_crit}`；或 `fit_group_<组名>` 分组拟合 |
| `matrix_r` / `matrix_p` / `matrix_n` | correlation_heatmap | 成对 Pearson 相关矩阵（pairwise-complete） |
| `colorbar_range` | correlation_heatmap | 固定 `[-1, 1]` |
| `bins` | distribution | 分箱规则（Sturges） |
| `significance_test` | comparison（`significance=true`） | `{omnibus{method, stat, p}, pairs[a, b, p_adj]}` |
| `significance_provided` | comparison（任务提供） | 透传的任务结果；图注注明「未计算任何检验」 |

约定：**未定义/不可计算的统计量写 `null`，不写 0**（n=1、零方差、有效对不足）。

### 2.3 `evidence_map`

| 键 | 含义 |
|---|---|
| `source` | `{case_path, data_path, tried_paths, snapshot, snapshot_sha256, n_rows_in, n_rows_out, columns}` |
| `run_plan` / `data_quality` / `dependencies` | 对应文件名 |
| `rules` | 4 个规则文件的 SHA-256 |
| `scripts` | 流水线/复核/审计脚本相对路径 |
| `figure_checks` / `audit` | **run 自动生成**的 QA 文件 |
| `reproducibility_compare` | `rerun` 生成 |
| `qa` | run 末尾写入的确定性汇总：`verify_all_pass / audit_all_pass / figures_checked / checks_total / checks_failed` |
| `reproduce_commands` | 可复制的重跑命令 |
| `layout_adjustments` | 版面调整记录 |
| `gaps` | `dependencies.gaps` 同内容 |

## 3. QA 文件结构

`figure_checks.json`：`{figures_checked, all_pass, figures: [{figure_id, pass, checks: [{check, pass, detail}]}], note}`

`audit.json`：`{figures: {<id>: {pass, checks: {png_blank_and_margins: {blank, margins{left_in,top_in,right_in,bottom_in}, min_margin_in, clipped, tight, pass}}}}, palette: {colors[], pairs[], summary{min_pairwise_cielstar_delta, pairs_cvd_indistinguishable, ...}}, summary: {all_pass}}`

`reproducibility_compare.json`：`{matched: [文件名...], mismatched: [文件名...], notes: [...]}`
（比对前规范化 `generated_at`、PDF/SVG 时间戳与随机元素 ID、绝对路径令牌、result.json 内嵌非 PNG 哈希。）
