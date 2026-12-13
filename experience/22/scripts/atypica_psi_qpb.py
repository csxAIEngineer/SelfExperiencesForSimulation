#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PSI rerun with the officially recommended schema: one FIELD per question.

Instead of an array of {item_id, score}, the action's parameters carry one property
per statement, each with its own option enum and all listed in `required`:

    {"required":["Item1","Item2",...],
     "properties":{"Item1":{"type":"string","enum":["1","2","3","4","5"]}, ...}}

Three asking modes, otherwise identical (same persons, same cards, same items, and in
ALL modes tools = [action] only — no think, no say — so the only variable is how many
questions one request carries):

    --qpb 1     one question per request            (60 requests / person)
    --qpb 30    thirty questions per action         ( 2 requests / person)
    --qpb 60    the whole inventory in one action   ( 1 request / person)

    python3 scripts/atypica_psi_qpb.py --qpb 60 --arm narrative --persons 30 --workers 6

Outputs (gitignored): outputs/atypica_psi_v2/q<qpb>/<arm>__<pid>.json (+ raw/ jsonl)
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

SCALE = "1 = disagree strongly, 2 = disagree, 3 = neither, 4 = agree, 5 = agree strongly"


def bfi_ids(items):
    return sorted((c for c in items if c.startswith("Item")), key=lambda c: int(c[4:]))


def action_tool(items_meta, block):
    """One field per question, each with its own enum, all required."""
    return [{"type": "action", "name": "answer_all",
             "description": "Submit this person's answers to the listed inventory statements",
             "parameters": {"type": "object", "required": list(block),
                            "properties": {c: {"type": "string", "enum": items_meta[c]["options"]}
                                           for c in block}}}]


def run_person(pid, card, cols, items_meta, stimuli, key, args, base):
    from atypica_api import persona_turn
    qpb = args.qpb
    groups = [cols[i:i + qpb] for i in range(0, len(cols), qpb)]
    ratings, seen, types = [], set(), Counter()
    usage = {"input_tokens": 0, "output_tokens": 0, "cost": 0.0, "requests": 0}
    base.mkdir(parents=True, exist_ok=True)
    (base / "raw").mkdir(parents=True, exist_ok=True)
    with (base / "raw" / f"{args.arm}__{pid}_raw.jsonl").open("w", encoding="utf-8") as fh:
        for block in groups:
            listing = "\n".join(f"{c}: {stimuli[c]['text']}" for c in block)
            hist = [{"type": "stimulus",
                     "content": (f"Rate each of the {len(block)} statements below as yourself, "
                                 f"as a single `answer_all` action carrying one field per statement "
                                 f"(1-5; {SCALE}).\n" + listing)}]
            tools = action_tool(items_meta, block)
            for attempt in range(args.retries):
                body = persona_turn({"model": "atypica-persona-1", "profile": card,
                                     "tools": tools, "items": hist}, key=key)
                fh.write(json.dumps(body, ensure_ascii=False) + "\n")
                usage["requests"] += 1
                u = body.get("usage") or {}
                usage["input_tokens"] += int(u.get("input_tokens") or 0)
                usage["output_tokens"] += int(u.get("output_tokens") or 0)
                usage["cost"] += float(u.get("cost") or 0.0)
                out = body.get("output") or []
                hist.extend(out)
                for it in out:
                    types[it["type"]] += 1
                    if it.get("type") != "action":
                        continue
                    a = it.get("arguments") or {}
                    for cid in block:
                        if a.get(cid) is not None and cid not in seen:
                            seen.add(cid)
                            ratings.append({"persona": pid, "item_id": cid,
                                            "score": int(a[cid])})
                    hist.append({"type": "action_result", "action_id": it["id"],
                                 "content": "Recorded."})
                missing = [c for c in block if c not in seen]
                if not missing or attempt + 1 == args.retries:
                    break
                hist.append({"type": "stimulus",
                             "content": "These still have no answer: " + ", ".join(missing) +
                                        ". Send the `answer_all` action for them now."})
            if body.get("stop_reason") == "refusal":
                break
    (base / f"{args.arm}__{pid}.json").write_text(
        json.dumps({"pid": pid, "arm": args.arm, "interface": f"atypica-psi-q{qpb}",
                    "qpb": qpb, "ratings": ratings, "item_types": dict(types), "usage": usage},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {pid}: {len(seen)}/{len(cols)} rated, requests={usage['requests']}, "
          f"types={dict(types)}, cost=${usage['cost']:.4f}", flush=True)
    return {"types": dict(types), "usage": usage, "n": len(seen)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--qpb", type=int, choices=[1, 30, 60], required=True,
                    help="questions per request/action")
    ap.add_argument("--arm", choices=["narrative", "demo"], required=True)
    ap.add_argument("--persons", type=int, default=30)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--skip-done", action="store_true", default=True)
    args = ap.parse_args(argv)
    from atypica_api import api_key

    pre = ROOT / "outputs/psi"
    cards = {json.loads(l)["subject_id"]: json.loads(l)["card_text"]
             for l in (pre / f"cards_{args.arm}.jsonl").read_text(encoding="utf-8").splitlines()}
    stimuli = json.loads((ROOT / "config/stimuli.json").read_text(encoding="utf-8"))
    items_meta = json.loads((pre / "items.json").read_text(encoding="utf-8"))
    plan = json.loads((pre / "plan.json").read_text(encoding="utf-8"))
    pids = plan["pilot30"][: args.persons]
    cols = bfi_ids(items_meta)
    key = api_key(ROOT / ".env")
    base = ROOT / "outputs/atypica_psi_v2" / f"q{args.qpb}"

    todo = []
    for p in pids:
        f = base / f"{args.arm}__{p}.json"
        if args.skip_done and f.is_file():
            try:
                if len(json.loads(f.read_text(encoding="utf-8")).get("ratings") or []) >= len(cols):
                    print(f"  skip {p}", flush=True)
                    continue
            except ValueError:
                pass
        todo.append(p)
    print(f"qpb={args.qpb} arm={args.arm} todo={len(todo)}/{len(pids)}")
    if args.workers > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            res = list(ex.map(lambda p: run_person(p, cards[p], cols, items_meta, stimuli,
                                                   key, args, base), todo))
    else:
        res = [run_person(p, cards[p], cols, items_meta, stimuli, key, args, base) for p in todo]
    tt = Counter()
    for r in res:
        tt.update(r["types"])
    print(f"\nqpb={args.qpb} arm={args.arm} persons={len(res)} "
          f"requests={sum(r['usage']['requests'] for r in res)} "
          f"cost=${sum(r['usage']['cost'] for r in res):.4f} item-types={dict(tt)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())