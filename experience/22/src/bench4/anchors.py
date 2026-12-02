from __future__ import annotations

import numpy as np

from .core import (BOOK, code_purchase, compute, _pearson, _ks, _tvd)


def noise_floor(items, gold, pids, cls, B=200, seed=42):
    """Noise floor: item-split halves -> D2 split-half reliability; person-split halves -> D3/D4 sampling noise."""
    rng = np.random.default_rng(seed)
    cols = [c for c, m in items.items() if m["cls"] == cls]
    cols = [c for c in cols if any((p, c) in gold for p in pids)]
    # noise floor only on fully-administered items (between-subject conditions
    # would make complete-case halves empty); coverage >= 90% of persons
    cols = [c for c in cols
            if sum(1 for p in pids if (p, c) in gold) >= 0.9 * len(pids)]
    rs, tvds, kss = [], [], []
    pids = list(pids)
    bycol, byperson = {}, {}
    for (pp, cc), vv in gold.items():
        bycol.setdefault(cc, {})[pp] = vv
        byperson.setdefault(pp, {})[cc] = vv
    for _ in range(B):
        perm = rng.permutation(len(cols))
        ca = set(cols[i] for i in perm[: len(cols) // 2])
        cb = set(cols[i] for i in perm[len(cols) // 2:])
        ga = {(pp, cc): vv for cc in ca for pp, vv in bycol.get(cc, {}).items()}
        gb = {(pp, cc): vv for cc in cb for pp, vv in bycol.get(cc, {}).items()}
        ra = compute(items, ga, ga, pids, cls)
        rb = compute(items, gb, gb, pids, cls)
        if ra and rb and ra["_scalars"][0] and rb["_scalars"][0]:
            rr = _pearson(ra["_scalars"][1], rb["_scalars"][1])
            if rr is not None:
                rs.append(rr)
        pp = rng.permutation(len(pids))
        pa = [pids[i] for i in pp[: len(pids) // 2]]
        pb = [pids[i] for i in pp[len(pids) // 2:]]
        gpa = {(pp, cc): vv for pp in pa for cc, vv in byperson.get(pp, {}).items()}
        gpb = {(pp, cc): vv for pp in pb for cc, vv in byperson.get(pp, {}).items()}
        sa = compute(items, gpa, gpa, pa, cls)
        sb = compute(items, gpb, gpb, pb, cls)
        if sa and sb and sa["_shares"] and sb["_shares"]:
            tv = [_tvd(sa["_shares"][c], sb["_shares"][c])
                  for c in sa["_shares"] if c in sb["_shares"]]
            if tv:
                tvds.append(float(np.mean(tv)))
            if sa["_scalars"][0] and sb["_scalars"][0]:
                kss.append(_ks(sa["_scalars"][1], sb["_scalars"][1]))
    def ci(a):
        if not a:
            return None, None
        return float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))
    return {"B": B, "seed": seed, "method": "item-split(D2)+person-split(D3/D4)",
            "D2_r_ci": ci(rs), "D3_tvd_ci": ci(tvds), "D4_ks_ci": ci(kss)}


def retest_anchor(items, gold13, gold4, pids, B=1000, seed=42):
    """Human retest anchor (wave1_3 vs wave4) on binary items; vectorized bootstrap."""
    cols = [c for c, m in items.items() if m["cls"] == "B"]
    cols = [c for c in cols if any((p, c) in gold13 and (p, c) in gold4 for p in pids)]
    P, C = len(pids), len(cols)
    pidx = {p: i for i, p in enumerate(pids)}
    cidx = {c: j for j, c in enumerate(cols)}
    M13 = np.full((P, C), np.nan)
    M4 = np.full((P, C), np.nan)
    for (p, c), v in gold13.items():
        if c in cidx and p in pidx:
            code = code_purchase(v, BOOK)
            if code is not None:
                M13[pidx[p], cidx[c]] = code
    for (p, c), v in gold4.items():
        if c in cidx and p in pidx:
            code = code_purchase(v, BOOK)
            if code is not None:
                M4[pidx[p], cidx[c]] = code
    both = ~np.isnan(M13) & ~np.isnan(M4)
    keep = both.sum(axis=0) >= 0.9 * P
    M13, M4, both = M13[:, keep], M4[:, keep], both[:, keep]
    acc = float(np.mean(M13[both] == M4[both])) if both.any() else None
    rows = both.all(axis=1)
    r13 = np.nanmean(np.where(both, M13, np.nan), axis=1)
    r4 = np.nanmean(np.where(both, M4, np.nan), axis=1)
    r = _pearson(r4[rows], r13[rows])
    rng = np.random.default_rng(seed)
    accs, rs = [], []
    for _ in range(B):
        s = rng.integers(0, P, P)
        b = both[s]
        if b.any():
            accs.append(float(np.mean(M13[s][b] == M4[s][b])))
        rw = rows[s]
        if rw.sum() >= 4:
            rr = _pearson(r4[s][rw], r13[s][rw])
            if rr is not None:
                rs.append(rr)
    def ci(a):
        return (float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))) if a else None
    return {"D1_acc": acc, "D1_acc_ci": ci(accs), "D2_r": r, "D2_r_ci": ci(rs),
            "B": B, "seed": seed, "method": "human-retest-wave13-vs-wave4"}


def gate(res, anchor, cls):
    if res is None:
        return {"pass": None, "reason": "no model data"}
    d1p = d2p = None
    if cls == "B" and anchor.get("D1_acc_ci"):
        d1p = res["D1"]["micro"] >= anchor["D1_acc_ci"][0]
    if anchor.get("D2_r_ci"):
        d2p = (res["D2"]["pearson"] is not None
               and res["D2"]["pearson"] >= anchor["D2_r_ci"][0]
               and (res["D2"]["ci_low"] or 0) > 0)
    if d1p is None:
        return {"pass": d2p, "d1": "N/A(no anchor)", "d2": d2p}
    return {"pass": bool(d1p and d2p), "d1": d1p, "d2": d2p}


