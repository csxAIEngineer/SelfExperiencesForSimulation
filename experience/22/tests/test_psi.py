# -*- coding: utf-8 -*-
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from bench4.core import compute
from bench4.scores import four_scores, tiers


def _mk(n=40, seed=0):
    rng = np.random.default_rng(seed)
    items, gold, model = {}, {}, {}
    pids = [f"p{i:03d}" for i in range(n)]
    for j in range(20):
        c = f"Item{j+1}"
        items[c] = {"cls": "O", "column": c, "options": ["1", "2", "3", "4", "5"],
                    "ordinal": True, "qid": c}
        for p in pids:
            g = str(rng.integers(1, 6))
            gold[(p, c)] = g
            model[(p, c)] = g if rng.random() < 0.6 else str(rng.integers(1, 6))
    return items, gold, model, pids


def test_ordinal_compute_and_tiers():
    items, gold, model, pids = _mk()
    r = compute(items, gold, model, pids, "O")
    assert 0 < r["D1"]["micro"] < 1
    assert r["D1"]["tol1_micro"] >= r["D1"]["micro"]
    sc = four_scores(r["D1"]["micro"], r["D1"]["chance"], r["D2"]["pearson"],
                     r["D3"]["mean_tvd"], r["D4"]["sd_ratio"], "O", None,
                     {"D2_r_ci": (0.4, 0.8), "D3_tvd_ci": (0.05, 0.1), "D4_ks_ci": (0.05, 0.2)}, 1.0)
    assert all(0 <= v <= 100 for v in sc.values() if isinstance(v, (int, float)))
    t = tiers(r, {"D3_tvd_ci": (0.05, 0.1), "D4_ks_ci": (0.05, 0.2)})
    assert t["tier"] in ("T1", "T2", "T3")


def test_reverse_coding_roundtrip():
    # scored = 6 - raw for reverse-keyed items; double reversal restores raw
    for raw in "12345":
        scored = str(6 - int(raw))
        assert str(6 - int(scored)) == raw
