#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Card-information causal contrast on PSI (narrative vs demo-only card).

Reads two four-dim profiles (same persons/items, different persona card) and
reports per-dim deltas = card-information effect. Canonical experiment: 22;
this mirror lives in 21 for benchmark-side analysis.

    python3 scripts/psi_card_effect.py A.json B.json [--out JSON]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("a", help="narrative-arm profile")
    ap.add_argument("b", help="demo-arm profile")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    a = json.loads(Path(args.a).read_text(encoding="utf-8"))
    b = json.loads(Path(args.b).read_text(encoding="utf-8"))
    rows = []
    for k in ("S_D1", "S_D2", "S_D3", "S_D4"):
        rows.append({"metric": k, "narrative": a["scores"][k], "demo": b["scores"][k],
                     "delta": round(a["scores"][k] - b["scores"][k], 2)})
    rows.append({"metric": "D1_exact", "narrative": a["D1"]["micro"], "demo": b["D1"]["micro"],
                 "delta": round(a["D1"]["micro"] - b["D1"]["micro"], 4)})
    rows.append({"metric": "D1_tol1", "narrative": a["D1"]["tol1_micro"], "demo": b["D1"]["tol1_micro"],
                 "delta": round(a["D1"]["tol1_micro"] - b["D1"]["tol1_micro"], 4)})
    rows.append({"metric": "D2_r", "narrative": a["D2"]["pearson"], "demo": b["D2"]["pearson"],
                 "delta": round(a["D2"]["pearson"] - b["D2"]["pearson"], 4)})
    rows.append({"metric": "D4_sd", "narrative": a["D4"]["sd_ratio"], "demo": b["D4"]["sd_ratio"],
                 "delta": round(a["D4"]["sd_ratio"] - b["D4"]["sd_ratio"], 4)})
    out = {"n": a["D2"]["n"], "rows": rows,
           "tiers": {"narrative": a["tiers"]["tier"], "demo": b["tiers"]["tier"]}}
    for r in rows:
        print(f"{r['metric']:10s} narrative={r['narrative']:.4f} demo={r['demo']:.4f} "
              f"delta={r['delta']:+.4f}")
    print("tiers:", out["tiers"], "n:", out["n"])
    if args.out:
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
