"""G3 conditional response.

G3a: identifiable within-subject treatment effects (no new collection).
G3b: individual price elasticities are not identifiable; only the group
     logit and the 11-tier / endpoint checks are reported.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np

from .constants import PRICE_ENDPOINTS, PRICE_PCTS
from .stats import pearson_r


@dataclass
class G3AResult:
    name: str
    n: int
    r_tau: float | None
    sign_agree: float | None
    effect_ratio: float | None
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class G3BResult:
    identifiable_individual_beta: bool
    alpha: float | None
    beta: float | None
    beta_se: float | None
    beta_ratio_to_human: float | None
    p_endpoints_model: dict
    p_endpoints_human: dict
    l1_all_tiers: float | None
    l1_endpoints: float | None
    g3_pass: bool | None
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def evaluate_g3a_pair(
    name: str,
    pred_c1: np.ndarray,
    pred_c2: np.ndarray,
    truth_c1: np.ndarray,
    truth_c2: np.ndarray,
) -> G3AResult:
    notes = []
    mask = np.isfinite(pred_c1) & np.isfinite(pred_c2) & np.isfinite(truth_c1) & np.isfinite(truth_c2)
    n = int(np.sum(mask))
    if n < 3:
        notes.append("有效成对观测不足，G3a 停止，不插补。")
        return G3AResult(name=name, n=n, r_tau=None, sign_agree=None, effect_ratio=None, notes=notes)
    tau_hat = pred_c1[mask] - pred_c2[mask]
    tau = truth_c1[mask] - truth_c2[mask]
    r = pearson_r(tau_hat, tau)
    sign = float(np.mean(np.sign(tau_hat) == np.sign(tau)))
    denom = float(np.mean(np.abs(tau)))
    ratio = float(np.mean(np.abs(tau_hat)) / denom) if denom else float("nan")
    return G3AResult(name=name, n=n, r_tau=r, sign_agree=sign, effect_ratio=ratio, notes=notes)


def _logit(p):
    p = np.clip(np.asarray(p, dtype=float), 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


def fit_group_logit(price_pct: np.ndarray, buy_rate: np.ndarray) -> tuple[float, float, float]:
    """logit(p) = alpha + beta * price_pct, OLS on the 11-tier (or available) rates."""
    x = np.asarray(price_pct, dtype=float)
    y = _logit(buy_rate)
    mask = np.isfinite(x) & np.isfinite(y)
    x = x[mask]
    y = y[mask]
    if x.size < 2:
        return float("nan"), float("nan"), float("nan")
    design = np.column_stack([np.ones(x.size), x])
    beta, *_ = np.linalg.lstsq(design, y, rcond=None)
    resid = y - design @ beta
    dof = max(x.size - 2, 1)
    sigma2 = float(resid @ resid / dof)
    xtx_inv = np.linalg.pinv(design.T @ design)
    se_beta = float(np.sqrt(sigma2 * xtx_inv[1, 1]))
    return float(beta[0]), float(beta[1]), se_beta


def evaluate_g3b(
    *,
    model_tier_rates: dict[int, float],
    human_tier_rates: dict[int, float],
    human_beta: float | None = None,
    human_beta_se: float | None = None,
) -> G3BResult:
    notes = [
        "个体 beta_i 不可识别：每人×每商品仅 1 档，wave4 为同条件重测，不得估个体弹性。",
        "只报群体层 logit(p)=alpha+beta·price_pct、三端点 p(0)/p(100)/p(200)、全 11 档 L1、beta 相对人类倍数带 SE。",
        "禁止单报 P50。",
        "G3 强制防御：三端点 + 全档 L1 同时达标；确定性对照；train/test 分离估表；消融隔离 LLM 贡献。",
    ]
    tiers = list(PRICE_PCTS)
    m = np.array([model_tier_rates.get(t, np.nan) for t in tiers], dtype=float)
    h = np.array([human_tier_rates.get(t, np.nan) for t in tiers], dtype=float)
    alpha, beta, se = fit_group_logit(np.array(tiers, dtype=float), m)
    h_alpha, h_beta, h_se = fit_group_logit(np.array(tiers, dtype=float), h)
    if human_beta is not None:
        h_beta = human_beta
    if human_beta_se is not None:
        h_se = human_beta_se
    ratio = float(beta / h_beta) if h_beta not in (0, None) and np.isfinite(h_beta) else float("nan")
    diff = np.abs(m - h)
    l1_all = float(np.nanmean(diff)) if np.isfinite(diff).any() else float("nan")
    end_m = {t: float(model_tier_rates.get(t, np.nan)) for t in PRICE_ENDPOINTS}
    end_h = {t: float(human_tier_rates.get(t, np.nan)) for t in PRICE_ENDPOINTS}
    l1_end = float(np.mean([abs(end_m[t] - end_h[t]) for t in PRICE_ENDPOINTS]))
    # The protocol requires both endpoint L1 and all-tier L1 to meet a bar, but
    # does not publish that numeric bar here. Do not invent one.
    notes.append("三端点与全档 L1 的通过阈值未在本协议写死，本层只报告数值，不自行设阈值。")
    return G3BResult(
        identifiable_individual_beta=False,
        alpha=alpha,
        beta=beta,
        beta_se=se,
        beta_ratio_to_human=ratio,
        p_endpoints_model=end_m,
        p_endpoints_human=end_h,
        l1_all_tiers=l1_all,
        l1_endpoints=l1_end,
        g3_pass=None,
        notes=notes,
    )


def human_beta_ratio(wave3_tiers: dict[int, float], wave4_tiers: dict[int, float]) -> dict:
    a3, b3, se3 = fit_group_logit(np.array(PRICE_PCTS, dtype=float), np.array([wave3_tiers[t] for t in PRICE_PCTS], dtype=float))
    a4, b4, se4 = fit_group_logit(np.array(PRICE_PCTS, dtype=float), np.array([wave4_tiers[t] for t in PRICE_PCTS], dtype=float))
    # difference relative to wave3
    rel = (b4 - b3) / b3 if b3 else float("nan")
    # Wald CI for (b4-b3)/b3 treating the waves as independent (conservative).
    # Protocol cites 5.5% with a CI containing 0; we report the ratio and a
    # simple SE under independence, labeled as such.
    se_diff = float(np.sqrt(se3**2 + se4**2)) if np.isfinite(se3) and np.isfinite(se4) else float("nan")
    se_rel = abs(se_diff / b3) if b3 else float("nan")
    ci = (rel - 1.96 * se_rel, rel + 1.96 * se_rel) if np.isfinite(se_rel) else (float("nan"), float("nan"))
    return {
        "beta_wave3": b3,
        "beta_wave4": b4,
        "se_wave3": se3,
        "se_wave4": se4,
        "relative_diff": rel,
        "relative_diff_ci": list(ci),
        "ci_contains_0": bool(ci[0] <= 0 <= ci[1]) if np.isfinite(ci[0]) else None,
        "se_assumption": "independent-waves Wald; not a paired person-level SE",
    }
