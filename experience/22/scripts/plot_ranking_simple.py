#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal one-chart explanation of cross-person correlation using real PSI data.

Blue staircase = each person's own BFI-2 mean (persons ordered by it, so it descends).
Red dots       = the model's mean for the SAME person.
If red follows blue -> ranking reproduced; scatter away from it -> rank errors.

    python3 scripts/plot_ranking_simple.py
Needs numpy + Pillow. Reads outputs/psi + output/responses (PSI pilot, narrative arm).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
BLUE = (37, 99, 235)
RED = (220, 38, 38)
INK = (31, 41, 55)
GRAY = (148, 163, 184)


def load():
    items = json.loads((ROOT / "outputs/psi/items.json").read_text(encoding="utf-8"))
    gold = json.loads((ROOT / "outputs/psi/gold.json").read_text(encoding="utf-8"))
    pids = json.loads((ROOT / "outputs/psi/plan.json").read_text(encoding="utf-8"))["subject_ids"][:30]
    cols = [c for c in items if c.startswith("Item")]
    hum = {p: float(np.mean([int(gold[f"{p}|{c}"]) for c in cols])) for p in pids}
    acc = {p: [] for p in pids}
    for line in (ROOT / "output/responses/qwen4-max__narrative/responses.jsonl").read_text(
            encoding="utf-8").splitlines():
        r = json.loads(line)
        for c, v in (r.get("csv_values") or {}).items():
            if c in cols and str(v).strip().isdigit():
                acc[r["subject_id"]].append(int(v))
    mod = {p: float(np.mean(v)) for p, v in acc.items() if v}
    order = sorted(pids, key=lambda p: -hum[p])
    xs = np.array([hum[p] for p in order])
    ys = np.array([mod[p] for p in order])
    return order, xs, ys


def main():
    from PIL import Image, ImageDraw, ImageFont

    def F(sz, bold=False):
        return ImageFont.truetype(FONT, sz, index=2 if bold else 0)

    order, x, y = load()
    n = len(x)
    W, H = 1500, 760
    L, R, T, B = 110, 120, 150, 120
    pw, ph = W - L - R, H - T - B
    lo, hi = float(min(x.min(), y.min())) - 0.15, float(max(x.max(), y.max())) + 0.15
    im = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)

    def X(i):
        return L + pw * (i + 0.5) / n

    def Y(v):
        return T + ph - ph * (v - lo) / (hi - lo)

    d.text((W / 2, 34), "跨人相关：把 30 个人各自压成一个分数，再看模型排的名次对不对",
           font=F(32, True), fill=INK, anchor="ma")
    d.text((W / 2, 82), "PSI 真实数据 · 60 道 BFI-2 · qwen4-max 叙事卡臂 · r = %.3f" % float(np.corrcoef(x, y)[0, 1]),
           font=F(24), fill=(107, 114, 128), anchor="ma")
    for t in np.arange(np.ceil(lo * 2) / 2, hi, 0.25):
        d.line([(L, Y(t)), (W - R, Y(t))], fill=(238, 242, 247), width=1)
        d.text((L - 14, Y(t)), f"{t:.2f}", font=F(19), fill=(107, 114, 128), anchor="rm")
    d.line([(L, T + ph), (W - R, T + ph)], fill=INK, width=3)
    d.line([(L, T), (L, T + ph)], fill=INK, width=3)

    # blue staircase = human means in human order (descending)
    pts = []
    for i in range(n):
        pts += [(X(i) - pw / n / 2, Y(x[i])), (X(i) + pw / n / 2, Y(x[i]))]
    d.line(pts, fill=BLUE, width=6, joint="curve")
    for i in range(n):
        d.line([(X(i), Y(x[i])), (X(i), Y(y[i]))], fill=(203, 213, 224), width=2)
    for i in range(n):
        d.ellipse([X(i) - 8, Y(y[i]) - 8, X(i) + 8, Y(y[i]) + 8], fill=RED)

    # highlight the swapped pair: human rank 15 vs rank 30
    for idx, note, dy in ((14, "真人第15名", -64), (29, "真人第30名(最低)", 74)):
        d.line([(X(idx), Y(y[idx]) - 16), (X(idx), Y(y[idx]) - 44)], fill=GRAY, width=2)
        d.text((X(idx), Y(y[idx]) + dy), f"{note}\n模型给 {y[idx]:.2f}", font=F(20, True),
               fill=INK, anchor="ma" if dy < 0 else "ma")
    d.rectangle([X(14) - 22, min(Y(y[14]), Y(x[14])) - 14, X(29) + 22, max(Y(y[29]), Y(x[29])) + 14],
                outline=(234, 88, 12), width=3)

    d.text((X(0), T + ph + 30), "#1", font=F(21, True), fill=INK, anchor="ma")
    d.text((X(n - 1), T + ph + 30), "#30", font=F(21, True), fill=INK, anchor="ma")
    d.text((L + pw / 2, T + ph + 72), "人的真人排名（#1 = 均分最高，已按真人排序）",
           font=F(23), fill=(107, 114, 128), anchor="ma")
    d.text((W - R + 20, Y(x[0])), "蓝线 真人", font=F(23, True), fill=BLUE, anchor="lm")
    d.text((W - R + 20, Y(x[0]) + 40), "红点 模型", font=F(23, True), fill=RED, anchor="lm")
    d.text((W - R + 20, Y(x[0]) + 86), "橙框 = 这俩\n被排反了", font=F(20), fill=(234, 88, 12), anchor="lm")
    out = ROOT / "output/ranking_simple.png"
    im.save(out)
    print("saved", out, im.size)
    print(f"  #15 human {x[14]:.2f} -> model {y[14]:.2f} ; #30 human {x[29]:.2f} -> model {y[29]:.2f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())