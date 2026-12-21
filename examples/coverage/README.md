# examples/coverage — 渲染器 / 路由覆盖回归用例

本目录是**合成覆盖用例**(非正式测试案例, 与平台正式案例无关), 供 `scripts/test_pipeline.py`
默认一并回归, 补齐提交测试此前未压到的渲染路径与异常路径:

| 用例 | 覆盖内容 | 断言 |
|---|---|---|
| `case_trend/` | `purpose=trend` + `x` 为 `datetime` → `line_with_points` | 图表类型 = `line_with_points`; 三格式导出; 复核/审计通过; 复现哈希一致 |
| `case_composition/` | `purpose=composition` + `group` 构成 → `stacked_bar` | 图表类型 = `stacked_bar`; 图例; 复核/审计通过; 复现哈希一致 |
| `case_route_conflict/` | `purpose` 与数据形状矛盾 (F1 trend×分类 x, F2 comparison×连续 x) | 不报「无渲染器: fallback_*」; F1→`comparison_auto`、F2→`scatter_with_fit`; `route_ok=false`、`route_notes` 含「路由冲突降级」、`status.unmet` 含「按实际形状降级」 |

运行:

```bash
python3 -B scripts/test_pipeline.py            # min_example + examples/coverage/* 全部
python3 -B scripts/test_pipeline.py --cases examples/coverage/case_route_conflict
```

数据均为手写合成, 清晰标注 "COVERAGE-…" `case_id` 与 "非正式测试案例", 不代表任何真实结论。
