#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experience 22 prep: PSI narrative-card vs demographics-only contrast (80 ordinal items).

Builds (runtime, gitignored outputs/psi/):
  items.json   80 O-class items (BFI-2 Item1-60, OCB1-10, CWB1-10; options 1-5)
  gold.json    {(pid, col): reverse-coded human value}  pid = p000..p356
  plan.json    subject_ids (357) + pilot30 (seed 42) + 2 batches x 40 items/person
  cards_narrative.jsonl / cards_demo.jsonl   persona text per arm (identifiable -> NOT committed)
Committed aggregates (output/):
  human_stats.json  block coverage, value distributions, person-scalar mean/SD
  anchors.json      noise-floor anchors (item-split D2 / person-split D3,D4), B=200 seed 42

NO model calls here. PSI license: academic prior approval required (see README).
    python3 scripts/prepare.py [--psi PATH] [--bootstrap 200]
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bench4 import anchors as anch  # noqa: E402

DEMO = ["Gender", "Race", "English", "Age", "Weight", "Height"]
BLOCKS = {"BFI2": [f"Item{i}" for i in range(1, 61)],
          "OCB": [f"OCB{i}" for i in range(1, 11)],
          "CWB": [f"CWB{i}" for i in range(1, 11)]}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--psi", default=str(ROOT.parent.parent / "data/psi/PSI_dataset.json"))
    ap.add_argument("--bootstrap", type=int, default=200)
    ap.add_argument("--out", default=str(ROOT / "outputs/psi"))
    args = ap.parse_args(argv)
    recs = json.loads(Path(args.psi).read_text(encoding="utf-8"))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    items, gold = {}, {}
    pids = []
    for i, r in enumerate(recs):
        pid = f"p{i:03d}"
        pids.append(pid)
        for block, cols in BLOCKS.items():
            for c in cols:
                items[c] = {"cls": "O", "column": c, "options": ["1", "2", "3", "4", "5"],
                            "ordinal": True, "qid": c, "block": block}
                v = r.get(c)
                if v is not None and str(v).strip() != "":
                    gold[(pid, c)] = str(v).strip()
    (out / "items.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    (out / "gold.json").write_text(json.dumps({f"{p}|{c}": v for (p, c), v in gold.items()},
                                              ensure_ascii=False), encoding="utf-8")
    cols = list(items)
    plan = {"subject_ids": pids,
            "pilot30": pids[:30],
            "batches": {p: [cols[k:k + 40] for k in range(0, len(cols), 40)] for p in pids}}
    (out / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    # persona cards (identifiable open text -> runtime only)
    qkeys = [f"Q{i}" for i in range(1, 33)]
    for arm in ("narrative", "demo"):
        with (out / f"cards_{arm}.jsonl").open("w", encoding="utf-8") as f:
            for i, r in enumerate(recs):
                head = "\n".join(f"{k}: {r.get(k)}" for k in DEMO)
                if arm == "narrative":
                    body = "\n".join(f"Q{j}: {r.get(qkeys[j - 1]) or ''}" for j in range(1, 33))
                    text = head + "\n\nInterview responses:\n" + body
                else:
                    text = head
                f.write(json.dumps({"subject_id": f"p{i:03d}", "card_text": text},
                                   ensure_ascii=False) + "\n")
    # human-side aggregates + noise-floor anchors (committed, non-identifiable)
    stats = {"n_records": len(recs), "n_items": len(items), "blocks": {}}
    for block, cs in BLOCKS.items():
        vals = Counter(gold[(p, c)] for p in pids for c in cs if (p, c) in gold)
        scal = [np.mean([int(gold[(p, c)]) for c in cs if (p, c) in gold]) for p in pids]
        stats["blocks"][block] = {"n_items": len(cs),
                                  "value_counts": dict(sorted(vals.items())),
                                  "person_mean_mean": round(float(np.mean(scal)), 4),
                                  "person_mean_sd": round(float(np.std(scal, ddof=1)), 4)}
    gold_t = {tuple(k.split("|")): v for k, v in
              json.loads((out / "gold.json").read_text(encoding="utf-8")).items()}
    nz = anch.noise_floor(items, gold_t, pids, "O", B=args.bootstrap)
    stats["noise_floor"] = nz
    (ROOT / "output").mkdir(parents=True, exist_ok=True)
    (ROOT / "output/human_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1),
                                                 encoding="utf-8")
    (ROOT / "output/anchors.json").write_text(json.dumps({"O": nz}, ensure_ascii=False, indent=1),
                                              encoding="utf-8")
    print("prepared:", len(recs), "persons,", len(items), "items;",
          "noise D2 ci:", [round(x, 4) for x in nz["D2_r_ci"]],
          "tvd ci:", [round(x, 4) for x in nz["D3_tvd_ci"]])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())