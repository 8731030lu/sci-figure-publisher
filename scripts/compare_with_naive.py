#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sci-figure-publisher / compare_with_naive.py
============================================
本地代理对照: 在同一输入上跑「最简默认写法」(baseline_naive.py) 与 sci-figure-publisher
(pipeline.py), 从输出文件确定性清点「图件要素与证据齐全度」, 写出 comparison.json / comparison.md。

**这不是平台白板**: 它是本地可复跑的代理对照, 结论只描述本地两个脚本的产出差异。
用法:
  python3 -B scripts/compare_with_naive.py \
     --input examples/min_example/input --work /tmp/cmp-work --out /tmp/cmp-out
"""
import argparse
import json
import os
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def png_dpi(path):
    try:
        with open(path, "rb") as f:
            f.read(8)
            while True:
                ln = f.read(4)
                if len(ln) < 4:
                    return None
                (length,) = struct.unpack(">I", ln)
                ctype = f.read(4)
                data = f.read(length)
                f.read(4)
                if ctype == b"pHYs":
                    ppux, _, unit = struct.unpack(">IIB", data)
                    return ppux * 0.0254 if unit == 1 else None
    except Exception:
        return None


def ext_counts(out_dir):
    counts = {}
    for fn in os.listdir(out_dir):
        p = os.path.join(out_dir, fn)
        if os.path.isfile(p):
            ext = os.path.splitext(fn)[1].lower().lstrip(".") or "?"
            counts[ext] = counts.get(ext, 0) + 1
    return counts


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def png_dpis(out_dir):
    vals = []
    for fn in os.listdir(out_dir):
        if fn.lower().endswith(".png"):
            d = png_dpi(os.path.join(out_dir, fn))
            if d:
                vals.append(round(d))
    return (min(vals), max(vals)) if vals else (None, None)


def run(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stdout[-1000:] + "\n" + proc.stderr[-1000:] + "\n")
    return proc.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default=None)
    args = ap.parse_args()
    input_dir = os.path.abspath(args.input)
    label = args.label or os.path.basename(input_dir)
    os.makedirs(args.out, exist_ok=True)
    naive_out = os.path.join(args.out, "naive")
    skill_out = os.path.join(args.out, "skill")
    os.makedirs(naive_out, exist_ok=True)
    os.makedirs(skill_out, exist_ok=True)
    task = os.path.join(input_dir, "task.md")

    rc1 = run([sys.executable, "-B", os.path.join(HERE, "baseline_naive.py"),
               "--input", input_dir, "--out", naive_out])
    rc2 = run([sys.executable, "-B", os.path.join(HERE, "pipeline.py"), "run",
               "--input", input_dir, "--task", task,
               "--work", os.path.join(args.work, "skill-work"), "--out", skill_out])

    case = read_json(os.path.join(input_dir, "case.json")) or {}
    reqs = case.get("figure_requests") or []
    res = read_json(os.path.join(skill_out, "result.json")) or {}
    figs = ((res.get("figures") or {}).get("figures") or [])
    qa = ((res.get("evidence_map") or {}).get("qa") or {})

    n_naive_png = ext_counts(naive_out).get("png", 0)
    n_req = len(reqs)
    dpi_naive = png_dpis(naive_out)
    dpi_skill = png_dpis(skill_out)
    c_naive = ext_counts(naive_out)
    c_skill = ext_counts(skill_out)

    captions = sum(1 for f in figs if (f.get("caption") or {}).get("standalone_text"))
    panels = sum(1 for f in figs if f.get("panel"))
    analyses = sum(1 for f in figs if (f.get("analysis") or {}).get("stats"))
    lineages = sum(1 for f in figs if f.get("lineage"))

    # 可选: 复现对照(rerun)
    rerun_out = os.path.join(args.out, "skill_rerun")
    repro = None
    if rc2 == 0:
        rc3 = run([sys.executable, "-B", os.path.join(HERE, "pipeline.py"), "rerun",
                   "--work", os.path.join(args.work, "rerun-work"),
                   "--out1", skill_out, "--out2", rerun_out])
        if rc3 == 0:
            rp = read_json(os.path.join(rerun_out, "reproducibility_compare.json")) or {}
            repro = {"matched": len(rp.get("matched") or []),
                     "mismatched": len(rp.get("mismatched") or [])}

    def yn(b):
        return "✔" if b else "—"

    def n_suffix(d, suffix):
        return sum(1 for fn in os.listdir(d) if fn.endswith(suffix))

    n_spec = n_suffix(skill_out, "_spec.json")
    n_ana_json = n_suffix(skill_out, "_analysis.json")
    n_lin = n_suffix(skill_out, "_lineage.json")

    rows = [
        ("每个请求都产出图件", "%d/%d" % (n_naive_png, n_req),
         "%d/%d" % ((res.get("figures") or {}).get("n_delivered", 0), n_req)),
        ("PNG ≥ 300 dpi", yn(dpi_naive[0] is not None and dpi_naive[0] >= 300),
         yn(dpi_skill[0] is not None and dpi_skill[0] >= 300)),
        ("矢量/可编辑导出 (PDF/SVG)", "%d" % (c_naive.get("pdf", 0) + c_naive.get("svg", 0)),
         "%d" % (c_skill.get("pdf", 0) + c_skill.get("svg", 0))),
        ("绘图数据表 (TSV/CSV)", "%d" % (c_naive.get("tsv", 0) + c_naive.get("csv", 0)),
         "%d" % (c_skill.get("tsv", 0) + c_skill.get("csv", 0))),
        ("每图 spec/analysis/lineage JSON", "0",
         "%d" % (n_spec + n_ana_json + n_lin)),
        ("独立图注 (caption.standalone_text)", "0", str(captions)),
        ("统计量记录 (analysis.stats)", "0", str(analyses)),
        ("行级血缘 (lineage)", "0", str(lineages)),
        ("面板编号 (panel 渲染)", "0", str(panels)),
        ("独立数值复核 (figure_checks.json)", "0", yn(bool(qa.get("verify_all_pass")))),
        ("渲染/色板审计 (audit.json)", "0", yn(bool(qa.get("audit_all_pass")))),
        ("复现对照 (rerun 哈希)", "0",
         ("%d/%d" % (repro["matched"], repro["matched"] + repro["mismatched"])) if repro else "—"),
    ]
    md = ["# 本地代理对照: baseline_naive vs sci-figure-publisher", "",
          "**范围声明**: 由 `scripts/compare_with_naive.py` 在 `%s`(合成最小示例)上自动生成；" % label,
          "`baseline_naive.py` 是「最简默认 matplotlib 写法」的本地代理（每个请求一张 100dpi PNG、",
          "轴标签用原始列名、无图注/无统计/无 QA），**不是平台白板，也不是基础 Agent 的实际运行结果**。",
          "平台侧的基础 Agent vs Skill Agent 公平对照由组织方运行。", "",
          "| 图件要素 / 证据项 | baseline_naive | sci-figure-publisher |",
          "|---|---|---|"]
    for a, b, c in rows:
        md.append("| %s | %s | %s |" % (a, b, c))
    md += ["", "文件数: baseline_naive=%d, sci-figure-publisher=%d; 扩展名分布: naive=%s, skill=%s" % (
        sum(c_naive.values()), sum(c_skill.values()),
        json.dumps(c_naive, ensure_ascii=False, sort_keys=True),
        json.dumps(c_skill, ensure_ascii=False, sort_keys=True)), ""]
    with open(os.path.join(args.out, "comparison.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    summary = {"scope": "local proxy (not platform whiteboard)", "input": label,
               "naive": {"files": sum(c_naive.values()), "exts": c_naive, "png_dpi": dpi_naive},
               "skill": {"files": sum(c_skill.values()), "exts": c_skill, "png_dpi": dpi_skill,
                         "captions": captions, "panels": panels, "analyses": analyses,
                         "lineages": lineages, "qa": qa, "reproducibility": repro},
               "rows": [{"item": a, "naive": b, "skill": c} for a, b, c in rows]}
    with open(os.path.join(args.out, "comparison.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps({"comparison": os.path.join(args.out, "comparison.md"),
                      "naive_files": sum(c_naive.values()), "skill_files": sum(c_skill.values())},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
