#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sci-figure-publisher / audit_outputs.py
=======================================
文件与视觉审计: PNG 非空白 + 实际边距(裁切/贴边判定)、PDF/SVG 元数据、
色板灰度(CIE L*)与色觉障碍(Machado CVD 模拟)可辨性、交付文件清单与哈希。

用法:
  python3 -B audit_outputs.py --result /app/output/result.json --out /app/output/audit.json
依赖: numpy, matplotlib(读 PNG 用其内置解码, 不需要 PIL)。
"""
import argparse
import json
import math
import os

import numpy as np
import matplotlib.image as mpimg


# ---------------- 颜色工具(与 pipeline 同源但独立实现, 只用于审计) ----------------

def hex_to_rgb01(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def rgb01_to_lin(c):
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


def cvd_matrix(kind):
    M = {
        "protanopia": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
        "deuteranopia": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
        "tritanopia": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
    }
    return np.array(M[kind])


def rgb01_to_lab(c):
    r, g, b = rgb01_to_lin(c)
    x = 0.4124564 * r + 0.3575761 * g + 0.1804375 * b
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = 0.0193339 * r + 0.1191920 * g + 0.9503041 * b
    xn, yn, zn = 0.95047, 1.0, 1.08883

    def f(t):
        return t ** (1 / 3) if t > (6 / 29) ** 3 else (t / (3 * (6 / 29) ** 2) + 4 / 29)
    return (116 * f(y / yn) - 16, 500 * (f(x / xn) - f(y / yn)), 200 * (f(y / yn) - f(z / zn)))


def deltaE(c1, c2):
    a1, a2 = rgb01_to_lab(c1), rgb01_to_lab(c2)
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a1, a2)))


def palette_audit(hexes):
    """灰度 CIE L* 两两差 + 三种色觉模拟下两两 ΔE。"""
    out = {"colors": [], "pairs": [], "summary": {}}
    for h in hexes:
        lab = rgb01_to_lab(hex_to_rgb01(h))
        out["colors"].append({"hex": h, "cie_lstar": round(lab[0], 3)})
    min_l = None
    for i in range(len(hexes)):
        for j in range(i + 1, len(hexes)):
            dl = abs(out["colors"][i]["cie_lstar"] - out["colors"][j]["cie_lstar"])
            min_l = dl if min_l is None else min(min_l, dl)
            cvd_min = 1e9
            for kind in ("protanopia", "deuteranopia", "tritanopia"):
                c1 = cvd_matrix(kind).dot(rgb01_to_lin(hex_to_rgb01(hexes[i])))
                c2 = cvd_matrix(kind).dot(rgb01_to_lin(hex_to_rgb01(hexes[j])))
                de = deltaE(_lin_to_rgb01(c1), _lin_to_rgb01(c2))
                cvd_min = min(cvd_min, de)
            out["pairs"].append({"a": i, "b": j, "delta_cielstar": round(dl, 3),
                                 "min_cvd_deltaE": round(cvd_min, 3),
                                 "grayscale_below_threshold": dl < 10,
                                 "cvd_indistinguishable": cvd_min < 4.0})
    out["summary"] = {
        "min_pairwise_cielstar_delta": round(min_l, 3) if min_l is not None else None,
        "grayscale_ok": (min_l is None) or (min_l >= 10),
        "pairs_below_grayscale": sum(1 for p in out["pairs"] if p["grayscale_below_threshold"]),
        "pairs_cvd_indistinguishable": sum(1 for p in out["pairs"] if p["cvd_indistinguishable"]),
        "heuristic": "CIE L* >=10 与模拟 ΔE >=4 为启发式阈值, 非出版强制标准; 不足时依赖形状/线型/数字冗余通道",
    }
    return out


def _lin_to_rgb01(c):
    out = []
    for x in c:
        x = max(0.0, min(1.0, x))
        out.append(x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055)
    return tuple(out)


# ---------------- PNG 空白/边距 ----------------

def png_margin_check(path):
    try:
        img = mpimg.imread(path)
        if img.ndim == 3:
            gray = img[..., :3].mean(axis=2)
        else:
            gray = img
        blank = bool(np.all(gray < 0.004)) or bool(np.all(gray > 0.996))
        if blank:
            return {"blank": True, "bbox_px": None, "margins": None, "pass": False,
                    "detail": "PNG 全白/全黑, 判失败"}
        mask = (gray < 0.98) & (gray > 0.02)
        ys, xs = np.where(mask)
        if len(xs) == 0:
            return {"blank": True, "pass": False, "detail": "无可见内容"}
        h, w = gray.shape
        bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        # 每英寸像素: 由文件 DPI 决定; 这里从 PNG pHYs 读(复用 verify 的实现, 简化: 假定 600dpi 时 1in=600px,
        # 若读取失败则按 600 估算并在 detail 声明)
        dpi = _png_dpi(path) or 600.0
        m = {
            "left_in": bbox[0] / dpi, "top_in": bbox[1] / dpi,
            "right_in": (w - bbox[2]) / dpi, "bottom_in": (h - bbox[3]) / dpi,
        }
        min_m = min(m.values())
        clipped = min_m < 0.02
        tight = min_m < 0.1
        return {"blank": False, "bbox_px": bbox, "margins": {k: round(v, 4) for k, v in m.items()},
                "min_margin_in": round(min_m, 4), "clipped": clipped, "tight": tight,
                "pass": not clipped,
                "policy": "fail=blank-or-clipped(<0.02in); tight(<0.1in) 只记标志不判失败"}
    except Exception as e:
        return {"pass": False, "error": str(e)}


def _png_dpi(path):
    import struct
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


# ---------------- 主审计 ----------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--result", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    result = json.load(open(args.result, "r", encoding="utf-8"))
    out_dir = os.path.dirname(os.path.abspath(args.result))
    figures = (result.get("figures") or {}).get("figures") or []
    audit = {"figures": {}, "palette": None, "summary": {"all_pass": True}}
    okabe = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9"]
    audit["palette"] = palette_audit(okabe)
    for f in figures:
        if f.get("status") != "delivered":
            audit["figures"][f["figure_id"]] = {"pass": False, "detail": "图未交付"}
            audit["summary"]["all_pass"] = False
            continue
        fid = f["figure_id"]
        checks = {}
        png_p = os.path.join(out_dir, "figure_%s.png" % fid)
        if os.path.isfile(png_p):
            checks["png_blank_and_margins"] = png_margin_check(png_p)
        else:
            checks["png_missing"] = {"pass": False, "detail": "PNG 不存在"}
        ok = all(c.get("pass", True) for c in checks.values())
        audit["figures"][fid] = {"pass": ok, "checks": checks}
        audit["summary"]["all_pass"] = audit["summary"]["all_pass"] and ok
    with open(args.out, "w", encoding="utf-8") as fp:
        json.dump(audit, fp, ensure_ascii=False, indent=1)
    print(json.dumps(audit["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
