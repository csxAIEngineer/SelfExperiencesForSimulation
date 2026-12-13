#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Capture BYTE-EXACT Atypica Persona API response bodies (no post-processing).

Writes one JSON line per turn = the raw response body as returned by the server
(id / model / output / stop_reason / usage), to outputs/atypica_raw/<arm>__<pid>_raw.jsonl.
Nothing is parsed, filtered or re-serialized beyond json.dumps of the decoded body.

    python3 scripts/atypica_raw_dump.py --arm narrative --pid p000 --items 0
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--arm", choices=["narrative", "demo"], default="narrative")
    ap.add_argument("--pid", default="p000")
    ap.add_argument("--items", type=int, default=0, help="0 = all 60 BFI-2 items")
    ap.add_argument("--max-requests", type=int, default=160)
    args = ap.parse_args(argv)
    from atypica_api import api_key, persona_turn

    pre = ROOT / "outputs/psi"
    card = [json.loads(l)["card_text"] for l in (pre / f"cards_{args.arm}.jsonl").read_text(
        encoding="utf-8").splitlines() if json.loads(l)["subject_id"] == args.pid][0]
    stimuli = json.loads((ROOT / "config/stimuli.json").read_text(encoding="utf-8"))
    items_meta = json.loads((pre / "items.json").read_text(encoding="utf-8"))
    cols = sorted((c for c in items_meta if c.startswith("Item")), key=lambda c: int(c[4:]))
    cols = cols if args.items == 0 else cols[: args.items]
    key = api_key(ROOT / ".env")
    tools = [{"type": "think"}, {"type": "say"},
             {"type": "action", "name": "rate",
              "description": "Record this person's self-rating for one inventory statement",
              "parameters": {"type": "object", "required": ["item_id", "score"],
                             "properties": {"item_id": {"type": "string", "enum": cols},
                                            "score": {"type": "integer", "minimum": 1,
                                                      "maximum": 5}}}}]
    listing = "\n".join(f"{c}: {stimuli[c]['text']}" for c in cols)
    hist = [{"type": "stimulus",
             "content": ("You are completing a personality inventory as yourself. Below are the "
                         "statements. For EACH statement, take the `rate` action once, with its exact "
                         "item_id and an integer score 1-5 (1 = disagree strongly, 5 = agree strongly), "
                         "answering as the person you are. Rate them in order, one action per reply, and "
                         "say nothing else that is not needed.\n" + listing)}]
    out_dir = ROOT / "outputs/atypica_raw"
    out_dir.mkdir(parents=True, exist_ok=True)
    seen = set()
    with (out_dir / f"{args.arm}__{args.pid}_raw.jsonl").open("w", encoding="utf-8") as fh:
        for _ in range(args.max_requests):
            body = persona_turn({"model": "atypica-persona-1", "profile": card,
                                 "tools": tools, "items": hist}, key=key)
            fh.write(json.dumps(body, ensure_ascii=False) + "\n")   # raw, verbatim
            out = body.get("output") or []
            hist.extend(out)
            for it in out:
                if it.get("type") == "action" and it.get("name") == "rate":
                    seen.add((it.get("arguments") or {}).get("item_id"))
                    hist.append({"type": "action_result", "action_id": it["id"],
                                 "content": "Recorded."})
            stop = body.get("stop_reason")
            if stop == "refusal" or len(seen) >= len(cols):
                break
            if stop in ("end_turn", "max_items"):
                missing = [c for c in cols if c not in seen]
                hist.append({"type": "stimulus",
                             "content": ("Continue the inventory. Statements still missing a rating: "
                                         + ", ".join(missing[:30]) +
                                         ". Take the `rate` action for each of them now, in order.")})
    print(f"wrote {out_dir / f'{args.arm}__{args.pid}_raw.jsonl'}: "
          f"{len(seen)}/{len(cols)} rated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())