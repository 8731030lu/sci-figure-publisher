# 本地代理对照: baseline_naive vs sci-figure-publisher

**范围声明**: 由 `scripts/compare_with_naive.py` 在 `examples/min_example/input`(合成最小示例)上自动生成；
`baseline_naive.py` 是「最简默认 matplotlib 写法」的本地代理（每个请求一张 100dpi PNG、
轴标签用原始列名、无图注/无统计/无 QA），**不是平台白板，也不是基础 Agent 的实际运行结果**。
平台侧的基础 Agent vs Skill Agent 公平对照由组织方运行。

| 图件要素 / 证据项 | baseline_naive | sci-figure-publisher |
|---|---|---|
| 每个请求都产出图件 | 2/2 | 2/2 |
| PNG ≥ 300 dpi | — | ✔ |
| 矢量/可编辑导出 (PDF/SVG) | 0 | 4 |
| 绘图数据表 (TSV/CSV) | 0 | 4 |
| 每图 spec/analysis/lineage JSON | 0 | 6 |
| 独立图注 (caption.standalone_text) | 0 | 2 |
| 统计量记录 (analysis.stats) | 0 | 2 |
| 行级血缘 (lineage) | 0 | 2 |
| 面板编号 (panel 渲染) | 0 | 2 |
| 独立数值复核 (figure_checks.json) | 0 | ✔ |
| 渲染/色板审计 (audit.json) | 0 | ✔ |
| 复现对照 (rerun 哈希) | 0 | 22/22 |

文件数: baseline_naive=2, sci-figure-publisher=22; 扩展名分布: naive={"png": 2}, skill={"csv": 2, "json": 12, "pdf": 2, "png": 2, "svg": 2, "tsv": 2}

