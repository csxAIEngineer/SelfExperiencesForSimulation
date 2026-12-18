#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23: full 192-cell figure (4 questions × 12 people × 4 concepts).

One heatmap per question; rows = person·concept (48), cols = human + 7 models.
times_of_10 range gold shown as midpoint for color, label keeps the range.
"""
from __future__ import annotations
import json, os
from pathlib import Path
import numpy as np
os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl23")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
for fp in ["/System/Library/Fonts/Hiragino Sans GB.ttc", "/Library/Fonts/Arial Unicode.ttf"]:
    if Path(fp).exists():
        font_manager.fontManager.addfont(fp)
        matplotlib.rcParams["font.family"] = font_manager.FontProperties(fname=fp).get_name()
        break
matplotlib.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[1]
d = json.load(open(ROOT / "output/combined_all.json"))
models = d["models"]; qids = d["qids"]; rows = d["rows"]
short = {"deepseek-flash":"ds-flash","deepseek-v4-flash":"ds-v4","gemini-3.8-flash":"g3.8",
         "gemini-3.5-flash":"g3.5","gemini-3.5-flash-lite":"g3.5L","claude-opus-5-5":"claude",
         "MiniMax-M3.1-Flash":"minimax"}
colnames = ["真人"]+[short[m] for m in models]

def num(s):
    if s in (None, "—"): return np.nan
    if "–" in str(s):
        a,b = str(s).split("–"); return (float(a)+float(b))/2
    return float(s)

fig, axes = plt.subplots(1, 4, figsize=(20, 16), sharey=True)
for ax, q in zip(axes, qids):
    sub = [r for r in rows if r[2]==q]
    labels = [f"{r[0]}·{r[1]}" for r in sub]
    data = np.array([[num(r[3+i]) for r in sub] for i in range(len(colnames))])
    vmax = 10 if q=="times_of_10" else (9 if q in ("liking","novelty") else 5)
    im = ax.imshow(data, aspect="auto", cmap="RdYlGn", vmin=0 if q=="times_of_10" else 1, vmax=vmax)
    ax.set_xticks(range(len(colnames))); ax.set_xticklabels(colnames, fontsize=9, rotation=45, ha="right")
    ax.set_title(q, fontsize=13)
    for i in range(data.shape[0]):
        for j in range(data.shape[1]):
            txt = sub[j][3+i]
            ax.text(i, j, str(txt), ha="center", va="center", fontsize=5.5)
    ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=6)
    ax.set_xticks(np.arange(-.5,len(colnames),1), minor=True)
    ax.set_yticks(np.arange(-.5,len(labels),1), minor=True)
    ax.grid(which="minor", color="white", linewidth=0.4)
fig.suptitle("biscuit-2022 全部 4 题：真人 vs 7 模型逐格对照（行=12人×4概念=48，每图一题）\ntimes_of_10 真值为区间(如1–2)，颜色取中点", fontsize=14)
fig.tight_layout(rect=[0,0,1,0.97])
fig.savefig(ROOT/"output/all_questions_heatmap.png", dpi=140)
plt.close(fig)
print("wrote output/all_questions_heatmap.png")