#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23 simulate: CR API simulates each person answering the concept-test sheet.

Persona card = the row's profile text verbatim (Chinese). For each person we walk their
stimuli in the task's order on ONE conversation history (mirrors the HumanSim harness):
setting.first -> concept + score sheet -> answer -> setting.next -> next concept ...
The model replies one JSON object per concept with one key per question id.

DeepSeek/GLM are thinking models: max_tokens must be >= 2000 (reasoning eats budget).

    python3 scripts/simulate.py --model deepseek-v4-flash --study biscuit-2022
    python3 scripts/simulate.py --model deepseek-v4-flash --limit 1     # smoke
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cr_api import CRClient, CRError  # noqa: E402
from cr_api.client import is_thinking_model  # noqa: E402

# biscuit-2022 times_of_10: the paper sheet offered buckets, humans picked a bucket.
# Source: external/humansim-bench/build/concept_test_zh/biscuit_2022/rows.py TIMES
TIMES_BUCKETS = {"1-2次": (1, 2), "3-4次": (3, 4), "5-6次": (5, 6),
                 "7-8次": (7, 8), "9-10次": (9, 10)}


def is_bucket(q):
    return q["id"] == "times_of_10"


def sheet_format(questions):
    ex = {}
    for q in questions:
        if is_bucket(q):
            ex[q["id"]] = "1-2次"
        elif q["type"] == "choice":
            ex[q["id"]] = q["options"][0]
        elif q["type"] == "amount":
            ex[q["id"]] = 0
        else:
            ex[q["id"]] = q["min"]
    return json.dumps(ex, ensure_ascii=False)


def sheet_text(questions):
    lines = []
    for q in questions:
        if is_bucket(q):
            opts = "、".join(TIMES_BUCKETS)
            lines.append(f"- {q['text']}：从这些档位里选一个填（{opts}），不要填单个数字")
        elif q["type"] == "choice":
            opts = "、".join(f"{lab}（{o}）" for o, lab in zip(q["options"], q.get("labels", q["options"])))
            lines.append(f"- {q['text']}：选一个，{opts}")
        elif q["type"] == "amount":
            lines.append(f"- {q['text']}（填一个正数，单位{q.get('unit','')}）")
        else:
            lines.append(f"- {q['text']}（填 {q['min']}–{q['max']} 的整数）")
    return "要回答的题目：\n" + "\n".join(lines)


def read_sheet(questions, values):
    sheet = {}
    for q in questions:
        v = values.get(q["id"])
        if is_bucket(q):
            # accept bucket label ("1-2次"), {"min","max"}, or a plain integer (map to its bucket)
            if isinstance(v, str) and v in TIMES_BUCKETS:
                lo, hi = TIMES_BUCKETS[v]
                sheet[q["id"]] = {"min": lo, "max": hi}
            elif isinstance(v, dict) and "min" in v and "max" in v:
                sheet[q["id"]] = {"min": int(v["min"]), "max": int(v["max"])}
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                iv = int(v)
                match = [(lo, hi) for lo, hi in TIMES_BUCKETS.values() if lo <= iv <= hi]
                if match:
                    sheet[q["id"]] = {"min": match[0][0], "max": match[0][1]}
                elif iv == 0:
                    sheet[q["id"]] = {"min": 0, "max": 0}
                else:
                    return None
            else:
                return None
        elif q["type"] == "choice":
            if v not in q["options"]:
                return None
            sheet[q["id"]] = v
        elif isinstance(v, bool) or not isinstance(v, (int, float)):
            return None
        elif q["type"] == "amount":
            if v <= 0:
                return None
            sheet[q["id"]] = v
        else:
            if not (q["min"] <= v <= q["max"]):
                return None
            sheet[q["id"]] = v
    return sheet


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--model", default="deepseek-v4-flash")
    ap.add_argument("--study", default="biscuit-2022")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--temperature", type=float, default=0.0)
    ap.add_argument("--max-tokens", type=int, default=4000)
    ap.add_argument("--attempts", type=int, default=4)
    ap.add_argument("--run", type=int, default=0, help="run index for repeated sampling (run>=1 -> temp 1.0, dir suffix _r<N>)")
    args = ap.parse_args(argv)

    rows = [json.loads(l) for l in (ROOT / "outputs" / args.study / "rows.jsonl").read_text(
        encoding="utf-8").splitlines() if l.strip()]
    if args.limit:
        rows = rows[: args.limit]
    client = CRClient(env_path=str(ROOT / ".env"))
    suffix = f"_r{args.run}" if args.run >= 1 else ""
    temp = 1.0 if args.run >= 1 else args.temperature
    out = ROOT / "output/responses" / f"{args.model}__{args.study}{suffix}"
    (out / "people").mkdir(parents=True, exist_ok=True)

    system_tpl = ("你就是下面资料里的这个人，正在参加一项消费者调研。按这个人会怎么回答来答，"
                  "要符合他是谁，不要按一般人的平均水平答。每次只回复一行 JSON，不要别的文字：{fmt}\n\n"
                  "<profile>\n{profile}\n</profile>")

    def run_person(r):
        pf = out / "people" / f"{r['id']}.json"
        if pf.is_file():
            return json.loads(pf.read_text(encoding="utf-8"))
        questions = r["questions"]
        fmt = sheet_format(questions)
        system = system_tpl.format(fmt=fmt, profile=r["profile"])
        messages = [{"role": "system", "content": system}]
        answers = {}
        usage_tot = {"input": 0, "output": 0, "reasoning": 0}
        for i, s in enumerate(r["stimuli"]):
            lead = r["setting"]["first"] if i == 0 else r["setting"]["next"]
            user = (f"{lead}\n\n{r['setting']['label'].format(id=s['id'])}\n{s['text']}\n\n"
                    + sheet_text(questions))
            messages.append({"role": "user", "content": user})
            sheet = None
            for k in range(args.attempts):
                try:
                    mt = args.max_tokens if is_thinking_model(args.model) else None
                    res = client.chat(messages, model=args.model, temperature=temp,
                                      max_tokens=mt, timeout=300)
                    raw = res.content or ""
                    u = getattr(res, "raw", {}) or {}
                    uu = u.get("usage") or {}
                    usage_tot["input"] += uu.get("prompt_tokens", 0)
                    usage_tot["output"] += uu.get("completion_tokens", 0)
                    m = re.search(r"\{.*\}", raw, re.S)
                    if m:
                        sheet = read_sheet(questions, json.loads(m.group()))
                    if sheet:
                        messages.append({"role": "assistant", "content": raw})
                        break
                except (CRError, OSError, TimeoutError, ValueError) as e:
                    time.sleep(min(20, 2 ** k))
            if sheet:
                answers[s["id"]] = sheet
            else:
                messages.pop()  # drop unanswered user turn
        rec = {"id": r["id"], "study": r["study"], "model": args.model,
               "answers": answers, "n_concepts": len(r["stimuli"]),
               "n_answered": len(answers), "usage": usage_tot}
        pf.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  {r['id']}: {len(answers)}/{len(r['stimuli'])} concepts answered", flush=True)
        return rec

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(run_person, rows))
    (out / "summary.json").write_text(json.dumps(
        {"model": args.model, "study": args.study, "n_people": len(results),
         "answered": sum(x["n_answered"] for x in results),
         "concepts": sum(x["n_concepts"] for x in results)}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    print(f"\n{args.model} {args.study}: {len(results)} people, "
          f"{sum(x['n_answered'] for x in results)}/{sum(x['n_concepts'] for x in results)} concept-sheets")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())