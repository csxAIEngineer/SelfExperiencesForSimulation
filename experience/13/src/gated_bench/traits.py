"""G1 structural theta tracker (Personality + Economic pref).

The protocol requires scoring keys for these multi-item scales, but does not
publish the keys in this document. This module will not invent a key. If a
locked datasheet does not provide one, the structural tracker is marked as a
protocol gap and stopped. The six-metric G1 card in g1.py still runs.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import json
import numpy as np

from .errors import ProtocolGap
from .stats import pearson_r


@dataclass
class TraitResult:
    n: int
    n_dimensions: int
    ranking_r: dict[str, float]
    profile_shape_r: float | None
    notes: list[str] = field(default_factory=list)
    gap: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def load_scoring_keys(path: Path | None) -> dict[str, Any]:
    if path is None or not Path(path).is_file():
        raise ProtocolGap(
            [
                "G1 结构量（Personality + Economic pref 的 theta 计分键）未在本协议写死，"
                "也未提供已锁定的 scoring-keys datasheet。本层停止，不自行发明计分键。"
                "六指标化简评分卡（g1.score_card）仍可独立运行。"
            ]
        )
    return json.loads(Path(path).read_text())


def score_theta(answers: np.ndarray, keys: dict[str, Any]) -> np.ndarray:
    """Apply a locked key. `keys` must already be registered; this does not invent items."""
    items = keys.get("items")
    if not items:
        raise ProtocolGap(["scoring-keys datasheet 缺少 items 列表，停止。"])
    # items: [{index or qid, sign: +1/-1, trait: name}, ...]
    traits = []
    for item in items:
        traits.append(item.get("trait") or "theta")
    names = list(dict.fromkeys(traits))
    out = np.full((answers.shape[0], len(names)), np.nan, dtype=float)
    col_index = {n: i for i, n in enumerate(names)}
    buckets: dict[str, list[np.ndarray]] = {n: [] for n in names}
    for item in items:
        idx = item.get("index")
        if idx is None:
            raise ProtocolGap(["scoring key 未提供列 index，题号到列的映射未锁定，停止。"])
        sign = float(item.get("sign", 1.0))
        name = item.get("trait") or "theta"
        col = np.asarray(answers[:, int(idx)], dtype=float)
        buckets[name].append(sign * col)
    for name, cols in buckets.items():
        out[:, col_index[name]] = np.nanmean(np.column_stack(cols), axis=1)
    return out


def evaluate_traits(
    pred_answers: np.ndarray,
    truth_answers: np.ndarray,
    keys_path: Path | None,
) -> TraitResult:
    try:
        keys = load_scoring_keys(keys_path)
    except ProtocolGap as exc:
        return TraitResult(
            n=int(pred_answers.shape[0]),
            n_dimensions=0,
            ranking_r={},
            profile_shape_r=None,
            notes=[],
            gap=list(exc.gaps),
        )
    theta_hat = score_theta(pred_answers, keys)
    theta = score_theta(truth_answers, keys)
    ranking = {}
    for j, name in enumerate(keys.get("trait_names") or [f"dim{j}" for j in range(theta.shape[1])]):
        if j < theta.shape[1]:
            ranking[str(name)] = pearson_r(theta_hat[:, j], theta[:, j])
    # profile shape: person-wise correlation after demeaning the trait vector
    shape = []
    for i in range(theta.shape[0]):
        a = theta_hat[i] - np.nanmean(theta_hat[i])
        b = theta[i] - np.nanmean(theta[i])
        shape.append(pearson_r(a, b))
    return TraitResult(
        n=int(pred_answers.shape[0]),
        n_dimensions=int(theta.shape[1]),
        ranking_r=ranking,
        profile_shape_r=float(np.nanmean(shape)) if shape else None,
        notes=["计分键来自已锁定 datasheet，不是本协议现场发明。"],
        gap=[],
    )
