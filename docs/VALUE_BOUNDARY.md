# 价值边界 (VALUE_BOUNDARY)

本 Skill 不是绘图库，而是「科研数据表 → 可投稿图件 + 可核验证据链」的**确定性流水线**（纯 Python + matplotlib，不依赖 R）。
它与现有工具的边界按能力层说明如下（只描述各自定位，不比较性能数字）。

## 与现有方案的分界

| 能力 | matplotlib 原生 | seaborn | ggplot2 (R) | 本 Skill (sci-figure-publisher) |
|---|---|---|---|---|
| 图型选择 | 全手写，无路由 | 常用统计图默认 | geom 手选 | `rules/chart_routing.json`：purpose × 数据形状 → 7 类可执行图型 + 拒绝理由（`selection_rationale` / `rejected_alternatives`） |
| 数据冻结与血缘 | 无 | 无 | 无 | `source_data.tsv` + SHA-256、`figure_N_lineage.json` 行级血缘、`data_quality.json` |
| 统计口径 | 用户自算 | 部分内置聚合 | `stat_*` 层 | mean/median/SD/SE/CI95；Levene → ANOVA+Tukey / Kruskal-Wallis+Dunn；Pearson/Spearman/OLS（可分组）；n=1 → null 不写 0 |
| 误差线/显著性 | 手写 | `errorbar` 默认 | `stat_summary` | 误差线口径逐图声明；显著性只透传或实算并注明，不凭空画星号 |
| 期刊规格 | 无 | 无 | `theme` | `venue`（栏宽/字号/DPI）；PDF Type42 字体嵌入、600dpi PNG、可编辑 SVG、TSV/CSV |
| 色板与无障碍 | 无 | palette 选项 | theme | Okabe-Ito + 形状冗余 + CIE L* 灰度差 + Machado CVD 模拟审计（`rules/palettes.json`） |
| 质量验收 | 无 | 无 | 无 | 独立纯 Python 数值复核 + 渲染审计 + 两次全链重跑哈希对照（`verify_figures.py` / `audit_outputs.py` / `rerun`） |
| 异常处理 | 逐处手写 | 逐处手写 | 逐处手写 | 20 行异常矩阵：缺列软化、路由冲突降级、致命异常最小 `result.json`、缺口全部记 `status.unmet` |

## 不做什么（边界之外）

- 交互式可视化 / dashboard / 动态图表；
- 统计方法学创新（贝叶斯、混合模型、因果推断）——只做图件所需的标准统计，并注明口径；
- 图像后期美化（位置微调、PS/Illustrator 类修饰）；
- 实验设计、数据采集；
- 替领域专家做最终的图型语义判断——本 Skill 给候选与理由，保留 `spec` 证据供复核。

## 何时选它 / 不选它

- **选**：输入是数据表 + 出图要求，需要「能直接投稿」的图件（多格式、正规版式、图注、统计口径、可复现证据）；
- **不选**：需要交互探索、需要新统计模型、只需一张快速 exploratory 图、或项目必须留在 R 生态中。
