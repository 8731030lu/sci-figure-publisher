# 维护信息 (MAINTENANCE)

## 版本

| 版本 | 变更 |
|---|---|
| **5.0.0** | ① 缺列检测软化：请求列不存在不再判 `error`，改为写入图 `notes` + `status.unmet` 后按现有数据降级渲染；② 新增字典键→列名别名映射（`data_dictionary` 条目声明 `column`/`col`/`name`/`field`/`source_column`/`source` 指向真实列时）；③ `SKILL.md` 压缩（约 80 行），完整行为契约移入 `docs/SKILL_DETAILS.md`；④ 新增 `docs/VALUE_BOUNDARY.md` 与 `CHANGELOG.md`；⑤ `test_shape_matrix.py` 缺列断言改软化语义 + 新增 dict-alias 用例 |
| **4.0.0** | ① 形状×purpose 矩阵补齐：`_shape_fallback_chart` 对分类×分类等错位形状统一降级 `sorted_horizontal_bar`（`render_count` 在 x 连续、y 非连续时改对 y 计数）；② `distribution.when` 改为 `x 连续` 或 `x 缺失且 y 连续`（修 x 分类/日期 + y 连续时 float() 报错）；③ 请求列不存在（x/y/group/variables）→ 该图 `status=error` + `status.unmet`；④ `figure_requests` 为空 → `status.unmet` 记「无图请求」；⑤ 新增 `scripts/test_shape_matrix.py`（42 组合+缺列+空请求），`test_pipeline.py` 末尾自动运行 |
| **3.0.0** | ① 修复路由冲突时 `fallback_*` 无渲染器：purpose 与数据形状矛盾时按实际形状降级（如 trend×分类 x → `comparison_auto`、comparison×连续 x → `scatter_with_fit`），`route_ok=false` 保留、冲突写入 `route_notes` 与 `status.unmet`；② 致命异常兜底：`main()` 捕获异常并写最小 `result.json`（case_id + 契约键 + `error` + status.unmet），退出码 0；③ 数据装载失败信息可读化（不再 `TypeError`）；④ 新增 `examples/coverage/`（`case_trend` / `case_composition` / `case_route_conflict`），并入 `test_pipeline.py` 默认回归并断言降级行为 |
| **2.0.0** | ① `run` 一次调用自动执行数值复核 + 渲染/色板审计，产出 `figure_checks.json`/`audit.json` 并把 `qa` 汇总写入 `result.json`；② 渲染请求中的面板编号 `panel` 并记入 `figure_N_spec.json` / `result.json`；③ 新增长容错 `normalize_case`（purpose/error_bar/format/variables 别名与大小写、output_contract list→dict、venue 字符串、data_dictionary list→dict）与列名重解析 `remap_request_columns`（空白/大小写差异对齐真实列名，不改写带尾随空格的合法列名），改写记入 `run_plan.schema_normalization_notes`；④ 新增 `docs/`（OUTPUT_SCHEMA / MAINTENANCE / RUBRIC / LOCAL_COMPARISON）；⑤ 新增 `scripts/baseline_naive.py` + `scripts/compare_with_naive.py` 本地代理对照；⑥ 新增 `examples/min_example/expected_output/` 示意输出；⑦ 新增 `scripts/test_schema_aliases.py`；⑧ SKILL.md 增「快速路径」 |
| 1.0.0 | 首个版本：流水线（清洗/统计/路由/绘图/三格式导出/独立复核/审计/复现哈希）+ 4 规则表 + 合成最小示例 |

## 运行环境与依赖

| 组件 | 最低版本 | 说明 |
|---|---|---|
| Python | 3.8 | 标准库 `csv/sqlite3/json/struct/zlib` 用于装载与复核 |
| numpy | 1.22 | 必需（统计与绘图） |
| matplotlib | 3.5 | 必需（Agg 后端；`pdf.fonttype=42`、`svg.fonttype=none`） |
| pandas | 1.4 | 可选（表格装载；缺失时内置 csv/sqlite3 装载） |
| scipy | 1.8 | 可选（p 值与 Tukey/Dunn 事后检验；缺失时记 `dependency_gaps`，统计量仍由 numpy 计算） |

探测命令：`python3 -B /skills/weekly-skill/scripts/pipeline.py selfcheck`（打印 numpy/matplotlib/pandas/scipy 可用性）。
依赖缺失时的降级路径见 docs/SKILL_DETAILS.md「异常处理矩阵」。离线时不要调用 pip；有网络可 `python3 -m pip install --user pandas scipy`。

## 字体

- 默认：`DejaVu Sans`（matplotlib 自带）。
- 需要 CJK 时按候选序查找真实字体并记录实际字体名：
  `Noto Sans CJK SC` → `Noto Sans CJK JP` → `Noto Sans SC` → `Source Han Sans SC` → `Source Han Sans CN` → `PingFang SC` → `Microsoft YaHei` → `SimHei` → `WenQuanYi Micro Hei` → `WenQuanYi Zen Hei` → `AR PL UMing CN` → `Arial Unicode MS`。
- 找不到任何 CJK 字体：保留文本、记 `dependency_gaps`（font_gap），不静默替换文字。
- PDF 用 Type42 子集嵌入（导出后由 `verify_figures.py` 检查 `FontFile2/FontFile3` 证据）。

## 文件地图

| 路径 | 作用 |
|---|---|
| `SKILL.md` | Agent 执行手册（快速路径/硬规则/输入契约/交付物/自查，约 80 行） |
| `docs/SKILL_DETAILS.md` | 完整行为契约（流程/统计/路由/编码/导出/四级 QA/异常矩阵 20 行/示例） |
| `SUBMISSION.md` | 好任务 / 好作品 / 好效果 |
| `scripts/pipeline.py` | 主流水线（`run` / `rerun` / `selfcheck`） |
| `scripts/verify_figures.py` | 独立纯 Python 数值复核（不 import numpy） |
| `scripts/audit_outputs.py` | PNG 边距/空白 + 色板 CIE L*/Machado CVD 审计 |
| `scripts/suggest_workorder.py` | 缺 `figure_requests` 时的确定性建议器 |
| `scripts/baseline_naive.py` / `compare_with_naive.py` | 本地代理对照（最简默认写法 vs 本 Skill） |
| `scripts/test_pipeline.py` | 端到端回归（含两次全链运行哈希对照） |
| `scripts/test_schema_aliases.py` | schema 别名/类型归一单测 |
| `scripts/test_shape_matrix.py` | 形状×purpose 矩阵(42 组合) + 缺列(soft) + dict-alias + 空请求回归 |
| `rules/*.json` | 图型路由 / 编码规则 / 期刊规格 / 色板（声明式） |
| `docs/*.md` | 字段字典 / 维护信息 / 评分表映射 / 本地对照 / 行为契约详版 / 价值边界 |
| `CHANGELOG.md` | 版本变更记录（v1 → v5） |
| `examples/min_example/` | 合成最小示例（input + expected_output 示意） |
| `examples/coverage/` | 合成覆盖用例（case_trend / case_composition / case_route_conflict；`test_pipeline.py` 默认一并回归） |

## 自检与回归

```bash
python3 -B scripts/test_schema_aliases.py          # schema 归一单测
python3 -B scripts/test_shape_matrix.py            # 形状×purpose 矩阵(42) + 缺列(soft) + dict-alias + 空请求
python3 -B scripts/test_pipeline.py                # min_example + examples/coverage 全链回归 + 复现哈希 + 形状矩阵
python3 -B scripts/compare_with_naive.py --input examples/min_example/input \
   --work /tmp/cmp-work --out /tmp/cmp-out         # 本地代理对照(自动生成 comparison.md)
```

## 维护方式

- 仓库: https://github.com/8731030lu/sci-figure-publisher （MIT）
- 修改规则表 `rules/*.json` 后无需改代码；修改 `scripts/*.py` 后请重跑上面三条自检。
- 规则文件哈希会在每次 `run` 时写入 `run_plan.json.rules`，可用于回溯某次结果使用了哪版规则。
- `pipeline.py selfcheck` 只打印环境信息，不写文件。

## 已知边界

- 不用于实验设计、统计方法创新、图像后期美化、交互式仪表盘。
- `panel` 仅渲染编号（A/B/C…），不做多面板自动拼版。
- 显著性标记只透传任务提供的结果，或渲染 `significance=true` 时实际执行的检验；绝不凭空画星号。
- 数据加载失败/无法解析值 → 如实 `error`/`partial`; 请求列不存在 → 记 `notes` + `status.unmet` 后按现有数据降级渲染（不硬 error）; 不猜测数据内容。
