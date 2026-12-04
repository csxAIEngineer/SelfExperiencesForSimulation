#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Visualize cross-person correlation (D2) with PSI pilot data.

Four panels:
  A/B scatter  : human per-person BFI-2 mean (x) vs model mean (y), per card arm,
                 with y=x ideal line, OLS fit (slope<1 = shrinkage), mean crosshair
  C slopegraph : human ranking -> model ranking lines (both arms) ; crossings = rank error
  D permutation: null distribution of r (person labels shuffled) with observed r and
                 the noise-floor reliability band marked

    python3 scripts/plot_ranking.py [--out PATH] [--permutations 2000]
Needs numpy + Pillow (bundled runtime works); reads outputs/psi + output/responses.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
ARM = {"narrative": (220, 38, 38), "demo": (37, 99, 235)}
ARMS = ("narrative", "demo")


def load():
    items = json.loads((ROOT / "outputs/psi/items.json").read_text(encoding="utf-8"))
    gold = json.loads((ROOT / "outputs/psi/gold.json").read_text(encoding="utf-8"))
    plan = json.loads((ROOT / "outputs/psi/plan.json").read_text(encoding="utf-8"))
    pids = plan["subject_ids"][:30]
    cols = [c for c in items if c.startswith("Item")]
    hum = {}
    for p in pids:
        v = [int(gold[f"{p}|{c}"]) for c in cols if f"{p}|{c}" in gold]
        hum[p] = float(np.mean(v))
    models = {}
    for arm in ARMS:
        acc = {p: [] for p in pids}
        for line in (ROOT / "output/responses" / f"qwen4-max__{arm}" / "responses.jsonl").read_text(
                encoding="utf-8").splitlines():
            r = json.loads(line)
            for c, v in (r.get("csv_values") or {}).items():
                if c in cols and r["subject_id"] in acc and str(v).strip().isdigit():
                    acc[r["subject_id"]].append(int(v))
        models[arm] = {p: float(np.mean(v)) for p, v in acc.items() if v}
    return pids, hum, models, len(cols)


def pearson(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(np.corrcoef(x, y)[0, 1])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "output/ranking_visualization.png"))
    ap.add_argument("--permutations", type=int, default=2000)
    args = ap.parse_args()
    from PIL import Image, ImageDraw, ImageFont

    def F(sz, bold=False):
        return ImageFont.truetype(FONT, sz, index=2 if bold else 0)

    pids, hum, models, ncol = load()
    human = np.array([hum[p] for p in pids])
    W, H, PW, PH = 2300, 900, 500, 540
    PAD = 78
    # explicit panel slots (left x of plot area); C is a 3-column slopegraph
    OX_A, OX_B = 80, 80 + PW + 66
    OX_C = OX_B + PW + 66
    COLW, CGAP = 96, 176
    OX_D = OX_C + COLW + 2 * CGAP + 92
    BASE = 128 + PH + PAD
    im = Image.new("RGBA", (W, H), (250, 249, 247, 255))
    d = ImageDraw.Draw(im)
    d.text((W / 2, 30), f"跨人相关 D2 —— PSI 试点（{len(pids)} 人 × {ncol} 道 BFI-2，qwen4-max，两卡臂）",
           font=F(34, True), fill=(31, 41, 55), anchor="ma")
    d.text((W / 2, 74), "把每人所有题压成一个代表值，再比「模型这一列」与「真人这一列」的一致性 —— 排的是人，不是题",
           font=F(23), fill=(107, 114, 128), anchor="ma")

    lo = float(min(human.min(), *[min(m.values()) for m in models.values()])) - 0.18
    hi = float(max(human.max(), *[max(m.values()) for m in models.values()])) + 0.18

    def axes(ox, oy, title, color, xlabel, ylabel):
        d.rectangle([ox, oy - PH, ox + PW, oy], fill=(255, 255, 255), outline=(203, 213, 224), width=2)
        d.text((ox + PW / 2, oy - PH - 46), title, font=F(27, True), fill=(31, 41, 55), anchor="ma")
        d.text((ox + PW / 2, oy - PH - 14), subtitle[0], font=F(21), fill=color, anchor="ma")
        d.text((ox + PW / 2, oy + 52), xlabel, font=F(22), fill=(31, 41, 55), anchor="ma")
        d.text((ox - 46, oy - PH / 2), ylabel, font=F(22), fill=(31, 41, 55), anchor="mm")
        for t in range(int(np.ceil(lo)), int(np.floor(hi)) + 1):
            px = ox + PW * (t - lo) / (hi - lo)
            py = oy - PH * (t - lo) / (hi - lo)
            d.line([(px, oy), (px, oy - PH)], fill=(238, 242, 247), width=1)
            d.line([(ox, py), (ox + PW, py)], fill=(238, 242, 247), width=1)
            d.text((px, oy + 14), str(t), font=F(19), fill=(107, 114, 128), anchor="ma")
            d.text((ox - 10, py), str(t), font=F(19), fill=(107, 114, 128), anchor="rm")

    def xy(ox, oy, vx, vy):
        return (ox + PW * (vx - lo) / (hi - lo), oy - PH * (vy - lo) / (hi - lo))

    subtitle = [""]
    # ---- Panels A / B : scatter
    stats = {}
    for i, arm in enumerate(ARMS):
        ox, oy = (OX_A, OX_B)[i], BASE
        mv = np.array([models[arm][p] for p in pids])
        r = pearson(human, mv)
        slope, intercept = np.polyfit(human, mv, 1)
        sdr = float(np.std(mv, ddof=1) / np.std(human, ddof=1))
        n = len(pids)
        z = np.arctanh(np.clip(r, -0.999999, 0.999999)); se = 1 / np.sqrt(n - 3)
        ci = (np.tanh(z - 1.96 * se), np.tanh(z + 1.96 * se))
        stats[arm] = dict(r=r, sdr=sdr, slope=float(slope), ci=ci)
        subtitle[0] = "叙事卡 = 6 项人口学 + 32 段开放问答" if arm == "narrative" else "对照卡 = 仅 6 项人口学"
        axes(ox, oy, f"{'A' if i==0 else 'B'}  {arm} 卡臂", ARM[arm],
             "真人 每人 BFI-2 均分", "模型 每人 BFI-2 均分")
        d.line([xy(ox, oy, lo, lo), xy(ox, oy, hi, hi)], fill=(148, 163, 184), width=3)
        d.text(xy(ox, oy, hi, hi), "  理想 y=x", font=F(19), fill=(148, 163, 184), anchor="rm")
        mu = float(human.mean())
        d.line([(ox, oy - PH * (float(mv.mean()) - lo) / (hi - lo)),
                (ox + PW, oy - PH * (float(mv.mean()) - lo) / (hi - lo))], fill=(203, 213, 224), width=2)
        d.line([(ox + PW * (mu - lo) / (hi - lo), oy - PH),
                (ox + PW * (mu - lo) / (hi - lo), oy)], fill=(203, 213, 224), width=2)
        xs = np.linspace(lo, hi, 8)
        pts = [xy(ox, oy, a, intercept + slope * a) for a in xs]
        d.line(pts, fill=ARM[arm], width=3, joint="curve")
        for p, hv in zip(pids, human):
            cx, cy = xy(ox, oy, hv, models[arm][p])
            d.ellipse([cx - 8, cy - 8, cx + 8, cy + 8], fill=ARM[arm], outline=(255, 255, 255), width=2)
        box = (ox + 14, oy - PH + 14)
        d.rectangle([box, (box[0] + 268, box[1] + 116)], fill=(255, 255, 255, 235), outline=(203, 213, 224))
        d.text((box[0] + 12, box[1] + 12), f"跨人相关 r = {r:.3f}", font=F(24, True), fill=ARM[arm])
        d.text((box[0] + 12, box[1] + 48), f"95% CI [{ci[0]:.2f}, {ci[1]:.2f}]", font=F(21), fill=(31, 41, 55))
        d.text((box[0] + 12, box[1] + 80), f"SD比 = {sdr:.2f}  斜率 = {slope:.2f}", font=F(21), fill=(31, 41, 55))

    # ---- Panel C : rank slopegraph
    ox, oy, colw, gap = OX_C, BASE, COLW, CGAP
    x_h, x_n, x_d = ox + 56, ox + 56 + gap, ox + 56 + 2 * gap
    d.rectangle([ox - 66, oy - PH - 66, x_d + colw, oy + 40], fill=(255, 255, 255), outline=(203, 213, 224), width=2)
    d.text((ox - 66 + (x_d + colw - ox + 66) / 2, oy - PH - 46), "C  名次对照：排的是「人」",
           font=F(27, True), fill=(31, 41, 55), anchor="ma")
    d.text((ox - 66 + (x_d + colw - ox + 66) / 2, oy - PH - 14), "交叉的线 = 名次颠倒的一对",
           font=F(21), fill=(107, 114, 128), anchor="ma")
    hrank = {p: k for k, p in enumerate(sorted(pids, key=lambda q: -hum[q]))}
    ranks = {}
    for arm in ARMS:
        order = sorted([p for p in pids if p in models[arm]], key=lambda q: -models[arm][q])
        ranks[arm] = {p: k for k, p in enumerate(order)}
    ys = [oy - PH * (k + 0.5) / len(pids) for k in range(len(pids))]
    for arm, color, x0, x1 in (("narrative", ARM["narrative"], x_h, x_n), ("demo", ARM["demo"], x_n, x_d)):
        for p in pids:
            d.line([(x0, ys[hrank[p]]), (x1, ys[ranks[arm][p]])], fill=color + (110,), width=2)
    d.text((x_h, oy + 26), "真人排名", font=F(23, True), fill=(31, 41, 55), anchor="ma")
    d.text((x_n, oy + 26), "narrative 排名", font=F(21, True), fill=ARM["narrative"], anchor="ma")
    for k, p in enumerate(sorted(pids, key=lambda q: -hum[q])):
        d.text((x_h - 52, ys[k]), f"#{k+1}", font=F(18), fill=(107, 114, 128), anchor="mm")
        d.circle((x_h, ys[k]), 5, fill=(31, 41, 55))
        d.circle((x_n, ys[ranks['narrative'][p]]), 4, fill=ARM["narrative"])
        d.circle((x_d, ys[ranks['demo'][p]]), 4, fill=ARM["demo"])
    d.text((x_d, oy + 52), "（demo 臂的线：中段名次 → 右列）", font=F(19), fill=ARM["demo"], anchor="ma")

    # ---- Panel D : permutation null vs observed + reliability band
    ox, oy = OX_D, BASE
    rng = np.random.default_rng(42)
    hv = human.copy()
    mv = np.array([models["narrative"][p] for p in pids])
    null = [abs(pearson(rng.permutation(hv), mv)) for _ in range(args.permutations)]
    band = json.loads((ROOT / "output/anchors.json").read_text(encoding="utf-8"))["O"]["D2_r_ci"]
    d.rectangle([ox, oy - PH, ox + PW, oy], fill=(255, 255, 255), outline=(203, 213, 224), width=2)
    d.text((ox + PW / 2, oy - PH - 46), "D  r 该判多高？随机基线 vs 信度天花板",
           font=F(27, True), fill=(31, 41, 55), anchor="ma")
    d.text((ox + PW / 2, oy - PH - 14), f"{args.permutations} 次把「人名」随机打乱后的 |r| 分布",
           font=F(21), fill=(107, 114, 128), anchor="ma")
    d.text((ox + PW / 2, oy + 52), "|r|（打乱人名 ⇒ 无任何个体信息）", font=F(22), fill=(31, 41, 55), anchor="ma")
    d.text((ox - 46, oy - PH / 2), "频数", font=F(22), fill=(31, 41, 55), anchor="mm")
    mx = max(max(null), band[1]) * 1.04
    hist, edges = np.histogram(np.abs(null), bins=28, range=(0, mx))
    hmax = hist.max()
    d.rectangle([ox + PW * band[0] / mx, oy - PH, ox + PW * band[1] / mx, oy],
                fill=(5, 150, 105, 45))
    for k, (cnt, e0) in enumerate(zip(hist, edges)):
        if cnt == 0:
            continue
        bx0 = ox + PW * e0 / mx
        bx1 = ox + PW * edges[k + 1] / mx - 2
        by1 = oy - PH * (cnt / hmax) * 0.92
        d.rectangle([bx0, by1, max(bx1, bx0 + 1), oy], fill=(148, 163, 184))
    for arm in ARMS:
        x = ox + PW * stats[arm]["r"] / mx
        d.line([(x, oy - PH), (x, oy)], fill=ARM[arm], width=5)
        d.text((x + 8, oy - PH + 16 + (0 if arm == "narrative" else 40)),
               f"{arm} r={stats[arm]['r']:.3f}", font=F(21, True), fill=ARM[arm])
    d.text((ox + PW * (band[0] + band[1]) / 2 / mx, oy - 22), "人类半分信度带",
           font=F(20, True), fill=(5, 150, 105), anchor="ma")
    d.text((ox + 12, oy - PH + 14), f"p95(随机) = {np.percentile(null, 95):.3f}", font=F(21), fill=(31, 41, 55))
    d.text((ox + 12, oy - PH + 46), f"p5(信度带) = {band[0]:.3f}", font=F(21), fill=(5, 150, 105))
    right = max(OX_A + PW, OX_B + PW, x_d + colw, OX_D + PW)
    if right > W - 8:
        raise SystemExit(f"layout overflow: right edge {right} > canvas {W}")
    # QA: every panel region must contain drawn pixels (not just background)
    rgb = im.convert("RGB")
    for name, bx in (("A", OX_A), ("B", OX_B), ("C", OX_C), ("D", OX_D)):
        crop = rgb.crop((bx, BASE - PH, min(bx + PW + 60, W), BASE + 8))
        px = list(crop.getdata())
        ink = sum(1 for c in px if c != (250, 249, 247))
        if ink < 0.15 * len(px):
            raise SystemExit(f"panel {name} looks empty: ink={ink}/{len(px)}")
        print(f"  QA panel {name}: ink {100*ink/len(px):.0f}%")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    rgb.save(out)
    print("saved", out, rgb.size)
    for arm in ARMS:
        s = stats[arm]
        print(f"  {arm}: r={s['r']:.4f} CI=[{s['ci'][0]:.3f},{s['ci'][1]:.3f}] SDratio={s['sdr']:.3f} slope={s['slope']:.3f}")
    print(f"  null |r| p95={np.percentile(null,95):.3f}  reliability band={list(np.round(band,3))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())