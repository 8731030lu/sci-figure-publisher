#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sci-figure-publisher / baseline_naive.py
=======================================
本机对照用的「最简默认写法」出图脚本 —— 不是平台白板, 只用于本地量化
sci-figure-publisher 相对默认 matplotlib 出图在「图件要素齐全度」上的增益。

它有意不做: 单位/图注/误差线口径/样本量/统计检验/多格式导出/独立复核/审计/复现证据。
（这正是基础 Agent 单次出图通常交付的形态: 每个请求一张 100dpi PNG, 轴标签用原始列名, 无图注。）

用法:
  python3 -B scripts/baseline_naive.py --input examples/min_example/input --out /tmp/naive_out
"""
import argparse
import csv
import json
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["figure.dpi"] = 100  # matplotlib 默认值


def load_rows(case, case_dir):
    ds = case.get("dataset") or {}
    rows = ds.get("rows")
    if isinstance(rows, list) and rows:
        return rows
    p = ds.get("path") or ds.get("file") or ds.get("source")
    if p:
        if not os.path.isabs(p):
            p = os.path.join(case_dir, p)
        if p.lower().endswith((".csv", ".tsv")):
            delim = "\t" if p.lower().endswith(".tsv") else ","
            with open(p, newline="", encoding="utf-8") as f:
                return list(csv.DictReader(f, delimiter=delim))
    return []


def fnum(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    case_path = os.path.join(args.input, "case.json")
    case = json.load(open(case_path, "r", encoding="utf-8"))
    rows = load_rows(case, args.input)
    reqs = case.get("figure_requests") or []

    for i, req in enumerate(reqs):
        fid = req.get("figure_id") or ("F%d" % (i + 1))
        purpose = (req.get("purpose") or "").lower()
        x = req.get("x")
        y = req.get("y")
        g = req.get("group")
        fig, ax = plt.subplots()  # 默认 6.4 x 4.8 in, 100 dpi
        try:
            if purpose == "comparison" and x and y:
                groups = {}
                for r in rows:
                    k = str(r.get(x))
                    v = fnum(r.get(y))
                    if v is not None:
                        groups.setdefault(k, []).append(v)
                names = list(groups.keys())
                ax.bar(names, [np.mean(groups[k]) for k in names])
                ax.set_xlabel(x)          # 原始列名, 无单位
                ax.set_ylabel(y)
            elif purpose == "correlation" and x and y:
                pts = [(fnum(r.get(x)), fnum(r.get(y))) for r in rows]
                pts = [(a, b) for a, b in pts if a is not None and b is not None]
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                ax.scatter(xs, ys, s=12)
                if len(xs) >= 2:
                    k, b = np.polyfit(xs, ys, 1)
                    xx = np.linspace(min(xs), max(xs), 50)
                    ax.plot(xx, k * xx + b)
                ax.set_xlabel(x)
                ax.set_ylabel(y)
            elif purpose == "correlation_heatmap":
                vs = req.get("variables") or list((case.get("data_dictionary") or {}).keys())
                mat = []
                for a in vs:
                    rowv = []
                    for bb in vs:
                        pairs = [(fnum(r.get(a)), fnum(r.get(bb))) for r in rows]
                        pairs = [(p, q) for p, q in pairs if p is not None and q is not None]
                        if len(pairs) < 3:
                            rowv.append(0.0)
                        else:
                            rowv.append(float(np.corrcoef([p[0] for p in pairs], [p[1] for p in pairs])[0, 1]))
                    mat.append(rowv)
                ax.imshow(np.array(mat), cmap="viridis")
                ax.set_xticks(range(len(vs)))
                ax.set_xticklabels(vs, rotation=90, fontsize=6)
                ax.set_yticks(range(len(vs)))
                ax.set_yticklabels(vs, fontsize=6)
            elif purpose == "distribution" and x:
                vals = [fnum(r.get(x)) for r in rows]
                vals = [v for v in vals if v is not None]
                ax.hist(vals, bins=10)
                ax.set_xlabel(x)
                ax.set_ylabel("count")
            else:
                if x and y:
                    pts = [(fnum(r.get(x)), fnum(r.get(y))) for r in rows]
                    pts = [(a, b) for a, b in pts if a is not None and b is not None]
                    pts.sort()
                    ax.plot([p[0] for p in pts], [p[1] for p in pts])
                    ax.set_xlabel(x)
                    ax.set_ylabel(y)
            ax.set_title(req.get("title") or "")
            fig.savefig(os.path.join(args.out, "figure_%s.png" % fid))
        finally:
            plt.close(fig)
    print(json.dumps({"naive_figures": len(reqs), "out": args.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
