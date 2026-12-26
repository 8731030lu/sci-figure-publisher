#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sci-figure-publisher / test_pipeline.py
=======================================
本地回归测试: 对最小示例(合成数据)完整执行 流水线 -> 独立复核 -> 渲染审计 ->
第二次全链运行哈希对照, 任何一步失败退出非零。
示例输出只用于回归, 不是正式案例结果。

v3: 默认用例 = examples/min_example/input + examples/coverage/*(trend/composition/路由冲突降级),
    并断言路由冲突图必须 delivered 且冲突进入 status.unmet。
v4: 末尾自动运行 test_shape_matrix.py (7 purpose × 6 shape = 42 组合 + 缺列 + 空请求)。
v5: shape matrix 增 缺列软化(notes+unmet, 不硬 error) 与 字典键→列名 别名断言; 默认用例不变。

用法:
  python3 -B scripts/test_pipeline.py [--cases DIR1 [DIR2 ...]]
  默认测 examples/min_example/input 与 examples/coverage 下全部用例。
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE = os.path.join(HERE, "pipeline.py")
VERIFY = os.path.join(HERE, "verify_figures.py")
AUDIT = os.path.join(HERE, "audit_outputs.py")
DEFAULT_CASE = os.path.join(HERE, "..", "examples", "min_example", "input")
COVERAGE_DIR = os.path.join(HERE, "..", "examples", "coverage")


def default_cases():
    """默认: min_example/input + examples/coverage 下所有含 case.json 的目录(渲染器覆盖用例)。"""
    cases = [DEFAULT_CASE]
    if os.path.isdir(COVERAGE_DIR):
        for name in sorted(os.listdir(COVERAGE_DIR)):
            d = os.path.join(COVERAGE_DIR, name)
            if os.path.isfile(os.path.join(d, "case.json")):
                cases.append(d)
    return cases


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print("FAIL cmd:", " ".join(cmd))
        print(proc.stderr[-2000:])
        raise SystemExit(1)
    return proc.stdout


def test_case(case_dir, tmp):
    out1 = os.path.join(tmp, "out1")
    out2 = os.path.join(tmp, "out2")
    work1 = os.path.join(tmp, "work1")
    work2 = os.path.join(tmp, "work2")
    task = os.path.join(case_dir, "task.md")
    args = ["-B", PIPELINE, "run", "--input", case_dir, "--task", task,
            "--work", work1, "--out", out1]
    run([sys.executable] + args)
    # v2: run 自动产出 figure_checks.json / audit.json(无需单独调用)
    for auto in ("figure_checks.json", "audit.json"):
        if not os.path.isfile(os.path.join(out1, auto)):
            print("FAIL: run 未自动产出 %s" % auto)
            raise SystemExit(1)
    # 第二次全链运行对照
    run([sys.executable, "-B", PIPELINE, "rerun", "--work", work2,
         "--out1", out1, "--out2", out2])
    cmp = json.load(open(os.path.join(out2, "reproducibility_compare.json"), encoding="utf-8"))
    checks = json.load(open(os.path.join(out1, "figure_checks.json"), encoding="utf-8"))
    audit = json.load(open(os.path.join(out1, "audit.json"), encoding="utf-8"))
    result = json.load(open(os.path.join(out1, "result.json"), encoding="utf-8"))
    qa = (result.get("evidence_map") or {}).get("qa") or {}
    # 契约键逐键存在
    case = json.load(open(os.path.join(case_dir, "case.json"), encoding="utf-8"))
    missing_contract = [k for k in (case.get("output_contract") or {}) if k not in result]
    panels_req = sum(1 for r in (case.get("figure_requests") or []) if r.get("panel"))
    panels_out = sum(1 for f in (result.get("figures") or {}).get("figures", []) if f.get("panel"))
    figs = (result.get("figures") or {}).get("figures", [])
    # v3: 路由冲突(fallback_*) 必须真的降级交付, 并把冲突写入 status.unmet
    conflicted = [f for f in figs if f.get("route_ok") is False]
    conflict_ok = all(f.get("status") == "delivered" and
                      any("路由冲突降级" in str(n) for n in (f.get("route_notes") or []))
                      for f in conflicted)
    # v3: coverage 用例的图表类型断言
    cid = str(case.get("case_id") or "").upper()
    chart_expect_ok = True
    if "COVERAGE-TREND" in cid:
        chart_expect_ok = any(f.get("chart_type") == "line_with_points" for f in figs)
    if "COVERAGE-COMPOSITION" in cid:
        chart_expect_ok = any(f.get("chart_type") == "stacked_bar" for f in figs)
    if "COVERAGE-ROUTE-CONFLICT" in cid:
        kinds = {f.get("chart_type") for f in figs}
        chart_expect_ok = (kinds == {"comparison_auto", "scatter_with_fit"}
                           and all(f.get("status") == "delivered" for f in figs)
                           and any("按实际形状降级" in str(u) for u in (result["status"].get("unmet") or [])))
    ok = (checks["all_pass"] and audit["summary"]["all_pass"] and not cmp["mismatched"]
          and result["status"]["overall"] == "complete" and not missing_contract
          and result.get("case_id") == case.get("case_id")
          and qa.get("verify_all_pass") is True and qa.get("audit_all_pass") is True
          and qa.get("checks_failed") == 0
          and (panels_req == 0 or panels_out == panels_req)
          and conflict_ok and chart_expect_ok)
    print("case=%s figures=%d/%d verify=%s audit=%s rerun_matched=%d/%d contract_missing=%s => %s" % (
        os.path.basename(case_dir),
        result["figures"]["n_delivered"], result["figures"]["n_requested"],
        checks["all_pass"], audit["summary"]["all_pass"],
        len(cmp["matched"]), len(cmp["matched"]) + len(cmp["mismatched"]),
        missing_contract or "none", "PASS" if ok else "FAIL"))
    if not ok:
        raise SystemExit(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", nargs="*", default=None,
                    help="用例目录列表; 省略则测 min_example/input + examples/coverage/*")
    args = ap.parse_args()
    cases = args.cases or default_cases()
    tmp = tempfile.mkdtemp(prefix="sciviz-test-")
    try:
        for case in cases:
            test_case(os.path.abspath(case), tempfile.mkdtemp(dir=tmp))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # v4: 形状×purpose 矩阵 + 缺列 + 空请求
    p = subprocess.run([sys.executable, "-B", os.path.join(HERE, "test_shape_matrix.py")],
                       capture_output=True, text=True)
    lines = [l for l in (p.stdout or "").strip().splitlines() if l.strip()]
    print(lines[-1] if lines else (p.stderr or "")[-300:])
    if p.returncode != 0:
        print((p.stdout or "")[-1500:])
        raise SystemExit(1)
    print("ALL PASS")


if __name__ == "__main__":
    main()
