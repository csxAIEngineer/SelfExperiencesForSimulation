"""G1 scoring card: frozen L0–L3 formulas (section 5–6).

The personality/economic theta tracker is a separate structural diagnostic
(see traits.py). The gated pass/fail in section 6 uses this card.

Person-level r is computed on the 40 QID-column means of the locked
scoring matrix. Those columns are survey slots, not unique products.
S_pos is reported but does not enter S_gate = min(S_r, S_sd*).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np

from .constants import GATE_THRESHOLD, PLACEBO_SR_MAX, R_FLOOR
from .stats import clip01, ci_excludes_zero, fisher_z_ci, pearson_r, sd


@dataclass
class G1Anchors:
    dmu_ceiling: float
    dmu_floor: float
    r_ceiling: float
    r_floor: float = R_FLOOR
    sdr_ceiling: float = float("nan")
    sample: str = ""
    truth_wave: str = "wave3"
    source: str = "computed_from_eval_human_retest"


@dataclass
class G1Card:
    n: int
    truth_wave: str
    tvd_version: str
    sample_role: str  # "in_sample_estimation" or "out_of_sample"
    dmu: float
    r: float
    r_ci: tuple[float, float]
    sdr: float
    s_pos: float
    s_r: float
    s_sd: float
    s_sd_star: float
    s_gate: float
    s_sd_binary: float | None
    s_sd_derandomized: float | None
    placebo_s_r: float | None
    anchors: G1Anchors
    pass_s_r: bool
    pass_s_sd_star: bool
    pass_s_gate: bool
    pass_placebo_and_g0: bool | None
    g1_pass: bool | None
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["r_ci"] = list(self.r_ci)
        return d


def person_means(matrix: np.ndarray) -> np.ndarray:
    """mean_i(·) over items. matrix is n_persons x n_items.

    Items are the 40 QID columns in the locked scoring matrix, not
    product_id. Person-mean r therefore compares people on their
    assigned (product, price) baskets as those answers were stored
    under QID9_*.
    """
    return np.asarray(matrix, dtype=float).mean(axis=1)


def dmu_aggregate(pred: np.ndarray, truth: np.ndarray) -> float:
    """Location term: |mean(P) - mean(y)|, aggregate version (L0.1)."""
    return float(abs(np.mean(pred) - np.mean(truth)))


def dmu_per_item_mean(pred: np.ndarray, truth: np.ndarray) -> float:
    """Appendix only: mean_j |p_j - y_j|. Must not be mixed with the aggregate."""
    p = np.asarray(pred, dtype=float)
    y = np.asarray(truth, dtype=float)
    return float(np.mean(np.abs(p.mean(axis=0) - y.mean(axis=0))))


def normalize_pos(dmu: float, anchors: G1Anchors) -> float:
    denom = anchors.dmu_floor - anchors.dmu_ceiling
    if denom == 0:
        return float("nan")
    return 100.0 * clip01((anchors.dmu_floor - dmu) / denom)


def normalize_r(r: float, anchors: G1Anchors) -> float:
    denom = anchors.r_ceiling - anchors.r_floor
    if denom == 0:
        return float("nan")
    return 100.0 * clip01((r - anchors.r_floor) / denom)


def normalize_sd(sdr: float, anchors: G1Anchors) -> float:
    if anchors.sdr_ceiling == 0 or not np.isfinite(anchors.sdr_ceiling):
        return float("nan")
    return 100.0 * clip01(sdr / anchors.sdr_ceiling)


def score_card(
    pred: np.ndarray,
    truth: np.ndarray,
    anchors: G1Anchors,
    *,
    pred_derandomized: np.ndarray | None = None,
    placebo_pred: np.ndarray | None = None,
    truth_wave: str = "wave3",
    sample_role: str = "out_of_sample",
    g0_increment_ci_excludes_0: bool | None = None,
    notes: list[str] | None = None,
) -> G1Card:
    """Score one mechanism on one truth wave. Anchors must already be locked."""
    pred = np.asarray(pred, dtype=float)
    truth = np.asarray(truth, dtype=float)
    if pred.shape != truth.shape:
        raise ValueError(f"pred shape {pred.shape} != truth shape {truth.shape}")
    notes = list(notes or [])
    notes.append("TVD 口径=聚合版 |mean(P)-mean(y)|；逐题版只进附录，两套不得混用。")
    notes.append(f"主真值波次={truth_wave}；人级统计用 mean_i，r 用 Pearson + Fisher z 95% CI，SD 用 ddof=1。")
    if sample_role == "in_sample_estimation":
        notes.append("93 人为估表样本，仅作样本内对照，不是样本外验证。")

    p_bar = person_means(pred)
    y_bar = person_means(truth)
    dmu = dmu_aggregate(pred, truth)
    r = pearson_r(p_bar, y_bar)
    r_ci = fisher_z_ci(r, n=len(p_bar))
    sdr = sd(p_bar, ddof=1) / sd(y_bar, ddof=1) if sd(y_bar, ddof=1) else float("nan")

    s_pos = normalize_pos(dmu, anchors)
    s_r = normalize_r(r, anchors)
    s_sd_binary = normalize_sd(sdr, anchors)

    s_sd_derand = None
    if pred_derandomized is not None:
        p2 = person_means(np.asarray(pred_derandomized, dtype=float))
        sdr2 = sd(p2, ddof=1) / sd(y_bar, ddof=1) if sd(y_bar, ddof=1) else float("nan")
        s_sd_derand = normalize_sd(sdr2, anchors)
        s_sd_star = min(s_sd_binary, s_sd_derand)
        notes.append("S_sd* = min(S_sd(二值抽样输出), S_sd(去抽样概率))，同一机制两个视图取低者。")
    else:
        s_sd_star = s_sd_binary
        notes.append("未提供去抽样概率视图；若本臂不是概率抽样臂，S_sd* = S_sd(二值)。概率抽样臂必须同时提供确定性版本。")

    s_gate = min(s_r, s_sd_star) if np.isfinite(s_r) and np.isfinite(s_sd_star) else float("nan")
    notes.append("S_pos 不进 S_gate（位置量可被零个体信息机制打满）。S_gate 是 G1 层门控分，不是全套评测的总分。")
    notes.append("阈值 50 为预注册默认值（人类重测达成率的一半），不是从数据里挑的。")

    placebo_s_r = None
    if placebo_pred is not None:
        placebo_s_r = normalize_r(pearson_r(person_means(np.asarray(placebo_pred, dtype=float)), y_bar), anchors)

    pass_s_r = bool(np.isfinite(s_r) and s_r >= GATE_THRESHOLD and ci_excludes_zero(r_ci))
    pass_s_sd = bool(np.isfinite(s_sd_star) and s_sd_star >= GATE_THRESHOLD)
    pass_s_gate = bool(np.isfinite(s_gate) and s_gate >= GATE_THRESHOLD)
    pass_placebo = None
    if placebo_s_r is not None and g0_increment_ci_excludes_0 is not None:
        pass_placebo = bool(placebo_s_r <= PLACEBO_SR_MAX and g0_increment_ci_excludes_0)
    elif placebo_s_r is not None or g0_increment_ci_excludes_0 is not None:
        # Section 6 item 4 requires both; missing either is fail, not a pass.
        pass_placebo = False
        notes.append("G1 第 4 条要求打乱配对后 S_r ≤ 10，且 G0 增量 CI 不含 0；缺任一项即判 fail。")

    if pass_placebo is None:
        g1_pass = None
        notes.append("G1 通过判定未完成：第 4 条（placebo 与 G0 增量）未提供，不判通过。")
    else:
        g1_pass = bool(pass_s_r and pass_s_sd and pass_s_gate and pass_placebo)

    return G1Card(
        n=int(pred.shape[0]),
        truth_wave=truth_wave,
        tvd_version="aggregate_|mean(P)-mean(y)|",
        sample_role=sample_role,
        dmu=dmu,
        r=r,
        r_ci=r_ci,
        sdr=float(sdr),
        s_pos=s_pos,
        s_r=s_r,
        s_sd=s_sd_binary,
        s_sd_star=s_sd_star,
        s_gate=s_gate,
        s_sd_binary=s_sd_binary,
        s_sd_derandomized=s_sd_derand,
        placebo_s_r=placebo_s_r,
        anchors=anchors,
        pass_s_r=pass_s_r,
        pass_s_sd_star=pass_s_sd,
        pass_s_gate=pass_s_gate,
        pass_placebo_and_g0=pass_placebo,
        g1_pass=g1_pass,
        notes=notes,
    )


def shuffle_person_means(pred: np.ndarray, seed: int = 42) -> np.ndarray:
    """Break the person-level pairing; used for the G1 placebo."""
    rng = np.random.default_rng(seed)
    out = np.asarray(pred, dtype=float).copy()
    rng.shuffle(out)
    return out
