#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23 score: HumanSim ConceptTest metrics (port of harness score.py).

Per person, on the primary question unless noted:
  reward      mean over stimuli of 1 - dist(pred, real)/span; missing/unreadable = 0.
              A real range answer {"min","max"} counts as 0 distance inside the range.
  mae_<q>     scale: mean absolute distance over answered stimuli (question's own units)
  hit_<q>     choice: share of answered stimuli where choice == real
  logerr_<q>  amount: mean |ln(pred/real)|
  top_hit     1 if predicted-highest stimulus is one the person rated highest (ties count)
  rank_corr   Spearman across stimuli on primary (left out if either side flat or any unanswered)
  answered    share of stimuli with a readable primary answer

Aggregated per study: mean +/- SE over people. Never averaged across studies.

    python3 scripts/score.py --model deepseek-v4-flash --study biscuit-2022
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_val(q, v):
    if q["type"] == "choice":
        return v if v in q["options"] else None
    # range prediction (model fills a bucket like the human sheet) -> use midpoint as the point value
    if isinstance(v, dict) and "min" in v and "max" in v:
        try:
            x = (float(v["min"]) + float(v["max"])) / 2
        except (TypeError, ValueError):
            return None
        return x if q["min"] <= x <= q["max"] else None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    if math.isnan(x):
        return None
    if q["type"] == "amount":
        return x if x > 0 else None
    return x if q["min"] <= x <= q["max"] else None


def dist(p, g):
    # both may be ranges; if prediction is a range, distance between intervals (0 if overlap)
    if isinstance(p, dict) and isinstance(g, dict):
        return max(g["min"] - p["max"], 0, p["min"] - g["max"])
    if isinstance(p, dict):
        p = (p["min"] + p["max"]) / 2
    if isinstance(g, dict):
        return max(g["min"] - p, 0, p - g["max"])
    return abs(p - g)


def point(g):
    return (g["min"] + g["max"]) / 2 if isinstance(g, dict) else g


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    va = sum((x - ma) ** 2 for x in ra)
    vb = sum((y - mb) ** 2 for y in rb)
    if not va or not vb:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / (va * vb) ** 0.5


def score_person(row, answers):
    questions = {q["id"]: q for q in row["questions"]}
    primary = row["primary"]
    real = {resp["stimulus_id"]: resp["answers"] for resp in row["responses"]}
    pred = {}
    for sid in real:
        a = answers.get(sid)
        if isinstance(a, dict):
            pred[sid] = {qid: x for qid, q in questions.items()
                         if (x := read_val(q, a.get(qid))) is not None}
    ids = list(real)
    pq = questions[primary]
    span = pq["max"] - pq["min"]
    got = [s for s in ids if primary in pred.get(s, {}) and primary in real[s]]
    scored = [s for s in ids if primary in real[s]]
    res = {
        "reward": sum(1 - dist(pred[s][primary], real[s][primary]) / span for s in got) / len(scored) if scored else None,
        "answered": len(got) / len(scored) if scored else None,
    }
    for qid, q in questions.items():
        both = [s for s in ids if qid in pred.get(s, {}) and qid in real[s]]
        if not both:
            continue
        if q["type"] == "scale":
            res[f"mae_{qid}"] = sum(dist(pred[s][qid], real[s][qid]) for s in both) / len(both)
        elif q["type"] == "choice":
            res[f"hit_{qid}"] = sum(pred[s][qid] == real[s][qid] for s in both) / len(both)
        elif q["type"] == "amount":
            res[f"logerr_{qid}"] = sum(abs(math.log(pred[s][qid] / real[s][qid])) for s in both) / len(both)
    if scored and len(got) == len(scored):
        pl = [pred[s][primary] for s in scored]
        gl = [point(real[s][primary]) for s in scored]
        top = max(range(len(scored)), key=lambda i: pl[i])
        res["top_hit"] = 1.0 if gl[top] == max(gl) else 0.0
        res["rank_corr"] = spearman(pl, gl)
    return {k: v for k, v in res.items() if v is not None}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", default="deepseek-v4-flash")
    ap.add_argument("--study", default="biscuit-2022")
    args = ap.parse_args(argv)
    rows = {r["id"]: r for r in (json.loads(l) for l in
            (ROOT / "outputs" / args.study / "rows.jsonl").read_text(encoding="utf-8").splitlines() if l.strip())}
    pdir = ROOT / "output/responses" / f"{args.model}__{args.study}/people"
    per = {}
    for pf in sorted(pdir.glob("*.json")):
        rec = json.loads(pf.read_text(encoding="utf-8"))
        per[rec["id"]] = score_person(rows[rec["id"]], rec["answers"])
    # aggregate
    keys = sorted({k for v in per.values() for k in v})
    agg = {}
    for k in keys:
        vals = [v[k] for v in per.values() if k in v]
        se = statistics.stdev(vals) / len(vals) ** 0.5 if len(vals) > 1 else 0.0
        agg[k] = {"mean": statistics.mean(vals), "se": se, "n": len(vals)}
    out = ROOT / "output" / f"scores__{args.model}__{args.study}.json"
    out.write_text(json.dumps({"model": args.model, "study": args.study,
                               "aggregate": agg, "per_person": per}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"=== {args.model} / {args.study}  (n={len(per)}) ===")
    for k in keys:
        a = agg[k]
        print(f"  {k:18s} {a['mean']:.3f} ± {a['se']:.3f}  (n={a['n']})")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())