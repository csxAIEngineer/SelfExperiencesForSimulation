#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23: bench4 evaluation for toothpaste-2025 (score=O, would_try=N, price=A).

price_120g is a free positive number (amount) -> new class "A":
  D1 = exp(-mean|ln(pred/real)|)  (ratio accuracy, 1.0=perfect)
  D2 = cross-person Pearson of per-person mean log-price
  D3 = TVD on log-scale bins
  D4 = SD-ratio/KS/energy of log-price person scalars
No human-retest anchor -> no tier; S_D2 ceiling=1.0 for readability only.

    python3 scripts/bench4_toothpaste.py
"""
from __future__ import annotations
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bench4.core import compute  # noqa: E402
from bench4.scores import four_scores  # noqa: E402


def main():
    rows = [json.loads(l) for l in (ROOT / "outputs/toothpaste-2025/rows.jsonl").read_text(
        encoding="utf-8").splitlines() if l.strip()]
    pids = [r["id"] for r in rows]
    concepts = sorted({s["id"] for r in rows for s in r["stimuli"]})
    qmeta = {q["id"]: q for q in rows[0]["questions"]}
    # items: one per (concept, question)
    items = {}
    for c in concepts:
        for qid, q in qmeta.items():
            col = f"{c}::{qid}"
            if q["type"] == "scale":
                items[col] = {"cls": "O", "column": col, "options": None, "numeric": True,
                              "span": float(q["max"] - q["min"]), "min": float(q["min"]), "qid": col}
            elif q["type"] == "choice":
                items[col] = {"cls": "N", "column": col, "options": q["options"], "qid": col}
            elif q["type"] == "amount":
                items[col] = {"cls": "A", "column": col, "amount": True, "qid": col}
    gold = {}
    for r in rows:
        for resp in r["responses"]:
            for qid, v in resp["answers"].items():
                col = f"{resp['stimulus_id']}::{qid}"
                if col in items:
                    gold[(r["id"], col)] = str(v)
    models = sorted({d.name.split("__")[0] for d in (ROOT / "output/responses").iterdir()
                     if d.is_dir() and d.name.endswith("__toothpaste-2025")})
    out = []
    for m in models:
        model = {}
        for pf in (ROOT / f"output/responses/{m}__toothpaste-2025/people").glob("*.json"):
            rec = json.loads(pf.read_text(encoding="utf-8"))
            for sid, sheet in rec["answers"].items():
                for qid, v in sheet.items():
                    col = f"{sid}::{qid}"
                    if col in items:
                        model[(rec["id"], col)] = str(v)
        for qid, q in qmeta.items():
            cls = {"scale": "O", "choice": "N", "amount": "A"}[q["type"]]
            sub = {c: it for c, it in items.items() if c.endswith(f"::{qid}")}
            res = compute(sub, gold, model, pids, cls)
            if res is None:
                continue
            le = res["D1"].get("mean_logerr")
            mae_norm = (res["D1"]["amount_mae"] / res["D1"]["amount_span"]) if res["D1"].get("amount_mae") is not None else None
            sc = four_scores(res["D1"]["micro"], res["D1"].get("chance", 0.0),
                             res["D2"]["pearson"], res["D3"]["mean_tvd"],
                             res["D4"]["sd_ratio"], cls, None, None, 1.0, logerr=le, mae_norm=mae_norm)
            out.append({"model": m, "question": qid, "cls": cls,
                        "n_pairs": res["D1"]["n_pairs"],
                        "D1_exact": round(res["D1"]["micro"], 3),
                        "amount_mae": round(res["D1"]["amount_mae"], 2) if res["D1"].get("amount_mae") is not None else None,
                        "mae_norm": round(mae_norm, 3) if mae_norm is not None else None,
                        "logerr": round(le, 3) if le is not None else None,
                        "exp_neg_logerr": round(res["D1"].get("exp_neg_logerr"), 3) if res["D1"].get("exp_neg_logerr") is not None else None,
                        "D2_r": round(res["D2"]["pearson"], 3) if res["D2"]["pearson"] is not None else None,
                        "D2_ci": [round(res["D2"]["ci_low"], 3), round(res["D2"]["ci_high"], 3)] if res["D2"]["ci_low"] is not None else None,
                        "D3_tvd": round(res["D3"]["mean_tvd"], 3) if res["D3"]["mean_tvd"] is not None else None,
                        "D4_sdr": round(res["D4"]["sd_ratio"], 3) if res["D4"]["sd_ratio"] is not None else None,
                        "S_D1": round(sc["S_D1"], 1) if sc["S_D1"] is not None else None,
                        "S_D2": round(100 * max(0, min(1, res["D2"]["pearson"])), 1) if res["D2"]["pearson"] is not None else None,
                        "S_D3": round(sc["S_D3"], 1) if sc["S_D3"] is not None else None,
                        "S_D4": round(sc["S_D4"], 1) if sc["S_D4"] is not None else None})
    (ROOT / "output/bench4__toothpaste-2025.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for qid in qmeta:
        print(f"\n=== {qid} ({ {'scale':'O','choice':'N','amount':'A'}[qmeta[qid]['type']] }) ===")
        print(f"{'model':22s} {'S_D1':>6s} {'S_D2':>6s} {'S_D3':>6s} {'S_D4':>6s} | {'MAE元':>7s} {'logerr':>7s} {'D2_r':>7s} {'SD比':>6s}")
        for r in out:
            if r["question"] != qid:
                continue
            f = lambda v: "—" if v is None else f"{v:.1f}"
            lg = f"{r['logerr']:.3f}" if r['logerr'] is not None else "—"
            ma = f"{r['amount_mae']:.2f}" if r.get('amount_mae') is not None else "—"
            print(f"{r['model']:22s} {f(r['S_D1']):>6s} {f(r['S_D2']):>6s} {f(r['S_D3']):>6s} {f(r['S_D4']):>6s} | "
                  f"{ma:>7s} {lg:>7s} {r['D2_r'] if r['D2_r'] is not None else '—':>7} {r['D4_sdr'] if r['D4_sdr'] is not None else '—':>6}")
    print(f"\nwrote output/bench4__toothpaste-2025.json ({len(out)} rows)")


if __name__ == "__main__":
    main()