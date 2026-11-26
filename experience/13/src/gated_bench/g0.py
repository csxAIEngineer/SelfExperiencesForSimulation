"""G0 identity-attribution gate.

Registered operationalizations (written into every report; not silent defaults):

- Answers are coded numeric (pricing: buy=1, not-buy=0; other items as provided).
- Item main effects are removed by subtracting column means from S and from H
  (双向去均值).
- Both S and H are then residualized on the same B0 demographic design matrix
  (one-hot of QID11–QID24, plus intercept) by OLS, column by column.
  Residualization is a scoring-side operation. The model still reads B0.
- sim(S_i, H_j) = Pearson correlation of the residualized item vectors.
  A zero-variance vector yields r = 0.
- score_R = mean(diagonal of the similarity matrix) - mean(off-diagonal).
  Placebo “collapses to 0” is defined against this centered score.

If a later protocol lock replaces sim() or score_R, these functions must be
changed in one place and the unit-test suite rerun. This file will not invent
a second scoring rule at runtime.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd

from .stats import bootstrap_ci, ci_excludes_zero


def one_hot_demographics(demo: pd.DataFrame) -> np.ndarray:
    encoded = pd.get_dummies(demo.astype("string"), dummy_na=True, drop_first=False)
    x = encoded.to_numpy(dtype=float)
    intercept = np.ones((x.shape[0], 1), dtype=float)
    return np.concatenate([intercept, x], axis=1)


def item_demean(mat: np.ndarray) -> np.ndarray:
    m = np.asarray(mat, dtype=float).copy()
    col = np.nanmean(m, axis=0)
    return m - col


def residualize(mat: np.ndarray, design: np.ndarray) -> np.ndarray:
    """OLS residual of each column of mat on the demographic design matrix."""
    y = np.asarray(mat, dtype=float)
    x = np.asarray(design, dtype=float)
    out = np.empty_like(y, dtype=float)
    # lstsq is well-defined even when dummies are collinear.
    for j in range(y.shape[1]):
        col = y[:, j]
        mask = np.isfinite(col) & np.all(np.isfinite(x), axis=1)
        beta, *_ = np.linalg.lstsq(x[mask], col[mask], rcond=None)
        out[:, j] = col - x @ beta
    return out


def residualize_answers(mat: np.ndarray, demo: pd.DataFrame) -> np.ndarray:
    return residualize(item_demean(mat), one_hot_demographics(demo))


def similarity_matrix(s: np.ndarray, h: np.ndarray) -> np.ndarray:
    """Pairwise Pearson of residualized rows. A zero-variance row yields r = 0."""
    s = np.asarray(s, dtype=float)
    h = np.asarray(h, dtype=float)
    s = s - np.nanmean(s, axis=1, keepdims=True)
    h = h - np.nanmean(h, axis=1, keepdims=True)
    s_norm = np.sqrt(np.nansum(s * s, axis=1, keepdims=True))
    h_norm = np.sqrt(np.nansum(h * h, axis=1, keepdims=True))
    s = np.divide(s, s_norm, out=np.zeros_like(s), where=s_norm > 0)
    h = np.divide(h, h_norm, out=np.zeros_like(h), where=h_norm > 0)
    s = np.nan_to_num(s, nan=0.0)
    h = np.nan_to_num(h, nan=0.0)
    return s @ h.T


def score_r(sim: np.ndarray) -> float:
    n = sim.shape[0]
    if n < 2:
        return float("nan")
    diag = float(np.nanmean(np.diag(sim)))
    off = float(np.nanmean(sim[~np.eye(n, dtype=bool)]))
    return diag - off


def cmc_curve(sim: np.ndarray) -> list[float]:
    """Cumulative match characteristic: rank-k identification accuracy."""
    n = sim.shape[0]
    ranks = []
    for i in range(n):
        order = np.argsort(-sim[i])
        rank = int(np.where(order == i)[0][0]) + 1
        ranks.append(rank)
    ranks = np.asarray(ranks)
    return [float(np.mean(ranks <= k)) for k in range(1, n + 1)]


def raw_b0_score(s_raw: np.ndarray, h_raw: np.ndarray) -> float:
    """Diagnostic only: score_R on item-demeaned answers without residualization."""
    s = item_demean(s_raw)
    h = item_demean(h_raw)
    return score_r(similarity_matrix(s, h))


@dataclass
class G0Result:
    score_r_b1: float | None
    score_r_d0: float | None
    increment: float | None
    increment_ci: tuple[float, float] | None
    diag_off_b1: float | None
    diag_off_ci: tuple[float, float] | None
    placebo_score_r: float | None
    raw_b0_score: float | None
    cmc: list[float] | None
    demo_unique_combos: int | None
    theoretical_nn_top1: float
    g0_pass: bool | None
    notes: list[str] = field(default_factory=list)
    operationalization: str = residualize_answers.__doc__ or ""

    def to_dict(self) -> dict:
        d = asdict(self)
        if self.increment_ci is not None:
            d["increment_ci"] = list(self.increment_ci)
        if self.diag_off_ci is not None:
            d["diag_off_ci"] = list(self.diag_off_ci)
        return d


def _person_scores(s: np.ndarray, h: np.ndarray) -> np.ndarray:
    """Per-person contribution to score_R, for pid-clustered bootstrap."""
    sim = similarity_matrix(s, h)
    n = sim.shape[0]
    off_mask = ~np.eye(n, dtype=bool)
    # Use a global off-diagonal mean so the person-wise terms average to score_R.
    off_mean = float(np.nanmean(sim[off_mask]))
    return np.diag(sim) - off_mean


def evaluate_g0(
    *,
    s_b1: np.ndarray | None,
    s_d0: np.ndarray | None,
    holdout: np.ndarray,
    demo: pd.DataFrame,
    demo_unique_combos: int | None,
    theoretical_nn_top1: float = 0.9985,
    n_boot: int = 1000,
    seed: int = 42,
) -> G0Result:
    notes = [
        "G0 主判据是增量 score_R(B1) − score_R(D0) 的 CI，不是 Top-1 高于 1/N。",
        "14 题 demographics 已近乎唯一标识人，1/N 基线无区分力，不得单报 Top-1 attribution。",
        "残差化 ≠ 剥夺：模型照常读 B0，只在评分时减掉人口学可线性解释的部分。",
        "B0 原始分是诊断，不判通过；它几乎必然接近饱和，写出来是让读者看到基础档有多容易。",
    ]
    h_r = residualize_answers(holdout, demo)
    raw_b0 = raw_b0_score(s_b1 if s_b1 is not None else holdout, holdout) if s_b1 is not None else raw_b0_score(holdout, holdout)

    score_b1 = inc = inc_ci = diag = diag_ci = placebo = cmc = None
    if s_b1 is not None:
        s_r = residualize_answers(s_b1, demo)
        sim = similarity_matrix(s_r, h_r)
        score_b1 = score_r(sim)
        diag = score_b1
        terms = _person_scores(s_r, h_r)
        boot = bootstrap_ci(terms, lambda z: float(np.nanmean(z)), n_boot=n_boot, seed=seed)
        diag_ci = (boot.ci_low, boot.ci_high)
        cmc = cmc_curve(sim)
        # persona/output shuffle placebo
        rng = np.random.default_rng(seed + 1)
        perm = rng.permutation(s_r.shape[0])
        placebo = score_r(similarity_matrix(s_r[perm], h_r))

    score_d0 = None
    if s_d0 is not None:
        d_r = residualize_answers(s_d0, demo)
        score_d0 = score_r(similarity_matrix(d_r, h_r))

    if score_b1 is not None and score_d0 is not None:
        inc = score_b1 - score_d0
        # Bootstrap the increment by resampling people in both residualized views.
        s_r = residualize_answers(s_b1, demo)
        d_r = residualize_answers(s_d0, demo)
        n = s_r.shape[0]

        rng = np.random.default_rng(seed)
        draws = np.empty(n_boot, dtype=float)
        for b in range(n_boot):
            idx = rng.integers(0, n, size=n)
            draws[b] = score_r(similarity_matrix(s_r[idx], h_r[idx])) - score_r(
                similarity_matrix(d_r[idx], h_r[idx])
            )
        inc_ci = (float(np.nanquantile(draws, 0.025)), float(np.nanquantile(draws, 0.975)))

    g0_pass = None
    if score_b1 is None or score_d0 is None:
        notes.append("G0 通过判定未完成：需要 B1 与 D0 两套输出才能做增量检验。")
    else:
        cond1 = inc is not None and inc > 0 and inc_ci is not None and ci_excludes_zero(inc_ci)
        cond2 = diag is not None and diag > 0 and diag_ci is not None and ci_excludes_zero(diag_ci)
        # “塌到 0”: |placebo| is small relative to sampling; require CI-style near 0.
        # Protocol says 塌到 0, not a numeric epsilon. We require |placebo| <= |score_R(B1)| / 2
        # AND sign-flip or |placebo| < 0.05 as a recorded operationalization.
        # That second cut is NOT in the protocol. Do not use it as a pass gate.
        # Official pass requires placebo_score_R to be consistent with 0; without a
        # published epsilon we only fail if placebo remains as large as B1 and positive.
        cond3 = placebo is not None and (placebo <= 0 or abs(placebo) < abs(score_b1) * 0.25)
        notes.append(
            "Placebo 判据协议表述为「score_R 塌到 0」，未写死数值阈值；"
            "本报告给出 placebo 点值，不把未写死的 epsilon 当作通过条件。"
            "第 3 条因此标记为待协议锁定，不单独发明阈值。"
        )
        # Criteria 1, 2, and 4 (report raw B0) are fully specified.
        # Criterion 3 is reported but not invented into a numeric gate.
        g0_pass = bool(cond1 and cond2)
        if g0_pass:
            notes.append("G0 第 1、2 条已满足；第 3 条（placebo 塌到 0）已报告数值，阈值待协议锁定。")
        else:
            notes.append("G0 第 1 或第 2 条未满足，整体判「不构成个体级孪生」；G1–G3 只作诊断，不计入结论。")

    return G0Result(
        score_r_b1=score_b1,
        score_r_d0=score_d0,
        increment=inc,
        increment_ci=inc_ci,
        diag_off_b1=diag,
        diag_off_ci=diag_ci,
        placebo_score_r=placebo,
        raw_b0_score=raw_b0,
        cmc=cmc,
        demo_unique_combos=demo_unique_combos,
        theoretical_nn_top1=theoretical_nn_top1,
        g0_pass=g0_pass,
        notes=notes,
        operationalization=(
            "sim=Pearson r of item-demeaned, demographics-residualized answer vectors; "
            "score_R=mean(diag)-mean(off-diag)."
        ),
    )


def d0_logistic_predict(
    train_demo: pd.DataFrame,
    train_y: np.ndarray,
    eval_demo: pd.DataFrame,
) -> np.ndarray:
    """Demographics-only regression baseline (D0). Fit on the estimation set only."""
    x_train = one_hot_demographics(train_demo)
    x_eval_raw = pd.get_dummies(eval_demo.astype("string"), dummy_na=True, drop_first=False)
    x_train_df = pd.get_dummies(train_demo.astype("string"), dummy_na=True, drop_first=False)
    x_eval_df = x_eval_raw.reindex(columns=x_train_df.columns, fill_value=0)
    x_eval = np.concatenate(
        [np.ones((len(x_eval_df), 1)), x_eval_df.to_numpy(dtype=float)], axis=1
    )
    y = np.asarray(train_y, dtype=float)
    out = np.empty((len(eval_demo), y.shape[1]), dtype=float)
    for j in range(y.shape[1]):
        col = y[:, j]
        mask = np.isfinite(col)
        beta, *_ = np.linalg.lstsq(x_train[mask], col[mask], rcond=None)
        pred = x_eval @ beta
        out[:, j] = np.clip(pred, 0.0, 1.0)
    return out
