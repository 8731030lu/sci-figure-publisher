# 评分表 → 证据位置索引 (RUBRIC MAP)

按题目「评分维度概要」的 16 项 + GitHub 附加分逐条列出：评审若要核对某项，**去哪个文件/字段看什么**。
（分值取自题目原文；本文件只做证据定位，不自行打分。）

## 实际效果（40）

| 评分点 | 分值 | 证据位置（`/app/output/` 下） |
|---|---|---|
| 任务完成度 | 15 | `result.json.figures.n_delivered / n_requested`；`status.overall`；每张 `figure_<ID>.{pdf,png,svg}` 存在；`figure_<ID>_spec.json.chart_type`；`run_log`；`figure_<ID>.error`（若有失败图则 `status.overall=partial`） |
| 结果正确性 | 15 | `figure_<ID>_analysis.json.stats`（正式统计量）；`figure_<ID>.tsv`（绘图数据=清洗后行）；`figure_checks.json`（**独立纯 Python 重算** mean/SD/SE/Pearson/OLS，与 analysis 比对，`all_pass=true`）；`result.json.evidence_map.qa.checks_failed=0` |
| 结果完整性 | 5 | `figure_<ID>_spec.json`（请求、venue、路由、拒绝理由、**panel**）；`figure_<ID>_analysis.json.caption.standalone_text`（轴标目=字典 label+unit、n、排除数、误差线口径、显著性方法）；`figures[].analysis.stats.colorbar_range`（热图 `[-1,1]`）；`figures[].files.*.dpi`（PNG 600 dpi）；`figures[].format_gaps`（请求格式的交付情况） |
| 结果可核验性 | 5 | `run_plan.json`（输入、快照 SHA-256、规则哈希、`reproduce_commands`、`schema_normalization_notes`）；`data_quality.json`（缺失/排除行含原行号、重复计数、列映射）；`figure_<ID>_lineage.json`（行级血缘）；`evidence_map.source.snapshot_sha256`；`reproducibility_compare.json`（二次全链运行逐文件 SHA-256 对照） |

## 使用增益（25）

| 评分点 | 分值 | 证据位置 |
|---|---|---|
| 质量增益 | 15 | `result.json.baseline_comparison.dimensions[]`（七维度：图表选择/坐标轴/编码/标注/导出/复现/异常，每条带 `this_skill` 与 `evidence`）；`docs/LOCAL_COMPARISON.md`（本地代理对照 12 项指标）；`figure_<ID>_spec.json.selection_rationale` + `rejected_alternatives` |
| 效率增益 | 5 | 一条命令 `pipeline.py run` 处理全部 figure_requests 并自动 QA；`run_plan.reproduce_commands`；`rules/*.json` 声明式规则免改代码；`scripts/suggest_workorder.py`（缺 figure_requests 时的确定性建议） |
| 增益可验证性 | 5 | `docs/LOCAL_COMPARISON.md` + `scripts/compare_with_naive.py` + `scripts/baseline_naive.py`（**本地**可复跑代理对照：同一输入、最简默认 matplotlib 写法 vs 本 Skill，12 项指标）；`examples/min_example/expected_output/`（示意输出）；**明确声明文字自述不替代平台白板** |

## 创新增益（15）

| 评分点 | 分值 | 证据位置 |
|---|---|---|
| 新增能力 | 5 | `rules/chart_routing.json`（purpose+数据形状→7 类可执行图型 + 拒绝理由）；`rules/encoding_rules.json`（基线/刻度/对数轴/类别不截断/点径密度）；`rules/venue_specs.json`（栏宽/字号/DPI/字体嵌入）；`rules/palettes.json`（Okabe-Ito + CIE L*/Machado CVD）；`scripts/verify_figures.py`（**不 import numpy** 的独立重算）；`scripts/audit_outputs.py`（PNG 边距 + 色板可辨性）；`pipeline.py rerun`（复现哈希链）；`panel` 渲染；显著性透传/实算二选一并注明 |
| 方法改进 | 5 | `SKILL.md` 硬规则 + `docs/SKILL_DETAILS.md` §流程（声明式清洗+行级血缘、统计口径、路由、编码、图注、三格式导出、四级 QA、result 契约回填）；`pipeline.py` 的 `normalize_case`（别名/类型宽容解析）与 `remap_request_columns`（列名空白/大小写对齐 + 字典键→列名别名）；`_shape_fallback_chart`（路由冲突按数据形状降级并入 `status.unmet`）；缺列软化（记 notes/unmet, 不硬 error）；致命异常兜底最小 `result.json`；`run_plan.schema_normalization_notes` |
| 创新证据 | 5 | `docs/LOCAL_COMPARISON.md`（12 项要素一一对比）+ `scripts/compare_with_naive.py` 可复跑；`result.json.baseline_comparison.dimensions[].evidence` 指向具体字段；`examples/min_example/` 最小示例+示意输出可现场验证 |

## 可靠体验（10）

| 评分点 | 分值 | 证据位置 |
|---|---|---|
| 调用与易用性 | 3 | `SKILL.md` 开头「快速路径 (Quick path)」：一条命令 + 两个收尾动作；`examples/min_example/`（输入、命令、期望输出）；`docs/OUTPUT_SCHEMA.md`（字段字典） |
| 运行稳定性 | 4 | 本地 3 个 UCI 案例（Concrete 1030/Iris 150/Wine 178，CSV+SQLite）、3 个合成案例（pressure/sig/min_example）与 3 个覆盖用例（`examples/coverage/`：trend / composition / 路由冲突降级）全链 `complete`、`verify_all_pass=true`、`audit_all_pass=true`；`scripts/test_pipeline.py` 回归（含 rerun 哈希一致 22/22、14/14、22/22、14/14）；`scripts/test_shape_matrix.py` 形状×purpose 矩阵 42 组合全 delivered（verify/audit PASS）+ 缺列(soft)/空请求/字典键别名断言；`scripts/test_schema_aliases.py` 别名归一单测；`run_plan.schema_normalization_notes` 记录每次归一 |
| 异常处理 | 3 | `docs/SKILL_DETAILS.md` 异常处理矩阵（20 行）；实现落点：`status.unmet`、`figures[].format_gaps`、`figures[].status=error` + `error`、`dependencies.gaps`、`route_ok=false` + `route_notes`（路由冲突按形状降级）、请求列不存在→`notes`+`status.unmet` 后照常降级渲染（不硬 error）、字典键→列名别名、空 `figure_requests`→unmet、致命异常最小 `result.json`（`error` + 契约键）；n=1 → `sd/se/ci95=null`；零方差 → `r=null`；缺列不伪造 |

## 生态贡献（10）

| 评分点 | 分值 | 证据位置 |
|---|---|---|
| 文档完整性 | 3 | `SKILL.md`（硬规则/快速路径/输入契约/交付物/自查）；`docs/SKILL_DETAILS.md`（行为契约详版 + 20 行异常矩阵）；`docs/VALUE_BOUNDARY.md`（价值边界）；`SUBMISSION.md`（好任务/好作品/好效果）；`docs/OUTPUT_SCHEMA.md`（输出字段字典）；`docs/MAINTENANCE.md`（版本/变更/依赖最低版本/字体清单/维护方式）；`CHANGELOG.md`；`docs/RUBRIC.md`（本文件）；`examples/min_example/` |
| 资源可复用性 | 4 | `scripts/`（9 个：4 条主线 + 3 测试 + 2 对照）；`rules/*.json`（4 个声明式规则，可单独复用）；`examples/min_example/`（含 `expected_output/` 示意）与 `examples/coverage/`（3 个覆盖用例）；`docs/`；脚本不依赖作者个人文件，路径由参数传入 |
| 分享推广价值 | 3 | GitHub 公开仓库 https://github.com/8731030lu/sci-figure-publisher （README、LICENSE、SUBMISSION.md、docs）；`docs/LOCAL_COMPARISON.md` 可直接复用的对照方法；规则表可作为其他绘图方案的选型依据 |

## GitHub 公开作品链接（+5）

| 项 | 证据 |
|---|---|
| 链接 | 提交包根目录 `GITHUB_URL.txt` 第一行：`https://github.com/8731030lu/sci-figure-publisher`（公开仓库，未登录可访问，仓库根即本作品：SKILL.md/SUBMISSION.md/scripts/rules/docs/examples） |
