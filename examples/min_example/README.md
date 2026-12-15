# 最小调用示例 (min_example)

**本目录是合成示例, 不是任何正式案例, 输出只用于回归验证。**

- `input/case.json`: 24 行合成数据(3 站点 × 8 样地), 含 1 个缺失值;
  两个 figure_requests: F1 组间比较(均值柱 + SD 误差线 + 原始点), F2 相关散点(按站点分色)。
- 调用:
  ```bash
  python3 -B scripts/pipeline.py run \
    --input examples/min_example/input --task examples/min_example/input/task.md \
    --work /tmp/sciviz-demo-work --out /tmp/sciviz-demo-out
  python3 -B scripts/verify_figures.py \
    --result /tmp/sciviz-demo-out/result.json --out /tmp/sciviz-demo-out/figure_checks.json
  python3 -B scripts/audit_outputs.py \
    --result /tmp/sciviz-demo-out/result.json --out /tmp/sciviz-demo-out/audit.json
  ```
- 期望: `figure_checks.json` 的 `all_pass=true`; `audit.json` 的 `summary.all_pass=true`;
  每图 PDF/PNG(600dpi)/SVG/TSV/CSV/spec/analysis/lineage 齐备。
- 回归测试: `python3 -B scripts/test_pipeline.py`(含第二次全链运行哈希对照)。
