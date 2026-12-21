# 覆盖用例: composition (stacked_bar) — 合成数据, 非正式测试案例

三个站点 × 三个类群的生物量构成:

- `purpose=composition, x=site, y=mass_g, group=species` → 路由到 `stacked_bar`;
- 验证: 堆叠柱渲染、图例、三格式导出、独立复核与渲染审计、第二次全链运行哈希一致。

运行: `python3 -B scripts/test_pipeline.py` 自动包含本用例。
