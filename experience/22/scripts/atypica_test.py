#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atypica Simulation API test on PSI (experiment 22).

Drives one moderated `interview` session per PSI participant and asks BFI-2
statements. The Simulation API is NOT a chat completion: the caller supplies
format/goal/guide/personas/tools/items and loops turns until `end_simulation`;
answers come back machine-coded via a caller-defined `rate` action (1-5).

    python3 scripts/atypica_test.py --arm narrative --persons 10 --items 0 --workers 4

`--items 0` = all 60 BFI-2 items. Reads ATYPICA_API_KEY from experience/22/.env.
Transcripts -> outputs/atypica/ (gitignored; contains identifiable text).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def bfi_ids(items):
    return sorted((c for c in items if c.startswith("Item")), key=lambda c: int(c[4:]))


def run_one(pid, cards, gold, stimuli, cols, guide, goal, tools, key, args, out_dir):
    from atypica_api import run_session
    print(f"\n===== {pid} ({args.arm} card, {len(cols)} items) =====", flush=True)
    items, ratings, usage = run_session(
        profile_personas=[{"name": pid, "profile": cards[pid]}],
        goal=goal, guide=guide, tools=tools,
        opening_stimulus=("A quiet online session. The interviewer and the participant are "
                          "alone. The interviewer will read personality statements aloud, one at "
                          "a time, and the participant answers as themselves."),
        key=key, max_turns=args.max_turns)
    (out_dir / f"{args.arm}__{pid}.json").write_text(
        json.dumps({"pid": pid, "arm": args.arm, "items": items,
                    "ratings": ratings, "usage": usage}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    seen, got, dups = set(), {}, []
    for r in ratings:
        if r.get("persona") != pid:
            continue
        if r["item_id"] in seen:
            dups.append(r["item_id"])
            continue
        seen.add(r["item_id"])
        got[r["item_id"]] = r["score"]
    print(f"  -> {len(got)}/{len(cols)} ratings, turns={usage['turns']} "
          f"cost=${usage['cost']:.4f} dups={dups or 'none'}", flush=True)
    return {"pid": pid, "ratings": got, "dups": dups, "usage": usage}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--arm", choices=["narrative", "demo"], default="narrative")
    ap.add_argument("--persons", type=int, default=2)
    ap.add_argument("--items", type=int, default=5, help="0 = all 60 BFI-2 items")
    ap.add_argument("--max-turns", type=int, default=80)
    ap.add_argument("--workers", type=int, default=1,
                    help="concurrent sessions (independent per person)")
    args = ap.parse_args(argv)

    from atypica_api import api_key

    pre = ROOT / "outputs/psi"
    cards = {json.loads(l)["subject_id"]: json.loads(l)["card_text"]
             for l in (pre / f"cards_{args.arm}.jsonl").read_text(encoding="utf-8").splitlines()}
    gold = json.loads((pre / "gold.json").read_text(encoding="utf-8"))
    stimuli = json.loads((ROOT / "config/stimuli.json").read_text(encoding="utf-8"))
    items_meta = json.loads((pre / "items.json").read_text(encoding="utf-8"))
    plan = json.loads((pre / "plan.json").read_text(encoding="utf-8"))
    pids = plan["pilot30"][: args.persons]
    all_ids = bfi_ids(items_meta)
    cols = all_ids if args.items == 0 else all_ids[: args.items]
    key = api_key(ROOT / ".env")

    tools = [{"type": "think"}, {"type": "say"},
             {"type": "action", "name": "rate",
              "description": "Record this person's self-rating for one inventory statement",
              "parameters": {"type": "object", "required": ["item_id", "score"],
                             "properties": {
                                 "item_id": {"type": "string", "enum": cols},
                                 "score": {"type": "integer", "minimum": 1, "maximum": 5}}}}]
    guide = ("Read the following personality statements to the participant, one at a time, in the "
             "order given. ALWAYS say the item_id out loud together with the statement, in the form "
             "'<item_id>: <statement>'. The participant must then record their agreement with the "
             "`rate` action using THAT SAME item_id and an integer score 1-5 (1 = disagree strongly, "
             "5 = agree strongly). Each item_id is recorded exactly once; never record an item_id "
             "that was already recorded, and never rate a statement that was not just read aloud. "
             "Do not answer for the participant and do not suggest a score. When every statement has "
             "exactly one recorded rating, close the session.\n"
             + "\n".join(f"{c}: {stimuli[c]['text']}" for c in cols))
    goal = ("Obtain this person's own agreement rating (1-5) for each listed personality "
            "statement, exactly as they would answer a Big Five inventory.")

    out_dir = ROOT / "outputs/atypica"
    out_dir.mkdir(parents=True, exist_ok=True)
    if args.workers > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            results = list(ex.map(lambda p: run_one(p, cards, gold, stimuli, cols, guide, goal,
                                                    tools, key, args, out_dir), pids))
    else:
        results = [run_one(p, cards, gold, stimuli, cols, guide, goal, tools, key, args, out_dir)
                   for p in pids]

    total = sum(r["usage"]["cost"] for r in results)
    missing = {r["pid"]: len(cols) - len(r["ratings"]) for r in results
               if len(r["ratings"]) != len(cols)}
    print(f"\narm={args.arm} persons={len(results)} items={len(cols)} "
          f"total_cost=${total:.4f} incomplete={missing or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())