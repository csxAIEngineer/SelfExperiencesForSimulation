#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mine arm_B_e7.json beyond the headline d_buy: effect shape, filler perception,
free-tier rationality, monotonicity violations, and links to 01 baseline bias.

    python3 scripts/mine_e7.py [--baseline ../01/output/responses]

Writes outputs/evaluate/experience07/e7_mined.csv and prints a per-model table.
Read-only w.r.t. responses; no model calls. Needs a venv with pyarrow+numpy (arm_b import chain).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from popbench.evaluate.arm_b import observation_p_buy  # noqa: E402


def _load(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _pearson(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    vx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    vy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return cov / (vx * vy) if vx and vy else None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--e7", default=str(ROOT / "reports/arm_B_e7.json"))
    ap.add_argument("--responses", default=str(ROOT / "output/responses"))
    ap.add_argument("--baseline", default=None, help="01 responses root for bias correlation")
    ap.add_argument("--csv", default=str(ROOT / "outputs/evaluate/experience07/e7_mined.csv"))
    args = ap.parse_args()
    e7 = json.loads(Path(args.e7).read_text(encoding="utf-8"))
    rows_out = []
    base_bias = {}
    if args.baseline:
        broot = Path(args.baseline)
        if not broot.is_absolute():
            broot = ROOT / broot
        for f in sorted((ROOT.parent / "01/outputs/evaluate/experience01").glob("report__*.json")):
            r = json.loads(f.read_text(encoding="utf-8"))
            pp = r["datasets"]["twin2k_500"]["pricing_person"]
            base_bias[r["model"]] = {
                "dmu_abs_aggregate_tvd": r["benchmark"]["dmu_abs_aggregate_tvd"],
                "glass_delta": (pp.get("glass_delta") or {}).get("value"),
            }
    print(f"{'model':24s} {'d_buy':>6s} {'peak':>4s} {'lo/hi':>6s} {'fillpos':>7s} {'d_t0':>6s} {'low_t0':>6s} {'upH':>3s} {'upL':>3s} {'P50':>5s} {'CIw':>6s}")
    for r in e7:
        m = r["model"]
        gaps = {t: r[f"d_buy_tier_{t}"] for t in range(11)}
        peak = max(gaps, key=lambda t: gaps[t])
        lo_hi = r["d_buy_tiers_0_to_4_mean"] / r["d_buy_tiers_6_to_10_mean"]
        fillpos = (r["P_buy_fill"] - r["P_buy_low"]) / (r["P_buy_high"] - r["P_buy_low"])
        rows = _load(Path(args.responses) / f"{m}__need-inject/twin2k_500/responses.jsonl")
        high0 = observation_p_buy(rows, "high", 0)
        low0 = observation_p_buy(rows, "low", 0)
        upH = len(json.loads(r["P50_high_upward"])) if r.get("P50_high_upward") else 0
        upL = len(json.loads(r["P50_low_upward"])) if r.get("P50_low_upward") else 0
        p50 = "null" if r["P50_high"] is None else "ok"
        ciw = r["d_buy_ci_high"] - r["d_buy_ci_low"]
        rows_out.append({
            "model": m, "d_buy": r["d_buy"], "ci_width": ciw, "peak_tier": peak,
            "low_half_over_high_half": lo_hi, "filler_perceived_need": fillpos,
            "d_buy_tier0": gaps[0], "P_buy_high_tier0": high0, "P_buy_low_tier0": low0,
            "upward_segments_high": upH, "upward_segments_low": upL, "p50_reportable": p50,
            "parse_rate": r["parse_rate"],
            "baseline_dmu": base_bias.get(m, {}).get("dmu_abs_aggregate_tvd"),
            "baseline_glass": base_bias.get(m, {}).get("glass_delta"),
        })
        print(f"{m:24s} {r['d_buy']:6.3f} {peak:4d} {lo_hi:6.2f} {fillpos:7.2f} {gaps[0]:6.3f} {low0:6.3f} {upH:3d} {upL:3d} {p50:>5s} {ciw:6.3f}")
    if base_bias:
        ms = [r["model"] for r in rows_out if r["baseline_dmu"] is not None]
        for key in ("baseline_dmu", "baseline_glass"):
            xs = [next(r[key] for r in rows_out if r["model"] == m) for m in ms]
            ys = [next(r["d_buy"] for r in rows_out if r["model"] == m) for m in ms]
            print(f"corr(d_buy, {key}) over {len(ms)} models = {_pearson(xs, ys):+.3f}")
    out = Path(args.csv)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0]))
        w.writeheader()
        w.writerows(rows_out)
    print("csv:", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())