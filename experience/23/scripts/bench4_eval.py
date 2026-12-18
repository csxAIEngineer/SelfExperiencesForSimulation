#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23: evaluate ConceptTest results with OUR four-dimension benchmark (bench4).

The HumanSim official score (score.py) is within-person across-concepts. Our bench4 is
cross-person on a fixed item. This script bridges them: treat each (concept, question)
as an ITEM and each person as a subject, build gold/model dicts, and run bench4.compute
per question type. Because every concept shares the same questions, this measures whether
the simulator reproduces the CROSS-PERSON distribution/ranking of reactions to each concept.

Items are numeric scales -> cls "O" with numeric=True (span=max-min), so D1 uses exact +
1-MAE/span, D2 cross-person Pearson of per-person mean, D3 10-bin TVD, D4 SD-ratio/KS/energy.
Range gold (biscuit times_of_10) is collapsed to its midpoint for our estimators.

No human-retest anchor exists for ConceptTest, so we report raw dims + four_scores with
ceiling=1.0 (N/O convention) and DO NOT assign T1/T2 tiers (anchors absent).

    python3 scripts/bench4_eval.py --study biscuit-2022
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bench4.core import compute  # noqa: E402
from bench4.scores import four_scores  # noqa: E402


def mid(v):
    return (v["min"] + v["max"]) / 2 if isinstance(v, dict) else v


def build_items(rows):
    """One item per (concept, question); numeric scale metadata."""
    items = {}
    qmeta = {}
    for r in rows:
        for q in r["questions"]:
            qmeta[q["id"]] = q
        for s in r["stimuli"]:
            for q in r["questions"]:
                col = f"{s['id']}::{q['id']}"
                if q["type"] == "scale":
                    items[col] = {"cls": "O", "column": col, "options": None,
                                  "numeric": True, "span": float(q["max"] - q["min"]),
                                  "min": float(q["min"]), "qid": col}
                elif q["type"] == "choice":
                    items[col] = {"cls": "N", "column": col, "options": q["options"], "qid": col}
                # amount handled separately (logerr), not in bench4 O/N
    return items, qmeta


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--study", default="biscuit-2022")
    args = ap.parse_args(argv)
    rows = [json.loads(l) for l in (ROOT / "outputs" / args.study / "rows.jsonl").read_text(
        encoding="utf-8").splitlines() if l.strip()]
    items, qmeta = build_items(rows)
    pids = [r["id"] for r in rows]
    # gold
    gold = {}
    for r in rows:
        for resp in r["responses"]:
            for qid, v in resp["answers"].items():
                col = f"{resp['stimulus_id']}::{qid}"
                if col in items:
                    # keep range gold as {"min","max"} so bench4 uses HumanSim dist (0 inside range)
                    gold[(r["id"], col)] = v if isinstance(v, dict) else (str(mid(v)) if items[col].get("numeric") else str(v))
    # models
    resp_dir = ROOT / "output/responses"
    models = sorted({d.name.split("__")[0] for d in resp_dir.iterdir()
                     if d.is_dir() and d.name.endswith(f"__{args.study}")})
    out_rows = []
    for m in models:
        model = {}
        for pf in (resp_dir / f"{m}__{args.study}/people").glob("*.json"):
            rec = json.loads(pf.read_text(encoding="utf-8"))
            for sid, sheet in rec["answers"].items():
                for qid, v in sheet.items():
                    col = f"{sid}::{qid}"
                    if col in items:
                        model[(rec["id"], col)] = str(mid(v)) if items[col].get("numeric") else str(v)
        # evaluate per question (aggregate concepts of that question)
        for qid, q in qmeta.items():
            if q["type"] == "amount":
                continue
            cls = "O" if q["type"] == "scale" else "N"
            sub = {c: it for c, it in items.items() if c.endswith(f"::{qid}")}
            res = compute(sub, gold, model, pids, cls)
            if res is None:
                continue
            sc = four_scores(res["D1"]["micro"], res["D1"].get("chance", 0.0),
                             res["D2"]["pearson"], res["D3"]["mean_tvd"],
                             res["D4"]["sd_ratio"], cls, None, None, 1.0)
            out_rows.append({"model": m, "question": qid, "cls": cls,
                             "n_pairs": res["D1"]["n_pairs"],
                             "D1_exact": round(res["D1"]["micro"], 3),
                             "D1_1mae": round(res["D1"].get("one_minus_mae_over_span"), 3) if res["D1"].get("one_minus_mae_over_span") is not None else None,
                             "D2_r": round(res["D2"]["pearson"], 3) if res["D2"]["pearson"] is not None else None,
                             "D2_ci": [round(res["D2"]["ci_low"], 3), round(res["D2"]["ci_high"], 3)] if res["D2"]["ci_low"] is not None else None,
                             "D3_tvd": round(res["D3"]["mean_tvd"], 3) if res["D3"]["mean_tvd"] is not None else None,
                             "D4_sdr": round(res["D4"]["sd_ratio"], 3) if res["D4"]["sd_ratio"] is not None else None,
                             "S_D1": round(sc["S_D1"], 1) if sc["S_D1"] is not None else None,
                             "S_D2": round(sc["S_D2"], 1) if sc["S_D2"] is not None else None,
                             "S_D3": round(sc["S_D3"], 1) if sc["S_D3"] is not None else None,
                             "S_D4": round(sc["S_D4"], 1) if sc["S_D4"] is not None else None})
    out = ROOT / "output" / f"bench4__{args.study}.json"
    out.write_text(json.dumps(out_rows, ensure_ascii=False, indent=1), encoding="utf-8")
    # print primary question table
    prim = rows[0]["primary"]
    print(f"=== bench4 cross-person on ConceptTest {args.study} (primary={prim}) ===")
    print(f"{'model':24s} {'D1exact':>8s} {'1-MAE':>7s} {'D2_r':>7s} {'D2_CI':>15s} {'D3tvd':>7s} {'D4sdr':>7s} | {'S_D1':>5s} {'S_D2':>5s} {'S_D3':>5s} {'S_D4':>5s}")
    for r in out_rows:
        if r["question"] != prim:
            continue
        ci = f"[{r['D2_ci'][0]:+.2f},{r['D2_ci'][1]:+.2f}]" if r["D2_ci"] else "—"
        f = lambda v: "—" if v is None else f"{v:.3f}"
        print(f"{r['model']:24s} {f(r['D1_exact']):>8s} {f(r['D1_1mae']):>7s} {f(r['D2_r']):>7s} {ci:>15s} "
              f"{f(r['D3_tvd']):>7s} {f(r['D4_sdr']):>7s} | {r['S_D1']:5.1f} {r['S_D2'] if r['S_D2'] is not None else '—':>5} {r['S_D3']:5.1f} {r['S_D4'] if r['S_D4'] is not None else '—':>5}")
    print(f"\nwrote {out}  ({len(out_rows)} model×question rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())