"""Appendix-only diagnostics. None of these enter a gate."""

from __future__ import annotations

import numpy as np


def group_top1(pred: np.ndarray, truth: np.ndarray) -> dict:
    """Human majority strictly > 0.5 (ties → no-buy); model binary ≥ 0.5.

    Appendix only. A constant all-not-buy predictor also scores 1.0 when no
    item has a human majority above one half.
    """
    p = np.asarray(pred, dtype=float)
    y = np.asarray(truth, dtype=float)
    human = (np.nanmean(y, axis=0) > 0.5).astype(float)
    model = (np.nanmean(p, axis=0) >= 0.5).astype(float)
    agree = float(np.mean(human == model))
    return {
        "group_top1": agree,
        "n_items": int(y.shape[1]),
        "n_human_majority_buy": int(np.sum(human == 1)),
        "n_model_majority_buy": int(np.sum(model == 1)),
        "note": "附录诊断，不进评分。真人多数严格 > 0.5（平票归不买），模型二值 ≥ 0.5。",
    }


def person_accuracy(pred: np.ndarray, truth: np.ndarray) -> dict:
    p = np.asarray(pred, dtype=float)
    y = np.asarray(truth, dtype=float)
    hard = (p >= 0.5).astype(float)
    per = np.mean(hard == y, axis=1)
    return {
        "mean_person_accuracy": float(np.mean(per)),
        "sd_person_accuracy": float(np.std(per, ddof=1)) if len(per) > 1 else float("nan"),
        "note": "个体准确率只作附录，不进 S_gate。",
    }
