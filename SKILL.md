---
name: sci-figure-publisher
description: 把科研数据表做成可投稿图件。声明式清洗与行级血缘、按数据形状与研究目的路由图型、matplotlib 统计绘图、PDF(字体嵌入)/600dpi PNG/可编辑 SVG 三格式导出、图注自动生成,并用独立纯 Python 数值复核、渲染边距与色板审计、两次全链重跑哈希对照验收。适用于科研数据的比较/相关/趋势/分布/构成/计数/相关热图任务。
---

# 科研数据可视化发布流水线 (sci-figure-publisher)

目标: 图上每个视觉元素都能回到源数据, 别人能用随附快照与脚本重跑。纯 Python + matplotlib, 不依赖 R。

## 快速路径 (Quick path)

```bash
python3 -B /skills/weekly-skill/scripts/pipeline.py run \
  --input /input --task /input/task.md --work /app/work --out /app/output
```

**一条命令**完成: 冻结输入 → 声明式清洗(行级血缘) → 统计 → 图型路由 → 绘图(含 panel) → PDF/PNG/SVG 三格式导出
→ **自动**独立数值复核(`figure_checks.json`) + 渲染/色板审计(`audit.json`) → `result.json` 逐键回填 `output_contract` → 复现证据。

随后只需两件事:
1. 用图片工具逐张看 `/app/output/figure_N.png`, 把实际渲染问题(遮挡/乱码/科学语义)写入 notes;
2. 打开 `/app/output/result.json`, 逐键核对 `case.output_contract` 每个键都在且有真实内容。

(可选)复现对照: `pipeline.py rerun --work /app/work2 --out1 /app/output --out2 /app/output_rerun`。

## 硬规则

1. 读实际 `/input/case.json` 与 `/input/task.md`, 不按数据集名称猜任务。
2. `result.json` 必须保留 `case_id` 并**逐键**回填 `output_contract`(每键有真实内容)。
3. 显著性标记只允许: 透传任务提供的结果, 或渲染请求显式 `significance=true` 时实际执行的检验; **绝不凭空画星号**。
4. 缺口/异常/不确定一律写入 `status.unmet` / `notes` / `uncertainty`; 不静默、不伪造; 部分结果写明边界。
5. 必须实际看过每张 PNG(像素检查 ≠ 视觉审查)。

## 输入契约(摘要)

- `case.json`: `case_id`, `task_instruction`, `output_contract`{键: 说明}, `venue`{width_mm,min_font_pt,dpi,…},
  `data_dictionary`{列: {label,type(continuous|categorical|key|datetime),unit,allowed_values,missing_values,sentinels}},
  `figure_requests[]`{figure_id,purpose(comparison|correlation|correlation_heatmap|trend|distribution|composition|category_count),
  chart_hint,x,y,group,variables,x_label,y_label,x_unit,unit,title,panel,error_bar(sd|se|ci95|none),fit_group,
  significance(bool|结果),venue,width_mm,height_mm,dpi,format|formats},
  `dataset`{内联 rows+columns, 或 path/file/source 指向 CSV/TSV/JSON/SQLite(需 table)}。
- 数据文件相对路径按 case 目录解析; 失败回退 case 目录、input 祖先、`/input`、`/app/work`、当前目录; 全失败报尝试路径。
- `environment/resources.yaml` 若存在, 并入 dependencies.json 与 evidence_map。
- 字段形状容错(每次改写记 `run_plan.schema_normalization_notes`): 别名/大小写; output_contract list→dict;
  venue 字符串; data_dictionary list→dict; 列名空白/大小写差异按真实列名重解析(合法首尾空格不 strip);
  字典键→列名(字典条目声明 column/col/name/field/source 时)。
- 缺 `figure_requests`: 先跑 `scripts/suggest_workorder.py --case /input/case.json --out /app/work/case.json` 并复核其假设, 不盲用。

## 交付物(全部在 /app/output)

`result.json` + 每图 `figure_N.{pdf,png,svg,tsv,csv}` + `figure_N_{spec,analysis,lineage}.json`
+ `figure_checks.json` + `audit.json`(均由 `run` 自动生成, 汇总在 `result.json.evidence_map.qa`)
+ `run_plan.json` + `data_quality.json` + `dependencies.json`。

## 行为要点(详版: `docs/SKILL_DETAILS.md`)

- 统计: mean/median/SD/SE/CI95, n=1 → null 不写 0; 检验仅在渲染显著性时执行(Levene → ANOVA+Tukey HSD 或 Kruskal-Wallis+Dunn-Bonferroni); Pearson/Spearman/OLS(可 `fit_group` 分组); 热图 pairwise-complete Pearson, 色阶固定 [-1,1]。
- 路由: comparison 按每组 n 自适应(点/均值/小提琴+箱线+点/显式 error_bar 才画均值柱+误差线); correlation 散点+OLS+CI 带; trend 按真实次序连线; distribution Sturges 直方图+KDE; composition 堆叠柱; category_count 排序横条; correlation_heatmap 发散色阶。purpose 与形状矛盾时按实际形状降级并记 `status.unmet`。
- 编码: 基线从 0、刻度覆盖误差线与显著性、类别不截断(旋转/增高画布, 字号下限 6pt)、点径按密度收缩、Okabe-Ito 色板+形状冗余+CIE L*/Machado CVD 审计; 对数轴仅在数据全正且跨 ≥2 个数量级时启用。
- 标注: 轴标签 = 字典 label(+unit); 误差线口径逐图声明; 图注独立可读; 有 `panel` 时左上角加粗渲染并写入 spec/result。
- 导出: PDF(Type42 字体嵌入)+600dpi PNG+可编辑 SVG+TSV/CSV; 尺寸 = venue 栏宽 ±0.2mm; 不支持格式记 `format_gaps`。
- QA: `verify_figures.py`(纯 Python, 不 import numpy/scipy, 重算 mean/SD/SE/Pearson/OLS 比对) + `audit_outputs.py`(PNG 边距/DPI/字体/色板) + `rerun`(逐文件 SHA-256, 除 generated_at)。
- 异常矩阵(20 行)与全部细节见 `docs/SKILL_DETAILS.md`。

## 交付前自查

1. `result.json` 每个 `output_contract` 键都有真实内容; `case_id` 一致。
2. 每张已交付图: 三格式存在; `evidence_map.qa.verify_all_pass=true`、`audit_all_pass=true`; 误差线口径与显著性方法与图注一致。
3. (若跑了 rerun) 除 generated_at 外哈希全一致。
4. 已实际查看 PNG 并记录所见问题; 缺口/不确定性全部写清。

## 文档

| 文件 | 内容 |
|---|---|
| `docs/SKILL_DETAILS.md` | 行为契约详版(流程/统计/路由/编码/导出/四级 QA/异常矩阵 20 行/示例) |
| `docs/OUTPUT_SCHEMA.md` | 输出文件与字段字典 |
| `docs/MAINTENANCE.md` | 版本与变更、依赖最低版本、字体清单、维护方式 |
| `docs/RUBRIC.md` | 16 项评分表 → 证据位置索引 |
| `docs/LOCAL_COMPARISON.md` | 本地代理对照(12 项指标) |
| `docs/VALUE_BOUNDARY.md` | 与 matplotlib 原生 / seaborn / ggplot2 的边界 |
