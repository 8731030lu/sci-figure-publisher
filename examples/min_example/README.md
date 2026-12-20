# 最小调用示例 (min_example)

**本目录是合成示例, 不是任何正式案例, 输出只用于回归验证。**

- `input/case.json`: 24 行合成数据(3 站点 × 8 样地), 含 1 个缺失值;
  两个 figure_requests: F1 组间比较(均值柱 + SD 误差线 + 原始点, panel A), F2 相关散点(按站点分色, panel B)。
- 调用(一条命令; `run` 会自动产出 `figure_checks.json` 与 `audit.json`):
  ```bash
  python3 -B scripts/pipeline.py run \
    --input examples/min_example/input --task examples/min_example/input/task.md \
    --work /tmp/sciviz-demo-work --out /tmp/sciviz-demo-out
  ```
  （独立复跑复核/审计也可，但 `run` 已内置：
  `python3 -B scripts/verify_figures.py --result .../result.json --out .../figure_checks.json`
  `python3 -B scripts/audit_outputs.py --result .../result.json --out .../audit.json`）
- 期望: `result.json.evidence_map.qa.verify_all_pass=true` 且 `audit_all_pass=true`;
  每图 PDF/PNG(600dpi)/SVG/TSV/CSV/spec/analysis/lineage 齐备, `panel` 已写入 spec/result。
- 示意输出: 见 `expected_output/`（**示例，非正式案例结果**；路径已令牌化）。
- 回归测试: `python3 -B scripts/test_pipeline.py`(含第二次全链运行哈希对照)。
- 本地代理对照: `python3 -B scripts/compare_with_naive.py --input examples/min_example/input --work /tmp/cmp-work --out /tmp/cmp-out --label examples/min_example/input`
