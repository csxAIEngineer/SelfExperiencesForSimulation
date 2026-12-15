#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Score Atypica interview ratings with the four-dimension benchmark (experiment 21 machinery).

Reads outputs/atypica/<arm>__<pid>.json produced by atypica_test.py, turns the `rate`
actions into a model answer table, and scores it with bench4 (O class) against PSI gold,
using the committed noise-floor anchors. Output is written in the same language as the
other experiments: S_D1..S_D4 + T1/T2/tier, narrative vs demo arms.

    python3 scripts/atypica_score.py [--arms narrative demo]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bench4.core import compute  # noqa: E402
from bench4.scores import four_scores, tiers  # noqa: E402

_STIM_PATH = ROOT / "config/stimuli.json"
_STIM = json.loads(_STIM_PATH.read_text(encoding="utf-8")) if _STIM_PATH.is_file() else {}


def load_ratings(arm: str, subdir: str) -> tuple[dict, dict]:
    """Return (model answers {(pid,col): '1'..'5'}, usage per pid)."""
    model, usage = {}, {}
    for f in sorted((ROOT / "outputs" / subdir).glob(f"{arm}__*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        pid = d["pid"]
        for r in (d.get("ratings") or []):
            if r.get("persona") == pid and r.get("score") is not None:
                c, v = r["item_id"], int(r["score"])
                # gold.json is reverse-coded; the Atypica runners stored the RAW agreement
                # answer, so reverse-key here to match gold (simulate.py does this for CR/Qwen).
                if _STIM.get(c, {}).get("reverse") and v in (1, 2, 3, 4, 5):
                    v = 6 - v
                model.setdefault((pid, c), str(v))
        usage[pid] = d.get("usage") or {}
    return model, usage


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--arms", nargs=2, default=["narrative", "demo"])
    ap.add_argument("--dir", default="atypica",
                    help="transcript subdir under outputs/ (atypica | atypica_persona)")
    ap.add_argument("--label", default=None, help="row label (default: dir name)")
    args = ap.parse_args(argv)
    pre = ROOT / "outputs/psi"
    items = json.loads((pre / "items.json").read_text(encoding="utf-8"))
    gold = {tuple(k.split("|")): v for k, v in
            json.loads((pre / "gold.json").read_text(encoding="utf-8")).items()}
    anchors = json.loads((ROOT / "output/anchors.json").read_text(encoding="utf-8"))["O"]
    plan = json.loads((pre / "plan.json").read_text(encoding="utf-8"))

    rows, detail = [], {}
    for arm in args.arms:
        model, usage = load_ratings(arm, args.dir)
        label = args.label or args.dir
        pids = sorted({p for p, _ in model})
        cols = sorted({c for _, c in model})
        sub = {c: items[c] for c in cols}
        res = compute(sub, gold, model, pids, "O")
        if res is None:
            print(f"{arm}: no scorable pairs")
            continue
        sc = four_scores(res["D1"]["micro"], res["D1"]["chance"], res["D2"]["pearson"],
                         res["D3"]["mean_tvd"], res["D4"]["sd_ratio"], "O", None, anchors, 1.0)
        res["scores"] = sc
        ti = tiers(res, anchors, "O")
        cost = round(sum(u.get("cost", 0) for u in usage.values()), 4)
        rows.append({"interface": label, "arm": arm, "n_persons": len(pids), "n_items": len(cols),
                     "n_pairs": res["D1"]["n_pairs"], "cost_usd": cost,
                     "S_D1": round(sc["S_D1"], 1), "S_D2": (None if sc["S_D2"] is None else round(sc["S_D2"], 1)),
                     "S_D3": round(sc["S_D3"], 1), "S_D4": round(sc["S_D4"], 1),
                     "D1_exact": round(res["D1"]["micro"], 3),
                     "D1_tol1": round(res["D1"]["tol1_micro"], 3),
                     "r": (None if res["D2"]["pearson"] is None else round(res["D2"]["pearson"], 3)),
                     "sd_ratio": round(res["D4"]["sd_ratio"], 3),
                     "tvd": round(res["D3"]["mean_tvd"], 3), "tier": ti["tier"]})
        detail[arm] = {"pids": pids, "cols": cols, "model": model}

    iface = args.label or args.dir
    md = [f"# Atypica `{iface}` 接口在 PSI 上的评分（四维 benchmark，O 类）", "",
          "接口：`POST /v1/simulation/responses`（内置主持人的访谈会话，非普通 chat completion）；"
          "PSI 的 BFI-2 题干放进 `guide`，参与者的作答经 `rate` action 回传 1–5 编码。",
          "评分：复用实验 21 的 `bench4`（O 类估计量 + PSI 噪声底锚），与 22 的 CR/Qwen 双臂同一口径。",
          "",
          "| 臂 | 人数 | 题数 | 可评对 | S_D1 配对 | S_D2 跨人 | S_D3 分布 | S_D4 结构 | D1 exact | D1 ±1 | r | SD比 | tvd | tier | 成本$ |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        f = lambda v: "—" if v is None else v
        md.append(f"| {r['arm']} | {r['n_persons']} | {r['n_items']} | {r['n_pairs']} | "
                  f"{f(r['S_D1'])} | {f(r['S_D2'])} | {f(r['S_D3'])} | {f(r['S_D4'])} | "
                  f"{r['D1_exact']} | {r['D1_tol1']} | {f(r['r'])} | {r['sd_ratio']} | {r['tvd']} | "
                  f"{r['tier']} | {r['cost_usd']} |")
    md += ["", "## 逐题对照（真人 gold vs Atypica）", ""]
    if rows:
        cols = detail[rows[0]["arm"]]["cols"]
        pids = detail[rows[0]["arm"]]["pids"]
        md.append("| pid | " + " | ".join(cols) + " |")
        md.append("|---" * (len(cols) + 1) + "|")
        for r in rows:
            md.append(f"**{r['arm']} 臂**")
            md.append("")
            for p in detail[r["arm"]]["pids"]:
                cells = []
                for c in detail[r["arm"]]["cols"]:
                    g = gold.get((p, c))
                    m = detail[r["arm"]]["model"].get((p, c))
                    if g is None or m is None:
                        cells.append("—")
                    else:
                        d = abs(int(g) - int(m))
                        cells.append(f"{m} vs {g}" + (" ✓" if d == 0 else (" ±1" if d == 1 else " ✗")))
                md.append(f"| {p} | " + " | ".join(cells) + " |")
            md.append("")
    md += ["## 怎么读这张表",
           "- **S_D1 配对精度**：逐「人×题」精确命中，按高于瞎猜的比例折算（O 类 chance=1/5）。",
           "- **S_D2 跨人相关**：把每人所有题压成一个均分后，模型与真人排序的 Pearson；**人数 <4 时不可算**（显示 —）。",
           "- **S_D3 分布保真**：逐题 1–5 份额分布与真人的重叠度（100=完全一致）。",
           "- **S_D4 结构保真**：模型的人群差异宽度 ÷ 真人的人群差异宽度（1.0=完全保留）。",
           "- **tier**：T2=个体级（S_D2/S_D4 达标且排序 CI>0；O 类的 D1 因无重测锚不进门控）、T1=分布级、T3=未达标。",
           "- 逐题格里 `m vs g` 后标 ✓ 精确 / ±1 差一档 / ✗ 差两档以上。",
           "", "原始 transcript：`outputs/atypica/`（gitignore，含可识别文本，不入库）。"]
    slug = (args.label or Path(args.dir).name).replace(" ", "_").replace("/", "_")
    out_md = ROOT / "output" / f"atypica_{slug}_scores.md"
    out_md.write_text("\n".join(md) + "\n", encoding="utf-8")
    print("wrote", out_md)
    for r in rows:
        print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())