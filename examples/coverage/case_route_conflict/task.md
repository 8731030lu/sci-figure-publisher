# 覆盖用例: 路由冲突降级 (purpose 与数据形状不符) — 合成数据, 非正式测试案例

两张图故意让 purpose 与数据形状矛盾:

- **F1**: `purpose=trend` 但 `x=quarter` 是分类变量(不是 datetime/continuous)→ 应降级为 `comparison_auto`;
- **F2**: `purpose=comparison` 但 `x=dose_mg` 是连续变量 → 应降级为 `scatter_with_fit`。

v3 起: 冲突图不得报「无渲染器: fallback_...」, 必须按实际数据形状降级交付,
并把冲突写入 `figures[].route_notes` 与 `status.unmet`(同时 `route_ok=false` 保留在结果里)。

运行: `python3 -B scripts/test_pipeline.py` 自动包含本用例并断言以上行为。
