#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Atypica on Twin-2K B (binary) and N (nominal) items for the locked 93 subjects.

Interface: Atypica Persona API (no moderator). Per person the B∪N items they have
gold for (125 each) are split into blocks; each block is one session whose opening
stimulus lists the block's questions, then each question is asked in its own
stimulus and answered via an `answer` action whose `choice` enum is that item's
own option labels (so replies arrive machine-valid).

Pricing items (QID9_*) use the PER-PERSON stem from outcomes.jsonl (product +
price tier differ across people); other items use the catalog QuestionText.
Model choices are canonicalised with popbench.match_option so label variants
("Would purchase" vs the full option text) are not scored as wrong.

    python3 scripts/atypica_twin2k_test.py --persons 2 --workers 2      # pilot
    python3 scripts/atypica_twin2k_test.py --persons 93 --workers 5 --skip-done

Outputs (gitignored): outputs/atypica_twin2k/<pid>.json and raw/<pid>_raw.jsonl
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bench4.core import load_catalog, load_gold, ROOT as BROOT, SAMPLE  # noqa: E402
from popbench.evaluate.options import match_option  # noqa: E402

PRICING = {f"QID9_{i}" for i in range(1, 41)}


def stems_and_options():
    """col -> (question_text_template, options)."""
    cat = json.loads((BROOT.parent.parent / "data/twin2k/question_catalog_and_human_response_csv/"
                      "question_catalog.json").read_text(encoding="utf-8"))
    meta = {}
    for e in cat:
        meta.setdefault(e["QuestionID"], e)
    items = load_catalog()
    out = {}
    for c, m in items.items():
        if m["cls"] not in ("B", "N"):
            continue
        e = meta.get(m["qid"]) or {}
        out[c] = (str(e.get("QuestionText") or "").strip(), list(m.get("options") or []))
    return items, out


def pricing_texts():
    """(pid, qid) -> per-person stem with product and price."""
    path = BROOT.parent.parent / "data/prepro/outcomes/twin2k_500/outcomes.jsonl"
    want = set(json.loads(SAMPLE.read_text(encoding="utf-8"))["subject_ids"])
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        pid = str(r.get("subject_id"))
        if pid not in want:
            continue
        for it in r.get("items") or []:
            qid = str(it.get("question_id"))
            if qid in PRICING:
                out[(pid, qid)] = str(it.get("question_text") or "").strip()
    return out


def run_person(pid, cols, items, stems, prices, cards, key, args, base):
    from atypica_api import persona_turn
    card = cards[pid]
    raw_path = base / "raw" / f"{pid}_raw.jsonl"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    answers, types = {}, {"think": 0, "say": 0, "action": 0}
    usage = {"input_tokens": 0, "output_tokens": 0, "cost": 0.0, "requests": 0}
    # tools stay CONSTANT for the whole person: changing them per request invalidates
    # the server-side prompt cache (measured: cached_tokens=0, 12x cost).
    if args.mode == "oneshot":
        tools = [{"type": "say"},
                 {"type": "action", "name": "answer_all",
                  "description": "Record this person's answers to ALL listed survey questions",
                  "parameters": {"type": "object", "required": ["answers"],
                                 "properties": {"answers": {
                                     "type": "array",
                                     "items": {"type": "object", "required": ["item_id", "choice"],
                                               "additionalProperties": False,
                                               "properties": {
                                                   "item_id": {"type": "string", "enum": cols},
                                                   "choice": {"type": "string"}}}}}}}]
    else:
        tools = [{"type": "think"}, {"type": "say"},
                 {"type": "action", "name": "answer",
                  "description": "Record this person's answer to one survey question",
                  "parameters": {"type": "object", "required": ["item_id", "choice"],
                                 "properties": {"item_id": {"type": "string", "enum": cols},
                                                "choice": {"type": "string",
                                                           "description": "answer text, copied exactly "
                                                                          "from the options listed in the "
                                                                          "question"}}}}]
    blocks = [cols[i:i + args.block] for i in range(0, len(cols), args.block)]
    with raw_path.open("w", encoding="utf-8") as fh:
        for bi, block in enumerate(blocks):
            listing = []
            for c in block:
                text, opts = stems[c]
                if c in PRICING:
                    text = prices.get((pid, c)) or text
                listing.append(f"{c}: {text[:700]}\n    options: {' | '.join(opts)}")
            hist = [{"type": "stimulus",
                     "content": ("You are completing a consumer survey as yourself. You will be asked "
                                 "questions one at a time; answer each as the person you are.")}]
            if args.mode == "oneshot":
                # ONE request per block: the array-valued action carries every answer, which is
                # the only way to batch given "at most one action per response".
                hist = [{"type": "stimulus",
                         "content": ("You are completing a consumer survey as yourself. Answer EVERY "
                                     "question below as the person you are, in a single `answer_all` "
                                     "action: the answers array must contain exactly one entry per "
                                     "question, each with the exact item_id and a choice copied "
                                     "exactly from that question's options.\n" + "\n".join(listing))}]
                for attempt in range(args.retries_per_item):
                    body = persona_turn({"model": "atypica-persona-1", "profile": card,
                                         "tools": tools, "items": hist}, key=key)
                    fh.write(json.dumps(body, ensure_ascii=False) + "\n")
                    usage["requests"] += 1
                    u = body.get("usage") or {}
                    usage["input_tokens"] += int(u.get("input_tokens") or 0)
                    usage["output_tokens"] += int(u.get("output_tokens") or 0)
                    usage["cost"] += float(u.get("cost") or 0.0)
                    for it in body.get("output") or []:
                        types[it["type"]] = types.get(it["type"], 0) + 1
                        if it.get("type") == "action":
                            for a in ((it.get("arguments") or {}).get("answers") or []):
                                cid, ch = a.get("item_id"), a.get("choice")
                                if cid in block and ch and cid not in answers:
                                    answers[cid] = match_option(ch, stems[cid][1]) or ch
                            hist.append({"type": "action_result", "action_id": it["id"],
                                         "content": "Recorded."})
                    missing = [c for c in block if c not in answers]
                    if not missing or attempt + 1 == args.retries_per_item:
                        break
                    hist.append({"type": "stimulus",
                                 "content": "You left these unanswered; add them to the answers array: "
                                            + ", ".join(missing)})
                continue
            for c in block:
                _, opts = stems[c]
                if c in PRICING:
                    text = prices.get((pid, c)) or text
                hist.append({"type": "stimulus",
                             "content": f"Now answer this question. Take the `answer` action with "
                                        f"item_id={c} and choice copied EXACTLY from the options.\n"
                                        f"{c}: {text[:700]}\n    options: {' | '.join(opts)}"})
                text, _ = stems[c]
                got = None
                for attempt in range(args.retries_per_item):
                    # Persona API requires the last item to be a stimulus or an action_result;
                    # a previous reply that only said/thought leaves an invalid tail.
                    if hist[-1]["type"] not in ("stimulus", "action_result"):
                        hist.append({"type": "stimulus",
                                     "content": f"Please answer {c} now: take the `answer` action with "
                                                f"item_id={c} and choice copied exactly from the options."})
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
                        types[it["type"]] = types.get(it["type"], 0) + 1
                        if it.get("type") == "action":
                            a = it.get("arguments") or {}
                            got = a.get("choice")
                            hist.append({"type": "action_result", "action_id": it["id"],
                                         "content": "Recorded."})
                    if got is not None:
                        break
                norm = match_option(got, opts) if got else None
                answers[c] = norm or got
    (base / f"{pid}.json").write_text(
        json.dumps({"pid": pid, "interface": "atypica-persona-twin2k", "answers": answers,
                    "n_expected": len(cols), "item_types": types, "usage": usage},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"  {pid}: {len(answers)}/{len(cols)} answered, think={types['think']} "
          f"requests={usage['requests']} cost=${usage['cost']:.4f}", flush=True)
    return usage


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--persons", type=int, default=2)
    ap.add_argument("--block", type=int, default=30)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--retries-per-item", type=int, default=2)
    ap.add_argument("--mode", choices=["peritem", "oneshot"], default="peritem",
                    help="peritem = one request per question; oneshot = one request per block "
                         "using an array-valued action (API allows one action per response)")
    ap.add_argument("--skip-done", action="store_true")
    ap.add_argument("--outdir", default="atypica_twin2k",
                    help="separate dir per variant so paid results are never overwritten")
    args = ap.parse_args(argv)
    from atypica_api import api_key

    items, stems = stems_and_options()
    gold = load_gold(items)
    prices = pricing_texts()
    pids = json.loads(SAMPLE.read_text(encoding="utf-8"))["subject_ids"][: args.persons]
    cards_path = BROOT.parent.parent / "data/prepro/twin2k_500/cards.jsonl"
    cards = {}
    for line in cards_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        sid = str(r.get("subject_id") or r.get("pid"))
        if sid in set(pids):
            cards[sid] = (r.get("card_text") or r.get("persona") or r.get("text")
                          or json.dumps({k: v for k, v in r.items() if k != "subject_id"},
                                        ensure_ascii=False)[:4000])
    key = api_key(ROOT / ".env")
    base = ROOT / "outputs" / args.outdir
    base.mkdir(parents=True, exist_ok=True)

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
    cols_by = {p: sorted(c for c in items if items[c]["cls"] in ("B", "N") and (p, c) in gold)
               for p in todo}
    print(f"persons={len(todo)} items/person={sorted({len(v) for v in cols_by.values()})} "
          f"block={args.block} workers={args.workers}")
    if args.workers > 1:
        from concurrent.futures import ThreadPoolExecutor
        def guard(p):
            try:
                return run_person(p, cols_by[p], items, stems, prices, cards, key, args, base)
            except Exception as exc:
                print(f"  FAILED {p}: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
                return {"requests": 0, "cost": 0.0, "failed": True}
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            res = list(ex.map(guard, todo))
    else:
        res = [run_person(p, cols_by[p], items, stems, prices, cards, key, args, base) for p in todo]
    tot = sum(r["cost"] for r in res)
    failed = [k for k, r in zip(todo, res) if r.get("failed")]
    print(f"\ntotal requests={sum(r['requests'] for r in res)} cost=${tot:.4f} failed={failed or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())