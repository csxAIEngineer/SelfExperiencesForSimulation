#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PSI BFI-2 replication of the two Twin-2K asking protocols.

  --protocol peritem   one stimulus per statement, one `rate` action per request  (60 requests/person)
  --protocol oneshot   one stimulus per block of 30 statements, an ARRAY-valued `rate_all`
                       action carries all 30 ratings in ONE response           (2 requests/person)

Twin-2K showed oneshot lifting B class from T3 to T2 (S_D1 49.6->65.5, S_D2 49.5->55.3);
the earlier PSI runs never tested true batch answering ("batch" there still asked one
item per request), so the ordinal result may be a protocol artifact. Same terse wording,
same block size, same raw logging as the Twin-2K runner.

    python3 scripts/atypica_psi_protocols.py --protocol oneshot --persons 30 --workers 5
    python3 scripts/atypica_psi_protocols.py --protocol peritem --persons 30 --workers 5

Outputs (gitignored): outputs/atypica_psi_proto/<protocol>/<arm>__<pid>.json (+ raw/ jsonl)
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def bfi_ids(items):
    return sorted((c for c in items if c.startswith("Item")), key=lambda c: int(c[4:]))


def tools_for(cols, mode):
    if mode == "oneshot":
        return [{"type": "say"},
                {"type": "action", "name": "rate_all",
                 "description": "Record this person's self-ratings for all listed inventory statements",
                 "parameters": {"type": "object", "required": ["ratings"],
                                "properties": {"ratings": {
                                    "type": "array",
                                    "items": {"type": "object", "required": ["item_id", "score"],
                                              "additionalProperties": False,
                                              "properties": {
                                                  "item_id": {"type": "string", "enum": cols},
                                                  "score": {"type": "integer", "minimum": 1,
                                                            "maximum": 5}}}}}}}]
    return [{"type": "think"}, {"type": "say"},
            {"type": "action", "name": "rate",
             "description": "Record this person's self-rating for one inventory statement",
             "parameters": {"type": "object", "required": ["item_id", "score"],
                            "properties": {"item_id": {"type": "string", "enum": cols},
                                           "score": {"type": "integer", "minimum": 1, "maximum": 5}}}}]


def run_person(pid, card, cols, stimuli, key, args, base):
    from atypica_api import persona_turn
    tools = tools_for(cols, args.protocol)          # CONSTANT across the person -> prompt cache
    base.mkdir(parents=True, exist_ok=True)
    (base / "raw").mkdir(parents=True, exist_ok=True)
    raw_path = base / "raw" / f"{args.arm}__{pid}_raw.jsonl"
    ratings, seen, types = [], set(), Counter()
    usage = {"input_tokens": 0, "output_tokens": 0, "cost": 0.0, "requests": 0}

    def call(hist, fh):
        body = persona_turn({"model": "atypica-persona-1", "profile": card,
                             "tools": tools, "items": hist}, key=key)
        fh.write(json.dumps(body, ensure_ascii=False) + "\n")
        usage["requests"] += 1
        u = body.get("usage") or {}
        usage["input_tokens"] += int(u.get("input_tokens") or 0)
        usage["output_tokens"] += int(u.get("output_tokens") or 0)
        usage["cost"] += float(u.get("cost") or 0.0)
        return body

    def harvest(out, hist):
        for it in out:
            types[it["type"]] += 1
            if it.get("type") != "action":
                continue
            pairs = []
            a = it.get("arguments") or {}
            if it.get("name") == "rate_all":
                pairs = [(x.get("item_id"), x.get("score")) for x in (a.get("ratings") or [])]
            else:
                pairs = [(a.get("item_id"), a.get("score"))]
            for cid, sc in pairs:
                if cid in cols and sc is not None and cid not in seen:
                    seen.add(cid)
                    ratings.append({"persona": pid, "item_id": cid, "score": int(sc)})
            hist.append({"type": "action_result", "action_id": it["id"], "content": "Recorded."})

    with raw_path.open("w", encoding="utf-8") as fh:
        if args.protocol == "oneshot":
            for i in range(0, len(cols), args.block):
                block = cols[i:i + args.block]
                listing = "\n".join(f"{c}: {stimuli[c]['text']}" for c in block)
                hist = [{"type": "stimulus",
                         "content": ("You are completing a personality inventory as yourself. Answer "
                                     "EVERY statement below in a single `rate_all` action: the ratings "
                                     "array must contain exactly one entry per statement, with the exact "
                                     "item_id and an integer score 1-5 (1 = disagree strongly, "
                                     "5 = agree strongly).\n" + listing)}]
                for attempt in range(args.retries):
                    body = call(hist, fh)
                    out = body.get("output") or []
                    hist.extend(out)
                    harvest(out, hist)
                    missing = [c for c in block if c not in seen]
                    if not missing or attempt + 1 == args.retries:
                        break
                    hist.append({"type": "stimulus",
                                 "content": "Still missing a rating: " + ", ".join(missing) +
                                            ". Add them to the ratings array now."})
                if body.get("stop_reason") == "refusal":
                    break
        else:  # peritem
            hist = [{"type": "stimulus",
                     "content": "You are completing a personality inventory as yourself. "
                                "You will be asked statements one at a time."}]
            for c in cols:
                hist.append({"type": "stimulus",
                             "content": f"Now rate this statement. Take the `rate` action with "
                                        f"item_id={c} and an integer score 1-5 (1 = disagree strongly, "
                                        f"5 = agree strongly).\n{c}: {stimuli[c]['text']}"})
                for _ in range(args.retries):
                    body = call(hist, fh)
                    out = body.get("output") or []
                    hist.extend(out)
                    harvest(out, hist)
                    if c in seen:
                        break
                    if hist[-1]["type"] not in ("stimulus", "action_result"):
                        hist.append({"type": "stimulus",
                                     "content": f"Please take the `rate` action for {c} now."})
                if body.get("stop_reason") == "refusal":
                    break
    (base / f"{args.arm}__{pid}.json").write_text(
        json.dumps({"pid": pid, "arm": args.arm, "interface": f"atypica-psi-{args.protocol}",
                    "ratings": ratings, "item_types": dict(types), "usage": usage},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {pid}: {len(seen)}/{len(cols)} rated, types={dict(types)}, "
          f"requests={usage['requests']}, cost=${usage['cost']:.4f}", flush=True)
    return {"usage": usage, "types": dict(types)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--protocol", choices=["oneshot", "peritem"], required=True)
    ap.add_argument("--arm", choices=["narrative", "demo"], default="narrative")
    ap.add_argument("--persons", type=int, default=30)
    ap.add_argument("--block", type=int, default=30)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--skip-done", action="store_true", default=True)
    ap.add_argument("--dir-name", default=None,
                    help="override subdir under outputs/atypica_psi_proto (use e.g. oneshot_b60 so different block sizes do not overwrite each other)")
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
    base = ROOT / "outputs/atypica_psi_proto" / (args.dir_name or args.protocol)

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
    print(f"protocol={args.protocol} arm={args.arm} todo={len(todo)}/{len(pids)} block={args.block}")
    if args.workers > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            res = list(ex.map(lambda p: run_person(p, cards[p], cols, stimuli, key, args, base), todo))
    else:
        res = [run_person(p, cards[p], cols, stimuli, key, args, base) for p in todo]
    tt = Counter()
    for r in res:
        tt.update(r["types"])
    print(f"\nprotocol={args.protocol} persons={len(res)} total=${sum(r['usage']['cost'] for r in res):.4f} "
          f"item-types={dict(tt)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())