#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pin down what triggers `think`: replicate the single-item probe exactly,
one INDEPENDENT session per item (tools enum = that single item, no inventory
framing, no 60-id list), invitation wording.

Contrast with atypica_protocol_test --wording invite, which keeps the inventory
framing and a 60-value enum and produced think=0.

    python3 scripts/atypica_solo_items_test.py --persons 3 --items 5
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--persons", type=int, default=3)
    ap.add_argument("--items", type=int, default=5)
    ap.add_argument("--arm", choices=["narrative", "demo"], default="narrative")
    ap.add_argument("--max-requests", type=int, default=6)
    args = ap.parse_args(argv)
    from atypica_api import api_key, persona_turn

    pre = ROOT / "outputs/psi"
    cards = {json.loads(l)["subject_id"]: json.loads(l)["card_text"]
             for l in (pre / f"cards_{args.arm}.jsonl").read_text(encoding="utf-8").splitlines()}
    stimuli = json.loads((ROOT / "config/stimuli.json").read_text(encoding="utf-8"))
    plan = json.loads((pre / "plan.json").read_text(encoding="utf-8"))
    items_meta = json.loads((pre / "items.json").read_text(encoding="utf-8"))
    cols = sorted((c for c in items_meta if c.startswith("Item")), key=lambda c: int(c[4:]))[: args.items]
    pids = plan["pilot30"][: args.persons]
    key = api_key(ROOT / ".env")
    base = ROOT / "outputs/atypica_proto/solo_invite"
    (base / "raw").mkdir(parents=True, exist_ok=True)

    types = Counter()
    ratings_all = []
    cost_total = 0.0
    for pid in pids:
        for c in cols:
            tools = [{"type": "think"}, {"type": "say"},
                     {"type": "action", "name": "rate",
                      "description": "Record this person's self-rating for the statement",
                      "parameters": {"type": "object", "required": ["item_id", "score"],
                                     "properties": {"item_id": {"type": "string", "enum": [c]},
                                                    "score": {"type": "integer", "minimum": 1,
                                                               "maximum": 5}}}}]
            hist = [{"type": "stimulus",
                     "content": (f"You are answering ONE personality statement as yourself. Think aloud "
                                 f"and speak freely in your own words first if you want; there is no rush "
                                 f"and no one will judge. When you are ready, record your agreement with "
                                 f"the `rate` action (score 1-5, 1 = disagree strongly, "
                                 f"5 = agree strongly).\n{c}: {stimuli[c]['text']}")}]
            score = None
            with (base / "raw" / f"{pid}__{c}_raw.jsonl").open("w", encoding="utf-8") as fh:
                for _ in range(args.max_requests):
                    body = persona_turn({"model": "atypica-persona-1", "profile": cards[pid],
                                         "tools": tools, "items": hist}, key=key)
                    fh.write(json.dumps(body, ensure_ascii=False) + "\n")
                    cost_total += float((body.get("usage") or {}).get("cost") or 0.0)
                    out = body.get("output") or []
                    hist.extend(out)
                    for it in out:
                        types[it["type"]] += 1
                        if it.get("type") == "action":
                            score = (it.get("arguments") or {}).get("score")
                            hist.append({"type": "action_result", "action_id": it["id"],
                                         "content": "Recorded."})
                    if score is not None or body.get("stop_reason") in ("end_turn", "refusal"):
                        break
            ratings_all.append({"pid": pid, "item_id": c, "score": score})
        print(f"  {pid}: types so far={dict(types)}", flush=True)
    (base / f"{args.arm}__summary.json").write_text(
        json.dumps({"arm": args.arm, "interface": "atypica-solo-invite", "ratings": ratings_all,
                    "item_types": dict(types), "cost_usd": round(cost_total, 4)},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nsolo_invite persons={len(pids)} items={len(cols)} item-types={dict(types)} "
          f"total=${cost_total:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())