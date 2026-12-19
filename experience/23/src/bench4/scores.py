# -*- coding: utf-8 -*-
"""G1 normalized scores for binary (B) arms, identical formulas/anchors to 01 evaluate.g1_scores.

S_pos = 100*clip01((dmu_floor-|dmu|)/(dmu_floor-dmu_ceiling))
S_r   = 100*clip01((r-r_floor)/(r_ceiling-r_floor))
S_sd  = 100*clip01(sdr/sdr_ceiling); S_sd* = S_sd (binary); S_gate = min(S_r, S_sd*)
criteria: c1 = S_r>=50 and fisher ci_lo>0; c2 = S_sd*>=50; c3 = S_gate>=50.
"""
from __future__ import annotations

import json
import math
from pathlib import Path


def _clip01(x):
    return max(0.0, min(1.0, x))


def g1_scores(dmu, r, sdr, n, anchors_path: Path, wave: str = "wave4") -> dict:
    payload = json.loads(Path(anchors_path).read_text(encoding="utf-8"))
    g1 = payload["g1"] if wave == "wave3" else payload["secondary_wave_anchors"]["g1"]
    if g1.get("truth_wave") != wave:
        raise ValueError(f"anchors truth_wave {g1.get('truth_wave')} != {wave}")
    out = {"anchors_wave": wave, "anchors_source": str(anchors_path)}
    if dmu is None or r is None or sdr is None or n < 4:
        out.update({"S_pos": None, "S_r": None, "S_sd": None, "S_sd_star": None,
                    "S_gate": None, "g1_criteria_1_3_pass": None})
        return out
    s_pos = 100 * _clip01((g1["dmu_floor"] - dmu) / (g1["dmu_floor"] - g1["dmu_ceiling"]))
    s_r = 100 * _clip01((r - g1["r_floor"]) / (g1["r_ceiling"] - g1["r_floor"]))
    s_sd = 100 * _clip01(sdr / g1["sdr_ceiling"]) if g1["sdr_ceiling"] else float("nan")
    z = math.atanh(max(-0.999999, min(0.999999, r)))
    se = 1.0 / math.sqrt(n - 3)
    ci_lo = math.tanh(z - 1.959963985 * se)
    s_sd_star = s_sd
    s_gate = min(s_r, s_sd_star)
    c1 = s_r >= 50 and ci_lo > 0
    c2 = s_sd_star >= 50
    c3 = s_gate >= 50
    out.update({"S_pos": s_pos, "S_r": s_r, "S_sd": s_sd, "S_sd_star": s_sd_star,
                "S_gate": s_gate, "g1_criteria_1_3_pass": bool(c1 and c2 and c3)})
    return out

def four_scores(acc, chance, r, tvd, sdr, cls, retest, noise, sdr_ceiling, logerr=None, mae_norm=None):
    """0-100 scores for the four dims (gate deferred). Higher = better.

    S_D1: above-chance fraction toward ceiling (B: human retest acc; N/O: 1.0)
          A (amount/free-number): 1 - MAE/span (span = gold range), same form as O numeric.
          mae_norm = mean|pred-real| / span passed in; logerr kept as secondary only.
    S_D2: r / reliability ceiling (B: retest r; N/O/A: noise-floor CI high)
    S_D3: 100*(1-tvd) distribution overlap (human noise band reported separately)
    S_D4: sdr / dispersion ceiling (B: wave4 sdr_ceiling; N/O/A: 1.0)
    """
    out = {}
    if cls == "A":
        out["S_D1"] = 100 * _clip01(1 - mae_norm) if mae_norm is not None else None
    else:
        ceil1 = (retest or {}).get("D1_acc") if cls == "B" else 1.0
        out["S_D1"] = 100 * _clip01((acc - chance) / (ceil1 - chance)) if (
            acc is not None and ceil1 is not None and ceil1 > chance) else None
    ceil2 = (retest or {}).get("D2_r") if cls == "B" else ((noise or {}).get("D2_r_ci") or [None, None])[1]
    out["S_D2"] = 100 * _clip01(r / ceil2) if (r is not None and ceil2) else None
    out["S_D2_over_ceiling"] = bool(r is not None and ceil2 and r > ceil2)
    out["S_D3"] = 100 * _clip01(1 - tvd) if tvd is not None else None
    ceil4 = sdr_ceiling if cls == "B" else 1.0
    out["S_D4"] = 100 * _clip01(sdr / ceil4) if (sdr is not None and ceil4) else None
    return out


def tiers(res, noise, cls="B"):
    """Gate v2 (2026-12-01 decisions): hybrid philosophy, per-class labels, no overall gate.

    T1 distribution-usable : tvd <= human noise-band CI_high AND ks <= CI_high
    T2 individual-twin     : S_D1,S_D2,S_D4 >= 50 AND D2 fisher ci_low > 0 AND not over_ceiling
    tier = highest passed (T2 > T1 > T3); T1/T2 evaluated independently.
    """
    sc = res.get("scores") or {}
    d2, d3, d4 = res.get("D2") or {}, res.get("D3") or {}, res.get("D4") or {}
    nz = noise or {}
    t_hi = (nz.get("D3_tvd_ci") or [None, None])[1]
    k_hi = (nz.get("D4_ks_ci") or [None, None])[1]
    tvd, ks = d3.get("mean_tvd"), d4.get("ks")
    t1 = bool(tvd is not None and ks is not None and t_hi is not None and k_hi is not None
              and tvd <= t_hi and ks <= k_hi)
    # D1 has a human-retest anchor only for binary items; for N/O the exact-match
    # ceiling is uncalibrated, so D1 is reported but does NOT gate (design doc v0.1 §5.2).
    # A (amount/free-number): S_D1 = exp(-logerr) IS calibrated (1.0=perfect ratio match),
    # so it gates like B.
    d1_ok = (sc.get("S_D1") is not None and sc["S_D1"] >= 50) if cls in ("B", "A") else True
    t2 = bool(d1_ok
              and all(sc.get(k) is not None and sc[k] >= 50 for k in ("S_D2", "S_D4"))
              and (d2.get("ci_low") or 0) > 0 and not sc.get("S_D2_over_ceiling"))
    return {"T1": t1, "T2": t2, "d1_gates": cls in ("B", "A"),
            "tier": "T2" if t2 else ("T1" if t1 else "T3")}
