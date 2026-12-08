#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atypica single-item verbalization probe (experiment 22).

Asks ONE BFI-2 statement per person with think+say ENABLED and an explicit
invitation to think aloud / speak before rating, then captures EVERY raw
response body until the person stops reacting (stop_reason == end_turn).
Purpose: check whether atypica-persona-1 produces think/say items at all when
the task is a single item (the 60-item runs returned action-only).

    python3 scripts/atypica_single_item_test.py [--persons 3] [--item Item1] [--arm narrative]

Raw bodies -> outputs/atypica_single/<arm>__<pid>__<item>_raw.jsonl (gitignored).
Committed summary (counts + stop_reasons only, NO verbatim persona text) ->
output/atypica_single_item.md.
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
    ap.add_argument("--item", default="Item1")
    ap.add_argument("--arm", choices=["narrative", "demo"], default="narrative")
    ap.add_argument("--max-requests", type=int, default=8)
    args = ap.parse_args(argv)
    from atypica_api import api_key, persona_turn

    pre = ROOT / "outputs/psi"
    cards = {json.loads(l)["subject_id"]: json.loads(l)["card_text"]
             for l in (pre / f"cards_{args.arm}.jsonl").read_text(encoding="utf-8").splitlines()}
    stimuli = json.loads((ROOT / "config/stimuli.json").read_text(encoding="utf-8"))
    plan = json.loads((pre / "plan.json").read_text(encoding="utf-8"))
    pids = plan["pilot30"][: args.persons]
    key = api_key(ROOT / ".env")
    out_dir = ROOT / "outputs/atypica_single"
    out_dir.mkdir(parents=True, exist_ok=True)

    tools = [{"type": "think"}, {"type": "say"},
             {"type": "action", "name": "rate",
              "description": "Record this person's self-rating for the statement",
              "parameters": {"type": "object", "required": ["item_id", "score"],
                             "properties": {"item_id": {"type": "string", "enum": [args.item]},
                                            "score": {"type": "integer", "minimum": 1,
                                                      "maximum": 5}}}}]
    summary = []
    for pid in pids:
        hist = [{"type": "stimulus",
                 "content": (f"You are answering ONE personality statement as yourself. Think aloud "
                             f"and speak freely in your own words first if you want; there is no rush "
                             f"and no one will judge. When you are ready, record your agreement with the "
                             f"`rate` action (score 1-5, 1 = disagree strongly, 5 = agree strongly).\n"
                             f"{args.item}: {stimuli[args.item]['text']}")}]
        raw_path = out_dir / f"{args.arm}__{pid}__{args.item}_raw.jsonl"
        types = Counter()
        stops = []
        with raw_path.open("w", encoding="utf-8") as fh:
            for _ in range(args.max_requests):
                body = persona_turn({"model": "atypica-persona-1", "profile": cards[pid],
                                     "tools": tools, "items": hist}, key=key)
                fh.write(json.dumps(body, ensure_ascii=False) + "\n")
                out = body.get("output") or []
                hist.extend(out)
                for it in out:
                    types[it["type"]] += 1
                    print(f"  [{it['type']:>6}] {json.dumps(it.get('content') or it.get('arguments'), ensure_ascii=False)}",
                          flush=True)
                stop = body.get("stop_reason")
                stops.append(stop)
                if stop == "action":
                    hist.append({"type": "action_result", "action_id": out[-1]["id"],
                                 "content": "Recorded. You may add anything else you want to say."})
                    continue
                break  # end_turn / refusal / max_items -> person is done
        cost = sum(json.loads(l).get("usage", {}).get("cost", 0)
                   for l in raw_path.read_text(encoding="utf-8").splitlines() if l.strip())
        print(f"{pid}: item-types={dict(types)} stops={stops} cost=${cost:.4f} -> {raw_path.name}",
              flush=True)
        summary.append({"pid": pid, "arm": args.arm, "item": args.item,
                        "item_types": dict(types), "stop_reasons": stops,
                        "cost_usd": round(cost, 4),
                        "raw": f"outputs/atypica_single/{raw_path.name}"})

    md = ["# Atypica 单题言语化探针（think+say 打开，只问 1 题）", "",
          f"arm=`{args.arm}`，item=`{args.item}`，persons={len(summary)}。",
          "目的：60 题批量运行时 atypica-persona-1 只回 `rate` action、零 think/say；",
          "本探针改为单题 + 明确邀请自由思考/发言，检查它是否**能**产出言语内容。",
          "", "| pid | think | say | action | stop_reasons | cost$ |", "|---|---|---|---|---|---|"]
    for r in summary:
        t = r["item_types"]
        md.append(f"| {r['pid']} | {t.get('think', 0)} | {t.get('say', 0)} | {t.get('action', 0)} | "
                  f"{','.join(r['stop_reasons'])} | {r['cost_usd']} |")
    md += ["", "逐字回答（含可能复述人物卡细节的 think/say 文本）**不入库**，见各 `raw` 路径（gitignore）。"]
    (ROOT / "output/atypica_single_item.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("wrote output/atypica_single_item.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())