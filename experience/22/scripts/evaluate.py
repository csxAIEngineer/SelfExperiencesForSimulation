#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experience 22 evaluate: four-dim benchmark + gate v2 on PSI 80 ordinal items.

Reads outputs/psi/{items,gold}.json + output/responses/<storage>/responses.jsonl,
uses committed output/anchors.json (noise floor). Also emits human-vs-human baseline.
    python3 scripts/evaluate.py [--storages qwen4-max__narrative ...]
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bench4.core import compute  # noqa: E402
from bench4.scores import four_scores, tiers  # noqa: E402


def load_gold(pre):
    return {tuple(k.split("|")): v for k, v in
            json.loads((pre / "gold.json").read_text(encoding="utf-8")).items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--storages", nargs="*", default=None)
    args = ap.parse_args(argv)
    pre = ROOT / "outputs/psi"
    items = json.loads((pre / "items.json").read_text(encoding="utf-8"))
    gold = load_gold(pre)
    pids = json.loads((pre / "plan.json").read_text(encoding="utf-8"))["subject_ids"]
    anchors = json.loads((ROOT / "output/anchors.json").read_text(encoding="utf-8"))
    out = ROOT / "outputs/benchmark4"
    out.mkdir(parents=True, exist_ok=True)
    storages = args.storages or [d.name for d in sorted((ROOT / "output/responses").iterdir())
                                 if d.is_dir()] if (ROOT / "output/responses").is_dir() else []
    rows = []
    targets = [("human", gold)]
    for st in storages:
        md = {}
        for line in (ROOT / "output/responses" / st / "responses.jsonl").read_text(
                encoding="utf-8").splitlines():
            r = json.loads(line)
            for c, v in (r.get("csv_values") or {}).items():
                md[(r["subject_id"], c)] = v
        targets.append((st, md))
    for name, md in targets:
        res = compute(items, gold, md, pids, "O")
        if res is None:
            print(f"{name}: no scorable pairs")
            continue
        res.pop("_scalars"), res.pop("_pairs"), res.pop("_cols"), res.pop("_shares")
        res["scores"] = four_scores(res["D1"]["micro"], res["D1"].get("chance", 0.2),
                                    res["D2"]["pearson"], res["D3"]["mean_tvd"],
                                    res["D4"]["sd_ratio"], "O", None, anchors.get("O"), 1.0)
        res["tiers"] = tiers(res, anchors.get("O"), "O")
        (out / f"profile__22__{name}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1),
                                                       encoding="utf-8")
        sc, ti = res["scores"], res["tiers"]
        f = lambda v: "None" if v is None else f"{v:.1f}"
        print(f"{name:28s} D1={f(res['D1']['micro'])} r={f(res['D2']['pearson'])} "
              f"tvd={f(res['D3']['mean_tvd'])} sd={f(res['D4']['sd_ratio'])} "
              f"| S=({f(sc['S_D1'])},{f(sc['S_D2'])},{f(sc['S_D3'])},{f(sc['S_D4'])}) "
              f"tier={ti['tier']}")
        rows.append({"storage": name, "S_D1": sc["S_D1"], "S_D2": sc["S_D2"],
                     "S_D3": sc["S_D3"], "S_D4": sc["S_D4"],
                     "T1": ti["T1"], "T2": ti["T2"], "tier": ti["tier"]})
    if rows:
        with (out / "summary.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())