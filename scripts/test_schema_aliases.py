#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sci-figure-publisher / test_schema_aliases.py
=============================================
schema 归一单测（纯内存，不需要文件系统数据）:
  - purpose / error_bar / format / variables 别名与大小写
  - output_contract list -> dict
  - venue 字符串 -> dict
  - dictionary / data 别名
  - data_dictionary 值/列表形态
  - remap_request_columns: 空白/大小写差异对齐真实列名; 带尾随空格的合法列名不被改写

用法: python3 -B scripts/test_schema_aliases.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pipeline as P  # noqa: E402


def main():
    case = {
        "case_id": "ALIAS-TEST",
        "output_contract": ["figures", "evidence_map"],
        "venue": "double_column",
        "dictionary": {"g": "Group", "v": {"label": "Value", "unit": "u", "type": "continuous"}},
        "data": {"rows": [{"g": "a", "v": 1}], "columns": ["g", "v"]},
        "figures": [
            {"figure_id": "F1", "purpose": "Compare", "x": "g", "y": "v",
             "error_bar": "STD", "format": "PDF, png", "significance": "true",
             "variables": "g,v", "width_mm": "89", "panel": " A ",
             "title": "  T  "},
            {"figure_id": "F2", "purpose": "heatmap", "variables": ["g", "v"]},
        ],
    }
    out, notes = P.normalize_case(case)
    assert out["output_contract"] == {"figures": "contract field", "evidence_map": "contract field"}, out["output_contract"]
    assert out["venue"] == {"name": "double_column"}, out["venue"]
    assert isinstance(out["dataset"], dict) and out["dataset"]["rows"]
    assert out["data_dictionary"]["g"] == {"label": "Group"}
    assert out["data_dictionary"]["v"]["label"] == "Value"
    r1, r2 = out["figure_requests"]
    assert r1["purpose"] == "comparison", r1["purpose"]
    assert r1["error_bar"] == "sd", r1["error_bar"]
    assert r1["significance"] is True
    assert r1["format"] == ["pdf", "png"], r1["format"]
    assert r1["variables"] == ["g", "v"], r1["variables"]
    assert r1["width_mm"] == 89.0
    assert r1["panel"] == "A" and r1["title"] == "T"
    assert r2["purpose"] == "correlation_heatmap", r2["purpose"]

    # remap_request_columns: 空白/大小写差异 -> 真实列名
    reqs = [{"x": "G", "y": "v ", "variables": ["g ", "V"]}]
    P.remap_request_columns(reqs, ["g", "v"])
    assert reqs[0]["x"] == "g" and reqs[0]["y"] == "v"
    assert reqs[0]["variables"] == ["g", "v"]
    # 真实列名带尾随空格时, 不改写
    reqs2 = [{"x": "g", "y": "v "}]
    P.remap_request_columns(reqs2, ["g", "v "])
    assert reqs2[0]["y"] == "v ", repr(reqs2[0]["y"])
    # 无法匹配的列名保持原样(不猜测)
    reqs3 = [{"x": "nope"}]
    P.remap_request_columns(reqs3, ["g", "v"])
    assert reqs3[0]["x"] == "nope"
    print("schema alias tests: PASS (notes=%d)" % len(notes))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
