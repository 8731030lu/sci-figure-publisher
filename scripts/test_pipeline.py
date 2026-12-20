#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sci-figure-publisher / test_pipeline.py
=======================================
本地回归测试: 对最小示例(合成数据)完整执行 流水线 -> 独立复核 -> 渲染审计 ->
第二次全链运行哈希对照, 任何一步失败退出非零。
示例输出只用于回归, 不是正式案例结果。

用法:
  python3 -B scripts/test_pipeline.py [--cases DIR1 [DIR2 ...]]
  默认测 examples/min_example/input。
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
    ok = (checks["all_pass"] and audit["summary"]["all_pass"] and not cmp["mismatched"]
          and result["status"]["overall"] == "complete" and not missing_contract
          and result.get("case_id") == case.get("case_id")
          and qa.get("verify_all_pass") is True and qa.get("audit_all_pass") is True
          and qa.get("checks_failed") == 0
          and (panels_req == 0 or panels_out == panels_req))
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
    ap.add_argument("--cases", nargs="*", default=[DEFAULT_CASE])
    args = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="sciviz-test-")
    try:
        for case in args.cases:
            test_case(os.path.abspath(case), tempfile.mkdtemp(dir=tmp))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("ALL PASS")


if __name__ == "__main__":
    main()
