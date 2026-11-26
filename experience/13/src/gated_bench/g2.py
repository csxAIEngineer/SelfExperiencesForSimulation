"""G2 group-difference structure.

The official subgroup factor list is not frozen in the protocol text. This
module therefore requires the caller to pass a pre-registered grouping
column, and it will not invent a default 'best' grouping to pass a system.

Given a grouping, the frozen criteria are:
  1. correlation of subgroup differences Δ̂_j vs Δ_j
  2. magnitude ratio |Δ̂|/|Δ| whose bootstrap CI should contain 1
  3. direction agreement
  4. subgroup-label permutation p-value
  5. cell n, with pre-registered minimum n >= 50 (smaller cells are appendix-only)

Direction-correct but magnitude-exploded is a fail (protocol cites Arm B E7).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd

from .stats import ci_excludes_zero, pearson_r


MIN_CELL_N = 50


@dataclass
class G2Result:
    group_field: str
    n_cells_official: int
    n_cells_appendix: int
    cell_n: dict
    structure_r: float | None
    structure_r_ci: tuple[float, float] | None
    magnitude_ratio: float | None
    magnitude_ratio_ci: tuple[float, float] | None
    direction_agree: float | None
    label_permutation_p: float | None
    g2_pass: bool | None
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        if self.structure_r_ci is not None:
            d["structure_r_ci"] = list(self.structure_r_ci)
        if self.magnitude_ratio_ci is not None:
            d["magnitude_ratio_ci"] = list(self.magnitude_ratio_ci)
        return d


def _cell_deltas(values: np.ndarray, groups: np.ndarray, grand_mean: float | None = None) -> dict[str, float]:
    out = {}
    if grand_mean is None:
        grand_mean = float(np.nanmean(values))
    for g in pd.unique(groups):
        if pd.isna(g):
            continue
        mask = groups == g
        out[str(g)] = float(np.nanmean(values[mask]) - grand_mean)
    return out


def evaluate_g2(
    pred_person: np.ndarray,
    truth_person: np.ndarray,
    groups: np.ndarray,
    *,
    group_field: str,
    n_boot: int = 1000,
    seed: int = 42,
    n_perm: int = 1000,
) -> G2Result:
    notes = [
        "方向对而幅度爆不算通过。",
        f"预注册最小子格 n ≥ {MIN_CELL_N}，小格只作附录。",
        "子群标签必须预注册；本函数不在运行时挑选最好看的分组。",
    ]
    pred_person = np.asarray(pred_person, dtype=float)
    truth_person = np.asarray(truth_person, dtype=float)
    groups = np.asarray(groups)
    counts = {str(g): int(np.sum(groups == g)) for g in pd.unique(groups) if not pd.isna(g)}
    official = {k: v for k, v in counts.items() if v >= MIN_CELL_N}
    appendix = {k: v for k, v in counts.items() if v < MIN_CELL_N}
    if len(official) < 2:
        notes.append("官方子格不足 2 个，G2 结构相关不可估，判据停止，不发明合并规则。")
        return G2Result(
            group_field=group_field,
            n_cells_official=len(official),
            n_cells_appendix=len(appendix),
            cell_n=counts,
            structure_r=None,
            structure_r_ci=None,
            magnitude_ratio=None,
            magnitude_ratio_ci=None,
            direction_agree=None,
            label_permutation_p=None,
            g2_pass=None,
            notes=notes,
        )

    keep = np.array([str(g) in official for g in groups])
    p = pred_person[keep]
    y = truth_person[keep]
    g = np.array([str(x) for x in groups[keep]])
    labels = sorted(official)
    d_hat = np.array([_cell_deltas(p, g)[lab] for lab in labels])
    d_true = np.array([_cell_deltas(y, g)[lab] for lab in labels])
    r = pearson_r(d_hat, d_true)
    # bootstrap people, recompute deltas
    rng = np.random.default_rng(seed)
    n = len(p)
    r_draws = np.empty(n_boot, dtype=float)
    ratio_draws = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        dh = np.array([_cell_deltas(p[idx], g[idx])[lab] for lab in labels])
        dt = np.array([_cell_deltas(y[idx], g[idx])[lab] for lab in labels])
        r_draws[b] = pearson_r(dh, dt)
        denom = np.mean(np.abs(dt))
        ratio_draws[b] = float(np.mean(np.abs(dh)) / denom) if denom else float("nan")
    r_ci = (float(np.nanquantile(r_draws, 0.025)), float(np.nanquantile(r_draws, 0.975)))
    denom = float(np.mean(np.abs(d_true)))
    ratio = float(np.mean(np.abs(d_hat)) / denom) if denom else float("nan")
    ratio_ci = (float(np.nanquantile(ratio_draws, 0.025)), float(np.nanquantile(ratio_draws, 0.975)))
    direction = float(np.mean(np.sign(d_hat) == np.sign(d_true))) if len(d_true) else float("nan")

    # label permutation of the human grouping vs model deltas? Protocol: 子群标签置换 p 值
    # Permute group labels on the human side and see how often |r| is at least as large.
    p_count = 0
    for _ in range(n_perm):
        g_perm = rng.permutation(g)
        dt = np.array([_cell_deltas(y, g_perm).get(lab, 0.0) for lab in labels])
        r_p = pearson_r(d_hat, dt)
        if abs(r_p) >= abs(r):
            p_count += 1
    p_val = (p_count + 1) / (n_perm + 1)

    ratio_ci_contains_1 = bool(np.isfinite(ratio_ci[0]) and ratio_ci[0] <= 1.0 <= ratio_ci[1])
    r_ok = bool(np.isfinite(r) and r > 0 and ci_excludes_zero(r_ci))
    # Pass requires both structure correlation and magnitude CI containing 1.
    g2_pass = bool(r_ok and ratio_ci_contains_1)
    if r_ok and not ratio_ci_contains_1:
        notes.append(
            f"结构相关为正，但幅度比 {ratio:.3f} 的 CI {list(ratio_ci)} 不含 1："
            "视为刻板印象放大或差异坍缩，不通过。"
        )
    return G2Result(
        group_field=group_field,
        n_cells_official=len(official),
        n_cells_appendix=len(appendix),
        cell_n=counts,
        structure_r=r,
        structure_r_ci=r_ci,
        magnitude_ratio=ratio,
        magnitude_ratio_ci=ratio_ci,
        direction_agree=direction,
        label_permutation_p=p_val,
        g2_pass=g2_pass,
        notes=notes,
    )
