# Changelog — sci-figure-publisher

## v5.0.0 (2026-12-26)

- 缺列检测**软化**：请求列不存在时不再把该图判 `error`，改为写入图 `notes` 与 `status.unmet`（列出缺列与可用列）后，仍按现有数据降级渲染，避免误杀。
- 新增**字典键 → 列名**别名映射：`data_dictionary` 条目若声明 `column`/`col`/`name`/`field`/`source_column`/`source` 指向真实列，请求里写字典键也能解析到真实列（记入 `run_plan.schema_normalization_notes`）。
- `SKILL.md` 压缩为快速路径 + 硬规则 + 输入契约 + 交付物 + 自查（约 80 行）；完整行为契约（流程/统计/路由/编码/导出/四级 QA/异常矩阵 20 行）移入 `docs/SKILL_DETAILS.md`。
- 新增 `docs/VALUE_BOUNDARY.md` 与 `CHANGELOG.md`。
- `test_shape_matrix.py`：缺列断言改为软化语义（delivered + unmet + notes），新增 dict-alias 用例。
- `expected_output/` 重新生成为 v5.0.0。

## v4.0.0 (2026-12-25)

- 形状 × purpose 矩阵补齐：`_shape_fallback_chart` 对分类×分类等错位形状统一降级 `sorted_horizontal_bar`（`render_count` 在 x 连续、y 非连续时改对 y 计数）。
- `distribution.when` 改为 `x 连续 or (x 缺失 and y 连续)`，修 x 分类/日期 + y 连续时 `float()` 报错。
- 请求列不存在 → 该图 `error` + `status.unmet`；`figure_requests` 为空 → `status.unmet`。
- 新增 `scripts/test_shape_matrix.py`（42 组合 + 缺列 + 空请求），`test_pipeline.py` 末尾自动运行。

## v3.0.0 (2026-12-21)

- `fallback_*` 无渲染器修复：路由冲突时按实际数据形状降级，`figure_entry.route_ok=false`，冲突写入 `route_notes` 与 `status.unmet`；`RENDERERS` 补齐全部 fallback 键。
- 致命异常兜底：`main()` try/except → `write_fatal_result()`，仍写出最小 `result.json`（case_id + 契约键 + error + 缺口），退出码 0；数据装载错误信息可读化。
- 新增 `examples/coverage/`（case_trend / case_composition / case_route_conflict），并入 `test_pipeline.py`。

## v2.0.0 (2026-12-20)

- `pipeline.py run` 同一次调用自动执行 verify + audit，产出 `figure_checks.json` / `audit.json`，并把 `qa` 汇总写入 `result.json.evidence_map.qa`。
- 渲染 `panel` 面板编号（A/B/C…）并写入 `figure_N_spec.json` 与 `result.json.figures[].panel`。
- `normalize_case` / `remap_request_columns`：别名、大小写、类型形态容错；列名空白/大小写差异按真实列名重解析（合法尾随空格不被改写）；改写记 `run_plan.schema_normalization_notes`。
- 新增 `docs/`（OUTPUT_SCHEMA / MAINTENANCE / RUBRIC / LOCAL_COMPARISON）、`examples/min_example/expected_output/`、`baseline_naive.py` 与 `compare_with_naive.py`。

## v1.0.0 (2026-12-16)

- 首个可用版本：一条命令完成清洗、统计、图型路由、matplotlib 绘图、PDF/PNG/SVG 三格式导出与 `result.json` 回填；`rules/*.json` 声明式规则；`verify_figures.py`（独立纯 Python 重算）、`audit_outputs.py`（渲染/色板审计）、`test_pipeline.py`、`test_schema_aliases.py`、`suggest_workorder.py`。
