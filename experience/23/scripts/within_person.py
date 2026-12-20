#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23: within-person "read one person" scores, 0-100 scale.

Three metrics on the primary question, per person then averaged:
  S_rank   = 100*(rank_corr+1)/2      Spearman across concepts -> [0,100], 50=chance
  S_top    = 100*top_hit              predicted-highest concept hits a real-highest
  S_reward = 100*mean(1-dist/span)    per-concept numeric closeness (range gold: 0 inside)

Baseline = 真人均值 (others-mean): mean of OTHER real people's gold answers, no profile.
A model "reads the person" only if it beats this baseline on rank_corr.

    python3 scripts/within_person.py
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from score import dist, point, spearman  # noqa: E402

STUDIES = ["biscuit-2022", "toothpaste-2025", "phone-2024"]
MODELS = ["deepseek-flash", "deepseek-v4-flash", "gemini-3.8-flash", "gemini-3.5-flash",
          "gemini-3.5-flash-lite", "claude-opus-5-5", "MiniMax-M3.1-Flash", "gpt-6.1-terra", "atypica-persona-1"]
SHORT = {"deepseek-flash":"ds-flash","deepseek-v4-flash":"ds-v4","gemini-3.8-flash":"g3.8",
         "gemini-3.5-flash":"g3.5","gemini-3.5-flash-lite":"g3.5L","claude-opus-5-5":"claude",
         "MiniMax-M3.1-Flash":"minimax","gpt-6.1-terra":"terra","atypica-persona-1":"atypica"}


def person_scores(row, answers):
    prim = row["primary"]
    q = next(q for q in row["questions"] if q["id"] == prim)
    span = q["max"] - q["min"]
    real = {r["stimulus_id"]: r["answers"].get(prim) for r in row["responses"]}
    ids = [s for s in real if real[s] is not None]
    pred = {s: answers.get(s, {}).get(prim) for s in ids}
    got = [s for s in ids if pred[s] is not None]
    if not ids:
        return None
    reward = sum(1 - dist(pred[s], real[s]) / span for s in got) / len(ids)
    rc = th = None
    if len(got) == len(ids) and len(ids) >= 2:
        pl = [pred[s] for s in ids]; gl = [point(real[s]) for s in ids]
        if len(set(pl)) > 1 and len(set(gl)) > 1:
            rc = spearman(pl, gl)
        top = max(range(len(ids)), key=lambda i: pl[i])
        th = 1.0 if gl[top] == max(gl) else 0.0
    return {"reward": reward, "rank_corr": rc, "top_hit": th, "n_concepts": len(ids)}


def main():
    out = []
    for study in STUDIES:
        rows = [json.loads(l) for l in (ROOT / f"outputs/{study}/rows.jsonl").read_text(
            encoding="utf-8").splitlines() if l.strip()]
        prim = rows[0]["primary"]
        # others-mean reference
        from collections import defaultdict
        pool = defaultdict(list)
        for r in rows:
            for resp in r["responses"]:
                v = resp["answers"].get(prim)
                if v is not None:
                    pool[resp["stimulus_id"]].append((r["id"], point(v)))
        ref_mean = {c: sum(v for _, v in vs) / len(vs) for c, vs in pool.items()}
        sources = MODELS + ["others-mean", "self-gold"]
        for m in sources:
            per = []
            for r in rows:
                if m == "others-mean":
                    ans = {resp["stimulus_id"]: {prim: ref_mean[resp["stimulus_id"]]}
                           for resp in r["responses"]}
                elif m == "self-gold":
                    # 真人本人：用本人真实答案当"预测" -> 满分上限
                    ans = {resp["stimulus_id"]: {prim: resp["answers"].get(prim)}
                           for resp in r["responses"]}
                else:
                    pf = ROOT / f"output/responses/{m}__{study}/people/{r['id']}.json"
                    if not pf.is_file():
                        continue
                    ans = json.loads(pf.read_text(encoding="utf-8"))["answers"]
                sc = person_scores(r, ans)
                if sc:
                    per.append(sc)
            if not per:
                continue
            def avg(k):
                vals = [p[k] for p in per if p[k] is not None]
                return sum(vals) / len(vals) if vals else None
            rc, th, rw = avg("rank_corr"), avg("top_hit"), avg("reward")
            out.append({"study": study, "model": m, "primary": prim, "n_people": len(per),
                        "S_rank": round(100 * (rc + 1) / 2, 1) if rc is not None else None,
                        "S_top": round(100 * th, 1) if th is not None else None,
                        "S_reward": round(100 * rw, 1) if rw is not None else None,
                        "rank_corr": round(rc, 3) if rc is not None else None,
                        "top_hit": round(th, 3) if th is not None else None,
                        "reward": round(rw, 3) if rw is not None else None})
    (ROOT / "output/within_person.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("=== within-person 读一个人 100分制（S_rank=(r+1)/2*100, S_top=top_hit*100, S_reward=reward*100）===")
    for study in STUDIES:
        print(f"\n## {study} (primary={next(r['primary'] for r in out if r['study']==study)})")
        print(f"{'model':14s} {'S_rank':>7s} {'S_top':>6s} {'S_reward':>8s} | {'rank_corr':>9s} {'top_hit':>7s} {'reward':>7s}")
        rs = [r for r in out if r["study"] == study]
        rs.sort(key=lambda x: -(x["S_rank"] if x["S_rank"] is not None else -1))
        for r in rs:
            tag = {"others-mean": " ←真人均值", "self-gold": " ←真人本人(上限)"}.get(r["model"], "")
            f = lambda v: "—" if v is None else f"{v:.1f}"
            print(f"{SHORT.get(r['model'],r['model']):14s} {f(r['S_rank']):>7s} {f(r['S_top']):>6s} {f(r['S_reward']):>8s} | "
                  f"{f(r['rank_corr']):>9s} {f(r['top_hit']):>7s} {f(r['reward']):>7s}{tag}")
    print(f"\nwrote output/within_person.json ({len(out)} rows)")


if __name__ == "__main__":
    main()