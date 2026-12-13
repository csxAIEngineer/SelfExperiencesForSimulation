#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Twin-2K rerun with the documented one-field-per-question schema.

125 fields in one action needs 18,683 characters > the 16,000 limit for `parameters`,
so the whole B∪N set cannot go in a single request. Each CLASS fits on its own
(B = 75 columns, N = 65 columns), and scoring is per class anyway, so this runner
issues TWO requests per person: one action carrying all B answers, one carrying all N.

tools = [action] only in every mode (no think/say), matching atypica_psi_qpb.py, so the
comparison against the old array-schema runs isolates the schema, not the tools.

    python3 scripts/atypica_twin2k_qpb.py --persons 1          # pilot
    python3 scripts/atypica_twin2k_qpb.py --persons 93 --workers 6 --skip-done

Output: outputs/atypica_twin2k_qpb/<pid>.json (answers + usage) + raw/<pid>_raw.jsonl
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def load_base():
    """Reuse stems/pricing/card loaders from the Twin-2K per-item runner."""
    spec = importlib.util.spec_from_file_location(
        "t2k", str(ROOT / "scripts/atypica_twin2k_test.py"))
    m = importlib.util.module_from_spec(spec)
    sys.argv = ["x"]
    spec.loader.exec_module(m)
    return m


def action_tool(items_meta, block):
    props = {c: {"type": "string", "enum": items_meta[c]["options"]} for c in block}
    return [{"type": "action", "name": "answer_all",
             "description": "Submit this person's answers to the listed questions",
             "parameters": {"type": "object", "required": list(block), "properties": props}}]


def run_person(pid, card, groups, items_meta, stems, prices, key, args, base):
    from atypica_api import persona_turn
    base.mkdir(parents=True, exist_ok=True)
    (base / "raw").mkdir(parents=True, exist_ok=True)
    answers, types = {}, Counter()
    usage = {"input_tokens": 0, "output_tokens": 0, "cost": 0.0, "requests": 0}
    with (base / "raw" / f"{pid}_raw.jsonl").open("w", encoding="utf-8") as fh:
        for cls, block in groups:
            listing = []
            for c in block:
                text, opts = stems[c]
                if c in ("QID9_" + str(i) for i in range(1, 41)):
                    text = prices.get((pid, c)) or text
                listing.append(f"{c}: {text[:700]}\n    options: {' | '.join(opts)}")
            tools = action_tool(items_meta, block)
            # A single `content` is capped at 20,000 characters, so the question list may span
            # several stimulus items inside ONE request; the action still carries every field.
            head = ("You are completing a consumer survey as yourself. Answer EVERY question listed "
                    "in the following messages in a single `answer_all` action carrying one field per "
                    "question; copy each option exactly as written.")
            parts, cur = [], ""
            for line in listing:
                if len(cur) + len(line) + 1 > 18500:
                    parts.append(cur); cur = ""
                cur += (line + "\n")
            if cur:
                parts.append(cur)
            hist = [{"type": "stimulus", "content": head}]
            for i, part in enumerate(parts, 1):
                hist.append({"type": "stimulus",
                             "content": f"Questions {i}/{len(parts)} (answer them all in one "
                                        f"`answer_all` action after the last list):\n{part}"})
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
                    for c in block:
                        if a.get(c) and c not in answers:
                            answers[c] = str(a[c])
                    hist.append({"type": "action_result", "action_id": it["id"],
                                 "content": "Recorded."})
                missing = [c for c in block if c not in answers]
                if not missing or attempt + 1 == args.retries:
                    break
                hist.append({"type": "stimulus",
                             "content": "Still unanswered: " + ", ".join(missing[:40]) +
                                        ". Send the `answer_all` action for them now."})
    (base / f"{pid}.json").write_text(
        json.dumps({"pid": pid, "interface": "atypica-twin2k-qpb", "answers": answers,
                    "n_expected": sum(len(b) for _, b in groups), "item_types": dict(types),
                    "usage": usage}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {pid}: {len(answers)} answered, requests={usage['requests']}, "
          f"cost=${usage['cost']:.4f}", flush=True)
    return usage


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--persons", type=int, default=93)
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--outdir", default="atypica_twin2k_qpb")
    ap.add_argument("--skip-done", action="store_true", default=True)
    args = ap.parse_args(argv)
    from atypica_api import api_key
    from bench4.core import load_catalog, load_gold, SAMPLE

    base_mod = load_base()
    items, stems = base_mod.stems_and_options()
    gold = load_gold(items)
    prices = base_mod.pricing_texts()
    pids = json.loads(SAMPLE.read_text(encoding="utf-8"))["subject_ids"][: args.persons]
    cards = {}
    for line in (base_mod.BROOT.parent.parent / "data/prepro/twin2k_500/cards.jsonl").read_text(
            encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if str(r.get("subject_id")) in set(pids):
            cards[str(r["subject_id"])] = r.get("text")
    key = api_key(ROOT / ".env")
    base = ROOT / "outputs" / args.outdir

    todo = []
    for p in pids:
        f = base / f"{p}.json"
        if args.skip_done and f.is_file():
            try:
                x = json.loads(f.read_text(encoding="utf-8"))
                if len(x.get("answers") or {}) >= x.get("n_expected", 999):
                    print(f"  skip {p}", flush=True)
                    continue
            except ValueError:
                pass
        todo.append(p)
    print(f"persons todo={len(todo)}/{len(pids)}  (2 requests each: B then N)")
    res = []
    if args.workers > 1:
        from concurrent.futures import ThreadPoolExecutor

        def guard(p):
            groups = [(cls, sorted(c for c in items if items[c]["cls"] == cls and (p, c) in gold))
                      for cls in ("B", "N")]
            try:
                return run_person(p, cards[p], groups, items, stems, prices, key, args, base)
            except Exception as exc:
                print(f"  FAILED {p}: {type(exc).__name__}: {str(exc)[:140]}", flush=True)
                return {"requests": 0, "cost": 0.0, "failed": True}
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            res = list(ex.map(guard, todo))
    else:
        for p in todo:
            groups = [(cls, sorted(c for c in items if items[c]["cls"] == cls and (p, c) in gold))
                      for cls in ("B", "N")]
            res.append(run_person(p, cards[p], groups, items, stems, prices, key, args, base))
    print(f"\ntotal requests={sum(r['requests'] for r in res)} "
          f"cost=${sum(r['cost'] for r in res):.4f} "
          f"failed={[k for k, r in zip(todo, res) if r.get('failed')] or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())