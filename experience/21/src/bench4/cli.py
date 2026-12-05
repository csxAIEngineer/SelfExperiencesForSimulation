from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from .core import ROOT, REPO, DATA, OUT, load_catalog, load_gold, load_model, compute, SAMPLE, W13, W4, YES_OPTION, NO_OPTION
from .anchors import noise_floor, retest_anchor, gate
from .scores import g1_scores, four_scores, tiers

KNOWN = ["01:gemini-3.8-flash", "01:claude-opus-5-5", "01:gemini-3.5-flash",
         "01:gemini-3.5-flash-lite", "01:gpt-5.6-sol", "01:deepseek-v4-flash",
         "01:MiniMax-M3.1-Flash", "01:deepseek-flash",
         "10:gemini-3.8-flash__dual-path", "10:deepseek-flash__dual-path",
         "11:deepseek-flash__dual-path-T0", "12:deepseek-flash__dual-path-P0",
         "14:gemini-3.5-flash-lite", "14:gemini-3.5-flash"]  # 14:deepseek-flash excluded (651 rows partial)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("config", nargs="?", default=None, help="optional json config (storages/bootstrap/seed/out/selfcheck)")
    ap.add_argument("--storages", nargs="*", default=None, help="exp:storage pairs")
    ap.add_argument("--all-known", action="store_true")
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--selfcheck", action="store_true")
    ap.add_argument("--reanchor", action="store_true")
    ap.add_argument("--anchors-wave", choices=["wave3", "wave4"], default="wave4")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    if args.config:
        cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
        for k, v in cfg.items():
            if hasattr(args, k) and v is not None:
                setattr(args, k, v)
    storages = args.storages or (KNOWN if args.all_known else KNOWN[:1])
    items = load_catalog()
    gold = load_gold(items)
    pids = json.loads(SAMPLE.read_text(encoding="utf-8"))["subject_ids"]
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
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
        bn = noise_floor(items, gold, pids, "B", B=args.bootstrap)
        anchors["B"]["D3_tvd_ci"] = bn["D3_tvd_ci"]
        anchors["B"]["D4_ks_ci"] = bn["D4_ks_ci"]
    for cls in ("N", "O"):
        if cls not in anchors:
            anchors[cls] = noise_floor(items, gold, pids, cls, B=args.bootstrap)
    apath.write_text(json.dumps(anchors, ensure_ascii=False, indent=1), encoding="utf-8")
    rows = []
    report_rows = []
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
            res["scores"] = four_scores(res["D1"]["micro"], res["D1"].get("chance", 0.0),
                                        res["D2"]["pearson"], res["D3"]["mean_tvd"],
                                        res["D4"]["sd_ratio"], cls,
                                        anchors.get("B") if cls == "B" else None,
                                        anchors.get(cls),
                                        (json.loads((REPO / "experience/13/output/anchors/insample93_wave3_anchors.json").read_text(encoding="utf-8"))["secondary_wave_anchors"]["g1"]["sdr_ceiling"]) if cls == "B" else 1.0)
            res["tiers"] = tiers(res, anchors.get(cls), cls)
            if cls == "B":
                res["g1"] = g1_scores(res["D3"].get("abs_dmu"), res["D2"]["pearson"],
                                      res["D4"]["sd_ratio"], res["D2"]["n"],
                                      REPO / "experience/13/output/anchors/insample93_wave3_anchors.json",
                                      args.anchors_wave)
            prof[cls] = res
        (out / f"profile__{exp}__{storage.replace('/', '__')}.json").write_text(
            json.dumps(prof, ensure_ascii=False, indent=1), encoding="utf-8")
        b = prof.get("B")
        if b:
            rows.append({"exp": exp, "storage": storage,
                         "D1_micro": b["D1"]["micro"], "D2_r": b["D2"]["pearson"],
                         "D3_tvd": b["D3"]["mean_tvd"], "D3_top1": b["D3"]["mean_top1"],
                         "D4_sd": b["D4"]["sd_ratio"], "D4_ks": b["D4"]["ks"],
                         "gate": b["gate"]["pass"],
                         "S_pos": (b.get("g1") or {}).get("S_pos"),
                         "S_r": (b.get("g1") or {}).get("S_r"),
                         "S_sd": (b.get("g1") or {}).get("S_sd"),
                         "S_gate": (b.get("g1") or {}).get("S_gate")})
            fmt = lambda v: f"{v:.4f}" if isinstance(v, (int, float)) else "  None"
            g = b.get("g1") or {}
            print(f"{exp}:{storage:36s} D1={fmt(b['D1']['micro'])} D2r={fmt(b['D2']['pearson'])} "
                  f"D3tvd={fmt(b['D3']['mean_tvd'])} D4sd={fmt(b['D4']['sd_ratio'])} "
                  f"gate={b['gate']['pass']} | S_pos={fmt(g.get('S_pos'))} S_r={fmt(g.get('S_r'))} "
                  f"S_sd={fmt(g.get('S_sd'))} S_gate={fmt(g.get('S_gate'))}")
        for cls in ("B", "N", "O"):
            rr = prof.get(cls)
            if not rr:
                continue
            sc = rr.get("scores") or {}
            ti = rr.get("tiers") or {}
            print(f"    {cls} **{ti.get('tier')}** (T1={ti.get('T1')} T2={ti.get('T2')}) "
                  f"scores=({fmt(sc.get('S_D1'))},{fmt(sc.get('S_D2'))},{fmt(sc.get('S_D3'))},{fmt(sc.get('S_D4'))})")
            report_rows.append({"exp": exp, "storage": storage, "class": cls,
                                "S_D1": sc.get("S_D1"), "S_D2": sc.get("S_D2"),
                                "S_D3": sc.get("S_D3"), "S_D4": sc.get("S_D4"),
                                "T1": ti.get("T1"), "T2": ti.get("T2"), "tier": ti.get("tier"),
                                "gate_old_keydim": (rr.get("gate") or {}).get("pass"),
                                "S_gate_old": (rr.get("g1") or {}).get("S_gate")})
        if not b:
            print(f"{exp}:{storage:36s} B: no model data")
    if report_rows:
        with (out / "summary.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(report_rows[0]))
            w.writeheader()
            w.writerows(report_rows)
        lines = ["# Twin-2K 四维 benchmark 孪生效果报告（gate v2）", "",
                 "口径：T2=个体级孪生（S_D1/S_D2/S_D4≥50 ∧ D2 CI>0 ∧ 无 over_ceiling；分数50哲学+wave4锚）；",
                 "T1=分布级可用（tvd/ks ≤ 人类噪声带 CI 上界）；T3=未达标仅描述。T1/T2 独立，T2 不蕴含 T1。", ""]
        for r in report_rows:
            f4 = lambda v: "None" if v is None else f"{v:.1f}"
            note = ""
            if r["T2"] and not r["T1"]:
                note = " **注意：个体级过但分布级未过（T2 不蕴含 T1）**"
            if r["tier"] == "T2":
                note += "（严格锚判据下会落 T3，引用须带口径限定）"
            lines.append(f"- {r['exp']}:{r['storage']} [{r['class']}] **{r['tier']}** "
                         f"(T1={r['T1']}, T2={r['T2']})；四维分 ({f4(r['S_D1'])}, {f4(r['S_D2'])}, "
                         f"{f4(r['S_D3'])}, {f4(r['S_D4'])}){note}")
        (out / "twin_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if args.selfcheck:
        sys.path.insert(0, str(ROOT / "src"))
        from popbench.evaluate.person import score_pricing_persons
        outcomes = [json.loads(l) for l in
                    (DATA / "prepro/outcomes/twin2k_500/outcomes.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        for spec in storages:
            exp, storage = spec.split(":", 1)
            path = REPO / f"experience/{exp}/output/responses/{storage}/twin2k_500/responses.jsonl"
            if not path.is_file():
                continue
            resp = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
            for r in resp:
                if isinstance(r.get("buy"), int):
                    r["answer"] = YES_OPTION if r["buy"] == 1 else NO_OPTION
            pp = score_pricing_persons(resp, outcomes)
            prof = json.loads((out / f"profile__{exp}__{storage.replace('/', '__')}.json").read_text(encoding="utf-8"))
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