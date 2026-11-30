#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Plot 08 dose-response from ARCHIVED summaries (raw responses missing).

Row 1: per model, fitted purchase prob at 0/100/200% of regular price across arms
       N1-N4 + BUD (logit arm_fit points from need_dose_params.csv).
Row 2: beta / human-beta across arms (human slope fixed -0.01486), dashed line = 1.

    python3 scripts/plot_dose.py [--out PATH]

Needs Pillow; reads archived summaries only (raw responses missing for 08).
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARMS = ["N1", "N2", "N3", "N4", "BUD"]
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"
MODELS = ["gemini-3.8-flash", "deepseek-flash", "deepseek-v4-flash"]
MCOLOR = {"gemini-3.8-flash": (37, 99, 235), "deepseek-flash": (5, 150, 105),
          "deepseek-v4-flash": (124, 58, 237)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--params", default=str(ROOT / "output/need_dose_params.csv"))
    ap.add_argument("--shape", default=str(ROOT / "output/need_dose_shape.csv"))
    ap.add_argument("--out", default=str(ROOT / "output/dose_response.png"))
    args = ap.parse_args()
    from PIL import Image, ImageDraw, ImageFont

    def F(s, b=False):
        return ImageFont.truetype(FONT, s, index=2 if b else 0)

    params = {}
    for r in csv.DictReader(open(args.params, encoding="utf-8")):
        params[(r["model"], r["need_arm"])] = r
    shape = {r["model"]: r for r in csv.DictReader(open(args.shape, encoding="utf-8"))}

    W, H = 2200, 1250
    im = Image.new("RGBA", (W, H), (250, 249, 247, 255))
    d = ImageDraw.Draw(im)
    d.text((W / 2, 36), "08 剂量-反应（归档汇总级：raw 缺失）；x = 臂，p 点 = 常规价 0/100/200%",
           font=F(34, True), fill=(31, 41, 55), anchor="ma")
    # row 1: three panels
    PW, PH = 680, 480
    for i, m in enumerate(MODELS):
        cx = 70 + i * (PW + 40)
        cy = 100
        ox, oy, pw, ph = cx + 60, cy + PH - 80, PW - 110, PH - 140
        sh = shape.get(m, {})
        verdict = f"m1={'pass' if sh.get('m1_pass') == 'True' else 'FAIL'} m2={sh.get('m2_shape', '?')} m3={'pass' if sh.get('m3_pass') == 'True' else 'FAIL'}"
        d.text((cx + PW / 2, cy + 8), m, font=F(26, True), fill=(31, 41, 55), anchor="ma")
        d.text((cx + PW / 2, cy + 40), verdict, font=F(21), fill=(107, 114, 128), anchor="ma")
        d.line([(ox, oy - ph), (ox, oy)], fill=(31, 41, 55), width=3)
        d.line([(ox, oy), (ox + pw, oy)], fill=(31, 41, 55), width=3)
        for v in (0, 0.5, 1.0):
            y = oy - ph * v
            d.line([(ox - 6, y), (ox, y)], fill=(31, 41, 55), width=2)
            d.line([(ox, y), (ox + pw, y)], fill=(226, 232, 240), width=1)
            d.text((ox - 10, y), f"{v:.1f}", font=F(20), fill=(107, 114, 128), anchor="rm")
        xs = {a: ox + pw * (j + 0.5) / len(ARMS) for j, a in enumerate(ARMS)}
        for a in ARMS:
            d.text((xs[a], oy + 14), a, font=F(22, True), fill=(31, 41, 55), anchor="ma")
        for key, color, width in (("p0", (150, 156, 165), 3), ("p100", (37, 99, 235), 6), ("p200", (220, 38, 38), 3)):
            pts = [(xs[a], oy - ph * float(params[(m, a)][key])) for a in ARMS if params[(m, a)][key]]
            d.line(pts, fill=color, width=width, joint="curve")
            for p in pts:
                d.ellipse([p[0] - 5, p[1] - 5, p[0] + 5, p[1] + 5], fill=color)
        d.text((ox + pw, oy + 44), "p0 灰 / p100 蓝 / p200 红", font=F(19), fill=(107, 114, 128), anchor="ra")
    # row 2: beta ratio
    cy = 640
    ox, oy, pw, ph = 130, cy + 480, W - 260, 400
    d.text((W / 2, cy + 6), "价格斜率比 β/β_human（虚线=1=真人；>1 表示比真人更价格敏感）",
           font=F(28, True), fill=(31, 41, 55), anchor="ma")
    d.line([(ox, oy - ph), (ox, oy)], fill=(31, 41, 55), width=3)
    d.line([(ox, oy), (ox + pw, oy)], fill=(31, 41, 55), width=3)
    ymax = 7.0
    for v in range(0, 8):
        y = oy - ph * v / ymax
        d.line([(ox - 6, y), (ox, y)], fill=(31, 41, 55), width=2)
        d.line([(ox, y), (ox + pw, y)], fill=(226, 232, 240), width=1)
        d.text((ox - 10, y), str(v), font=F(20), fill=(107, 114, 128), anchor="rm")
    y1 = oy - ph * 1 / ymax
    for x in range(ox, ox + pw, 24):
        d.line([(x, y1), (min(x + 12, ox + pw), y1)], fill=(120, 126, 135), width=3)
    d.text((ox + 8, y1 - 10), "human=1", font=F(20), fill=(120, 126, 135), anchor="lm")
    xs = {a: ox + pw * (j + 0.5) / len(ARMS) for j, a in enumerate(ARMS)}
    for a in ARMS:
        d.text((xs[a], oy + 14), a, font=F(24, True), fill=(31, 41, 55), anchor="ma")
    for m in MODELS:
        pts = [(xs[a], oy - ph * float(params[(m, a)]["beta_over_human"]) / ymax) for a in ARMS]
        d.line(pts, fill=MCOLOR[m], width=5, joint="curve")
        for p in pts:
            d.ellipse([p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6], fill=MCOLOR[m])
        d.text((pts[-1][0] + 12, pts[-1][1]), m, font=F(21, True), fill=MCOLOR[m], anchor="lm")
    d.text((W / 2, H - 24), "来源：output/need_dose_params.csv + need_dose_shape.csv（归档汇总；raw 缺失不可复算）；β_human=-0.01486 固定参考",
           font=F(21), fill=(107, 114, 128), anchor="ma")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(out)
    print("saved", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())