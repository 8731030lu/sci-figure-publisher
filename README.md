# sci-figure-publisher

科研数据可视化发表级流水线 Skill —— 把科研数据表做成可投稿图件, 并让图上每个视觉元素都能回到源数据、让他人可重跑。

本仓库是 Agentic Science Playground 题目 **「科研数据可视化」(challenge-9562cc8d)** 的参赛作品（v5.0.0）。
入口: [SKILL.md](SKILL.md); 作品说明: [SUBMISSION.md](SUBMISSION.md); 变更记录: [CHANGELOG.md](CHANGELOG.md); 文档: [docs/](docs/)。

## 一条命令完成全链

```bash
python3 -B scripts/pipeline.py run \
  --input /input --task /input/task.md --work /app/work --out /app/output
```

冻结输入 → 数据字典适配与声明式清洗(行级血缘) → 统计 → 图型路由(带拒绝理由)
→ matplotlib 绘图(含面板编号 panel) → PDF(字体嵌入)/600dpi PNG/可编辑 SVG 三格式导出
→ **自动**独立纯 Python 数值复核(figure_checks.json) → **自动**渲染与色板审计(audit.json)
→ result.json 动态回填 output_contract → 复现证据。

## v5.0.0 变更要点

- 缺列检测软化：请求列不存在不再判 `error`，改为写入图 `notes` + `status.unmet` 后按现有数据降级渲染（不误杀）
- 新增字典键→列名别名映射（`data_dictionary` 条目声明 `column`/`col`/`name`/`field`/`source_column`/`source` 指向真实列时）
- `SKILL.md` 压缩为快速路径 + 硬规则（约 80 行），完整行为契约移入 `docs/SKILL_DETAILS.md`（含 20 行异常矩阵）
- 新增 `docs/VALUE_BOUNDARY.md`、`CHANGELOG.md`、`docs/demo/`（示例图）
- `test_shape_matrix.py` 缺列断言改软化语义 + 新增 dict-alias 用例；`expected_output/` 重新生成为 v5.0.0

## v4.0.0 变更要点

- 形状×purpose 矩阵补齐：`_shape_fallback_chart` 对分类×分类等错位形状统一降级 `sorted_horizontal_bar`（`render_count` 在 x 连续、y 非连续时改对 y 计数）
- `distribution.when` 改为 `x 连续 or (x 缺失 and y 连续)`，修 x 分类/日期 + y 连续时 `float()` 报错
- 请求列不存在 → 该图 `status=error` + `status.unmet`；`figure_requests` 为空 → `status.unmet`
- 新增 `scripts/test_shape_matrix.py`（7 purpose × 6 shape = 42 组合 + 缺列 + 空请求），`test_pipeline.py` 末尾自动运行
- `expected_output/` 重新生成为 v4.0.0

## v3.0.0 变更要点

- 修复路由冲突时 `fallback_*` 无渲染器：purpose 与数据形状矛盾时按实际形状降级（trend×分类 x → `comparison_auto`、comparison×连续 x → `scatter_with_fit` 等），`route_ok=false` 且冲突写入 `route_notes` 与 `status.unmet`
- 致命异常兜底：`main()` 捕获异常并写最小 `result.json`（case_id + 契约键 + `error` + status.unmet），不伪造图件/统计
- 新增 `examples/coverage/`（case_trend / case_composition / case_route_conflict），`test_pipeline.py` 默认并入并断言降级行为
- 数据装载失败信息可读化（不再 `TypeError`）；`expected_output/` 重新生成为 v3.0.0

## v2.0.0 变更要点

- `run` 同一次调用自动执行 `verify_figures.py` 与 `audit_outputs.py`，并写 `result.json.evidence_map.qa`
- 渲染 `panel` 面板编号（写入 `figure_N_spec.json` 与 `result.json.figures[].panel`）
- `normalize_case` / `remap_request_columns`: 字段别名/大小写/类型形态容错；列名空白/大小写对齐（不改写带尾随空格的合法列名），改写记入 `run_plan.schema_normalization_notes`
- 新增 `docs/`（OUTPUT_SCHEMA / MAINTENANCE / RUBRIC / LOCAL_COMPARISON）
- 新增 `scripts/baseline_naive.py` + `scripts/compare_with_naive.py`（本地代理对照）与 `examples/min_example/expected_output/`
- 新增 `scripts/test_schema_aliases.py`；`scripts/test_pipeline.py` 增加自动 QA 与 panel 断言
- SKILL.md 开头加「快速路径 (Quick path)」

## 目录结构

```
SKILL.md                     # Skill 执行手册(快速路径/硬规则/输入契约/交付物/自查, 约 80 行)
SUBMISSION.md                # 好任务 / 好作品 / 好效果
CHANGELOG.md                 # 版本变更记录(v1 → v5)
docs/
  SKILL_DETAILS.md           # 完整行为契约(流程/统计/路由/编码/导出/四级 QA/20 行异常矩阵)
  OUTPUT_SCHEMA.md           # 输出文件与字段字典
  MAINTENANCE.md             # 版本/依赖最低版本/字体清单/维护方式
  RUBRIC.md                  # 16 项评分表 → 证据位置索引
  LOCAL_COMPARISON.md        # 本地代理对照(baseline_naive vs 本 Skill, 12 项指标)
  VALUE_BOUNDARY.md          # 与 matplotlib/seaborn/ggplot2 的价值边界
  demo/                      # 示例图(min_example_F1.png / min_example_F2.png)
scripts/
  pipeline.py                # 主流水线(确定性, 纯 Python + matplotlib, 不依赖 R)
  verify_figures.py          # 独立复核: 纯 Python 重算统计量与渲染值比对(不 import numpy)
  audit_outputs.py           # PNG 边距/空白、色板 CIE L*/Machado CVD 审计
  suggest_workorder.py       # 缺 figure_requests 时的确定性建议器(假设逐条记录)
  baseline_naive.py          # 本地对照用「最简默认写法」出图(100dpi PNG, 无图注/统计/QA)
  compare_with_naive.py      # 本地代理对照: 跑两套并清点 12 项要素指标
  test_pipeline.py           # 端到端回归(含两次全链运行哈希对照)
  test_schema_aliases.py     # schema 别名/类型归一单测
  test_shape_matrix.py       # 形状×purpose 矩阵(42 组合)+缺列(soft)+dict-alias+空请求回归
rules/
  chart_routing.json         # 图型路由与拒绝理由
  encoding_rules.json        # 视觉编码、基线、对数轴、可读性防御
  venue_specs.json           # 期刊栏宽/字号/DPI/字体嵌入规格
  palettes.json              # Okabe-Ito 色板与灰度/色觉审计参数
examples/min_example/        # 合成最小示例(明确标注非正式案例)
  input/                     #   case.json + task.md (24 行合成数据)
  expected_output/           #   示意输出(示例, 路径已令牌化)
examples/coverage/           # 合成覆盖用例(case_trend / case_composition / case_route_conflict)
```

## 图型覆盖

组间比较(小提琴/箱线/均值柱+误差线+原始点, 按样本量自适应)、散点+OLS+置信带(总体/分组拟合)、
成对 Pearson 相关热图(发散色阶固定 [-1,1])、趋势线、分布(直方图+KDE)、构成(堆叠柱)、分类计数(排序横条)。
显著性标记只透传任务结果或渲染实际执行的检验(Levene→ANOVA+Tukey HSD / Kruskal-Wallis+Dunn-Bonferroni)并注明方法, 绝不凭空画星号。

## 示例图

`examples/min_example/`（合成 24 行数据）运行产物（本地生成，**非正式案例**）：

![min_example F1](docs/demo/min_example_F1.png)
![min_example F2](docs/demo/min_example_F2.png)

## 自测证据(与平台正式案例无关)

3 个 UCI 数据集(Concrete 1030 / Iris 150 / Wine 178, CSV 与 SQLite 装载)、3 个合成压力案例
(中文列名、缺失、重复行、n=1 组、零方差列、10 类别、显著性透传、最小示例)与 3 个覆盖用例
(`examples/coverage/`: trend / composition / 路由冲突降级)在本地全链运行:
全部 `complete`，独立数值复核与渲染审计全 PASS，第二次全链运行文件哈希一致(iris 38/38、最小示例 22/22、coverage 14/14、14/14、22/22)。
致命异常兜底实测: 数据文件缺失 / 空输入目录仍写出最小 `result.json`(case_id + 契约键 + error)。
形状矩阵(`scripts/test_shape_matrix.py`, 合成): 7 purpose × 6 shape = 42 组合全部 delivered(verify/audit PASS); 扩展 20 个形状组合亦 20/20 delivered; 缺列(soft)→notes+unmet 后降级 delivered; 字典键→列名别名 PASS; 空请求→unmet。
本地代理对照(`docs/LOCAL_COMPARISON.md`): 同一输入下 baseline_naive 2 文件 / 100dpi PNG / 0 图注,
本 Skill 22 文件 / 600dpi / 2 图注 / 2 panel / 数值复核 ✔ / 审计 ✔ / 复现 22/22。

## 版本历史

| 版本 | commit | 说明 |
|---|---|---|
| [v5.0.0](https://github.com/8731030lu/sci-figure-publisher/tree/v5.0.0) | `06346cc` | 缺列软化、字典键→列名别名、SKILL.md 压缩、VALUE_BOUNDARY / CHANGELOG / demo |
| [v4.0.0](https://github.com/8731030lu/sci-figure-publisher/tree/v4.0.0) | `8470ca6` | 形状×purpose 矩阵补齐、distribution 路由修正、test_shape_matrix |
| [v3.0.0](https://github.com/8731030lu/sci-figure-publisher/tree/v3.0.0) | `0c680d0` | 路由冲突按形状降级、致命异常兜底、coverage 用例 |
| [v2.0.0](https://github.com/8731030lu/sci-figure-publisher/tree/v2.0.0) | `bd3203c` | 自动 QA、panel、schema 容错、docs、本地对照 |
| [v1.0.0](https://github.com/8731030lu/sci-figure-publisher/tree/v1.0.0) | `8b1b047` | 首个版本 |

各版变更详情见 [CHANGELOG.md](CHANGELOG.md)。

## 依赖与适用边界

依赖: Python ≥3.8, numpy ≥1.22, matplotlib ≥3.5 (必需); pandas ≥1.4, scipy ≥1.8 (推荐, 缺失时如实降级并记录)。
适用: 科研数据的比较/相关/趋势/分布/构成/计数与相关热图任务, 期刊单栏/双栏规格导出。
不适用: 实验设计、统计方法创新、图像后期美化、交互式仪表盘。

## 许可

MIT，见 [LICENSE](LICENSE)。
