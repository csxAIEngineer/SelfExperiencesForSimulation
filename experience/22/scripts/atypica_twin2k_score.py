#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Score the Atypica Twin-2K run (B and N classes) with the four-dim benchmark.

Uses experiment 21's anchors (B = human retest + noise band; N = noise floor) so the
numbers are directly comparable with 01/14/21 storages.

    python3 scripts/atypica_twin2k_score.py [--dir atypica_twin2k_v2]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bench4.core import load_catalog, load_gold, ROOT as BROOT, SAMPLE  # noqa: E402
from bench4.scores import four_scores, tiers  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dir", default="atypica_twin2k_v2")
    args = ap.parse_args(argv)
    items = load_catalog()
    gold = load_gold(items)
    pids_all = json.loads(SAMPLE.read_text(encoding="utf-8"))["subject_ids"]
    EXP = BROOT.parent  # experience/
    anchors = json.loads((EXP / "21/output/anchors.json").read_text(encoding="utf-8"))
    sdr_ceil = json.loads((EXP / "13/output/anchors/insample93_wave3_anchors.json")
                          .read_text(encoding="utf-8"))["secondary_wave_anchors"]["g1"]["sdr_ceiling"]

    model = {}
    done = []
    for f in sorted((ROOT / "outputs" / args.dir).glob("*.json")):
        try:
            x = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        pid = x.get("pid")
        ans = x.get("answers") or {}
        if pid not in set(pids_all) or not ans:
            continue
        for c, v in ans.items():
            if v:
                model[(pid, str(c))] = str(v)
        done.append(pid)
    rows = []
    for cls in ("B", "N"):
        sub = {c: m for c, m in items.items() if m["cls"] == cls}
        res = compute_safe(sub, gold, model, done, cls)
        if res is None:
            rows.append({"cls": cls, "note": "no scorable pairs"})
            continue
        sc = four_scores(res["D1"]["micro"], res["D1"].get("chance", 0.5), res["D2"]["pearson"],
                         res["D3"]["mean_tvd"], res["D4"]["sd_ratio"], cls,
                         anchors.get("B") if cls == "B" else None, anchors.get(cls),
                         sdr_ceil if cls == "B" else 1.0)
        res["scores"] = sc
        ti = tiers(res, anchors.get(cls if cls != "B" else "B"), cls)
        rows.append({"cls": cls, "n_persons": res["D2"]["n"], "n_pairs": res["D1"]["n_pairs"],
                     "S_D1": sc["S_D1"], "S_D2": sc["S_D2"], "S_D3": sc["S_D3"], "S_D4": sc["S_D4"],
                     "D1_exact": res["D1"]["micro"], "D1_tol1": res["D1"].get("tol1_micro"),
                     "r": res["D2"]["pearson"], "ci": (res["D2"]["ci_low"], res["D2"]["ci_high"]),
                     "sd_ratio": res["D4"]["sd_ratio"], "tvd": res["D3"]["mean_tvd"],
                     "top1": res["D3"]["mean_top1"], "ks": res["D4"]["ks"], "tier": ti["tier"],
                     "T1": ti["T1"], "T2": ti["T2"]})
    md = [f"# Atypica 在 Twin-2K 的评分（B / N 类，{len(done)} 人）", "",
          f"数据目录 `outputs/{args.dir}/`；锚点与 01/14/21 同一套（B=人类重测+噪声带，N=噪声底）。", "",
          "| 类 | 人数 | 可评对 | S_D1 | S_D2 | S_D3 | S_D4 | exact | r | r CI | SD比 | tvd | top1 | ks | tier |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    f = lambda v, n=1: "—" if v is None else (f"{v:.{n}f}" if isinstance(v, float) else str(v))
    for r in rows:
        if r.get("note"):
            md.append(f"| {r['cls']} | {r['note']} |")
            continue
        ci = f"[{r['ci'][0]:+.2f},{r['ci'][1]:+.2f}]" if r["ci"][0] is not None else "—"
        md.append(f"| {r['cls']} | {r['n_persons']} | {r['n_pairs']} | {f(r['S_D1'])} | {f(r['S_D2'])} | "
                  f"{f(r['S_D3'])} | {f(r['S_D4'])} | {f(r['D1_exact'],3)} | {f(r['r'],3)} | {ci} | "
                  f"{f(r['sd_ratio'],3)} | {f(r['tvd'],3)} | {f(r['top1'],3)} | {f(r['ks'],3)} | {r['tier']} |")
    md += ["", "## 与 14 全题（同 93 人、同 B/N 支持集）对照", "",
           "| 存储 | B: S_D1 | S_D2 | S_D3 | S_D4 | tier | N: S_D1 | S_D2 | S_D3 | S_D4 | tier |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, d in (("14:gemini-3.5-flash", "profile__14__gemini-3.5-flash.json"),
                    ("14:gemini-3.5-flash-lite", "profile__14__gemini-3.5-flash-lite.json"),
                    ("14:gpt-6.1-terra", "profile__14__gpt-6.1-terra.json")):
        fp = EXP / f"21/outputs/benchmark4/{d}"
        if not fp.is_file():
            continue
        pr = json.loads(fp.read_text(encoding="utf-8"))
        cells = []
        for cls in ("B", "N"):
            r = pr.get(cls) or {}
            sc = r.get("scores") or {}
            cells += [f"{sc.get('S_D1'):.1f}" if sc.get('S_D1') is not None else "—",
                      f"{sc.get('S_D2'):.1f}" if sc.get('S_D2') is not None else "—",
                      f"{sc.get('S_D3'):.1f}" if sc.get('S_D3') is not None else "—",
                      f"{sc.get('S_D4'):.1f}" if sc.get('S_D4') is not None else "—",
                      (r.get("tiers") or {}).get("tier", "—")]
        md.append(f"| {name} | " + " | ".join(cells) + " |")
    tag = args.dir.replace("atypica_twin2k", "twin2k").replace("_", "")
    out = ROOT / "output" / f"atypica_{tag}_scores.md"
    out.write_text("\n".join(md) + "\n", encoding="utf-8")
    for r in rows:
        print(json.dumps(r, ensure_ascii=False, default=str))
    print("wrote", out)
    return 0


def compute_safe(sub, gold, model, pids, cls):
    from bench4.core import compute
    try:
        return compute(sub, gold, model, pids, cls)
    except Exception:
        return None


if __name__ == "__main__":
    raise SystemExit(main())