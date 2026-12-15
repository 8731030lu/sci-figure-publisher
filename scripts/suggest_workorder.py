#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
sci-figure-publisher / suggest_workorder.py
===========================================
案例只有自然语言任务而缺 figure_requests 时, 用确定性关键词路由生成工作工单
(写回 case.json 的 figure_requests), 全部假设逐条记录到 workorder_assumptions,
供 Agent 复核后交给 pipeline; 绝不盲用。

用法:
  python3 -B suggest_workorder.py --case /input/case.json --out /app/work/case.json
"""
import argparse
import json
import os
import re

# purpose 关键词 -> 图型
KEYWORD_ROUTES = [
    ("correlation_heatmap", ["热图", "相关矩阵", "全部变量", "变量间相关", "heatmap", "correlation matrix", "全部特征"]),
    ("comparison", ["比较", "差异", "组间", "各组", "不同类", "compare", "difference", "between groups", "across species", "各类别"]),
    ("correlation", ["相关", "关联", "关系", "correlat", "relation", "scatter", "散点"]),
    ("trend", ["趋势", "随时间", "时间序列", "变化", "trend", "time series", "over time", "年龄", "随.*增长"]),
    ("distribution", ["分布", "histogram", "直方", "distribut"]),
    ("composition", ["构成", "占比", "比例", "组成", "composit", "proportion"]),
    ("category_count", ["计数", "频数", "count", "数量"]),
]


def pick_columns(dictionary, kind):
    cols = []
    for k, v in dictionary.items():
        t = (v or {}).get("type")
        if kind == "categorical" and t == "categorical":
            cols.append(k)
        elif kind == "continuous" and t in ("continuous", "numeric"):
            cols.append(k)
    return cols


def suggest(case):
    task = str(case.get("task_instruction") or "")
    dictionary = case.get("data_dictionary") or {}
    requests = []
    assumptions = []
    purpose = None
    for p, kws in KEYWORD_ROUTES:
        if any(k.lower() in task.lower() for k in kws):
            purpose = p
            assumptions.append("任务文本命中关键词路由 purpose=%s" % p)
            break
    if purpose is None:
        purpose = "correlation"
        assumptions.append("任务文本无已知关键词, 默认 purpose=correlation(保守选择, 请复核)")

    cont = pick_columns(dictionary, "continuous")
    cat = pick_columns(dictionary, "categorical")
    if purpose == "correlation_heatmap":
        if len(cont) >= 2:
            requests.append({"figure_id": "F1", "purpose": "correlation_heatmap",
                             "variables": cont, "panel": "A",
                             "title": "全部连续变量的成对 Pearson 相关热图"})
            assumptions.append("variables=%s (数据字典全部连续列)" % cont)
        else:
            assumptions.append("连续列不足 2, 无法出热图")
    elif purpose == "comparison":
        x = cat[0] if cat else None
        y = cont[0] if cont else None
        if x and y:
            requests.append({"figure_id": "F1", "purpose": "comparison", "x": x, "y": y,
                             "panel": "A", "title": "%s 各组 %s 比较" % (x, y)})
            assumptions.append("x=%s(首个分类列), y=%s(首个连续列); 未指定误差线, 默认按样本量展示原始点" % (x, y))
        else:
            assumptions.append("缺分类或连续列, 无法出比较图")
    elif purpose == "correlation":
        if len(cont) >= 2:
            x, y = cont[0], cont[1]
            req = {"figure_id": "F1", "purpose": "correlation", "x": x, "y": y, "panel": "A",
                   "title": "%s 与 %s 的关系" % (x, y)}
            if cat:
                req["group"] = cat[0]
                assumptions.append("group=%s(首个分类列), fit_group 默认 false(总体拟合)" % cat[0])
            requests.append(req)
            assumptions.append("x=%s, y=%s(前两个连续列)" % (x, y))
    elif purpose == "trend":
        x = cont[0] if cont else None
        y = cont[1] if len(cont) > 1 else cont[0]
        if x and y:
            requests.append({"figure_id": "F1", "purpose": "trend", "x": x, "y": y, "panel": "A",
                             "title": "%s 随 %s 的变化" % (y, x)})
            assumptions.append("x=%s, y=%s(按前两个连续列; 若 x 应为时间列请手工修正)" % (x, y))
    elif purpose == "distribution":
        y = cont[0] if cont else None
        if y:
            req = {"figure_id": "F1", "purpose": "distribution", "x": y, "panel": "A",
                   "title": "%s 的分布" % y}
            if cat:
                req["group"] = cat[0]
            requests.append(req)
    elif purpose == "composition":
        x = cat[0] if cat else None
        y = cont[0] if cont else None
        if x and y:
            requests.append({"figure_id": "F1", "purpose": "composition", "x": x, "y": y, "panel": "A",
                             "title": "%s 构成" % x})
    elif purpose == "category_count":
        x = cat[0] if cat else None
        if x:
            requests.append({"figure_id": "F1", "purpose": "category_count", "x": x, "panel": "A",
                             "title": "%s 频数" % x})
    case_out = dict(case)
    case_out["figure_requests"] = requests
    case_out["workorder_assumptions"] = assumptions
    return case_out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    case = json.load(open(args.case, "r", encoding="utf-8"))
    out_case = suggest(case)
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(out_case, f, ensure_ascii=False, indent=1)
    print(json.dumps({"figure_requests": out_case["figure_requests"],
                      "assumptions": out_case["workorder_assumptions"]},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
