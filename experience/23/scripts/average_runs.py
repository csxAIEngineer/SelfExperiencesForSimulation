#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23: average within-person scores over repeated runs (run0 + _r1.._r9).

For each model x study, collect all run dirs, compute per-run S_rank/S_top/S_reward,
then report mean +/- std across runs. Stabilizes small-n (phone n=3) estimates.

    python3 scripts/average_runs.py --study phone-2024
"""
from __future__ import annotations
import argparse, json, statistics, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from within_person import person_scores  # noqa: E402

MODELS = ["deepseek-flash", "deepseek-v4-flash", "gemini-3.8-flash", "gemini-3.5-flash",
          "gemini-3.5-flash-lite", "claude-opus-5-5", "MiniMax-M3.1-Flash", "gpt-6.1-terra",
          "atypica-persona-1"]
SHORT = {"deepseek-flash":"ds-flash","deepseek-v4-flash":"ds-v4","gemini-3.8-flash":"g3.8",
         "gemini-3.5-flash":"g3.5","gemini-3.5-flash-lite":"g3.5L","claude-opus-5-5":"claude",
         "MiniMax-M3.1-Flash":"minimax","gpt-6.1-terra":"terra","atypica-persona-1":"atypica"}


def run_dirs(model, study, mode="full"):
    base = ROOT / "output/responses"
    if mode == "full":
        dirs = [base / f"{model}__{study}"]
        dirs += sorted(base.glob(f"{model}__{study}_r*"))
        # exclude profile-mode variants (_extract / _role)
        dirs = [d for d in dirs if not d.name.endswith("_extract") and "_extract_r" not in d.name
                and not d.name.endswith("_role") and "_role_r" not in d.name]
    else:
        dirs = [base / f"{model}__{study}_{mode}"]
        dirs += sorted(base.glob(f"{model}__{study}_r*_{mode}"))
    return [d for d in dirs if (d / "people").is_dir()]


def score_run(rows, d):
    per = []
    for r in rows:
        pf = d / "people" / f"{r['id']}.json"
        if not pf.is_file():
            continue
        ans = json.loads(pf.read_text(encoding="utf-8"))["answers"]
        sc = person_scores(r, ans)
        if sc:
            per.append(sc)
    if not per:
        return None
    def avg(k):
        vals = [p[k] for p in per if p[k] is not None]
        return sum(vals) / len(vals) if vals else None
    rc, th, rw = avg("rank_corr"), avg("top_hit"), avg("reward")
    return {"S_rank": 100 * (rc + 1) / 2 if rc is not None else None,
            "S_top": 100 * th if th is not None else None,
            "S_reward": 100 * rw if rw is not None else None,
            "n_people": len(per)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--study", default="phone-2024")
    ap.add_argument("--profile-mode", default="full", help="full | extract | role")
    args = ap.parse_args(argv)
    rows = [json.loads(l) for l in (ROOT / f"outputs/{args.study}/rows.jsonl").read_text(
        encoding="utf-8").splitlines() if l.strip()]
    out = []
    for m in MODELS:
        runs = []
        for d in run_dirs(m, args.study, args.profile_mode):
            sc = score_run(rows, d)
            if sc:
                runs.append(sc)
        if not runs:
            continue
        def ms(k):
            vals = [r[k] for r in runs if r[k] is not None]
            if not vals:
                return None, None, 0
            return statistics.mean(vals), (statistics.stdev(vals) if len(vals) > 1 else 0.0), len(vals)
        rk, rk_sd, n = ms("S_rank"); tp, tp_sd, _ = ms("S_top"); rw, rw_sd, _ = ms("S_reward")
        out.append({"model": m, "study": args.study, "n_runs": len(runs),
                    "S_rank_mean": round(rk, 1) if rk is not None else None, "S_rank_sd": round(rk_sd, 1),
                    "S_top_mean": round(tp, 1) if tp is not None else None, "S_top_sd": round(tp_sd, 1),
                    "S_reward_mean": round(rw, 1) if rw is not None else None, "S_reward_sd": round(rw_sd, 1)})
    tag = args.study if args.profile_mode == "full" else f"{args.study}_{args.profile_mode}"
    (ROOT / "output" / f"averaged__{tag}.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"=== {tag} 多次运行平均（mean±sd over runs）===")
    print(f"{'model':12s} {'runs':>4s} {'S_rank':>14s} {'S_top':>14s} {'S_reward':>14s}")
    for r in sorted(out, key=lambda x: -(x["S_rank_mean"] or 0)):
        f = lambda v, s: "—" if v is None else f"{v:.1f}±{s:.1f}"
        print(f"{SHORT.get(r['model'],r['model']):12s} {r['n_runs']:4d} "
              f"{f(r['S_rank_mean'],r['S_rank_sd']):>14s} {f(r['S_top_mean'],r['S_top_sd']):>14s} "
              f"{f(r['S_reward_mean'],r['S_reward_sd']):>14s}")
    print(f"\nwrote output/averaged__{tag}.json")


if __name__ == "__main__":
    raise SystemExit(main())