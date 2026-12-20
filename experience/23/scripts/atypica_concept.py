#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23: Atypica Persona API on ConceptTest-ZH (mirrors official harness agent).

Per person: profile = row profile (compress to <=20k chars via gpt-6.1-sol if longer,
like the official fit_profile). Walk stimuli in order on ONE items history; each concept
is a stimulus (setting + concept text + score sheet), answered via a fill_score_sheet
action built from the questions (one field per question, enum for choice). think enabled.

    python3 scripts/atypica_concept.py --study biscuit-2022
"""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from atypica_api import api_key, persona_turn  # noqa: E402
from cr_api import CRClient  # noqa: E402

PROFILE_LIMIT = 20000
COMPRESS_TARGET = (15000, 18000)
COMPRESS_INSTRUCTIONS = f"""下面是一个真人的资料，可能是一场访谈的原文。请把它改写得更短，用来让别人扮演这个人。改写后在 {COMPRESS_TARGET[0]} 到 {COMPRESS_TARGET[1]} 个汉字之间：字数够用，就多留细节和原话，不要删到更短。
- 保留这个人说过的事实、经历、习惯、偏好、顾虑、花钱的方式、做决定的理由，以及这个人自己的说法和口头禅。能用原话的地方用原话。
- 删掉寒暄、重复、口水话、主持人的追问和铺垫；主持人的问题只在需要它才能看懂回答时，用几个字带上。
- 不加入资料里没有的内容，不总结成"这是一个……的人"这类评价，不推测。
- 用第一人称、按原来的话题顺序写。只输出改写后的资料。"""


def sheet_tool(questions):
    props = {}
    for q in questions:
        if q["type"] == "choice":
            props[q["id"]] = {"type": "string", "enum": q["options"], "description": q["text"]}
        elif q["type"] == "amount":
            props[q["id"]] = {"type": "number", "minimum": 0, "description": f"{q['text']}（{q.get('unit','')}）"}
        else:
            kind = "integer" if q.get("step", 1) == 1 else "number"
            props[q["id"]] = {"type": kind, "minimum": q["min"], "maximum": q["max"], "description": q["text"]}
    props["reason"] = {"type": "string", "description": "为什么这样答，一两句话"}
    return {"type": "action", "name": "fill_score_sheet",
            "description": "把自己对这一款的回答写下来。",
            "parameters": {"type": "object", "required": list(props),
                           "properties": props, "additionalProperties": False}}


def sheet_text(questions):
    lines = []
    for q in questions:
        if q["type"] == "choice":
            opts = "、".join(f"{lab}（{o}）" for o, lab in zip(q["options"], q.get("labels", q["options"])))
            lines.append(f"- {q['text']}：选一个，{opts}")
        else:
            lines.append(f"- {q['text']}")
    return "要回答的题目：\n" + "\n".join(lines)


def read_sheet(questions, values):
    sheet = {}
    for q in questions:
        v = values.get(q["id"])
        if q["type"] == "choice":
            ok = v in q["options"]
        elif isinstance(v, bool) or not isinstance(v, (int, float)):
            ok = False
        elif q["type"] == "amount":
            ok = v > 0
        else:
            ok = q["min"] <= v <= q["max"]
        if not ok:
            return None
        sheet[q["id"]] = v
    return sheet


def fit_profile(profile, cr):
    if len(profile) <= PROFILE_LIMIT:
        return profile, 0.0
    # cache compressed profile by hash so reruns don't re-pay / re-timeout
    import hashlib
    cdir = ROOT / "output" / "compressed_profiles"
    cdir.mkdir(parents=True, exist_ok=True)
    cf = cdir / f"{hashlib.sha1(profile.encode()).hexdigest()}.json"
    if cf.is_file():
        d = json.loads(cf.read_text(encoding="utf-8"))
        return d["profile"], d.get("cost", 0.0)
    src = profile; cost = 0.0
    for _ in range(3):
        res = cr.chat([{"role": "user", "content": COMPRESS_INSTRUCTIONS + "\n\n" + src}],
                      model="gpt-6.1-terra", temperature=1.0, timeout=900)
        text = (res.content or "").strip()
        u = (getattr(res, "raw", {}) or {}).get("usage") or {}
        cost += (u.get("prompt_tokens", 0) * 2.0 + u.get("completion_tokens", 0) * 10.0) / 1e6
        if 0 < len(text) <= PROFILE_LIMIT:
            cf.write_text(json.dumps({"profile": text, "cost": cost}, ensure_ascii=False), encoding="utf-8")
            return text, cost
        if 0 < len(text) < len(src):
            src = text
    raise RuntimeError("could not compress profile under limit")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--study", default="biscuit-2022")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--run", type=int, default=0, help="run index for repeated sampling (run>=1 -> dir suffix _r<N>)")
    ap.add_argument("--profile-mode", choices=["full", "extract"], default="full",
                    help="extract = keep only respondent turns (drop moderator noise)")
    args = ap.parse_args(argv)
    rows = [json.loads(l) for l in (ROOT / "outputs" / args.study / "rows.jsonl").read_text(
        encoding="utf-8").splitlines() if l.strip()]
    if args.limit:
        rows = rows[: args.limit]
    key = api_key(ROOT / ".env")
    cr = CRClient(env_path=str(ROOT / ".env"))
    suffix = f"_r{args.run}" if args.run >= 1 else ""
    if args.profile_mode != "full":
        suffix += f"_{args.profile_mode}"
    out = ROOT / f"output/responses/atypica-persona-1__{args.study}{suffix}"
    (out / "people").mkdir(parents=True, exist_ok=True)

    def prep_profile(text):
        if args.profile_mode == "extract":
            kept = []
            for ln in text.split("\n"):
                s = ln.strip()
                if s.startswith("受访者") or s.startswith("基本信息") or s.startswith("以下"):
                    kept.append(s)
            return "\n".join(kept)
        return text

    def run(r):
        pf = out / "people" / f"{r['id']}.json"
        if pf.is_file():
            return json.loads(pf.read_text(encoding="utf-8"))
        profile, comp_cost = fit_profile(prep_profile(r["profile"]), cr)
        tool = sheet_tool(r["questions"])
        items = []; answers = {}; cost = comp_cost
        for i, s in enumerate(r["stimuli"]):
            lead = r["setting"]["first"] if i == 0 else r["setting"]["next"]
            content = f"{lead}\n\n{r['setting']['label'].format(id=s['id'])}\n{s['text']}\n\n{sheet_text(r['questions'])}"
            items.append({"type": "stimulus", "content": content})
            sheet = None
            for attempt in range(3):
                body = persona_turn({"model": "atypica-persona-1", "profile": profile,
                                     "tools": [{"type": "think"}, tool], "items": items}, key=key, timeout=600)
                cost += (body.get("usage") or {}).get("cost", 0.0)
                output = body.get("output") or []
                items.extend(output)
                last = output[-1] if output else None
                if body.get("stop_reason") == "action" and last and last.get("name") == "fill_score_sheet":
                    sheet = read_sheet(r["questions"], last.get("arguments") or {})
                    if sheet:
                        items.append({"type": "action_result", "action_id": last["id"], "content": "已写好。"})
                        break
                if body.get("stop_reason") in ("end_turn", "max_items"):
                    items.append({"type": "stimulus", "content": "请把这一款的评分表填完（fill_score_sheet）。"})
            if sheet:
                answers[s["id"]] = sheet
        rec = {"id": r["id"], "study": args.study, "model": "atypica-persona-1",
               "answers": answers, "n_concepts": len(r["stimuli"]), "n_answered": len(answers),
               "compressed": len(profile) != len(r["profile"]), "cost_usd": round(cost, 4)}
        pf.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  {r['id']}: {len(answers)}/{len(r['stimuli'])} answered, cost=${cost:.3f}", flush=True)
        return rec

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        res = list(ex.map(run, rows))
    print(f"\natypica-persona-1 {args.study}: {len(res)} people, "
          f"{sum(x['n_answered'] for x in res)}/{sum(x['n_concepts'] for x in res)} sheets, "
          f"total ${sum(x['cost_usd'] for x in res):.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())