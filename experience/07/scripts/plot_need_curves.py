#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Plot price x purchase-rate curves per need state (high/low/fill) for 07.

Product-equal-weight within each state; x axis = % of REGULAR price (0-200%),
converted from the max-based tier (tier k = 2k% of regular, since max = 2x regular).
Gray dashed = 01 default-arm baseline curve (from 01/output/demand_by_tier.csv).

    python3 scripts/plot_need_curves.py [--out PATH]

Needs Pillow (bundled runtime or a venv with Pillow); no pyarrow required.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def product_equal_p_buy(rows, state):
    """与 popbench.evaluate.arm_b.product_equal_p_buy 同口径（内联以避免 pyarrow 依赖链）。"""
    from collections import defaultdict
    buckets = defaultdict(list)
    for row in rows:
        if row.get("need_state") != state:
            continue
        code, product, tier = row.get("buy"), row.get("product_id"), row.get("tier")
        if not isinstance(code, int) or not isinstance(tier, int) or not product:
            continue
        buckets[(str(product), tier)].append(code)
    by_tier = defaultdict(list)
    for (_product, tier), codes in buckets.items():
        if codes:
            by_tier[tier].append(sum(codes) / len(codes))
    return {tier: sum(rates) / len(rates) for tier, rates in by_tier.items() if rates}

STATES = (("high", (220, 38, 38)), ("low", (37, 99, 235)), ("fill", (217, 119, 6)))
FONT = "/System/Library/Fonts/Hiragino Sans GB.ttc"


def _load(p: Path):
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--responses", default=str(ROOT / "output/responses"))
    ap.add_argument("--baseline-csv", default=str(ROOT.parent / "01/output/demand_by_tier.csv"))
    ap.add_argument("--out", default=str(ROOT / "output/need_state_curves.png"))
    args = ap.parse_args()
    from PIL import Image, ImageDraw, ImageFont

    def F(s, b=False):
        return ImageFont.truetype(FONT, s, index=2 if b else 0)

    base = {}
    for r in csv.DictReader(open(args.baseline_csv, encoding="utf-8")):
        base.setdefault(r["series"], {})[int(r["tier"])] = float(r["purchase_rate"])

    models = sorted(p.name.replace("__need-inject", "") for p in Path(args.responses).iterdir()
                    if p.is_dir() and p.name.endswith("__need-inject"))
    cols, rows_n = 4, (len(models) + 3) // 4
    PW, PH = 560, 420
    W, H = cols * PW + 150, rows_n * PH + 190
    im = Image.new("RGBA", (W, H), (250, 249, 247, 255))
    d = ImageDraw.Draw(im)
    d.text((W / 2, 34), "07 需求状态 × 价格档位 × 购买率（产品等权；x = 常规价百分比）", font=F(34, True), fill=(31, 41, 55), anchor="ma")
    lx = 150
    for name, color in STATES:
        d.line([(lx, 78), (lx + 46, 78)], fill=color, width=6)
        d.text((lx + 56, 78), name, font=F(26, True), fill=(31, 41, 55), anchor="lm")
        lx += 150
    d.line([(lx, 78), (lx + 46, 78)], fill=(120, 126, 135), width=4)
    d.text((lx + 56, 78), "01 baseline", font=F(26), fill=(120, 126, 135), anchor="lm")

    for i, m in enumerate(models):
        cx, cy = 90 + (i % cols) * PW, 120 + (i // cols) * PH
        ox, oy, pw, ph = cx, cy + PH - 70, PW - 90, PH - 110
        d.text((cx + pw / 2, cy + 6), m, font=F(24, True), fill=(31, 41, 55), anchor="ma")
        d.line([(ox, oy - ph), (ox, oy)], fill=(31, 41, 55), width=3)
        d.line([(ox, oy), (ox + pw, oy)], fill=(31, 41, 55), width=3)
        for t in range(0, 201, 40):
            x = ox + pw * t / 200
            d.line([(x, oy), (x, oy + 7)], fill=(31, 41, 55), width=2)
            d.text((x, oy + 12), f"{t}", font=F(19), fill=(107, 114, 128), anchor="ma")
        for v in (0, 0.5, 1.0):
            y = oy - ph * v
            d.line([(ox - 6, y), (ox, y)], fill=(31, 41, 55), width=2)
            d.line([(ox, y), (ox + pw, y)], fill=(226, 232, 240), width=1)
            d.text((ox - 10, y), f"{v:.1f}", font=F(19), fill=(107, 114, 128), anchor="rm")
        rows = _load(Path(args.responses) / f"{m}__need-inject/twin2k_500/responses.jsonl")
        series = [(name, color, product_equal_p_buy(rows, name)) for name, color in STATES]
        series.append(("base", (120, 126, 135), base.get(m, {})))
        for name, color, curve in series:
            # 07 tier 为最高价口径 0-10（×20 换常规价%）；01 csv 已是常规价% 0-200（×1）
            factor = 20 if curve and max(curve) <= 10 else 1
            pts = [(ox + pw * (t * factor) / 200, oy - ph * rate) for t, rate in sorted(curve.items())]
            if len(pts) >= 2:
                if name == "base":
                    for a, b in zip(pts, pts[1:]):
                        d.line([a, b], fill=color, width=3)
                else:
                    d.line(pts, fill=color, width=4, joint="curve")
            for p in pts:
                d.ellipse([p[0] - 4, p[1] - 4, p[0] + 4, p[1] + 4], fill=color)
    d.text((W / 2, H - 26), "tier k（最高价 k/10）已换算为常规价 2k%；免费档 = 0%", font=F(22), fill=(107, 114, 128), anchor="ma")
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(out)
    print("saved", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())