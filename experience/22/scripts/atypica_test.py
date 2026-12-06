#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atypica Simulation API smoke test on PSI (experiment 22).

Drives one moderated `interview` session per PSI participant and asks a few
BFI-2 statements. Unlike a plain chat completion, the Simulation API runs a
built-in moderator toward a `goal`; we hand it the statements as the `guide`
and give the participant a `rate` action so answers come back machine-coded
(1-5) instead of free text only.

    python3 scripts/atypica_test.py [--arm narrative] [--persons 2] [--items 5]

Reads ATYPICA_API_KEY from experience/22/.env. Transcripts -> outputs/atypica/
(gitignored); a short summary -> output/atypica_test.md (committed).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

ITEM_IDS = ["Item1", "Item3", "Item2", "Item4", "Item5", "Item6", "Item7", "Item8"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--arm", choices=["narrative", "demo"], default="narrative")
    ap.add_argument("--persons", type=int, default=2)
    ap.add_argument("--items", type=int, default=5)
    ap.add_argument("--max-turns", type=int, default=12)
    args = ap.parse_args(argv)

    from atypica_api import api_key, run_session

    pre = ROOT / "outputs/psi"
    cards = {json.loads(l)["subject_id"]: json.loads(l)["card_text"]
             for l in (pre / f"cards_{args.arm}.jsonl").read_text(encoding="utf-8").splitlines()}
    gold = json.loads((pre / "gold.json").read_text(encoding="utf-8"))
    stimuli = json.loads((ROOT / "config/stimuli.json").read_text(encoding="utf-8"))
    plan = json.loads((pre / "plan.json").read_text(encoding="utf-8"))
    pids = plan["pilot30"][: args.persons]
    cols = ITEM_IDS[: args.items]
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
    summary = []
    for pid in pids:
        print(f"\n===== {pid} ({args.arm} card) =====", flush=True)
        items, ratings, usage = run_session(
            profile_personas=[{"name": pid, "profile": cards[pid]}],
            goal=goal, guide=guide, tools=tools,
            opening_stimulus=("A quiet online session. The interviewer and the participant are "
                              "alone. The interviewer will read personality statements aloud, "
                              "one at a time, and the participant answers as themselves."),
            key=key, max_turns=args.max_turns,
            on_item=lambda it: print(f"  [{it.get('type'):>6}] "
                                     f"{it.get('persona') or ''} {str(it.get('content') or it.get('arguments'))[:150]}",
                                     flush=True))
        (out_dir / f"{args.arm}__{pid}.json").write_text(
            json.dumps({"pid": pid, "arm": args.arm, "items": items,
                        "ratings": ratings, "usage": usage}, ensure_ascii=False, indent=1),
            encoding="utf-8")
        seen, got, dups = set(), {}, []
        for r in ratings:
            if r["persona"] != pid:
                continue
            if r["item_id"] in seen:
                dups.append(r["item_id"])
                continue
            seen.add(r["item_id"])
            got[r["item_id"]] = r["score"]
        row = {"pid": pid, "arm": args.arm, "turns": usage["turns"], "cost": round(usage["cost"], 4),
               "ratings": got, "duplicate_item_ids": dups}
        for c in cols:
            g = gold.get(f"{pid}|{c}")
            m = got.get(c)
            row[c] = {"gold": g, "atypica": m,
                      "match": (g == str(m)) if (g and m is not None) else None,
                      "within1": (abs(int(g) - int(m)) <= 1) if (g and m is not None) else None}
        summary.append(row)
        print(f"  -> ratings {got} | turns={usage['turns']} cost=${usage['cost']:.4f}", flush=True)

    md = ["# Atypica Simulation API smoke test on PSI (2026-12-06)", "",
          f"接口：`POST /v1/simulation/responses`（moderated interview，非普通 chat completion）。"
          f"每参与者一个 session；statements 走 `guide`；答案经 `rate` action 回传 1–5 编码。",
          f"arm=`{args.arm}`，persons={len(pids)}，items={cols}。", "",
          "| pid | " + " | ".join(cols) + " | turns | cost$ |",
          "|---|" + "---|" * (len(cols) + 2)]
    for r in summary:
        cells = []
        for c in cols:
            d = r[c]
            mark = "✓" if d["match"] else ("±" if d["within1"] else "✗")
            cells.append(f"{d['atypica']}/{d['gold']}{mark}")
        md.append(f"| {r['pid']} | " + " | ".join(cells) + f" | {r['turns']} | {r['cost']} |")
    md += ["", "格内为 `Atypica评分/真人gold`；✓ 精确、± 差一格、✗ 差两格以上、空=未回传 rating。",
           "", "格内为 `Atypica评分/真人gold`；✓ 精确、± 差一格、✗ 差两格以上、空=未回传 rating。",
           "", "原始 transcript：`outputs/atypica/`（gitignore）。"]
    (ROOT / "output/atypica_test.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\nwrote output/atypica_test.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())