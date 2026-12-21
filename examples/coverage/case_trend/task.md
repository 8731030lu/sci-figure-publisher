# 覆盖用例: trend (datetime x) — 合成数据, 非正式测试案例

用 12 个月的月平均气温画趋势线:

- `month` 在数据字典里声明 `type: datetime` → 路由到 `line_with_points`;
- 验证: 时间型 x 的趋势渲染、三格式导出、独立复核与渲染审计、第二次全链运行哈希一致。

运行: `python3 -B scripts/test_pipeline.py` 自动包含本用例。
