#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23: unified bench4 four-dim scores across all three ConceptTest studies.

Each (concept, question) is an item; each person a subject. Class by question type:
scale->O, choice->N, amount->A. Reports S_D1..S_D4 per model x study x question,
plus a primary-question summary table. No retest anchor -> no tier (S_D2 ceiling=1.0).

    python3 scripts/bench4_all.py
"""
from __future__ import annotations
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bench4.core import compute  # noqa: E402
from bench4.scores import four_scores  # noqa: E402

STUDIES = ["biscuit-2022", "toothpaste-2025", "phone-2024"]
MODELS = ["deepseek-flash", "deepseek-v4-flash", "gemini-3.8-flash", "gemini-3.5-flash",
          "gemini-3.5-flash-lite", "claude-opus-5-5", "MiniMax-M3.1-Flash", "gpt-6.1-terra", "atypica-persona-1"]


def build(study):
    rows = [json.loads(l) for l in (ROOT / f"outputs/{study}/rows.jsonl").read_text(
        encoding="utf-8").splitlines() if l.strip()]
    pids = [r["id"] for r in rows]
    qmeta = {q["id"]: q for q in rows[0]["questions"]}
    concepts = sorted({s["id"] for r in rows for s in r["stimuli"]})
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
                    gold[(r["id"], col)] = v if isinstance(v, dict) else str(v)
    return rows, pids, qmeta, items, gold


def main():
    out = []
    for study in STUDIES:
        rows, pids, qmeta, items, gold = build(study)
        prim = rows[0]["primary"]
        for m in MODELS:
            model = {}
            pdir = ROOT / f"output/responses/{m}__{study}/people"
            if not pdir.is_dir():
                continue
            for pf in pdir.glob("*.json"):
                rec = json.loads(pf.read_text(encoding="utf-8"))
                for sid, sheet in rec["answers"].items():
                    for qid, v in sheet.items():
                        col = f"{sid}::{qid}"
                        if col in items:
                            model[(rec["id"], col)] = v if isinstance(v, dict) else str(v)
            for qid, q in qmeta.items():
                cls = {"scale": "O", "choice": "N", "amount": "A"}[q["type"]]
                sub = {c: it for c, it in items.items() if c.endswith(f"::{qid}")}
                res = compute(sub, gold, model, pids, cls)
                if res is None:
                    continue
                le = res["D1"].get("mean_logerr")
                mn = (res["D1"]["amount_mae"] / res["D1"]["amount_span"]) if res["D1"].get("amount_mae") is not None else None
                sc = four_scores(res["D1"]["micro"], res["D1"].get("chance", 0.0),
                                 res["D2"]["pearson"], res["D3"]["mean_tvd"],
                                 res["D4"]["sd_ratio"], cls, None, None, 1.0, logerr=le, mae_norm=mn)
                r2 = res["D2"]["pearson"]
                out.append({"study": study, "model": m, "question": qid, "cls": cls,
                            "primary": qid == prim, "n_pairs": res["D1"]["n_pairs"],
                            "S_D1": round(sc["S_D1"], 1) if sc["S_D1"] is not None else None,
                            "S_D2": round(100 * max(0, min(1, r2)), 1) if r2 is not None else None,
                            "S_D3": round(sc["S_D3"], 1) if sc["S_D3"] is not None else None,
                            "S_D4": round(sc["S_D4"], 1) if sc["S_D4"] is not None else None,
                            "D2_r": round(r2, 3) if r2 is not None else None,
                            "D4_sdr": round(res["D4"]["sd_ratio"], 3) if res["D4"]["sd_ratio"] is not None else None})
    (ROOT / "output/bench4_all.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    # primary summary table
    print("=== 各研究 primary 题的四维分数（cross-person, 无锚不判tier, S_D2 ceiling=1.0）===")
    print(f"{'study':16s} {'model':22s} {'S_D1':>6s} {'S_D2':>6s} {'S_D3':>6s} {'S_D4':>6s} | {'D2_r':>7s} {'SD比':>6s}")
    for r in out:
        if not r["primary"]:
            continue
        f = lambda v: "—" if v is None else f"{v:.1f}"
        print(f"{r['study']:16s} {r['model']:22s} {f(r['S_D1']):>6s} {f(r['S_D2']):>6s} {f(r['S_D3']):>6s} {f(r['S_D4']):>6s} | "
              f"{r['D2_r'] if r['D2_r'] is not None else '—':>7} {r['D4_sdr'] if r['D4_sdr'] is not None else '—':>6}")
    print(f"\nwrote output/bench4_all.json ({len(out)} rows)")


if __name__ == "__main__":
    main()