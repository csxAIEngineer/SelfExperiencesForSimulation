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