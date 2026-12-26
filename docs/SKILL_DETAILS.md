# sci-figure-publisher — 行为契约详版 (SKILL_DETAILS)

> 本文件是 `SKILL.md` 的完整行为契约附录; `SKILL.md` 保留快速路径与硬规则, 细节全部在此。


目标不是"画出一张图",而是让图上每个视觉元素都能回到源数据,并让别人用随附快照和脚本重跑出同一交付件。本 Skill 是一条命令完成从原始数据到投稿图件 + 证据链的确定性流水线(纯 Python,matplotlib 渲染,不依赖 R)。

## 快速路径 (Quick path)

```bash
python3 -B /skills/weekly-skill/scripts/pipeline.py run \
  --input /input --task /input/task.md --work /app/work --out /app/output
```

**一条命令**即完成清洗/统计/路由/绘图/三格式导出,并自动执行数值复核与渲染审计(`figure_checks.json`、`audit.json`)与 `result.json` 回填。随后只需两件事:

1. 用图片工具查看每张 `/app/output/figure_N.png`,记录实际渲染问题(标签遮挡/乱码/科学语义),写入 notes;
2. 打开 `/app/output/result.json`,逐键核对 `case.output_contract` 每个键都在且有真实内容。

(可选,需额外时间)复现对照: `pipeline.py rerun --work /app/work2 --out1 /app/output --out2 /app/output_rerun`。
交付物: `result.json` + 每图 `figure_N.{pdf,png,svg,tsv,csv}` + `figure_N_{spec,analysis,lineage}.json` + `figure_checks.json` + `audit.json` + `run_plan.json` + `data_quality.json` + `dependencies.json`。
文档: `docs/OUTPUT_SCHEMA.md`(字段字典)、`docs/MAINTENANCE.md`(版本/依赖/字体)、`docs/RUBRIC.md`(评分项→证据位置)、`docs/LOCAL_COMPARISON.md`(本地代理对照)。

## 何时使用

- 输入是科研数据表(内联 rows / CSV / TSV / JSON / SQLite)与出图任务(`/input/case.json`),需要真实图件、统计口径、图注与复现证据;
- 任务属于:比较、相关、相关热图、趋势、分布、构成、分类计数;
- 需要期刊栏宽、DPI、三格式导出与字体嵌入;
- 需要识别缺失、非有限数、重复、小样本、常量相关与类别过多,而不是静默删数据。

不用于:实验设计、统计方法创新、图像后期美化、交互式仪表盘。显著性标记只渲染(a)任务提供的结果(透传并注明方法与校正口径)或(b)图请求显式 `significance=true` 时本流水线实际执行的检验;绝不凭空画星号。

## 输入契约(平台固定)

1. 读取实际 `/input/case.json` 与 `/input/task.md`,不根据数据集名称猜任务。`case.json` 结构:
   - `case_id`、`task_instruction`、`source{title,doi}`、`constraints`;
   - `output_contract`: 键为必交字段,值为该字段的说明;result.json 必须**逐键回填**;
   - `venue`: 名称/`width_mm`/`min_font_pt`/`dpi` 等版式约束;
   - `data_dictionary`: 每列 `label`(短名,优先作轴标签)/`type`(continuous|categorical|key|datetime)/`unit`/`allowed_values`/`missing_values`/`sentinels`;数值型哨兵(-999 等)必须显式声明,不全局猜测;
   - `figure_requests[]`: `figure_id`/`purpose`(comparison|correlation|correlation_heatmap|trend|distribution|composition|category_count)/`chart_hint`/`x`/`y`/`group`/`variables`/`x_label`/`y_label`/`x_unit`/`unit`/`title`/`panel`/`error_bar`(sd|se|ci95|none)/`fit_group`/`significance`(bool 或提供的结果)/`venue`/`width_mm`/`height_mm`/`dpi`/`format|formats`;
   - `dataset`: 内联 `rows`+`columns`,或 `path`/`file`/`source` 指向 CSV/TSV/JSON/SQLite(多表 SQLite 需 `table` 指明)。
2. 数据文件相对路径按 case 所在目录解析;失败时自动回退:case 目录、input/ 祖先目录、`/input`、`/app/work`、当前目录;全部失败时报出完整尝试路径,不猜测数据内容。
3. 环境声明 `environment/resources.yaml` 若存在,读取并并入 dependencies.json 与 evidence_map。
4. 字段形状容错(每次改写都记入 `run_plan.schema_normalization_notes`): purpose/error_bar/format/variables 的别名与大小写;`output_contract` 为 list、`venue` 为字符串、`data_dictionary` 为 list 或字符串值、`dataset`/`data_dictionary` 别名;请求列名与数据列仅空白/大小写差异时按真实列名重解析(`remap_request_columns`; 数据列名可合法带首尾空格, 不做 strip); 若 `data_dictionary` 的键与真实列名不同且条目声明 `column`/`col`/`name`/`field`/`source` 指向真实列, 按其做字典键→列名映射。缺列不硬 error: 记 `status.unmet` + `notes` 后按现有数据降级渲染。

## 执行(生产环境)

```bash
python3 -B /skills/weekly-skill/scripts/pipeline.py run \
  --input /input --task /input/task.md --work /app/work --out /app/output
```

- 若 case.json 缺 `figure_requests`,先运行建议器再复核微调:
  ```bash
  python3 -B /skills/weekly-skill/scripts/suggest_workorder.py --case /input/case.json --out /app/work/case.json
  ```
  建议器按任务文本关键词确定性路由,所有假设逐条写入 `workorder_assumptions`;Agent 必须复核这些假设(尤其 x/y 选列)后再跑 pipeline,不盲用。
- `run` 同一次调用自动完成独立数值复核与渲染/色板审计, 写出 `/app/output/figure_checks.json` 与 `/app/output/audit.json`, 汇总写入 `result.json.evidence_map.qa`; **无需再手动调用**。如需独立复跑(可选):
  ```bash
  python3 -B /skills/weekly-skill/scripts/verify_figures.py --result /app/output/result.json --out /app/output/figure_checks.json
  python3 -B /skills/weekly-skill/scripts/audit_outputs.py --result /app/output/result.json --out /app/output/audit.json
  ```
- 全链复现对照(可选, 第二次全链运行, 比对除 generated_at 外全部文件哈希):
  ```bash
  python3 -B /skills/weekly-skill/scripts/pipeline.py rerun --work /app/work2 --out1 /app/output --out2 /app/output_rerun
  ```
- **Agent 必须查看实际 PNG**(用可查看图片的工具读取 `/app/output/figure_N.png`),检查标签重叠、乱码、遮挡与科学语义;像素边距检查不等于视觉审查。发现问题(如标签重叠)时:修改 case 的 `height_mm` 或加 `panel`,重跑 pipeline。
- 最后逐键核对 `/app/output/result.json` 与 `case.output_contract`:每个契约键都必须存在且有真实内容;缺的键手工补内容并记入 `status.notes`。

依赖:numpy、matplotlib(必需);pandas、scipy(推荐)。缺 pandas 时以内置 csv/sqlite3 装载;缺 scipy 时相关 p 值/事后检验记为 `dependency_gaps`,统计量仍由 numpy 计算。缺依赖且有网络可:
```bash
python3 -m pip install --user pandas scipy
```
安装失败不阻塞:依赖探测结果写入 dependencies.json,交付按部分完成口径如实降级。

## 流程(脚本内确定性执行,以下为行为契约)

### 1. 冻结输入与清洗
- 原始快照 `source_data.tsv` + SHA-256;`run_plan.json`(规则文件哈希、复现命令);`data_quality.json`(缺失计数/排除行/重复行/列映射)。
- 缺失标记:空值/NA/N/A/NaN/null/None/./-;字典声明的哨兵才当缺失;不可解析数值整行排除并记录原行号与原因;完全重复行默认保留并报告,仅 `constraints.drop_duplicates=true` 才删除;不插补、不删异常值(只报告)。

### 2. 统计口径(正式计算)
- 组摘要:mean/median/SD/SE/CI95;n=1 时 SD/SE/CI95 为 null 不写 0。
- 比较检验(仅渲染显著性时执行):Levene → one-way ANOVA+Tukey HSD 或 Kruskal-Wallis+Dunn(Bonferroni)。
- 相关:Pearson r + p(有效对)、Spearman rho;OLS slope/intercept/SE/置信带(总体或 `fit_group` 分组);常量列/有效对不足 → null 并注明。
- 热图:pairwise-complete Pearson,发散色阶固定 [-1,1],p≥0.05 的格只标数字不着色(记录)。

### 3. 图型路由(规则文件 `rules/chart_routing.json`)
- comparison:每组 n<3 只画点;3≤n<10 点+均值标记;n≥10 小提琴+内嵌箱线+抖动点;显式 error_bar 才画均值柱+误差线+原始点(柱从 0 起)。拒绝饼图/裸均值柱/无序连线/3D。
- correlation:散点+总体 OLS+95% 置信带;`fit_group` 分组拟合;颜色+形状双编码;拒绝连线。
- trend:按真实次序连线;重复 x 画均值±SD;时间刻度抽稀两行标签。
- distribution:Sturges 直方图+KDE(Silverman);group 叠加。
- composition/category_count:堆叠柱(柱顶标累计总量)/排序横条;饼图仅在明确要求且 ≤3 组分时允许并记录角度编码局限。
- correlation_heatmap:发散色阶+colorbar 范围标注;格内数字为冗余通道。

### 4. 编码与可读性防御(规则文件 `rules/encoding_rules.json`)
- 基础字号 = clamp(min_font_pt, 0.09×min(宽, 1.55×高), 10);散点点径按"绘图面积/点数"收缩(下限 0.9pt),大 n 透明 0.6;≥8 类标签旋转 45/90°并增高画布(封顶 max_height_mm),绝不截断为 Top-N;热图格内字号按格宽定径(上限 9pt),格 <5.5mm 或变量 >12 时省略格内数字;对数轴仅当全正且跨 ≥2 个数量级(等比值语义写入图注);双轴默认拒绝。

### 5. 标注与图注
- 轴标签 = 字典 `label` + 括号 `unit`(无字典用原始列名);误差线口径逐图声明(SD/SE/CI95 含义);图注独立可读:标题、统计量、n、排除条数、检验方法与校正口径、生成工具与复核方式。
- 请求带 `panel`(A/B/C…)时, 在画布左上角渲染加粗面板编号, 并写入 `figure_N_spec.json` 与 `result.json.figures[].panel`; 无 `panel` 不画。

### 6. 三格式导出(规则文件 `rules/venue_specs.json`)
- 每图:`figure_N.pdf`(Type42 子集嵌入,导出后检查 FontFile2/3 证据)+`figure_N.png`(600dpi 默认,最低 300)+`figure_N.svg`(可编辑文本)+`figure_N.tsv/csv`(绘图数据)+`figure_N_spec.json`(请求/路由/拒绝理由)+`figure_N_analysis.json`(统计)+`figure_N_lineage.json`(行级血缘)。
- 页面尺寸 = venue 栏宽/高(±0.2mm);请求不支持的格式(如 emf)→ 记 `format_gaps` 并交付默认三格式,不静默忽略也不伪造。

### 7. 四级 QA
1. **科学表达**:路由与拒绝理由、误差线口径、显著性方法与图注一致(写入 spec)。
2. **数值复核**(verify_figures.py,独立纯 Python 实现,不 import numpy/scipy):从 figure_N.tsv 重算 mean/SD/SE、Pearson、OLS,与 analysis 比对(容差 1e-9);核对 n、n=1 空值、热图对称与对角线。
3. **文件与视觉**(audit_outputs.py):PNG 非空白+边距(距画布 <0.02in 判失败,<0.1in 记 tight)、pHYs DPI≥300、PDF 页面尺寸与字体嵌入、SVG 轴标签文本、Okabe-Ito 色板 CIE L* 灰度差与 Machado 三种色觉模拟 ΔE 审计。
4. **端到端复现**:`rerun` 第二次全链运行,除 result.json 的 generated_at 外逐文件 SHA-256 一致(`reproducibility_compare.json`)。

### 8. result.json(输出契约)
- 顶层 = `case_id` + **每个** `output_contract` 键(逐键回填:figures/data_to_visual_map/evidence_map/状态说明 等预置;未知键给通用证据并记 status.unmet)+ `skill{name,version}` + `status{overall,completed,unmet}` + `uncertainty` + `baseline_comparison`(七维度防御对照,只描述本 Skill 行为与证据位置,**不虚构基线分数**)+ `run_log`。
- 所有交付文件位于 `/app/output`;可独立重跑:
  ```bash
  cd /app/output
  python3 -B /skills/weekly-skill/scripts/pipeline.py run --input /input --task /input/task.md --work /tmp/work-repro --out .
  ```

## 异常处理矩阵

| 情况 | 行为 |
|------|------|
| case.json 不可解析/缺字段/重复列名 | 写诚实的 error/partial 与缺口,不伪造图件 |
| 缺失/NaN/Inf/声明哨兵 | 该图不可用观测被排除,保留源行号与原因;不插补 |
| 完全重复行 | 默认保留并报告;仅 `drop_duplicates=true` 删除 |
| 某组 n=1 | 画原始点;SD/SE/CI95=null |
| 常量列相关/零 x 方差拟合 | 只画可用点;r/拟合=null,不写 0 |
| 类别或系列过多 | 不截断;旋转标签/增高画布/收缩字号(下限 6pt)并记 layout_adjustment |
| 热图变量多/标签长 | 字典短名;角度 45/90 自适应;格内数字按格宽省略 |
| 日期/时间刻度密集 | 按画布宽度抽稀,MM-DD / YYYY 两行标签 |
| 请求不支持的导出格式 | 记 format_gaps 范围外缺口,交付默认三格式,不判 partial、不静默 |
| 任务提供显著性结果 | 透传渲染(配对括线),图注注明方法与"未计算任何检验"声明;绝不自己造星号 |
| 对数轴请求 | 仅全正且跨 ≥2 个数量级启用;10^pretty 刻度+图注等比值语义;误差线下限为负时裁剪到轴下限并留痕;不适配则保持线性并写明原因 |
| CJK 标签无可用字体 | 按候选表查找真实 CJK 字体并记录实际字体;无则保留文本并记 font_gap(缺字形如实记录),绝不静默替换文字 |
| pandas/scipy 缺失 | 内置装载器/统计降级;写 dependencies.gaps;有网络时 pip 安装后复跑 |
| 数据文件路径失效 | 多基目录回退;仍失败报告全部尝试路径 |
| purpose 与数据形状矛盾(路由冲突) | `route_ok=false`;按实际形状降级到可执行图型(如 trend×分类 x → comparison_auto、comparison×连续 x → scatter_with_fit),冲突写入 `route_notes` 与 `status.unmet`;不报「无渲染器」 |
| run 起始/中段致命异常 | 仍写最小 `result.json`(case_id + 契约键 + `error` + `status.unmet`),不伪造图件/统计 |
| 图请求引用不存在的列 | 记录到 `status.unmet` 与图 `notes`(列出缺哪些列、可用列),仍按现有数据降级渲染(不硬 error);可先经字典键/列名别名解析 |
| `figure_requests` 为空 | 不出图;`status.unmet` 记「figure_requests 为空」并提示可运行 `suggest_workorder.py` |
| 单图渲染失败 | 其他图继续;该图 status=error + 真实原因 |
| 任一出图或 QA 失败 | 整体状态 partial,不写 complete |

## 交付前自查

1. `result.json` 的每个 `output_contract` 键都有真实内容;`case_id` 与原契约字段名一致。
2. 每张已交付图:三格式存在、`result.json.evidence_map.qa.verify_all_pass=true`、`audit_all_pass=true`、误差线口径与显著性方法与图注一致。
3. (若运行了 `rerun`)哈希对照:除 generated_at 外全部一致。
4. Agent 已实际查看每张 PNG 的渲染效果并记录所见问题(记入 result.json 的 `status.notes` 或图 entry 的 `notes`)。
5. 未完成项、缺口、不确定性全部写清,不静默掩盖。

## 最小调用示例

见 `examples/min_example/`(合成数据,24 行,含一个组间比较图与一个相关图;仅用于回归测试,不是正式案例结果),示意输出见 `examples/min_example/expected_output/`(示例,路径已令牌化):

```bash
python3 -B /skills/weekly-skill/scripts/pipeline.py run \
  --input examples/min_example/input --task examples/min_example/input/task.md \
  --work /tmp/sciviz-demo-work --out /tmp/sciviz-demo-out
```

覆盖用例(合成, 非正式): `examples/coverage/` —— `case_trend`(datetime 趋势)、`case_composition`(堆叠构成)、`case_route_conflict`(路由冲突按实际形状降级); `scripts/test_pipeline.py` 默认一并回归。
形状矩阵回归: `scripts/test_shape_matrix.py`(7 purpose × 6 shape = 42 组合 + 缺列(soft) + 字典键别名 + 空请求; `test_pipeline.py` 末尾自动运行)。

## 文档

| 文件 | 内容 |
|---|---|
| `SKILL.md` | 快速路径 + 硬规则 + 输入契约摘要 + 交付物 + 自查（约 80 行） |
| `docs/OUTPUT_SCHEMA.md` | 输出文件与字段字典(`result.json`/spec/analysis/lineage/QA) |
| `docs/MAINTENANCE.md` | 版本与变更、依赖最低版本、字体清单、维护方式 |
| `docs/RUBRIC.md` | 16 项评分表 → 证据位置索引 |
| `docs/LOCAL_COMPARISON.md` | 本地代理对照(baseline_naive vs 本 Skill，12 项指标) |
| `docs/VALUE_BOUNDARY.md` | 与 matplotlib/seaborn/ggplot2 的价值边界 |
| `CHANGELOG.md` | 版本变更记录（v1 → v5） |
