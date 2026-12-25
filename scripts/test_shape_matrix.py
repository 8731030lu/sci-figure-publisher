#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sci-figure-publisher / test_shape_matrix.py
===========================================
v4: purpose × 数据形状 矩阵回归 + 缺列 + 空 figure_requests 边界。

- 42 个图请求 = 7 个 purpose × 6 种形状(同一张 24 行合成表):
  cat+cont / cont+cont / date+cont / cont_only / cat_only / cat+cat
  断言: 全部 delivered、无 error、status.overall=complete、auto-QA(verify/audit) 通过。
- 缺列请求(figure 引用不存在的列): 该图 status=error 且 error 含「请求列不存在」;
  overall=partial; status.unmet 含同信息。
- 空 figure_requests: status.unmet 含「figure_requests 为空」。

退出码非零表示失败。数据为合成, 仅用于回归, 不是正式案例。
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PIPELINE = os.path.join(HERE, "pipeline.py")

PURPOSES = ("comparison", "correlation", "correlation_heatmap", "trend",
            "distribution", "composition", "category_count")
SHAPES = {
    "cat+cont": {"x": "grp", "y": "val"},
    "cont+cont": {"x": "val", "y": "val2"},
    "date+cont": {"x": "date", "y": "val"},
    "cont_only": {"x": "val"},
    "cat_only": {"x": "grp"},
    "cat+cat": {"x": "grp", "y": "sub"},
}
DD = {"grp": {"type": "categorical"}, "sub": {"type": "categorical"},
      "val": {"type": "continuous"}, "val2": {"type": "continuous"},
      "date": {"type": "datetime"}}
ROWS = []
for _i in range(24):
    ROWS.append({"grp": ["A", "B", "C"][_i % 3], "sub": ["X", "Y", "Z"][_i % 3],
                 "val": round(10 + _i * 0.7 + (_i % 5) * 0.4, 2),
                 "val2": round(5 + (_i * 3) % 11 + 0.1 * _i, 2),
                 "date": "2024-%02d-01" % (_i % 12 + 1)})


def build_case(case_id, reqs):
    return {
        "case_id": case_id,
        "task_instruction": "shape matrix regression (synthetic, not an official case)",
        "output_contract": {"figures": "figures", "状态说明": "status"},
        "venue": {"name": "default_single_column", "width_mm": 89, "height_mm": 62,
                  "min_font_pt": 6, "dpi": 600},
        "data_dictionary": DD,
        "figure_requests": reqs,
        "dataset": {"columns": ["grp", "sub", "val", "val2", "date"], "rows": ROWS},
    }


def run_case(tmp, name, case):
    inp = os.path.join(tmp, name)
    os.makedirs(inp)
    with open(os.path.join(inp, "case.json"), "w", encoding="utf-8") as f:
        json.dump(case, f, ensure_ascii=False)
    with open(os.path.join(inp, "task.md"), "w", encoding="utf-8") as f:
        f.write("# synthetic shape-matrix regression\n")
    out = os.path.join(tmp, "out-" + name)
    work = os.path.join(tmp, "work-" + name)
    p = subprocess.run([sys.executable, "-B", PIPELINE, "run",
                        "--input", inp, "--task", os.path.join(inp, "task.md"),
                        "--work", work, "--out", out], capture_output=True, text=True)
    if p.returncode != 0:
        print("FAIL: pipeline exit %d: %s" % (p.returncode, (p.stderr or "")[-500:]))
        raise SystemExit(1)
    with open(os.path.join(out, "result.json"), encoding="utf-8") as f:
        return json.load(f)


def main():
    tmp = tempfile.mkdtemp(prefix="sciviz-matrix-")
    failures = []
    try:
        # ---- 1) 42 组合矩阵 ----
        reqs = []
        n = 0
        for purpose in PURPOSES:
            for shape_name, xy in SHAPES.items():
                n += 1
                req = {"figure_id": "M%02d" % n, "purpose": purpose}
                req.update(xy)
                if purpose == "correlation_heatmap":
                    req["variables"] = ["val", "val2"]
                if purpose == "composition":
                    req["group"] = "sub"
                reqs.append(req)
        r = run_case(tmp, "matrix", build_case("SHAPE-MATRIX-42", reqs))
        figs = r["figures"]["figures"]
        delivered = r["figures"]["n_delivered"]
        errs = [f for f in figs if f["status"] != "delivered"]
        qa = ((r.get("evidence_map") or {}).get("qa") or r.get("qa") or {})
        ok = (delivered == 42 and not errs and r["status"]["overall"] == "complete"
              and qa.get("verify_all_pass") is True and qa.get("audit_all_pass") is True)
        print("matrix: delivered=%d/42 errors=%d overall=%s qa_verify=%s qa_audit=%s => %s" % (
            delivered, len(errs), r["status"]["overall"], qa.get("verify_all_pass"),
            qa.get("audit_all_pass"), "PASS" if ok else "FAIL"))
        for f in errs[:10]:
            print("   ERR", f.get("figure_id"), f.get("purpose"),
                  f.get("request", {}).get("x"), f.get("request", {}).get("y"), "|", str(f.get("error"))[:120])
        if not ok:
            failures.append("matrix")

        # ---- 2) 缺列请求 ----
        r2 = run_case(tmp, "missing", build_case(
            "MISSING-COLUMN", [{"figure_id": "F1", "purpose": "comparison", "x": "grp", "y": "nope"}]))
        f = r2["figures"]["figures"][0]
        ok2 = (f["status"] == "error" and "请求列不存在" in (f.get("error") or "")
               and r2["status"]["overall"] == "partial"
               and any("请求列不存在" in str(u) for u in (r2["status"].get("unmet") or [])))
        print("missing-column: status=%s overall=%s unmet_has=%s => %s" % (
            f["status"], r2["status"]["overall"],
            any("请求列不存在" in str(u) for u in (r2["status"].get("unmet") or [])),
            "PASS" if ok2 else "FAIL"))
        if not ok2:
            failures.append("missing-column")

        # ---- 3) 空 figure_requests ----
        r3 = run_case(tmp, "empty", build_case("EMPTY-REQUESTS", []))
        ok3 = any("figure_requests 为空" in str(u) for u in (r3["status"].get("unmet") or []))
        print("empty-requests: n=%d/%d unmet_has=%s => %s" % (
            r3["figures"]["n_delivered"], r3["figures"]["n_requested"], ok3, "PASS" if ok3 else "FAIL"))
        if not ok3:
            failures.append("empty-requests")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    if failures:
        print("FAILED:", ", ".join(failures))
        raise SystemExit(1)
    print("ALL PASS")


if __name__ == "__main__":
    main()
