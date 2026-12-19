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

import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT.parent.parent
DATA = REPO / "data"
CATALOG = DATA / "twin2k/question_catalog_and_human_response_csv/question_catalog.json"
W13 = DATA / "twin2k/question_catalog_and_human_response_csv/wave1_3_response_label.csv"
W4 = DATA / "twin2k/question_catalog_and_human_response_csv/wave4_response_label.csv"
SAMPLE = DATA / "prepro/twin2k_500/sample.json"
OUT = ROOT / "outputs/benchmark4"

sys.path.insert(0, str(ROOT / "src"))
from popbench.evaluate.options import code_purchase, match_option, YES_OPTION, NO_OPTION  # noqa: E402
BOOK = {NO_OPTION: 0, YES_OPTION: 1}


def _bin_code(label, options):
    """Generic binary code = option index (consistent both sides); alias-aware."""
    m = match_option(label, options)
    return options.index(m) if m is not None else None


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
        # demographics live in the persona card (basic-info-v2) -> evaluating them
        # would measure copying, not simulation; exclude from all classes & anchors
        if str(e.get("BlockName") or "").strip() == "Demographics":
            continue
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
    path = REPO / f"experience/{exp}/output/responses/{storage}/twin2k_500/responses.jsonl"
    if not path.is_file():
        path = REPO / f"experience/{exp}/output/responses/{storage}/responses.jsonl"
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
    if isinstance(v, dict) and "min" in v and "max" in v:
        try:
            return (float(v["min"]) + float(v["max"])) / 2
        except (TypeError, ValueError):
            return None
    try:
        return float(str(v).replace(",", ""))
    except ValueError:
        return None


def _range(v):
    """A real answer given as a range {"min","max"} -> (lo, hi), else None.
    Matches HumanSim score.py: distance is 0 anywhere inside the range."""
    if isinstance(v, dict) and "min" in v and "max" in v:
        return float(v["min"]), float(v["max"])
    return None


def _dist_to_gold(mn, g):
    """Distance from a numeric prediction to gold; gold may be a point or a range.
    Range gold: 0 inside [lo,hi], else distance to nearest endpoint (HumanSim dist())."""
    rg = _range(g)
    if rg is not None:
        lo, hi = rg
        return max(lo - mn, 0.0, mn - hi)
    gn = _num(g)
    return abs(gn - mn) if gn is not None else None


def _gold_point(g):
    """Midpoint for range gold (used for person-scalar / distribution binning)."""
    rg = _range(g)
    if rg is not None:
        return (rg[0] + rg[1]) / 2
    return _num(g)


def _logerr(m, g):
    """Amount-type error |ln(pred/real)| (HumanSim logerr); None if either <=0/unreadable."""
    mn, gn = _num(m), _gold_point(g)
    if mn is None or gn is None or mn <= 0 or gn <= 0:
        return None
    return abs(math.log(mn / gn))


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
    logerrs = []
    amount_abs = []   # |pred-real| for amount items (raw units)
    amount_gold = []  # real values, to derive a data-driven span
    per_person = defaultdict(list)
    for p, c in pairs:
        g, m = gold[(p, c)], model[(p, c)]
        meta = items[c]
        if cls == "B":
            hc, mc = _bin_code(g, meta["options"]), _bin_code(m, meta["options"])
            ok = hc is not None and mc is not None and hc == mc
        else:
            ok = (g == m)
        if meta.get("amount"):
            mn, gn = _num(m), _gold_point(g)
            if mn is not None and gn is not None and mn > 0 and gn > 0:
                amount_abs.append(abs(mn - gn))
                amount_gold.append(gn)
                logerrs.append(abs(math.log(mn / gn)))
                ok = abs(mn - gn) < 1e-9
        elif meta.get("numeric"):
            mn = _num(m)
            if mn is not None:
                dd = _dist_to_gold(mn, g)
                if dd is not None:
                    mae.append(dd / meta["span"])
                    ok = dd < 1e-9
        elif meta.get("ordinal") and meta.get("options"):
            if g in meta["options"] and m in meta["options"]:
                d = abs(meta["options"].index(g) - meta["options"].index(m))
                tol_correct += (d <= 1)
        correct += ok
        per_person[p].append(ok)
    chance = float(np.mean([1.0 / len(items[c]["options"]) if items[c].get("options") else 0.0
                            for c in cols])) if cols else 0.0
    d1 = {"chance": chance, "micro": correct / len(pairs),
          "macro": float(np.mean([np.mean(v) for v in per_person.values()])),
          "n_pairs": len(pairs), "n_persons": len(per_person)}
    if mae:
        d1["one_minus_mae_over_span"] = 1 - float(np.mean(mae))
    if amount_abs:
        # MAE in raw units + normalized by the gold range (data-driven span)
        a_span = (max(amount_gold) - min(amount_gold)) or 1.0
        d1["amount_mae"] = float(np.mean(amount_abs))
        d1["amount_span"] = float(a_span)
        d1["one_minus_mae_over_span"] = 1 - float(np.mean(amount_abs)) / a_span
    if logerrs:
        d1["mean_logerr"] = float(np.mean(logerrs))
        d1["exp_neg_logerr"] = float(np.exp(-np.mean(logerrs)))  # kept as secondary ratio metric
    if cls == "O":
        d1["tol1_micro"] = tol_correct / len(pairs)
    # person scalars
    modals = {}
    if cls == "N":
        # non-modal rate (idiosyncrasy) scalar, same construct both sides;
        # modal per column over REF population (de-confounds "modal-ness")
        for c in cols:
            cnt = defaultdict(int)
            for q in ref:
                if (q, c) in gold:
                    cnt[gold[(q, c)]] += 1
            modals[c] = max(cnt, key=cnt.get) if cnt else None
    scal_m, scal_h = [], []
    for p in sorted(per_person):
        if cls == "B":
            cs = [c for c in cols if (p, c) in gold and (p, c) in model
                  and _bin_code(model[(p, c)], items[c]["options"]) is not None
                  and _bin_code(gold[(p, c)], items[c]["options"]) is not None]
        else:
            cs = [c for c in cols if (p, c) in gold and (p, c) in model]
        ng = len([c for c in cols if (p, c) in gold])
        # B: complete-case only (match person.py cross-person policy); N/O: 80% mapped
        thr = ng if cls == "B" else 0.8 * ng
        if len(cs) < thr:
            continue
        if cls == "B":
            mv = [_bin_code(model[(p, c)], items[c]["options"]) for c in cs]
            hv = [_bin_code(gold[(p, c)], items[c]["options"]) for c in cs]
            mv = [v for v in mv if v is not None]
            hv = [v for v in hv if v is not None]
            if not mv or not hv:
                continue
            sm, sh = float(np.mean(mv)), float(np.mean(hv))
        elif cls == "N":
            sm = float(np.mean([1 if model[(p, c)] != modals[c] else 0 for c in cs]))
            sh = float(np.mean([1 if gold[(p, c)] != modals[c] else 0 for c in cs]))
        else:
            mv, hv = [], []
            for c in cs:
                meta = items[c]
                if meta.get("amount"):
                    a, b = _num(model[(p, c)]), _gold_point(gold[(p, c)])
                    if a is not None and b is not None and a > 0 and b > 0:
                        mv.append(math.log(a)); hv.append(math.log(b))
                    continue
                if meta.get("numeric"):
                    a, b = _num(model[(p, c)]), _gold_point(gold[(p, c)])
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
        if items[c].get("amount"):
            # log-scale bins for positive amounts (price etc.)
            gn = [math.log(_gold_point(v)) for v in gv if _gold_point(v) and _gold_point(v) > 0]
            mn = [math.log(_num(v)) for v in mv if _num(v) and _num(v) > 0]
            if not gn or not mn:
                continue
            lo = min(min(gn), min(mn)); hi = max(max(gn), max(mn))
            span = (hi - lo) or 1.0
            bins = 10
            gb = defaultdict(int); mb = defaultdict(int)
            for v in gn:
                gb[min(int((v - lo) / span * bins), bins - 1)] += 1
            for v in mn:
                mb[min(int((v - lo) / span * bins), bins - 1)] += 1
            tg = sum(gb.values()) or 1; tm = sum(mb.values()) or 1
            tvds.append(_tvd({k: v / tg for k, v in gb.items()}, {k: v / tm for k, v in mb.items()}))
            top1s.append(1 if (max(gb, key=gb.get) if gb else None) == (max(mb, key=mb.get) if mb else None) else 0)
        elif items[c].get("numeric"):
            gn = [_gold_point(v) for v in gv]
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
                gv = [_bin_code(v, items[c]["options"]) if _bin_code(v, items[c]["options"]) is not None else 2 for v in gv]
                mv = [_bin_code(v, items[c]["options"]) if _bin_code(v, items[c]["options"]) is not None else 2 for v in mv]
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


