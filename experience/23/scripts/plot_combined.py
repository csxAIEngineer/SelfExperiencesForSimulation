#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experiment 23: combined human+model table + inspection figure for biscuit liking.

Writes:
  output/combined_liking.csv          full table (person, concept, human, each model)
  output/liking_heatmap.png           heatmap rows=48 person×concept, cols=human+models
  output/liking_per_person.png        per-person small multiples (concept A/B/C/S lines)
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
from matplotlib.colors import TwoSlopeNorm

ROOT = Path(__file__).resolve().parents[1]
d = json.load(open(ROOT / "output/combined_liking.json"))
models = d["models"]; people = d["people"]; concepts = d["concepts"]
short = {"deepseek-flash":"ds-flash","deepseek-v4-flash":"ds-v4","gemini-3.8-flash":"g3.8",
         "gemini-3.5-flash":"g3.5","gemini-3.5-flash-lite":"g3.5L","claude-opus-5-5":"claude",
         "MiniMax-M3.1-Flash":"minimax"}
rows = d["rows"]  # [person, concept, human, m1..m7]
labels = [f"{p.split('-')[-1]}·{c}" for p,c,*_ in rows]
human = np.array([r[2] for r in rows], float)
M = np.array([[r[3+i] for r in rows] for i in range(len(models))], float)  # models × rows

# CSV
with open(ROOT/"output/combined_liking.csv","w",encoding="utf-8") as f:
    f.write("person,concept,human,"+",".join(short[m] for m in models)+"\n")
    for r in rows:
        f.write(",".join(str(x) for x in r)+"\n")

# ---- Heatmap ----
fig, ax = plt.subplots(figsize=(11, 16))
data = np.vstack([human, M])  # (1+7) × 48
colnames = ["真人"]+[short[m] for m in models]
im = ax.imshow(data, aspect="auto", cmap="RdYlGn", vmin=1, vmax=9)
ax.set_xticks(range(len(colnames))); ax.set_xticklabels(colnames, fontsize=11)
ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels, fontsize=7)
for i in range(data.shape[0]):
    for j in range(data.shape[1]):
        ax.text(i, j, f"{int(data[i,j])}", ha="center", va="center", fontsize=6,
                color="black")
ax.set_xlabel("答题者（真人 + 7 模型）", fontsize=12)
ax.set_ylabel("人·概念（liking 1–9）", fontsize=12)
ax.set_title("biscuit-2022 liking：真人 vs 各模型逐格对照\n(行=12人×4概念，列=真人+模型；颜色越绿越高)", fontsize=13)
ax.set_xticks(np.arange(-.5, len(colnames), 1), minor=True)
ax.set_yticks(np.arange(-.5, len(labels), 1), minor=True)
ax.grid(which="minor", color="white", linewidth=0.5)
fig.colorbar(im, ax=ax, shrink=0.5, label="liking 分")
fig.tight_layout()
fig.savefig(ROOT/"output/liking_heatmap.png", dpi=150)
plt.close(fig)

# ---- Per-person small multiples ----
fig, axes = plt.subplots(3, 4, figsize=(16, 10), sharey=True)
x = np.arange(len(concepts))
for k, p in enumerate(people):
    ax = axes[k//4][k%4]
    idx = [i for i,r in enumerate(rows) if r[0]==p]
    h = [rows[i][2] for i in idx]
    ax.plot(x, h, "k-o", lw=2.5, ms=7, label="真人", zorder=10)
    for mi, m in enumerate(models):
        vals = [rows[i][3+mi] for i in idx]
        ax.plot(x, vals, "-o", lw=1, ms=3, alpha=0.6, label=short[m])
    ax.set_title(p.replace("biscuit-2022-",""), fontsize=10)
    ax.set_xticks(x); ax.set_xticklabels(concepts)
    ax.set_ylim(0.5, 9.5); ax.set_yticks(range(1,10))
    ax.grid(alpha=0.3)
    if k==0: ax.legend(fontsize=6, loc="upper left", ncol=2)
fig.suptitle("biscuit-2022 liking：每人 4 概念(A/B/C/S) 真人(黑粗) vs 7 模型(细线)\n看每条黑线是否被模型跟随——偏离即未读到人", fontsize=13)
fig.tight_layout(rect=[0,0,1,0.96])
fig.savefig(ROOT/"output/liking_per_person.png", dpi=150)
plt.close(fig)
print("wrote output/combined_liking.csv, liking_heatmap.png, liking_per_person.png")