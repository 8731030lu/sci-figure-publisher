#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sci-figure-publisher / verify_figures.py
========================================
图件-源数据一致性独立复核。刻意不 import numpy/pandas/scipy:
统计量用纯 Python 独立实现(与 pipeline 的 numpy 计算路径不同),
从绘图 TSV 重新读取数据, 与 figure_N_analysis.json 逐一比对;
再检查 PDF/PNG/SVG 文件的存在性、PNG 物理尺寸与 DPI(pHYs 解析)、
PDF 页面尺寸(MediaBox)与字体嵌入证据(FontFile2/FontFile3)、
SVG 轴标签文本。输出 figure_checks.json。

用法:
  python3 -B verify_figures.py --result /app/output/result.json --out /app/output/figure_checks.json
"""
import argparse
import csv
import json
import math
import os
import re
import struct
import zlib

TOL_REL = 1e-9
TOL_ABS = 1e-12


# ---------------- 纯 Python 统计实现 (与 numpy 路径独立) ----------------

def p_mean(vals):
    return sum(vals) / len(vals)


def p_var(vals, ddof=1):
    m = p_mean(vals)
    return sum((x - m) ** 2 for x in vals) / (len(vals) - ddof)


def p_sd(vals):
    return math.sqrt(p_var(vals, 1))


def p_se(vals):
    return p_sd(vals) / math.sqrt(len(vals))


def p_pearson(xs, ys):
    n = len(xs)
    mx, my = p_mean(xs), p_mean(ys)
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0 or dy == 0:
        return None
    return cov / (dx * dy)


def p_ols(xs, ys):
    n = len(xs)
    mx, my = p_mean(xs), p_mean(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for y, x in zip(ys, xs))
    if sxx == 0 or n < 3:
        return None, None
    slope = sxy / sxx
    intercept = my - slope * mx
    return slope, intercept


def close(a, b, tol_rel=TOL_REL, tol_abs=TOL_ABS):
    if a is None or b is None:
        return a is None and b is None
    try:
        return abs(a - b) <= max(tol_abs, tol_rel * max(abs(a), abs(b)))
    except TypeError:
        return False


# ---------------- 文件级检查 ----------------

def png_info(path):
    """解析 PNG IHDR(尺寸) 与 pHYs(DPI)。"""
    try:
        with open(path, "rb") as f:
            sig = f.read(8)
            if sig != b"\x89PNG\r\n\x1a\n":
                return {"error": "not a PNG"}
            w = h = None
            dpi = None
            while True:
                ln = f.read(4)
                if len(ln) < 4:
                    break
                (length,) = struct.unpack(">I", ln)
                ctype = f.read(4)
                data = f.read(length)
                f.read(4)  # crc
                if ctype == b"IHDR":
                    w, h = struct.unpack(">II", data[:8])
                elif ctype == b"pHYs":
                    ppux, ppuy, unit = struct.unpack(">IIB", data)
                    if unit == 1:  # meter
                        dpi = round(ppux * 0.0254, 2)
            return {"width_px": w, "height_px": h, "dpi": dpi}
    except Exception as e:
        return {"error": str(e)}


def pdf_info(path):
    """PDF 页面尺寸(MediaBox pt) 与字体嵌入证据(FontFile2/FontFile3)。"""
    try:
        raw = open(path, "rb").read()
        m = re.search(rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", raw)
        page_pt = None
        if m:
            x0, y0, x1, y1 = (float(v) for v in m.groups())
            page_pt = [x1 - x0, y1 - y0]
        embedded = (b"FontFile2" in raw) or (b"FontFile3" in raw)
        return {"page_size_pt": page_pt, "font_embedded_evidence": bool(embedded)}
    except Exception as e:
        return {"error": str(e)}


def svg_has_text(path, needles):
    try:
        raw = open(path, "r", encoding="utf-8", errors="replace").read()
        missing = [n for n in needles if n not in raw]
        return {"text_elements": len(re.findall(r"<text", raw)), "missing_labels": missing}
    except Exception as e:
        return {"error": str(e)}


# ---------------- 主复核 ----------------

def read_tsv(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f, delimiter="\t")]


def check_figure(fig_entry, out_dir):
    fid = fig_entry["figure_id"]
    checks = []
    ana = fig_entry.get("analysis") or {}
    stats = ana.get("stats") or {}
    tsv_path = os.path.join(out_dir, "figure_%s.tsv" % fid)

    if not os.path.isfile(tsv_path):
        return {"figure_id": fid, "pass": False, "checks": [
            {"check": "plot_tsv_exists", "pass": False, "detail": tsv_path + " 不存在"}]}
    rows = read_tsv(tsv_path)

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": str(detail)})

    # 1. 组摘要独立重算
    if stats.get("per_group"):
        req = fig_entry.get("request") or {}
        x_key, y_key = req.get("x"), req.get("y")
        groups = {}
        for r in rows:
            if r.get(y_key) in ("", None):
                continue
            try:
                groups.setdefault(str(r.get(x_key)), []).append(float(r[y_key]))
            except ValueError:
                continue
        for g, d in stats["per_group"].items():
            vals = groups.get(g, [])
            if len(vals) != d.get("n"):
                check("recheck_group_n_%s" % g, False, "n 重算 %d != 分析 %s" % (len(vals), d.get("n")))
            else:
                check("recheck_group_n_%s" % g, True, "n=%d" % len(vals))
            if len(vals) >= 2:
                ok_m = close(p_mean(vals), d.get("mean"))
                ok_sd = close(p_sd(vals), d.get("sd"))
                ok_se = close(p_se(vals), d.get("se"))
                check("recheck_mean_%s" % g, ok_m, "mean 重算 %.10g vs %.10g" % (p_mean(vals), d.get("mean") or 0))
                check("recheck_sd_%s" % g, ok_sd, "")
                check("recheck_se_%s" % g, ok_se, "")
            elif len(vals) == 1:
                check("recheck_n1_nulls_%s" % g, d.get("sd") is None and d.get("se") is None,
                      "n=1 时 sd/se/ci95 应为 null")
    # 2. Pearson 独立重算
    if stats.get("pearson"):
        req = fig_entry.get("request") or {}
        x_key, y_key = req.get("x"), req.get("y")
        pairs = []
        for r in rows:
            try:
                pairs.append((float(r[x_key]), float(r[y_key])))
            except (ValueError, KeyError):
                continue
        if len(pairs) >= 3:
            r_ours = p_pearson([p[0] for p in pairs], [p[1] for p in pairs])
            if r_ours is None:
                # 常量列/零方差: 分析端 r 也应为 null
                check("recheck_pearson", stats["pearson"].get("r") is None,
                      "x 零方差, r 重算 None; 分析端 r=%s" % stats["pearson"].get("r"))
            else:
                check("recheck_pearson", close(r_ours, stats["pearson"].get("r")),
                      "r 重算 %.10g vs %.10g" % (r_ours, stats["pearson"].get("r") or 0))
            check("recheck_pearson_n", len(pairs) == stats["pearson"].get("n"),
                  "n 重算 %d vs %s" % (len(pairs), stats["pearson"].get("n")))
    # 3. OLS 独立重算
    if stats.get("ols") and stats["ols"].get("slope") is not None:
        req = fig_entry.get("request") or {}
        x_key, y_key = req.get("x"), req.get("y")
        pairs = []
        for r in rows:
            try:
                pairs.append((float(r[x_key]), float(r[y_key])))
            except (ValueError, KeyError):
                continue
        if len(pairs) >= 3:
            s_ours, i_ours = p_ols([p[0] for p in pairs], [p[1] for p in pairs])
            check("recheck_ols_slope", close(s_ours, stats["ols"].get("slope"), 1e-8),
                  "slope 重算 %.10g vs %.10g" % (s_ours, stats["ols"].get("slope") or 0))
            check("recheck_ols_intercept", close(i_ours, stats["ols"].get("intercept"), 1e-8), "")
    # 4. 热图矩阵重算(抽样: 对角线应为 1, 对称)
    if stats.get("matrix_r"):
        R = stats["matrix_r"]
        k = len(R)
        ok_diag = all(close(R[i][i], 1.0) for i in range(k))
        check("recheck_heatmap_diag", ok_diag, "对角线应为 1")
        check("recheck_heatmap_sym", all(close(R[i][j], R[j][i]) for i in range(k) for j in range(k)),
              "矩阵应对称")
    # 5. 文件存在性
    for fmt in ("pdf", "png", "svg"):
        p = os.path.join(out_dir, "figure_%s.%s" % (fid, fmt))
        check("file_%s" % fmt, os.path.isfile(p), p)
    png_p = os.path.join(out_dir, "figure_%s.png" % fid)
    if os.path.isfile(png_p):
        info = png_info(png_p)
        dpi = info.get("dpi")
        check("png_dpi_ge_300", dpi is not None and dpi >= 300, info)
    pdf_p = os.path.join(out_dir, "figure_%s.pdf" % fid)
    if os.path.isfile(pdf_p):
        info = pdf_info(pdf_p)
        check("pdf_font_embedded", info.get("font_embedded_evidence"), info)
        v = fig_entry.get("venue") or {}
        w_pt = (v.get("width_mm") or 89) / 25.4 * 72
        h_pt = (v.get("height_mm") or 62) / 25.4 * 72
        ps = info.get("page_size_pt")
        check("pdf_page_size", ps and close(ps[0], w_pt, 0.01, 1.0) and close(ps[1], h_pt, 0.01, 1.0),
              "页面 %s vs 期望 %.1f x %.1f pt" % (ps, w_pt, h_pt))
    svg_p = os.path.join(out_dir, "figure_%s.svg" % fid)
    if os.path.isfile(svg_p):
        req = fig_entry.get("request") or {}
        needles = [str(v) for k, v in req.items() if k in ("x_label", "y_label") and v]
        info = svg_has_text(svg_p, needles)
        check("svg_axis_labels", not info.get("missing_labels"), info)
    return {"figure_id": fid, "pass": all(c["pass"] for c in checks), "checks": checks}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--result", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    result = json.load(open(args.result, "r", encoding="utf-8"))
    out_dir = os.path.dirname(os.path.abspath(args.result))
    figures = (result.get("figures") or {}).get("figures") or []
    per_fig = [check_figure(f, out_dir) for f in figures if f.get("status") == "delivered"]
    summary = {
        "figures_checked": len(per_fig),
        "all_pass": all(f["pass"] for f in per_fig),
        "figures": per_fig,
        "note": "独立纯 Python 重算(不依赖 numpy/scipy)与 pipeline 数值比对; 文件级检查覆盖 DPI/页面尺寸/字体嵌入/SVG 文本",
    }
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps({"figures_checked": len(per_fig), "all_pass": summary["all_pass"]}, ensure_ascii=False))
    return 0 if summary["all_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
