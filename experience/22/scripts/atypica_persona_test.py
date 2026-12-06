#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atypica PERSONA API (no moderator) on PSI BFI-2, for interface A/B against the
Simulation-API interview run.

Protocol (per https://atypica.ai/docs/simulation, Persona API section):
  * one stimulus carries the statements; the person rates them via the `rate` action
  * each response holds AT MOST ONE action, as its last item -> one rating per request
  * a round (stimulus..next stimulus) holds <= 30 think/say/action items -> when
    stop_reason == "max_items" (or when we must nudge) we append a NEW stimulus,
    which both reminds about unrated ids and starts a fresh round
  * caller keeps `items` and resends everything each request

    python3 scripts/atypica_persona_test.py --arm narrative --persons 10 --items 0 --workers 3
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


def run_person(pid, card, cols, stimuli, key, args, out_dir):
    from atypica_api import persona_turn
    tools = [{"type": "think"}, {"type": "say"},
             {"type": "action", "name": "rate",
              "description": "Record this person's self-rating for one inventory statement",
              "parameters": {"type": "object", "required": ["item_id", "score"],
                             "properties": {"item_id": {"type": "string", "enum": cols},
                                            "score": {"type": "integer", "minimum": 1,
                                                      "maximum": 5}}}}]
    listing = "\n".join(f"{c}: {stimuli[c]['text']}" for c in cols)
    opening = ("You are completing a personality inventory as yourself. Below are the statements. "
               "For EACH statement, take the `rate` action once, with its exact item_id and an "
               "integer score 1-5 (1 = disagree strongly, 5 = agree strongly), answering as the "
               "person you are. Rate them in order, one action per reply, and say nothing else "
               "that is not needed.\n" + listing)
    items = [{"type": "stimulus", "content": opening}]
    ratings, seen = [], set()
    usage = {"input_tokens": 0, "output_tokens": 0, "cost": 0.0, "requests": 0}
    for _ in range(args.max_requests):
        resp = persona_turn({"model": "atypica-persona-1", "profile": card,
                             "tools": tools, "items": items}, key=key)
        usage["requests"] += 1
        u = resp.get("usage") or {}
        usage["input_tokens"] += int(u.get("input_tokens") or 0)
        usage["output_tokens"] += int(u.get("output_tokens") or 0)
        usage["cost"] += float(u.get("cost") or 0.0)
        out = resp.get("output") or []
        items.extend(out)
        stop = resp.get("stop_reason")
        for it in out:
            if it.get("type") == "action" and it.get("name") == "rate":
                a = it.get("arguments") or {}
                if a.get("item_id") not in seen and a.get("score") is not None:
                    seen.add(a["item_id"])
                    ratings.append({"persona": pid, "item_id": a["item_id"], "score": a["score"]})
                items.append({"type": "action_result", "action_id": it["id"],
                              "content": "Recorded."})
        if stop == "refusal":
            break
        if len(seen) >= len(cols):
            break
        if stop in ("end_turn", "max_items"):
            missing = [c for c in cols if c not in seen]
            items.append({"type": "stimulus",
                          "content": ("Continue the inventory. Statements still missing a rating: "
                                      + ", ".join(missing[:30]) +
                                      ". Take the `rate` action for each of them now, in order.")})
    got = {r["item_id"]: r["score"] for r in ratings}
    (out_dir / f"{args.arm}__{pid}.json").write_text(
        json.dumps({"pid": pid, "arm": args.arm, "interface": "persona",
                    "items": items, "ratings": ratings, "usage": usage},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {pid}: {len(got)}/{len(cols)} ratings, requests={usage['requests']} "
          f"cost=${usage['cost']:.4f}", flush=True)
    return {"pid": pid, "ratings": got, "usage": usage}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--arm", choices=["narrative", "demo"], default="narrative")
    ap.add_argument("--persons", type=int, default=10)
    ap.add_argument("--items", type=int, default=0, help="0 = all 60 BFI-2 items")
    ap.add_argument("--max-requests", type=int, default=160)
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args(argv)
    from atypica_api import api_key

    pre = ROOT / "outputs/psi"
    cards = {json.loads(l)["subject_id"]: json.loads(l)["card_text"]
             for l in (pre / f"cards_{args.arm}.jsonl").read_text(encoding="utf-8").splitlines()}
    stimuli = json.loads((ROOT / "config/stimuli.json").read_text(encoding="utf-8"))
    items_meta = json.loads((pre / "items.json").read_text(encoding="utf-8"))
    plan = json.loads((pre / "plan.json").read_text(encoding="utf-8"))
    pids = plan["pilot30"][: args.persons]
    all_ids = bfi_ids(items_meta)
    cols = all_ids if args.items == 0 else all_ids[: args.items]
    key = api_key(ROOT / ".env")
    out_dir = ROOT / "outputs/atypica_persona"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.workers > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            res = list(ex.map(lambda p: run_person(p, cards[p], cols, stimuli, key, args, out_dir),
                              pids))
    else:
        res = [run_person(p, cards[p], cols, stimuli, key, args, out_dir) for p in pids]
    total = sum(r["usage"]["cost"] for r in res)
    bad = {r["pid"]: len(cols) - len(r["ratings"]) for r in res if len(r["ratings"]) != len(cols)}
    print(f"\narm={args.arm} persons={len(res)} items={len(cols)} total=${total:.4f} "
          f"incomplete={bad or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
