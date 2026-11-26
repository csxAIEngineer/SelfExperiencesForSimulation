"""Compute and lock human-retest ceiling / zero-information floor.

Anchors must be written to the datasheet before any model score is computed.
They are never back-solved from model output.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from .constants import OOS100_WAVE3_ANCHORS, PRIMARY_TRUTH_WAVE, R_FLOOR
from .g1 import G1Anchors, dmu_aggregate, person_means
from .stats import pearson_r, sd


@dataclass
class LockedAnchors:
    g1: G1Anchors
    pricing_item_agree: float
    n: int
    sample: str
    pid_sha256: str
    checked_against_registered_oos100: dict | None

    def to_dict(self) -> dict:
        return asdict(self)


def compute_g1_anchors(
    wave3: np.ndarray,
    wave4: np.ndarray,
    *,
    sample: str,
    pid_sha256: str,
    truth_wave: str = PRIMARY_TRUTH_WAVE,
) -> LockedAnchors:
    """Ceiling = the other human wave treated as a 'model'; floor = all-not-buy.

    Primary truth is wave3: y = wave3, retest = wave4.
    If truth_wave is wave4, the roles swap. Both must be reported and labeled.
    """
    w3 = np.asarray(wave3, dtype=float)
    w4 = np.asarray(wave4, dtype=float)
    if w3.shape != w4.shape:
        raise ValueError("wave3 and wave4 matrices must have the same shape")
    if truth_wave == "wave3":
        y, retest = w3, w4
    elif truth_wave == "wave4":
        y, retest = w4, w3
    else:
        raise ValueError(f"unknown truth wave: {truth_wave}")

    dmu_ceiling = dmu_aggregate(retest, y)
    dmu_floor = abs(0.0 - float(np.mean(y)))  # all-not-buy constant
    r_ceiling = pearson_r(person_means(retest), person_means(y))
    sdr_ceiling = sd(person_means(retest), ddof=1) / sd(person_means(y), ddof=1)
    item_agree = float(np.mean(w3 == w4))

    g1 = G1Anchors(
        dmu_ceiling=dmu_ceiling,
        dmu_floor=dmu_floor,
        r_ceiling=r_ceiling,
        r_floor=R_FLOOR,
        sdr_ceiling=sdr_ceiling,
        sample=sample,
        truth_wave=truth_wave,
        source="computed_from_eval_human_retest_before_model_scores",
    )

    check = None
    if sample == "oos100" and truth_wave == "wave3":
        check = _compare_oos100(g1)

    return LockedAnchors(
        g1=g1,
        pricing_item_agree=item_agree,
        n=int(w3.shape[0]),
        sample=sample,
        pid_sha256=pid_sha256,
        checked_against_registered_oos100=check,
    )


def _compare_oos100(g1: G1Anchors) -> dict:
    exp = OOS100_WAVE3_ANCHORS
    def close(a, b, nd=5):
        return bool(np.isfinite(a) and np.isfinite(b) and abs(a - b) <= 0.5 * 10 ** (-nd))

    # Protocol prints 5 / 4 decimals; accept rounding to the published digits.
    return {
        "dmu_ceiling_match": abs(g1.dmu_ceiling - exp["dmu_ceiling"]) < 5e-6,
        "dmu_floor_match": abs(g1.dmu_floor - exp["dmu_floor"]) < 5e-6,
        "r_ceiling_match": abs(g1.r_ceiling - exp["r_ceiling"]) < 5e-5,
        "sdr_ceiling_match": abs(g1.sdr_ceiling - exp["sdr_ceiling"]) < 5e-5,
        "published": exp,
        "computed": {
            "dmu_ceiling": g1.dmu_ceiling,
            "dmu_floor": g1.dmu_floor,
            "r_ceiling": g1.r_ceiling,
            "sdr_ceiling": g1.sdr_ceiling,
        },
    }
