# SUBMISSION: sci-figure-publisher — 科研数据可视化发表级流水线 Skill（v5.0.0）

## 好任务

科研数据可视化不是"画张图", 而是一条从原始数据表到可投稿图件的链条: 确认数据口径(缺失/异常/重复)、判断统计假设、按数据结构与分析目的选图、决定视觉编码、补标注与图注、按期刊规格导出。任何一环出错, 图看起来仍然"漂亮", 但结论可能被改变。真实痛点(本题目列举且基础 Agent 高频失败):

- 图表类型与数据结构不匹配(无序分类画饼图、时序画并列柱、只给文字建议不出图);
- 坐标轴处理不当(截断基线、刻度不覆盖误差线);
- 编码不可读(灰度/色觉障碍下无法区分、类别过多硬塞一张图);
- 标注缺失(误差线不写 SD/SE/CI95 口径、显著性凭空画星号);
- 导出不可用(低分辨率、字体未嵌入、尺寸不符栏宽、中文乱码);
- 过程不可复核(清洗与统计口径无记录, 换机器重跑得到另一张图)。

该任务高频、真实、可检查, 做成可复跑 Benchmark/Skill 有明确价值。

## 好作品

`sci-figure-publisher` 是一个可被 Agent 直接调用的 Skill(纯 Python + matplotlib, 不依赖 R): **一条命令**完成"冻结输入 → 数据字典适配与声明式清洗(行级血缘) → 统计 → 图型路由 → 绘图(含面板编号 panel) → PDF/PNG/SVG 三格式导出 → 自动独立数值复核(figure_checks.json) → 自动渲染/色板审计(audit.json) → result.json 动态回填 output_contract → 复现证据"。

- **调用方式**: 读 `/input/case.json` 与 `/input/task.md` 后执行
  `python3 -B /skills/weekly-skill/scripts/pipeline.py run --input /input --task /input/task.md --work /app/work --out /app/output`;
  缺 `figure_requests` 时先跑 `suggest_workorder.py`(确定性建议器, 假设逐条记录供复核)。
- **输入**: case.json 的 figure_requests(x/y/group/variables/purpose/chart_hint/error_bar/fit_group/significance/panel/venue/formats)、data_dictionary(label/type/unit/sentinels)、dataset(内联 rows 或 CSV/TSV/JSON/SQLite 路径); 字段别名/大小写/类型形态会被容错归一, 每次改写记入 `run_plan.schema_normalization_notes`; 字典键与真实列名不同时(条目声明 column/col/name/field/source)也有字典键→列名别名映射。
- **输出**: 每图 PDF(字体嵌入)+600dpi PNG+可编辑 SVG+绘图 TSV/CSV+spec/analysis/lineage; `result.json` 保留 case_id 并逐键回填 output_contract; 同一次 `run` 自动产出 `figure_checks.json`/`audit.json` 并把 `qa` 汇总写入 `result.json.evidence_map.qa`。
- **适用条件**: 科研数据的比较/相关/相关热图/趋势/分布/构成/计数任务; 期刊单栏(89mm)/双栏(183mm)导出。不用于实验设计、统计方法创新、图像后期美化。
- **关键方法**: 图型路由规则表(chart_routing.json, 含拒绝理由)、编码与可读性防御(encoding_rules.json: 基线从 0、刻度覆盖、对数轴条件、类别不截断、密度自适应点径)、发表规格(venue_specs.json)、Okabe-Ito 色板 + CIE L*/Machado 色觉模拟审计; 统计检验(Levene→ANOVA+Tukey / Kruskal+Dunn-Bonferroni, 仅渲染请求的显著性)。
- **异常处理**: 缺失/哨兵逐行记录排除、重复默认保留报告、n=1 组 SD/SE/CI=null、零方差/常量相关拟合=null、类别过多不截断、未知导出格式记 format_gaps、CJK 无字体记 font_gap、单图失败不影响其余图、路由冲突(purpose 与数据形状矛盾)按实际形状降级并记 status.unmet、请求列不存在→notes + status.unmet 后照常降级渲染(不硬 error; 可先经字典键/列名别名解析)、figure_requests 为空→status.unmet、run 致命异常也写最小 result.json(case_id + 契约键 + error)——任何缺口都写进 status.unmet, 不静默、不伪造。
- **文档**: `SKILL.md`(快速路径+硬规则+输入契约+交付物+自查, 约 80 行)、`docs/SKILL_DETAILS.md`(完整行为契约 + 20 行异常矩阵)、`docs/OUTPUT_SCHEMA.md`(输出字段字典)、`docs/MAINTENANCE.md`(版本/依赖/字体/维护)、`docs/RUBRIC.md`(16 项评分表→证据位置)、`docs/LOCAL_COMPARISON.md`(本地代理对照)、`docs/VALUE_BOUNDARY.md`(价值边界)、`CHANGELOG.md`。

## 好效果

本 Skill 在本地用 3 个 UCI 数据集(Concrete 1030 行、Iris 150 行、Wine 178 行, CSV 与 SQLite 两种装载)+ 3 个合成压力案例(中文列名、缺失、重复行、n=1 组、零方差列、10 类别、显著性透传、最小示例)完成了端到端自测(自测案例与正式案例无关, 平台侧对照由组织方运行):

- 全部案例 `complete`, 图件全量交付; `verify_figures.py`(纯 Python 独立重算 mean/SD/SE/Pearson/OLS, 不 import numpy)全 PASS; `audit_outputs.py` 渲染审计全 PASS(PNG 600dpi/边距、色板灰度与色觉模拟);
- 第二次全链运行 38/38(iris)、22/22(最小示例)文件哈希一致(仅规范化 generated_at/时间戳/随机元素 ID/绝对路径);
- **本地代理对照**(`scripts/compare_with_naive.py` 在 `examples/min_example` 上自动生成, 见 `docs/LOCAL_COMPARISON.md`; 是本地可复跑代理, **不是平台白板**): 同一输入下, 最简默认 matplotlib 写法(每请求 1 张 100dpi PNG、原始列名、无图注/无统计/无 QA) vs 本 Skill: 文件数 2 vs 22; PNG ≥300dpi ✘ vs ✔; 矢量导出 0 vs 4; 绘图数据表 0 vs 4; spec/analysis/lineage JSON 0 vs 6; 独立图注 0 vs 2; 统计量记录 0 vs 2; 行级血缘 0 vs 2; 面板编号 0 vs 2; 独立数值复核 0 vs ✔(28 项检查 0 失败); 渲染/色板审计 0 vs ✔; 复现哈希对照 0 vs 22/22。
- **渲染器/异常覆盖用例**(`examples/coverage/`, 合成): `case_trend`(datetime x → line_with_points, 1/1)、`case_composition`(stacked_bar, 1/1)、`case_route_conflict`(purpose 与形状矛盾两图 → 按实际形状降级为 comparison_auto / scatter_with_fit 并交付, route_ok=false 且冲突入 status.unmet, 2/2), 全部 verify/audit PASS, 复现哈希 14/14、14/14、22/22; 另验证致命异常兜底(数据文件缺失 / 空输入目录 → 仍写出含 case_id + 契约键 + error 的最小 result.json)。
- **形状×purpose 矩阵**(`scripts/test_shape_matrix.py`, 合成): 7 个 purpose × 6 种数据形状 = **42 组合全部 delivered**、无 error、overall complete、verify/audit 全 PASS(含此前失败的 cat×cat 与 distribution 误路由); 缺列请求→不再硬 error: 记 notes + status.unmet「请求列不存在」后照常降级渲染(delivered); 字典键→列名别名(条目声明 column)可解析并记入 schema_normalization_notes; figure_requests 为空→status.unmet 记录「figure_requests 为空」。
- 相对基础 Agent 的七维度防御对照(图表选择/坐标轴/编码可读性/标注图注/导出规格/复现证据/异常降级)以确定性行为与证据位置写入 result.json 的 baseline_comparison, 不虚构基线数字。

自测覆盖: 3 个 UCI 数据集(Concrete 1030 / Iris 150 / Wine 178, CSV 与 SQLite 装载)、3 个合成案例、3 个覆盖用例(trend/composition/路由冲突)与 42 组形状×purpose 矩阵; 自测案例为本地验证材料, 与平台正式案例无关, 不随 Skill 提交。
