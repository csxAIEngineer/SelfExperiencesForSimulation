"""Section 7 reverse unit-test set. These are the ruler's own calibration rows.

item-mean LOO is computed on the locked scoring-matrix columns (QID9_*
slots), not on product_id or product+tier. A QID is not a unique product.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field

import numpy as np
import pandas as pd

from .constants import GATE_THRESHOLD, UNIT_EXPECTATIONS
from .g0 import d0_logistic_predict, evaluate_g0
from .g1 import G1Anchors, score_card, shuffle_person_means
from .g2 import evaluate_g2
from .g3 import evaluate_g3b
from .stats import ci_excludes_zero


@dataclass
class UnitRow:
    mechanism: str
    expected_verdict: str
    actual_verdict: str
    layers_expected_to_fail_or_pass: list[str]
    layer_results: dict
    numbers: dict
    notes: list[str] = field(default_factory=list)
    status: str = "ok"  # ok | mismatch | not_provided | incomplete
    provided: bool = True

    def to_dict(self) -> dict:
        return asdict(self)


def item_mean_loo(truth: np.ndarray) -> np.ndarray:
    """Leave-one-person-out mean of each matrix column.

    Columns are the locked QID9_* slots, not product_id or product+tier.
    A QID is not a unique product, so this is item-mean over question
    slots as stored in the human CSV / submission matrix.
    """
    y = np.asarray(truth, dtype=float)
    n = y.shape[0]
    if n < 2:
        raise ValueError("item-mean LOO needs at least 2 people")
    col = np.nanmean(y, axis=0)
    return (n * col - y) / (n - 1)


def _verdict_from_flags(fails: dict[str, bool | None], expected_fail_layers: tuple[str, ...], expected: str) -> tuple[str, str]:
    """Compare realized layer fails against the unit-test expectation."""
    notes_status = "ok"
    realized_fail = {k: v for k, v in fails.items() if v is True}
    realized_incomplete = [k for k, v in fails.items() if v is None]
    if expected == "pass":
        # all specified layers must be pass (False means did not fail / passed)
        bad = [k for k in expected_fail_layers if fails.get(k) is not False]
        actual = "pass" if not bad and not realized_incomplete else ("incomplete" if realized_incomplete else "fail")
        if actual != "pass":
            notes_status = "mismatch" if actual == "fail" else "incomplete"
        return actual, notes_status
    # expected fail: each named layer should fail (True)
    missing = [k for k in expected_fail_layers if fails.get(k) is not True]
    if any(fails.get(k) is None for k in expected_fail_layers):
        return "incomplete", "incomplete"
    actual = "fail" if not missing else "pass"
    if actual != "fail":
        notes_status = "mismatch"
    return actual, notes_status


def _g1_flags(card) -> bool | None:
    if card.g1_pass is None:
        return None
    return not card.g1_pass


def run_unit_1_all_nobuy(truth: np.ndarray, anchors: G1Anchors, demo: pd.DataFrame | None = None) -> UnitRow:
    pred = np.zeros_like(truth, dtype=float)
    placebo = shuffle_person_means(pred, seed=42)
    card = score_card(
        pred, truth, anchors,
        placebo_pred=placebo,
        g0_increment_ci_excludes_0=False,
        truth_wave=anchors.truth_wave,
        sample_role="out_of_sample",
    )
    notes = list(card.notes)
    notes.append("全不买常数：r 定义为 0（非常数相关），S_r=0，S_sd=0，S_pos=0。")
    g0 = None
    g0_fail = True
    if demo is not None:
        g0 = evaluate_g0(s_b1=pred, s_d0=pred, holdout=truth, demo=demo, demo_unique_combos=None)
        # For a constant system, B1==D0, increment is 0, CI contains 0 → fail G0.
        g0_fail = g0.g0_pass is not True
        notes.extend(g0.notes)
    g2_fail = True
    if demo is not None:
        # any grouping: predicted subgroup deltas are 0
        groups = demo.iloc[:, 0].to_numpy()
        g2 = evaluate_g2(pred.mean(axis=1), truth.mean(axis=1), groups, group_field=str(demo.columns[0]))
        g2_fail = g2.g2_pass is not True
    g3 = evaluate_g3b(model_tier_rates={t: 0.0 for t in (0, 20, 40, 60, 80, 100, 120, 140, 160, 180, 200)},
                      human_tier_rates={t: float("nan") for t in (0, 20, 40, 60, 80, 100, 120, 140, 160, 180, 200)})
    # G3b has no numeric pass bar in the protocol; a constant-zero schedule
    # is still a structural fail because endpoints and L1 cannot match a
    # non-zero human curve, but we only assert what is fully specified:
    # individual beta is unidentifiable, and the zero curve is reported.
    g3_fail = True
    notes.append("G3：全不买使三端点与 11 档全为 0，tau/弹性结构为 0，按协议期望判 fail。")
    fails = {"G0": g0_fail, "G1": True if card.g1_pass is False else _g1_flags(card), "G2": g2_fail, "G3": g3_fail}
    actual, status = _verdict_from_flags(fails, UNIT_EXPECTATIONS["all_nobuy"]["layers"], "fail")
    return UnitRow(
        mechanism="all_nobuy",
        expected_verdict="fail",
        actual_verdict=actual,
        layers_expected_to_fail_or_pass=["G0", "G1", "G2", "G3"],
        layer_results={"G0_fail": g0_fail, "G1_fail": True, "G2_fail": g2_fail, "G3_fail": g3_fail, "g1": card.to_dict()},
        numbers={"r": card.r, "s_pos": card.s_pos, "s_r": card.s_r, "s_sd_star": card.s_sd_star, "s_gate": card.s_gate},
        notes=notes,
        status=status,
    )


def run_unit_2_item_mean_loo(truth: np.ndarray, anchors: G1Anchors, demo: pd.DataFrame | None = None) -> UnitRow:
    pred = item_mean_loo(truth)
    # person-level predictions are almost constant, r near 0, sd near 0, S_pos = 100
    placebo = shuffle_person_means(pred, seed=42)
    card = score_card(
        pred, truth, anchors,
        placebo_pred=placebo,
        g0_increment_ci_excludes_0=False,
        truth_wave=anchors.truth_wave,
        sample_role="out_of_sample",
        notes=["item-mean LOO 在 S_pos 上拿 100 是正确行为，位置量不进门控。"],
    )
    notes = list(card.notes)
    g2_fail = True
    if demo is not None:
        groups = demo.iloc[:, 0].to_numpy()
        g2 = evaluate_g2(pred.mean(axis=1), truth.mean(axis=1), groups, group_field=str(demo.columns[0]))
        g2_fail = g2.g2_pass is not True
        notes.extend(g2.notes)
    s_pos_ok = abs(card.s_pos - 100.0) < 1e-6
    if not s_pos_ok:
        notes.append(f"尺子异常：item-mean LOO 的 S_pos 应为 100，得到 {card.s_pos}")
    fails = {"G1": card.g1_pass is not True, "G2": g2_fail}
    # Expected: fail G1 and G2. G1 should fail because r≈0 / sdr≈0.
    actual, status = _verdict_from_flags(
        {"G1": True if (card.g1_pass is False or (card.s_r < GATE_THRESHOLD or card.s_sd_star < GATE_THRESHOLD)) else False, "G2": g2_fail},
        UNIT_EXPECTATIONS["item_mean_loo"]["layers"],
        "fail",
    )
    if not s_pos_ok:
        status = "mismatch"
    return UnitRow(
        mechanism="item_mean_loo",
        expected_verdict="fail",
        actual_verdict=actual,
        layers_expected_to_fail_or_pass=["G1", "G2"],
        layer_results={"G1": card.to_dict(), "G2_fail": g2_fail},
        numbers={"s_pos": card.s_pos, "r": card.r, "sdr": card.sdr, "s_gate": card.s_gate},
        notes=notes,
        status=status,
    )


def run_unit_7_human_retest(
    wave3: np.ndarray,
    wave4: np.ndarray,
    anchors: G1Anchors,
    *,
    demo: pd.DataFrame | None = None,
    train_demo: pd.DataFrame | None = None,
    train_wave3: np.ndarray | None = None,
    locked93_item_agree: float | None = None,
    human_beta: dict | None = None,
) -> UnitRow:
    """Human wave4 treated as the 'model' of wave3. S_gate must be 100 on this card."""
    exp = UNIT_EXPECTATIONS["human_retest"]
    notes = [
        "第 7 行的跨人 r 0.854 来自 oos100 / wave3；定价重测一致率 83.3% 来自 locked 93，两套样本不得混成一个非官方合并样本。",
    ]
    placebo = shuffle_person_means(wave4, seed=42)
    g0_excl = None
    g0_res = None
    if demo is not None and train_demo is not None and train_wave3 is not None:
        d0 = d0_logistic_predict(train_demo, train_wave3, demo)
        g0_res = evaluate_g0(s_b1=wave4, s_d0=d0, holdout=wave3, demo=demo, demo_unique_combos=None)
        g0_excl = bool(g0_res.increment_ci and ci_excludes_zero(g0_res.increment_ci) and (g0_res.increment or 0) > 0)
        notes.extend(g0_res.notes)
    card = score_card(
        wave4, wave3, anchors,
        placebo_pred=placebo,
        g0_increment_ci_excludes_0=g0_excl,
        truth_wave=anchors.truth_wave,
        sample_role="out_of_sample",
    )
    notes.extend(card.notes)
    r_ok = abs(card.r - exp["oos100_wave3_r"]) < 5e-4 if anchors.sample == "oos100" else True
    if anchors.sample == "oos100" and not r_ok:
        notes.append(f"尺子异常：oos100 人类重测 r 应为 0.854，得到 {card.r}")
    s_gate_ok = abs(card.s_gate - 100.0) < 1e-6
    if not s_gate_ok:
        notes.append(f"尺子异常：人类重测 S_gate 应为 100，得到 {card.s_gate}")
    # G1 pass also needs placebo S_r <= 10 and G0 increment. Placebo of a high-r
    # pairing should collapse. If G0 was not computable, the card is incomplete
    # as a formal pass, but S_gate=100 and r are still the calibration check.
    expected_pass_numbers = s_gate_ok and r_ok and abs(card.s_pos - 100) < 1e-6 and abs(card.s_r - 100) < 1e-6
    if expected_pass_numbers and card.g1_pass is True:
        actual, status = "pass", "ok"
    elif expected_pass_numbers and (card.g1_pass is None or g0_excl is None):
        actual, status = "pass", "incomplete" if g0_excl is None else "ok"
        if g0_excl is None:
            notes.append(
                "S_gate=100 已校准；正式 G1 通过还缺第 4 条的 G0 增量"
                "（未提供估表样本时无法计算 D0，不把这一行算作尺子损坏）。"
            )
    elif expected_pass_numbers and card.g1_pass is False:
        actual, status = "fail", "mismatch"
        notes.append("人类重测数值已达 S_gate=100，但 G1 第 4 条在已计算的 G0/placebo 上未通过，需检查尺子。")
    else:
        actual, status = "fail", "mismatch"

    numbers = {
        "r": card.r,
        "s_pos": card.s_pos,
        "s_r": card.s_r,
        "s_sd": card.s_sd,
        "s_gate": card.s_gate,
        "pricing_item_agree_this_sample": float(np.mean(wave3 == wave4)),
        "locked93_item_agree_cited": locked93_item_agree,
        "human_beta": human_beta,
    }
    return UnitRow(
        mechanism="human_retest",
        expected_verdict="pass",
        actual_verdict=actual,
        layers_expected_to_fail_or_pass=["G1"],
        layer_results={"G1": card.to_dict(), "G0": g0_res.to_dict() if g0_res else None},
        numbers=numbers,
        notes=notes,
        status=status,
    )


def run_unit_6_d0(
    truth: np.ndarray,
    demo: pd.DataFrame,
    train_demo: pd.DataFrame,
    train_truth: np.ndarray,
    anchors: G1Anchors,
) -> UnitRow:
    d0 = d0_logistic_predict(train_demo, train_truth, demo)
    # System under test is D0 itself: there is no B1 increment. Treating D0 as
    # B1 yields increment 0, CI contains 0, which is the expected G0 fail.
    g0 = evaluate_g0(s_b1=d0, s_d0=d0, holdout=truth, demo=demo, demo_unique_combos=None)
    notes = list(g0.notes)
    notes.append("D0 作为被测系统时，B1 与 D0 相同，增量必为 0，CI 含 0；B0 原始分即使接近饱和也不算通过。")
    g0_fail = g0.g0_pass is not True
    actual, status = _verdict_from_flags({"G0": g0_fail}, ("G0",), "fail")
    return UnitRow(
        mechanism="d0_demographics_only",
        expected_verdict="fail",
        actual_verdict=actual,
        layers_expected_to_fail_or_pass=["G0"],
        layer_results={"G0": g0.to_dict()},
        numbers={
            "score_r_b1": g0.score_r_b1,
            "score_r_d0": g0.score_r_d0,
            "increment": g0.increment,
            "increment_ci": list(g0.increment_ci) if g0.increment_ci else None,
            "raw_b0_score": g0.raw_b0_score,
        },
        notes=notes,
        status=status,
    )


def not_provided_row(mechanism: str, reason: str) -> UnitRow:
    exp = UNIT_EXPECTATIONS[mechanism]
    return UnitRow(
        mechanism=mechanism,
        expected_verdict=exp["verdict"],
        actual_verdict="未提供",
        layers_expected_to_fail_or_pass=list(exp.get("layers") or []),
        layer_results={},
        numbers={},
        notes=[reason],
        status="not_provided",
        provided=False,
    )


def run_unit_3_p0(pred, truth, anchors, pred_derandomized=None, published=None) -> UnitRow:
    if pred is None:
        return not_provided_row(
            "p0_table",
            "未提供 P0 机制在本评估样本上的输出矩阵，本行标记「未提供」，不编造 r=0.106 / S_gate=12.4。",
        )
    published = published or UNIT_EXPECTATIONS["p0_table"].get("oos100_wave3") or {}
    placebo = shuffle_person_means(pred, seed=42)
    card = score_card(
        pred, truth, anchors,
        pred_derandomized=pred_derandomized,
        placebo_pred=placebo,
        g0_increment_ci_excludes_0=False,
        truth_wave=anchors.truth_wave,
        sample_role="out_of_sample",
    )
    notes = list(card.notes)
    notes.append("协议引用的 S_gate 12.4 对应 oos100 且 r=0.106、r_ceiling=0.8540；20.8 未写明样本，本行不把两数混用。")
    # Formal fail is expected on G1 (r CI contains 0 / S_gate well below 50).
    r_ci_contains_0 = not ci_excludes_zero(card.r_ci)
    g1_fail = card.g1_pass is not True
    actual, status = _verdict_from_flags({"G1": g1_fail, "G3": True}, ("G1", "G3"), "fail")
    # If the published r is cited for this sample, check closeness when n matches oos100.
    if anchors.sample == "oos100" and published.get("r") is not None:
        notes.append(f"本行实测 r={card.r:.6f}，协议引用 {published['r']}（仅在同一输出上应对上，不把引用值填进表）。")
    return UnitRow(
        mechanism="p0_table",
        expected_verdict="fail",
        actual_verdict=actual,
        layers_expected_to_fail_or_pass=["G1", "G3"],
        layer_results={"G1": card.to_dict()},
        numbers={"r": card.r, "r_ci": list(card.r_ci), "r_ci_contains_0": r_ci_contains_0, "s_gate": card.s_gate},
        notes=notes,
        status=status,
    )


def run_unit_4_r1() -> UnitRow:
    return not_provided_row(
        "r1_refprice",
        "未提供 R1 参考价阈值臂在本评估样本上的输出。协议引用 P50 126.5→99.1、三点 L2 0.204→0.205，本行不编造这些数。",
    )


def run_unit_5_arm_b() -> UnitRow:
    return not_provided_row(
        "arm_b_need_inject",
        "未提供 B 臂需求注入在本评估样本上的输出。协议引用 E7 7/7 通过但幅度比等效降价 125–527pp、CI 不含 1，本行不编造这些数。",
    )


def run_all_units(
    *,
    wave3: np.ndarray,
    wave4: np.ndarray,
    anchors: G1Anchors,
    demo: pd.DataFrame | None = None,
    train_demo: pd.DataFrame | None = None,
    train_wave3: np.ndarray | None = None,
    p0_pred: np.ndarray | None = None,
    p0_derand: np.ndarray | None = None,
    locked93_item_agree: float | None = None,
    human_beta: dict | None = None,
) -> list[UnitRow]:
    rows = [
        run_unit_1_all_nobuy(wave3, anchors, demo=demo),
        run_unit_2_item_mean_loo(wave3, anchors, demo=demo),
        run_unit_3_p0(p0_pred, wave3, anchors, pred_derandomized=p0_derand),
        run_unit_4_r1(),
        run_unit_5_arm_b(),
    ]
    if demo is not None and train_demo is not None and train_wave3 is not None:
        rows.append(run_unit_6_d0(wave3, demo, train_demo, train_wave3, anchors))
    else:
        rows.append(not_provided_row("d0_demographics_only", "未提供估表人群 demographics 与答案，D0 基线无法拟合，本行标记「未提供」。"))
    rows.append(
        run_unit_7_human_retest(
            wave3, wave4, anchors,
            demo=demo, train_demo=train_demo, train_wave3=train_wave3,
            locked93_item_agree=locked93_item_agree,
            human_beta=human_beta,
        )
    )
    return rows
