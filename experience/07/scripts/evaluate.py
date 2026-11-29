#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""07 need-state evaluation: P_buy by need state (high / low / fill) + d_buy + cluster CI.

Rewritten 2026-11-30: pooled twin-fidelity scores (person / matched / G1) are
intentionally NOT computed here. With a need sentence injected, "does the pooled
arm look like the human" is not the question 07 asks; the per-state intervention
effect is. Fidelity for 07 lives in 13's scorecard (suite 3, need-inject-phase1).

This file deliberately DIVERGES from the 01-synced evaluate.py — do not overwrite
it with the generic version.

    python3 evaluate.py                                    # 7 storages from evaluate.json
    python3 evaluate.py --baseline ../01/output/responses  # add fill-minus-baseline column
    python3 evaluate.py --csv out.csv                      # long-form csv destination
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from popbench.evaluate.arm_b import (  # noqa: E402
    bootstrap_d_buy,
    d_buy,
    e7_pass,
    observation_p_buy,
)

STATES = ("high", "low", "fill")


def _load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _rel(value: object) -> Path:
    p = Path(str(value))
    return p if p.is_absolute() else ROOT / p


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="07: P_buy by need state, d_buy + cluster CI.")
    parser.add_argument("config", nargs="?", default=str(ROOT / "simulation" / "evaluate.json"))
    parser.add_argument("--baseline", default=None,
                        help="01 responses root (e.g. ../01/output/responses) for fill-minus-baseline")
    parser.add_argument("--csv", default=str(ROOT / "outputs/evaluate/experience07/need_state_p_buy.csv"))
    args = parser.parse_args(argv)
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    models = config.get("models") or [config["model"]]
    responses_root = _rel(config["responses_dir"])

    long_rows: list[dict] = []
    rc = 0
    for storage in models:
        path = responses_root / storage / "twin2k_500" / "responses.jsonl"
        if not path.is_file():
            print(f"error[{storage}]: missing {path}", file=sys.stderr)
            rc = 1
            continue
        rows = _load(path)
        per = {}
        for state in STATES:
            subset = [r for r in rows if r.get("need_state") == state]
            per[state] = {"n_offers": len(subset), "p_buy": observation_p_buy(rows, state)}
        boot = bootstrap_d_buy(rows)
        point = d_buy(rows)
        ci_lo, ci_hi = boot.get("ci_low"), boot.get("ci_high")
        base_p = None
        if args.baseline:
            bpath = _rel(args.baseline) / storage.replace("__need-inject", "") / "twin2k_500" / "responses.jsonl"
            if bpath.is_file():
                from popbench.evaluate.options import NO_OPTION, YES_OPTION, code_purchase
                book = {NO_OPTION: 0, YES_OPTION: 1}
                brows = _load(bpath)
                codes = [code_purchase(str(r.get("answer") or "").strip(), book) for r in brows]
                codes = [c for c in codes if c is not None]
                base_p = sum(codes) / len(codes) if codes else None
        fill_gap = (per["fill"]["p_buy"] - base_p) if (base_p is not None and per["fill"]["p_buy"] is not None) else None
        report = {
            "model": storage,
            "states": per,
            "d_buy": point,
            "d_buy_ci_low": ci_lo,
            "d_buy_ci_high": ci_hi,
            "e7_pass": e7_pass(point, ci_lo, ci_hi),
            "baseline_p_buy": base_p,
            "fill_minus_baseline": fill_gap,
        }
        out = ROOT / "outputs/evaluate/experience07" / f"need_state__{storage}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for state in STATES:
            long_rows.append({"model": storage, "need_state": state, **per[state]})
        fb = f"{fill_gap:+.4f}" if fill_gap is not None else "   n/a"
        print(f"{storage:36s} high={per['high']['p_buy']:.4f} low={per['low']['p_buy']:.4f} "
              f"fill={per['fill']['p_buy']:.4f} | d_buy={point:.4f} [{ci_lo:.3f},{ci_hi:.3f}] "
              f"e7={report['e7_pass']} | fill-base={fb}")
    csv_path = Path(args.csv)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["model", "need_state", "n_offers", "p_buy"])
        w.writeheader()
        w.writerows(long_rows)
    print(f"csv: {csv_path}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())