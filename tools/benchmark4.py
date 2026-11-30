#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Twin-2K four-dimension benchmark (design: benchmark_design.md v0.1).

Dims (same constructs across question types, type-specific estimators):
  D1 pairing   : exact match micro/macro (unmapped counts wrong); O also +-1 tol / 1-MAE/span
  D2 ranking   : cross-person Pearson (+Fisher z CI) of type-specific person scalar; O +Spearman
  D3 distribution: per-item categorical/binned TVD + Top-1; B adds aggregate |dmu|
  D4 structure : SD ratio + KS + energy/humanSD of person-scalar distributions

Type classes: B binary MC(2 opts), N nominal MC(>2 opts, single-answer), O Matrix/Slider,
T TE (excluded), X multi-select MAVR/MAHR (excluded).

Anchors: B = human retest (wave1_3 vs wave4 pricing); N/O = human resampling noise floor
(B=1000 persons-with-replacement). Gating = key dims D1 & D2 (D1 N/A without anchor).

    python3 tools/benchmark4.py --storages 01:gemini-3.8-flash 01:deepseek-flash ...
    python3 tools/benchmark4.py --all-known --selfcheck

Outputs (gitignored runtime): outputs/benchmark4/{profile__<exp>__<storage>.json,summary.csv,anchors.json}
Needs numpy. Gold labels read from wave label CSVs (local controlled data, not committed).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CATALOG = DATA / "twin2k/question_catalog_and_human_response_csv/question_catalog.json"
W13 = DATA / "twin2k/question_catalog_and_human_response_csv/wave1_3_response_label.csv"
W4 = DATA / "twin2k/question_catalog_and_human_response_csv/wave4_response_label.csv"
SAMPLE = DATA / "prepro/twin2k_500/sample.json"
OUT = ROOT / "outputs/benchmark4"

sys.path.insert(0, str(ROOT / "experience/01/src"))
from popbench.evaluate.options import code_purchase, YES_OPTION, NO_OPTION  # noqa: E402
BOOK = {NO_OPTION: 0, YES_OPTION: 1}
KNOWN = ["01:gemini-3.8-flash", "01:claude-opus-5-5", "01:gemini-3.5-flash",
         "01:gemini-3.5-flash-lite", "01:gpt-5.6-sol", "01:deepseek-v4-flash",
         "01:MiniMax-M3.1-Flash", "01:deepseek-flash",
         "10:gemini-3.8-flash__dual-path", "10:deepseek-flash__dual-path",
         "11:deepseek-flash__dual-path-T0", "12:deepseek-flash__dual-path-P0"]


def _fisher_ci(r, n, z=1.959963985):
    if n < 4 or r is None or abs(r) >= 1:
        return None, None
    zz = math.atanh(r)
    se = 1 / math.sqrt(n - 3)
    return math.tanh(zz - z * se), math.tanh(zz + z * se)


def _pearson(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or x.std() == 0 or y.std() == 0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def _rank(a):
    a = np.asarray(a, float)
    order = a.argsort()
    ranks = np.empty(len(a), float)
    ranks[order] = np.arange(1, len(a) + 1)
    # average ties
    _, inv, cnt = np.unique(a, return_inverse=True, return_counts=True)
    sums = np.zeros(len(cnt))
    np.add.at(sums, inv, ranks)
    return (sums / cnt)[inv]


def _spearman_safe(x, y):
    return _pearson(_rank(x), _rank(y))


def _ks(x, y):
    x, y = np.sort(np.asarray(x, float)), np.sort(np.asarray(y, float))
    allv = np.concatenate([x, y])
    cx = np.searchsorted(x, allv, side="right") / len(x)
    cy = np.searchsorted(y, allv, side="right") / len(y)
    return float(np.max(np.abs(cx - cy)))


def _energy(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    xy = np.abs(x[:, None] - y[None, :]).mean()
    xx = np.abs(x[:, None] - x[None, :]).mean()
    yy = np.abs(y[:, None] - y[None, :]).mean()
    return float(2 * xy - xx - yy)


def _tvd(p, q):
    keys = sorted(set(p) | set(q))
    return 0.5 * sum(abs(p.get(k, 0) - q.get(k, 0)) for k in keys)


def _shares(vals):
    c = defaultdict(int)
    for v in vals:
        c[v] += 1
    n = len(vals)
    return {k: v / n for k, v in c.items()}


def load_catalog():
    entries = json.loads(CATALOG.read_text(encoding="utf-8"))
    items = {}   # item_id -> dict(cls, column, options, span, qid)
    for e in entries:
        qid = e["QuestionID"]
        typ = e["QuestionType"]
        sel = (e.get("Settings") or {}).get("Selector")
        opts = e.get("Options") or []
        cols = e.get("csv_columns") or []
        if typ == "MC" and sel in ("SAVR", "SAHR"):
            cls = "B" if len(opts) == 2 else "N"
            for c in cols:
                items[c] = {"cls": cls, "column": c, "options": opts, "qid": qid}
        elif typ == "Matrix":
            rows = e.get("RowsID") or []
            scale = e.get("Columns") or []
            for i, c in enumerate(cols):
                items[c] = {"cls": "O", "column": c, "options": scale, "qid": qid,
                            "ordinal": True}
        elif typ == "Slider":
            stmts = e.get("StatementsID") or []
            rng = e.get("Range") or {}
            span = (rng.get("Max", 100) - rng.get("Min", 0)) or 100
            for c in cols:
                items[c] = {"cls": "O", "column": c, "options": None, "qid": qid,
                            "numeric": True, "span": float(span),
                            "min": float(rng.get("Min", 0))}
        # TE / DB / MAVR / MAHR excluded (T / X)
    return items


def load_gold(items):
    gold = {}
    for path in (W4, W13):  # wave4 = held-out gold for pricing; wave1_3 fills non-pricing
        if not path.is_file():
            continue
        with path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                pid = str(row.get("pid") or "").strip()
                for col, val in row.items():
                    if col in items and val is not None and str(val).strip() != "":
                        gold.setdefault((pid, col), str(val).strip())
    return gold


def load_model(exp, storage, items):
    path = ROOT / f"experience/{exp}/output/responses/{storage}/twin2k_500/responses.jsonl"
    if not path.is_file():
        path = ROOT / f"experience/{exp}/output/responses/{storage}/responses.jsonl"
    if not path.is_file():
        return {}
    model = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        pid = str(r.get("subject_id") or r.get("pid") or "")
        if r.get("parse_error"):
            continue
        cv = r.get("csv_values")
        if isinstance(cv, dict):
            for c, v in cv.items():
                if c in items and v is not None and str(v).strip() != "":
                    model[(pid, c)] = str(v).strip()
        else:
            qid = str(r.get("question_id") or "")
            ans = str(r.get("answer") or "").strip()
            if isinstance(r.get("buy"), int):
                ans = YES_OPTION if r["buy"] == 1 else NO_OPTION
            if not ans:
                continue
            for c, meta in items.items():
                if meta["qid"] == qid:
                    model[(pid, c)] = ans
    return model


def _num(v):
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def compute(items, gold, model, pids, cls, ref=None):
    ref = ref or pids
    cols = [c for c, m in items.items() if m["cls"] == cls]
    # support set = items this storage actually answered (model-side), else 80% filter kills all
    cols = [c for c in cols if any((p, c) in model for p in pids)]
    pairs = [(p, c) for p in pids for c in cols if (p, c) in gold and (p, c) in model]
    if not pairs:
        return None
    # D1
    correct = 0
    tol_correct = 0
    mae = []
    per_person = defaultdict(list)
    for p, c in pairs:
        g, m = gold[(p, c)], model[(p, c)]
        meta = items[c]
        if cls == "B":
            hc, mc = code_purchase(g, BOOK), code_purchase(m, BOOK)
            ok = hc is not None and mc is not None and hc == mc
        else:
            ok = (g == m)
        if meta.get("numeric"):
            gn, mn = _num(g), _num(m)
            if gn is not None and mn is not None:
                mae.append(abs(gn - mn) / meta["span"])
                ok = abs(gn - mn) < 1e-9
        elif meta.get("ordinal") and meta.get("options"):
            if g in meta["options"] and m in meta["options"]:
                d = abs(meta["options"].index(g) - meta["options"].index(m))
                tol_correct += (d <= 1)
        correct += ok
        per_person[p].append(ok)
    d1 = {"micro": correct / len(pairs),
          "macro": float(np.mean([np.mean(v) for v in per_person.values()])),
          "n_pairs": len(pairs), "n_persons": len(per_person)}
    if mae:
        d1["one_minus_mae_over_span"] = 1 - float(np.mean(mae))
    if cls == "O":
        d1["tol1_micro"] = tol_correct / len(pairs)
    # person scalars
    scal_m, scal_h = [], []
    for p in sorted(per_person):
        if cls == "B":
            cs = [c for c in cols if (p, c) in gold and (p, c) in model
                  and code_purchase(model[(p, c)], BOOK) is not None
                  and code_purchase(gold[(p, c)], BOOK) is not None]
        else:
            cs = [c for c in cols if (p, c) in gold and (p, c) in model]
        ng = len([c for c in cols if (p, c) in gold])
        # B: complete-case only (match person.py cross-person policy); N/O: 80% mapped
        thr = ng if cls == "B" else 0.8 * ng
        if len(cs) < thr:
            continue
        if cls == "B":
            mv = [code_purchase(model[(p, c)], BOOK) for c in cs]
            hv = [code_purchase(gold[(p, c)], BOOK) for c in cs]
            mv = [v for v in mv if v is not None]
            hv = [v for v in hv if v is not None]
            if not mv or not hv:
                continue
            sm, sh = float(np.mean(mv)), float(np.mean(hv))
        elif cls == "N":
            sm = np.mean([1 if model[(p, c)] == gold[(p, c)] else 0 for c in cs])
            sh = 0.0  # replaced below by modal-match self-consistency scalar
        else:
            mv, hv = [], []
            for c in cs:
                meta = items[c]
                if meta.get("numeric"):
                    a, b = _num(model[(p, c)]), _num(gold[(p, c)])
                else:
                    opts = meta.get("options") or []
                    a = opts.index(model[(p, c)]) if model[(p, c)] in opts else None
                    b = opts.index(gold[(p, c)]) if gold[(p, c)] in opts else None
                if a is not None and b is not None:
                    mv.append(a)
                    hv.append(b)
            if not mv:
                continue
            sm, sh = float(np.mean(mv)), float(np.mean(hv))
        scal_m.append(sm)
        scal_h.append(sh)
    if cls == "N":
        # human scalar = modal-match self-consistency (single-administration proxy);
        # modal per column computed ONCE over REF population (O(P*C), not O(P^2*C))
        modals = {}
        for c in cols:
            cnt = defaultdict(int)
            for q in ref:
                if (q, c) in gold:
                    cnt[gold[(q, c)]] += 1
            modals[c] = max(cnt, key=cnt.get) if cnt else None
        scal_h = []
        for p in sorted(per_person):
            cs = [c for c in cols if (p, c) in gold and (p, c) in model]
            vals = [1 if gold[(p, c)] == modals[c] else 0 for c in cs]
            scal_h.append(float(np.mean(vals)) if vals else 0.0)
    n = len(scal_m)
    r = _pearson(scal_m, scal_h)
    lo, hi = _fisher_ci(r, n)
    d2 = {"pearson": r, "ci_low": lo, "ci_high": hi, "n": n,
          "spearman": _spearman_safe(scal_m, scal_h) if n >= 3 else None}
    # D3 per-item
    tvds, top1s = [], []
    shares_m = {}
    for c in cols:
        gv = [gold[(p, c)] for p in pids if (p, c) in gold and (p, c) in model]
        mv = [model[(p, c)] for p in pids if (p, c) in gold and (p, c) in model]
        if not gv:
            continue
        if items[c].get("numeric"):
            gn = [_num(v) for v in gv]
            mn = [_num(v) for v in mv]
            span = items[c]["span"]
            bins = 10
            gb = defaultdict(int)
            mb = defaultdict(int)
            for v in gn:
                if v is not None:
                    gb[min(int((v - items[c]["min"]) / span * bins), bins - 1)] += 1
            for v in mn:
                if v is not None:
                    mb[min(int((v - items[c]["min"]) / span * bins), bins - 1)] += 1
            tg = sum(gb.values()) or 1
            tm = sum(mb.values()) or 1
            tvds.append(_tvd({k: v / tg for k, v in gb.items()}, {k: v / tm for k, v in mb.items()}))
            top1s.append(1 if (max(gb, key=gb.get) if gb else None) == (max(mb, key=mb.get) if mb else None) else 0)
        else:
            if cls == "B":
                gv = [code_purchase(v, BOOK) if code_purchase(v, BOOK) is not None else 2 for v in gv]
                mv = [code_purchase(v, BOOK) if code_purchase(v, BOOK) is not None else 2 for v in mv]
            pg, pm = _shares(gv), _shares(mv)
            shares_m[c] = pm
            tvds.append(_tvd(pg, pm))
            top1s.append(1 if (max(pg, key=pg.get) if pg else None) == (max(pm, key=pm.get) if pm else None) else 0)
    d3 = {"mean_tvd": float(np.mean(tvds)) if tvds else None,
          "mean_top1": float(np.mean(top1s)) if top1s else None,
          "n_items": len(tvds)}
    if cls == "B" and scal_m:
        d3["abs_dmu"] = abs(float(np.mean(scal_m)) - float(np.mean(scal_h)))
    # D4
    if n >= 3 and np.std(scal_h) > 0:
        d4 = {"sd_ratio": float(np.std(scal_m, ddof=1) / np.std(scal_h, ddof=1)),
              "ks": _ks(scal_m, scal_h),
              "energy_over_human_sd": _energy(scal_m, scal_h) / float(np.std(scal_h, ddof=1))}
    else:
        d4 = {"sd_ratio": None, "ks": None, "energy_over_human_sd": None}
    return {"D1": d1, "D2": d2, "D3": d3, "D4": d4,
            "_scalars": (scal_m, scal_h), "_pairs": pairs, "_cols": cols,
            "_shares": shares_m}


def _yes_label(items, cols):
    labels = set()
    for c in cols:
        for o in items[c]["options"]:
            if o.lower().startswith("yes"):
                labels.add(o)
    return labels or {items[cols[0]]["options"][0]}


def noise_floor(items, gold, pids, cls, B=200, seed=42):
    """Noise floor: item-split halves -> D2 split-half reliability; person-split halves -> D3/D4 sampling noise."""
    rng = np.random.default_rng(seed)
    cols = [c for c, m in items.items() if m["cls"] == cls]
    cols = [c for c in cols if any((p, c) in gold for p in pids)]
    rs, tvds, kss = [], [], []
    pids = list(pids)
    for _ in range(B):
        perm = rng.permutation(len(cols))
        ca = set(cols[i] for i in perm[: len(cols) // 2])
        cb = set(cols[i] for i in perm[len(cols) // 2:])
        ga = {k: v for k, v in gold.items() if k[1] in ca}
        gb = {k: v for k, v in gold.items() if k[1] in cb}
        ra = compute(items, ga, ga, pids, cls)
        rb = compute(items, gb, gb, pids, cls)
        if ra and rb and ra["_scalars"][0] and rb["_scalars"][0]:
            rr = _pearson(ra["_scalars"][1], rb["_scalars"][1])
            if rr is not None:
                rs.append(rr)
        pp = rng.permutation(len(pids))
        pa = [pids[i] for i in pp[: len(pids) // 2]]
        pb = [pids[i] for i in pp[len(pids) // 2:]]
        gpa = {k: v for k, v in gold.items() if k[0] in set(pa)}
        gpb = {k: v for k, v in gold.items() if k[0] in set(pb)}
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


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--storages", nargs="*", default=None, help="exp:storage pairs")
    ap.add_argument("--all-known", action="store_true")
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--selfcheck", action="store_true")
    ap.add_argument("--reanchor", action="store_true")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    storages = args.storages or (KNOWN if args.all_known else KNOWN[:1])
    items = load_catalog()
    gold = load_gold(items)
    pids = json.loads(SAMPLE.read_text(encoding="utf-8"))["subject_ids"]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    # anchors
    apath = out / "anchors.json"
    if apath.is_file() and not args.reanchor:
        anchors = json.loads(apath.read_text(encoding="utf-8"))
    else:
        anchors = {}
    if "B" not in anchors:
        g13 = {}
        with W13.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                for c, v in row.items():
                    if c in items and v and str(v).strip():
                        g13[(str(row["pid"]), c)] = str(v).strip()
        g4 = {}
        with W4.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                for c, v in row.items():
                    if c in items and v and str(v).strip():
                        g4[(str(row["pid"]), c)] = str(v).strip()
        anchors["B"] = retest_anchor(items, g13, g4, pids)
    for cls in ("N", "O"):
        if cls not in anchors:
            anchors[cls] = noise_floor(items, gold, pids, cls, B=args.bootstrap)
    apath.write_text(json.dumps(anchors, ensure_ascii=False, indent=1), encoding="utf-8")
    rows = []
    for spec in storages:
        exp, storage = spec.split(":", 1)
        model = load_model(exp, storage, items)
        prof = {"exp": exp, "storage": storage}
        for cls in ("B", "N", "O"):
            res = compute(items, gold, model, pids, cls)
            if res is None:
                prof[cls] = None
                continue
            scal = res.pop("_scalars")
            res.pop("_pairs")
            res.pop("_cols")
            res["gate"] = gate(res, anchors.get(cls, {}), cls)
            prof[cls] = res
        (out / f"profile__{exp}__{storage}.json").write_text(
            json.dumps(prof, ensure_ascii=False, indent=1), encoding="utf-8")
        b = prof.get("B")
        if b:
            rows.append({"exp": exp, "storage": storage,
                         "D1_micro": b["D1"]["micro"], "D2_r": b["D2"]["pearson"],
                         "D3_tvd": b["D3"]["mean_tvd"], "D3_top1": b["D3"]["mean_top1"],
                         "D4_sd": b["D4"]["sd_ratio"], "D4_ks": b["D4"]["ks"],
                         "gate": b["gate"]["pass"]})
            print(f"{exp}:{storage:36s} D1={b['D1']['micro']:.4f} D2r={b['D2']['pearson']:.4f} "
                  f"D3tvd={b['D3']['mean_tvd']:.4f} D4sd={b['D4']['sd_ratio']:.3f} "
                  f"gate={b['gate']['pass']}")
        else:
            print(f"{exp}:{storage:36s} B: no model data")
    if rows:
        with (out / "summary.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    if args.selfcheck:
        sys.path.insert(0, str(ROOT / "experience/01/src"))
        from popbench.evaluate.person import score_pricing_persons
        outcomes = [json.loads(l) for l in
                    (DATA / "prepro/outcomes/twin2k_500/outcomes.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        for spec in storages:
            exp, storage = spec.split(":", 1)
            path = ROOT / f"experience/{exp}/output/responses/{storage}/twin2k_500/responses.jsonl"
            if not path.is_file():
                continue
            resp = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
            for r in resp:
                if isinstance(r.get("buy"), int):
                    r["answer"] = YES_OPTION if r["buy"] == 1 else NO_OPTION
            pp = score_pricing_persons(resp, outcomes)
            prof = json.loads((out / f"profile__{exp}__{storage}.json").read_text(encoding="utf-8"))
            b = prof.get("B")
            if not b or not pp:
                continue
            pr = (pp.get("cross_person_pearson") or {}).get("value")
            ps = (pp.get("sd_ratio") or {}).get("value")
            if pr is None or ps is None or b["D2"]["pearson"] is None:
                print(f"selfcheck {exp}:{storage} skip (None)")
                continue
            dr = abs(b["D2"]["pearson"] - pr)
            ds = abs(b["D4"]["sd_ratio"] - ps)
            print(f"selfcheck {exp}:{storage} dR={dr:.2e} dSD={ds:.2e} "
                  f"{'OK' if dr < 1e-9 and ds < 1e-9 else 'DIFF'}")
    print("out:", out)


if __name__ == "__main__":
    main()