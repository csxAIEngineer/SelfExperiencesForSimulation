#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23 prepare: load ConceptTest-ZH (HumanSim Bench) into local task files.

Reads external/humansim-bench/datasets/concept-test-zh/data/dev.jsonl and writes, per study:
  outputs/<study>/rows.jsonl      one row per person (profile + setting + questions + stimuli + gold)
  outputs/<study>/meta.json       study-level summary

The profile text IS the persona card (no rewriting). Gold answers are kept verbatim,
including range answers ({"min","max"}) for biscuit times_of_10.

    python3 scripts/prepare.py [--study biscuit-2022]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT.parent.parent / "external/humansim-bench/datasets/concept-test-zh/data/dev.jsonl"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--study", default="biscuit-2022")
    args = ap.parse_args(argv)
    rows = [json.loads(l) for l in SRC.read_text(encoding="utf-8").splitlines() if l.strip()]
    sel = [r for r in rows if r["study"] == args.study]
    out = ROOT / "outputs" / args.study
    out.mkdir(parents=True, exist_ok=True)
    with (out / "rows.jsonl").open("w", encoding="utf-8") as f:
        for r in sel:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    meta = {
        "study": args.study,
        "n_people": len(sel),
        "source": sel[0]["source"],
        "primary": sel[0]["primary"],
        "questions": sel[0]["questions"],
        "setting": sel[0]["setting"],
        "concept_ids": sorted({s["id"] for r in sel for s in r["stimuli"]}),
        "profile_chars": [len(r["profile"]) for r in sel],
        "concepts_per_person": [len(r["stimuli"]) for r in sel],
    }
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{args.study}: {len(sel)} people -> {out}/rows.jsonl")
    print(f"  primary={meta['primary']} concepts={meta['concept_ids']}")
    print(f"  profile chars min/max={min(meta['profile_chars'])}/{max(meta['profile_chars'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())