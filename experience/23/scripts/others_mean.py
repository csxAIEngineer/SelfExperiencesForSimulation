#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23 reference line: others-mean (no profile), the HumanSim oracle baseline.

For each person, predict every concept's answer as the mean of the OTHER people in the
same study who answered that concept+question (scale/amount: mean; choice: mode).
This knows the concepts but not the person -> ranks concepts identically for everyone.
A simulator must beat this on rank_corr to show it read the person.

    python3 scripts/others_mean.py --study biscuit-2022
"""
from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT / "scripts"))
from score import score_person  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--study", default="biscuit-2022")
    args = ap.parse_args(argv)
    rows = [json.loads(l) for l in (ROOT / "outputs" / args.study / "rows.jsonl").read_text(
        encoding="utf-8").splitlines() if l.strip()]
    questions = {q["id"]: q for q in rows[0]["questions"]}
    # collect real answers per (concept, question) across people
    pool = defaultdict(list)
    for r in rows:
        for resp in r["responses"]:
            for qid, v in resp["answers"].items():
                pool[(resp["stimulus_id"], qid)].append((r["id"], v))
    per = {}
    for r in rows:
        pred = {}
        for resp in r["responses"]:
            sid = resp["stimulus_id"]
            sheet = {}
            for qid, q in questions.items():
                others = [v for (pid, v) in pool[(sid, qid)] if pid != r["id"]]
                if not others:
                    continue
                if q["type"] == "choice":
                    sheet[qid] = Counter(others).most_common(1)[0][0]
                else:
                    nums = [(v["min"] + v["max"]) / 2 if isinstance(v, dict) else v for v in others]
                    m = statistics.mean(nums)
                    sheet[qid] = round(m) if q.get("step", 1) == 1 and q["type"] == "scale" else m
            pred[sid] = sheet
        per[r["id"]] = score_person(r, pred)
    keys = sorted({k for v in per.values() for k in v})
    agg = {}
    for k in keys:
        vals = [v[k] for v in per.values() if k in v]
        se = statistics.stdev(vals) / len(vals) ** 0.5 if len(vals) > 1 else 0.0
        agg[k] = {"mean": statistics.mean(vals), "se": se, "n": len(vals)}
    out = ROOT / "output" / f"scores__others-mean__{args.study}.json"
    out.write_text(json.dumps({"model": "others-mean", "study": args.study,
                               "aggregate": agg, "per_person": per}, ensure_ascii=False, indent=1),
                   encoding="utf-8")
    print(f"=== others-mean / {args.study}  (n={len(per)}) ===")
    for k in keys:
        a = agg[k]
        print(f"  {k:18s} {a['mean']:.3f} ± {a['se']:.3f}  (n={a['n']})")
    print(f"\nwrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())