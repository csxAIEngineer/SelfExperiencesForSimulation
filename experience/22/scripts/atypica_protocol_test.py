#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atypica asking-protocol A/B on PSI BFI-2 (experiment 22), raw responses saved.

  --protocol batch     ONE stimulus listing all 60 statements; the person rates them
                       one action per request (API allows at most one action per output).
  --protocol onebyone  ONE stimulus per statement, 60 stimuli in a single session;
                       each statement is asked alone, in order.

Every turn's raw response body is written verbatim to
  outputs/atypica_proto/<protocol>/raw/<arm>__<pid>_raw.jsonl          (gitignored)
and a scorer-compatible summary (ratings + item-type counts + usage) to
  outputs/atypica_proto/<protocol>/<arm>__<pid>.json                   (gitignored;
  committed aggregates go to output/atypica_protocol.md).

    python3 scripts/atypica_protocol_test.py --protocol batch    --arm narrative --persons 10 --workers 3
    python3 scripts/atypica_protocol_test.py --protocol onebyone --arm narrative --persons 10 --workers 3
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


def tools_for(cols, no_think=False):
    tools = [{"type": "say"}] if no_think else [{"type": "think"}, {"type": "say"}]
    return tools + [
        {"type": "action", "name": "rate",
         "description": "Record this person's self-rating for one inventory statement",
         "parameters": {"type": "object", "required": ["item_id", "score"],
                        "properties": {"item_id": {"type": "string", "enum": cols},
                                       "score": {"type": "integer", "minimum": 1,
                                                  "maximum": 5}}}}]


def run_person(pid, card, cols, stimuli, key, args, base):
    from atypica_api import persona_turn
    tools = tools_for(cols, args.no_think)
    raw_dir = base / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / f"{args.arm}__{pid}_raw.jsonl"
    ratings, seen, types = [], set(), Counter()
    usage = {"input_tokens": 0, "output_tokens": 0, "cost": 0.0, "requests": 0}

    def call(hist):
        body = persona_turn({"model": "atypica-persona-1", "profile": card,
                             "tools": tools, "items": hist}, key=key)
        usage["requests"] += 1
        u = body.get("usage") or {}
        usage["input_tokens"] += int(u.get("input_tokens") or 0)
        usage["output_tokens"] += int(u.get("output_tokens") or 0)
        usage["cost"] += float(u.get("cost") or 0.0)
        return body

    def harvest(out, hist):
        for it in out:
            types[it["type"]] += 1
            if it.get("type") == "action" and it.get("name") == "rate":
                a = it.get("arguments") or {}
                if a.get("item_id") not in seen and a.get("score") is not None:
                    seen.add(a["item_id"])
                    ratings.append({"persona": pid, "item_id": a["item_id"], "score": a["score"]})
                hist.append({"type": "action_result", "action_id": it["id"], "content": "Recorded."})

    hist = [{"type": "stimulus",
             "content": "A quiet online session. You are completing a personality inventory as yourself."}]
    with raw_path.open("w", encoding="utf-8") as fh:
        if args.protocol == "batch":
            listing = "\n".join(f"{c}: {stimuli[c]['text']}" for c in cols)
            if args.wording == "invite":
                hist[0]["content"] += (" Below are ALL the statements. Before each rating, think aloud "
                                       "and speak freely in your own words if you want — reflect on what "
                                       "the statement means for you, hesitate, or qualify it. There is no "
                                       "rush and no one will judge you. When you are ready, record your "
                                       "agreement with the `rate` action (score 1-5, 1 = disagree "
                                       "strongly, 5 = agree strongly), one statement at a time in order.\n"
                                       + listing)
            else:
                hist[0]["content"] += (" Below are ALL the statements. For EACH statement take the `rate` "
                                       "action once, with its exact item_id and an integer score 1-5 "
                                       "(1 = disagree strongly, 5 = agree strongly), in order, one action "
                                       "per reply, and say nothing else that is not needed.\n" + listing)
            for _ in range(args.max_requests):
                body = call(hist); fh.write(json.dumps(body, ensure_ascii=False) + "\n")
                out = body.get("output") or []
                hist.extend(out); harvest(out, hist)
                if body.get("stop_reason") == "refusal" or len(seen) >= len(cols):
                    break
                if body.get("stop_reason") in ("end_turn", "max_items"):
                    missing = [c for c in cols if c not in seen]
                    if not missing:
                        break
                    hist.append({"type": "stimulus",
                                 "content": "Continue. Statements still missing a rating: "
                                            + ", ".join(missing[:30]) + ". Rate each of them now."})
        else:  # onebyone
            for c in cols:
                if args.wording == "invite":
                    hist.append({"type": "stimulus",
                                 "content": f"Next statement. Think aloud and speak freely in your own "
                                            f"words first if you want — there is no rush and no one will "
                                            f"judge you. When ready, record your agreement with the "
                                            f"`rate` action (score 1-5, 1 = disagree strongly, "
                                            f"5 = agree strongly).\n{c}: {stimuli[c]['text']}"})
                else:
                    hist.append({"type": "stimulus",
                                 "content": f"Next statement, and the only one to answer now.\n{c}: "
                                            f"{stimuli[c]['text']}\nTake the `rate` action for {c} "
                                            f"(score 1-5, 1 = disagree strongly, 5 = agree strongly), "
                                            f"and say nothing else that is not needed."})
                for _ in range(4):
                    if usage["requests"] >= args.max_requests:
                        break
                    body = call(hist); fh.write(json.dumps(body, ensure_ascii=False) + "\n")
                    out = body.get("output") or []
                    hist.extend(out); harvest(out, hist)
                    stop = body.get("stop_reason")
                    if c in seen and stop in ("action", "end_turn"):
                        break
                    if stop == "end_turn" and c not in seen:
                        hist.append({"type": "stimulus",
                                     "content": f"You have not recorded a rating for {c} yet. Please "
                                                f"take the `rate` action for {c} now (you may still "
                                                f"think or speak first)."})
                        continue
                    if stop == "max_items":
                        break
                if usage["requests"] >= args.max_requests:
                    break
    (base / f"{args.arm}__{pid}.json").write_text(
        json.dumps({"pid": pid, "arm": args.arm, "wording": args.wording,
                    "interface": f"atypica-{args.protocol}-{args.wording}",
                    "ratings": ratings, "item_types": dict(types), "usage": usage},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {pid}: {len(seen)}/{len(cols)} rated, types={dict(types)}, "
          f"requests={usage['requests']}, cost=${usage['cost']:.4f}", flush=True)
    return {"pid": pid, "n": len(seen), "types": dict(types), "usage": usage}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--protocol", choices=["batch", "onebyone"], required=True)
    ap.add_argument("--arm", choices=["narrative", "demo"], default="narrative")
    ap.add_argument("--wording", choices=["terse", "invite"], default="terse",
                    help="terse = directive (previous runs); invite = ask it to think/speak freely. Results go to separate dirs; nothing is overwritten")
    ap.add_argument("--persons", type=int, default=30)
    ap.add_argument("--no-think", action="store_true",
                    help="drop the think tool (say+rate only); dir gets a _nothink suffix")
    ap.add_argument("--skip-done", action="store_true",
                    help="skip persons whose summary json already holds full ratings")
    ap.add_argument("--items", type=int, default=0, help="0 = all 60")
    ap.add_argument("--workers", type=int, default=1)
    ap.add_argument("--max-requests", type=int, default=400)
    args = ap.parse_args(argv)
    from atypica_api import api_key

    pre = ROOT / "outputs/psi"
    cards = {json.loads(l)["subject_id"]: json.loads(l)["card_text"]
             for l in (pre / f"cards_{args.arm}.jsonl").read_text(encoding="utf-8").splitlines()}
    stimuli = json.loads((ROOT / "config/stimuli.json").read_text(encoding="utf-8"))
    items_meta = json.loads((pre / "items.json").read_text(encoding="utf-8"))
    plan = json.loads((pre / "plan.json").read_text(encoding="utf-8"))
    pids = plan["pilot30"][: args.persons]
    cols = bfi_ids(items_meta) if args.items == 0 else bfi_ids(items_meta)[: args.items]
    key = api_key(ROOT / ".env")
    suffix = "" if args.wording == "terse" else f"_{args.wording}"
    if args.no_think:
        suffix += "_nothink"
    base = ROOT / "outputs/atypica_proto" / f"{args.protocol}{suffix}"

    todo = []
    for p in pids:
        f = base / f"{args.arm}__{p}.json"
        if args.skip_done and f.is_file():
            try:
                if len(json.loads(f.read_text(encoding="utf-8")).get("ratings") or []) >= len(cols):
                    print(f"  skip {p} (already complete)", flush=True)
                    continue
            except ValueError:
                pass
        todo.append(p)
    if args.workers > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            res = list(ex.map(lambda p: run_person(p, cards[p], cols, stimuli, key, args, base), todo))
    else:
        res = [run_person(p, cards[p], cols, stimuli, key, args, base) for p in todo]
    tot = sum(r["usage"]["cost"] for r in res)
    tt = Counter()
    for r in res:
        tt.update(r["types"])
    print(f"\nprotocol={args.protocol} wording={args.wording} arm={args.arm} persons={len(res)} items={len(cols)} "
          f"total=${tot:.4f} item-types={dict(tt)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())