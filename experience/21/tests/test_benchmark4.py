# -*- coding: utf-8 -*-
"""Fast synthetic tests for tools/benchmark4.py (no controlled data needed).

Run: <venv-with-numpy>/bin/python3 -m pytest tools/test_benchmark4.py -q
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import bench4 as b4


def _mk(cls, n_person=30, n_item=10, seed=0):
    rng = np.random.default_rng(seed)
    items, gold, model = {}, {}, {}
    pids = [str(1000 + i) for i in range(n_person)]
    for j in range(n_item):
        c = f"Q{j}"
        if cls == "B":
            items[c] = {"cls": "B", "column": c, "options": ["Yes, I would purchase the product",
                                                            "No, I would not purchase the product"], "qid": c}
            for p in pids:
                g = rng.choice(items[c]["options"])
                gold[(p, c)] = g
                model[(p, c)] = g if rng.random() < 0.7 else rng.choice(items[c]["options"])
        elif cls == "N":
            opts = ["optA", "optB", "optC", "optD"]
            items[c] = {"cls": "N", "column": c, "options": opts, "qid": c}
            for p in pids:
                g = rng.choice(opts)
                gold[(p, c)] = g
                model[(p, c)] = g if rng.random() < 0.6 else rng.choice(opts)
    return items, gold, model, pids


def test_d3_nominal_permutation_invariant():
    items, gold, model, pids = _mk("N")
    r1 = b4.compute(items, gold, model, pids, "N")
    perm = {"optA": "z1", "optB": "z2", "optC": "z3", "optD": "z4"}
    items2 = {c: {**m, "options": [perm[o] for o in m["options"]]} for c, m in items.items()}
    gold2 = {k: perm[v] for k, v in gold.items()}
    model2 = {k: perm[v] for k, v in model.items()}
    r2 = b4.compute(items2, gold2, model2, pids, "N")
    assert abs(r1["D3"]["mean_tvd"] - r2["D3"]["mean_tvd"]) < 1e-12
    assert abs(r1["D1"]["micro"] - r2["D1"]["micro"]) < 1e-12


def test_d1_unmapped_counts_wrong():
    items, gold, model, pids = _mk("B")
    base = b4.compute(items, gold, model, pids, "B")
    # turn one mapped reply into an unmappable string: D1 must drop, pairs unchanged
    k = next(iter(model))
    model2 = dict(model)
    model2[k] = "????"
    r2 = b4.compute(items, gold, model2, pids, "B")
    assert r2["D1"]["n_pairs"] == base["D1"]["n_pairs"]
    assert r2["D1"]["micro"] < base["D1"]["micro"]


def test_d2_perfect_simulator_r1():
    items, gold, model, pids = _mk("B")
    r = b4.compute(items, gold, gold, pids, "B")
    assert r["D2"]["pearson"] == pytest.approx(1.0)
    assert r["D3"]["mean_tvd"] == pytest.approx(0.0)
    assert r["D4"]["sd_ratio"] == pytest.approx(1.0)
    assert r["D4"]["ks"] == pytest.approx(0.0)


def test_d4_compression_detected():
    items, gold, model, pids = _mk("B", seed=3)
    # shrink model toward population mean -> SD ratio < 1
    yes = "Yes, I would purchase the product"
    rates = {}
    for p in pids:
        cs = [c for c in items if (p, c) in gold]
        rates[p] = np.mean([1 if gold[(p, c)] == yes else 0 for c in cs])
    mu = np.mean(list(rates.values()))
    no = "No, I would not purchase the product"
    model2 = {}
    for p in pids:
        cs = [c for c in items if (p, c) in gold]
        target = mu + 0.3 * (rates[p] - mu)
        want = int(round(target * len(cs)))
        have = sum(1 for c in cs if gold[(p, c)] == yes)
        vals = {c: gold[(p, c)] for c in cs}
        if have > want:  # flip yes->no deterministically
            for c in cs:
                if have <= want:
                    break
                if vals[c] == yes:
                    vals[c] = no
                    have -= 1
        elif have < want:  # flip no->yes
            for c in cs:
                if have >= want:
                    break
                if vals[c] == no:
                    vals[c] = yes
                    have += 1
        model2.update({(p, c): vals[c] for c in cs})
    r = b4.compute(items, gold, model2, pids, "B")
    assert r["D4"]["sd_ratio"] < 0.6


def test_gate_key_dims():
    items, gold, model, pids = _mk("B")
    res = b4.compute(items, gold, model, pids, "B")
    anchor = {"D1_acc_ci": (0.9, 0.95), "D2_r_ci": (0.9, 0.95)}
    g = b4.gate(res, anchor, "B")
    assert g["pass"] is False  # synthetic model far below anchors
    g2 = b4.gate(res, {}, "N")
    assert g2["d1"] == "N/A(no anchor)"

def test_tiers_v2():
    from bench4.scores import tiers
    noise = {"D3_tvd_ci": (0.05, 0.09), "D4_ks_ci": (0.07, 0.25)}
    good = {"scores": {"S_D1": 60, "S_D2": 55, "S_D3": 90, "S_D4": 65, "S_D2_over_ceiling": False},
            "D2": {"ci_low": 0.3}, "D3": {"mean_tvd": 0.06}, "D4": {"ks": 0.2}}
    t = tiers(good, noise)
    assert t["T1"] and t["T2"] and t["tier"] == "T2"
    # individual pass but distribution fail -> T2 with T1 False (independence)
    bad_dist = {**good, "D3": {"mean_tvd": 0.12}}
    t = tiers(bad_dist, noise)
    assert t["T2"] and not t["T1"] and t["tier"] == "T2"
    # distribution pass but individual fail -> T1
    bad_ind = {**good, "scores": {**good["scores"], "S_D2": 20}}
    t = tiers(bad_ind, noise)
    assert t["T1"] and not t["T2"] and t["tier"] == "T1"
    # over-ceiling blocks T2 even if scores high
    over = {**good, "scores": {**good["scores"], "S_D2_over_ceiling": True}}
    assert not tiers(over, noise)["T2"]
    # negative r -> S_D2 0 -> T3
    neg = {**good, "scores": {**good["scores"], "S_D2": 0}, "D2": {"ci_low": -0.1},
           "D3": {"mean_tvd": 0.3}, "D4": {"ks": 0.4}}
    assert tiers(neg, noise)["tier"] == "T3"
    # negative r alone does not block T1 (independence)
    neg2 = {**good, "scores": {**good["scores"], "S_D2": 0}, "D2": {"ci_low": -0.1}}
    assert tiers(neg2, noise)["tier"] == "T1"
