#!/usr/bin/env python3
"""Score six locked-93 in-sample suites with the official gated G1 card.

Read-only: does not modify harness formulas, thresholds, caches, or responses.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

import numpy as np

def _experiment_root() -> Path:
    here = Path(__file__).resolve().parent
    for p in [here, *here.parents]:
        if (p / "persona").is_dir() and (
            (p / "src" / "gated_bench").is_dir() or (p / "src" / "popbench").is_dir()
        ):
            return p
    raise SystemExit("cannot find this experiment folder")


def _data_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "data" / "DATA.md").is_file() or (p / "data" / "locks").is_dir():
            return p
    raise SystemExit("cannot find shared data/ directory")


ROOT = _experiment_root()
DATA_ROOT = _data_root(ROOT)
sys.path.insert(0, str(ROOT / "src"))

from gated_bench.cli import _load_locked_anchors  # noqa: E402
from gated_bench.constants import PRICING_QIDS  # noqa: E402
from gated_bench.g1 import score_card, shuffle_person_means  # noqa: E402
from gated_bench.io import load_sample_pids, load_csv, to_buy_matrix  # noqa: E402
from gated_bench.stats import ci_excludes_zero  # noqa: E402
from gated_bench.unit_mechanisms import item_mean_loo  # noqa: E402
from popbench.evaluate.options import (  # noqa: E402
    NO_OPTION,
    YES_OPTION,
    binary_codebook,
    code_purchase,
)

# Local data (gitignored microdata) plus optional original response trees.
# This rescoring has not been re-run in this repo; existing tables are in ../output/.
OUT = ROOT / "outputs" / "evaluate" / "g1_six_suites"
ANCHORS = Path(
    __import__("os").environ.get(
        "SIMXP_G1_ANCHORS",
        str(ROOT / "output" / "anchors" / "insample93_wave3_anchors.json"),
    )
)
SAMPLE93 = ROOT / "persona" / "sample.json"
W13 = DATA_ROOT / "data" / "twin2k" / "question_catalog_and_human_response_csv" / "wave1_3_response.csv"
W4 = DATA_ROOT / "data" / "twin2k" / "question_catalog_and_human_response_csv" / "wave4_response.csv"
SNAP = Path(
    __import__("os").environ.get(
        "SIMXP_SNAP_RESPONSES",
        "/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate",
    )
)
DUAL = Path(
    __import__("os").environ.get(
        "SIMXP_DUAL_RESPONSES",
        "/Users/shaneson/Github/BenchMarkForSimulation-dual-path/outputs/simulate",
    )
)

OFFICIAL7 = (
    "gemini-3.8-flash",
    "claude-opus-5-5",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "deepseek-v4-flash",
    "deepseek-flash",
    "MiniMax-M3.1-Flash",
)
REASONING4 = (
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "deepseek-flash",
)
DOSE_MODELS = ("gemini-3.8-flash", "deepseek-flash", "deepseek-v4-flash")
CODEBOOK = binary_codebook([YES_OPTION, NO_OPTION])
assert CODEBOOK is not None

COLUMNS = [
    "suite", "arm_condition", "model", "view", "scope", "truth_wave", "n",
    "dmu", "r", "r_ci_lo", "r_ci_hi", "r_ci_excludes_0", "sdr",
    "S_pos", "S_r", "S_sd", "S_sd_star", "S_gate",
    "g1_score_pass", "g1_criterion4", "notes",
    "unmapped_cells", "incomplete_persons", "completeness", "artifact_path",
]


def _fmt(x, digits=6):
    if x is None or x == "未提供":
        return "未提供"
    if isinstance(x, bool):
        return x
    try:
        if x is None or (isinstance(x, float) and not np.isfinite(x)):
            return "未提供"
    except TypeError:
        return x
    if isinstance(x, (int, np.integer)) and not isinstance(x, bool):
        return int(x)
    return round(float(x), digits)


def load_option_aligned(path: Path, pids: list[int]) -> tuple[np.ndarray, dict]:
    """Map default/reasoning short answers with the official option-alignment parser."""
    by: dict[int, dict[str, float]] = {}
    unmapped_examples: Counter[str] = Counter()
    n_rows = 0
    with path.open() as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            n_rows += 1
            pid = int(rec.get("subject_id") or rec.get("pid"))
            qid = str(rec.get("question_id") or rec.get("qid"))
            code = code_purchase(str(rec.get("answer") or ""), CODEBOOK)
            if code is None:
                unmapped_examples[str(rec.get("answer") or "")] += 1
                continue
            by.setdefault(pid, {})[qid] = float(code)
    mat, meta = _matrix_from_by(by, pids)
    meta.update({"n_rows": n_rows, "parser": "official_option_alignment", "unmapped_examples": unmapped_examples})
    return mat, meta


def load_buy_field(path: Path, pids: list[int]) -> tuple[np.ndarray, dict]:
    """Use the official parsed `buy` field (1=buy, 0=not-buy). Do not invent values."""
    by: dict[int, dict[str, float]] = {}
    n_rows = 0
    n_missing_buy = 0
    n_parse_error = 0
    skill = set()
    with path.open() as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            n_rows += 1
            if rec.get("parse_error"):
                n_parse_error += 1
            if rec.get("skill_version"):
                skill.add(str(rec["skill_version"]))
            pid = int(rec.get("subject_id") or rec.get("pid"))
            qid = str(rec.get("question_id") or rec.get("qid"))
            buy = rec.get("buy")
            if buy is None and isinstance(rec.get("parsed"), dict):
                buy = rec["parsed"].get("buy")
            if buy is None:
                n_missing_buy += 1
                continue
            by.setdefault(pid, {})[qid] = 1.0 if buy in (True, 1, "1", "buy") else 0.0
    mat, meta = _matrix_from_by(by, pids)
    meta.update({
        "n_rows": n_rows,
        "parser": "official_parsed_buy_field",
        "n_missing_buy": n_missing_buy,
        "n_parse_error": n_parse_error,
        "skill_version": sorted(skill),
    })
    return mat, meta


def _matrix_from_by(by: dict[int, dict[str, float]], pids: list[int]) -> tuple[np.ndarray, dict]:
    out = np.full((len(pids), len(PRICING_QIDS)), np.nan, dtype=float)
    for i, pid in enumerate(pids):
        row = by.get(int(pid), {})
        for j, q in enumerate(PRICING_QIDS):
            if q in row:
                out[i, j] = row[q]
    missing_cells = int(np.isnan(out).sum())
    incomplete_persons = int(np.isnan(out).any(axis=1).sum())
    complete_persons = int((~np.isnan(out).any(axis=1)).sum())
    return out, {
        "missing_cells": missing_cells,
        "incomplete_persons": incomplete_persons,
        "complete_persons": complete_persons,
        "n_expected": len(pids) * len(PRICING_QIDS),
    }


def completeness_label(meta: dict, n_pids: int = 93) -> str:
    if meta.get("complete_persons") == n_pids and meta.get("missing_cells", 0) == 0:
        return "complete_93x40"
    return f"incomplete: missing_cells={meta.get('missing_cells')} incomplete_persons={meta.get('incomplete_persons')}"


def score_matrix(pred: np.ndarray, truth: np.ndarray, anchors, *, truth_wave: str) -> tuple[object | None, str, int, str]:
    """Return (card, completeness, n_used, note). Official card only if 93x40 is complete.

    Incomplete submissions are also scored on complete persons only, labeled diagnostic.
    """
    if pred.shape != truth.shape:
        raise ValueError(f"shape mismatch {pred.shape} vs {truth.shape}")
    complete_mask = ~np.isnan(pred).any(axis=1)
    n_complete = int(complete_mask.sum())
    missing = int(np.isnan(pred).sum())
    if missing == 0 and n_complete == pred.shape[0]:
        card = score_card(
            pred, truth, anchors,
            pred_derandomized=None,
            placebo_pred=None,
            g0_increment_ci_excludes_0=None,
            truth_wave=truth_wave,
            sample_role="in_sample_estimation",
        )
        return card, "complete_93x40", int(pred.shape[0]), ""
    if n_complete < 2:
        return None, "incomplete_unscorable", n_complete, f"mapped complete persons={n_complete}, missing_cells={missing}"
    # Diagnostic complete-case only; anchors remain the locked 93-person datasheet.
    card = score_card(
        pred[complete_mask], truth[complete_mask], anchors,
        pred_derandomized=None,
        placebo_pred=None,
        g0_increment_ci_excludes_0=None,
        truth_wave=truth_wave,
        sample_role="in_sample_estimation",
        notes=[
            f"诊断：官方 93×40 矩阵不完整（缺 {missing} 格、{int((~complete_mask).sum())} 人不完整），"
            f"仅用完整的 {n_complete} 人计算，锚点仍是锁定的样本内 93 人 datasheet，不作正式 n=93 过关。"
        ],
    )
    return card, "complete_case_diagnostic", n_complete, (
        f"官方 93×40 不完整：缺 {missing} 格、{int((~complete_mask).sum())} 人不完整；"
        f"此行为完整个案诊断 n={n_complete}，锚点未按子集重算。"
    )


def placebo_sr(pred: np.ndarray, truth: np.ndarray, anchors) -> float | None:
    complete_mask = ~np.isnan(pred).any(axis=1)
    if int(complete_mask.sum()) < 2:
        return None
    p = pred[complete_mask]
    y = truth[complete_mask]
    shuffled = shuffle_person_means(p, seed=42)
    from gated_bench.g1 import person_means, normalize_r, pearson_r
    return float(normalize_r(pearson_r(person_means(shuffled), person_means(y)), anchors))


def row_from_card(
    *,
    suite, arm, model, view, truth_wave, n, card, completeness, notes,
    unmapped=None, incomplete_persons=None, artifact="",
):
    if card is None:
        g1_pass = "未提供"
        nums = {k: "未提供" for k in [
            "dmu", "r", "r_ci_lo", "r_ci_hi", "r_ci_excludes_0", "sdr",
            "S_pos", "S_r", "S_sd", "S_sd_star", "S_gate",
        ]}
        crit13 = "未提供"
    else:
        nums = {
            "dmu": _fmt(card.dmu, 8),
            "r": _fmt(card.r, 8),
            "r_ci_lo": _fmt(card.r_ci[0], 8),
            "r_ci_hi": _fmt(card.r_ci[1], 8),
            "r_ci_excludes_0": bool(ci_excludes_zero(card.r_ci)),
            "sdr": _fmt(card.sdr, 8),
            "S_pos": _fmt(card.s_pos, 4),
            "S_r": _fmt(card.s_r, 4),
            "S_sd": _fmt(card.s_sd, 4),
            "S_sd_star": _fmt(card.s_sd_star, 4),
            "S_gate": _fmt(card.s_gate, 4),
        }
        # Criteria 1–3 only. Incomplete n!=93 is not an official pass.
        official_n = completeness == "complete_93x40" and n == 93
        if official_n:
            crit13 = bool(card.pass_s_r and card.pass_s_sd_star and card.pass_s_gate)
        else:
            crit13 = "incomplete"
        g1_pass = crit13
    note = notes
    return {
        "suite": suite,
        "arm_condition": arm,
        "model": model,
        "view": view,
        "scope": "insample93",
        "truth_wave": truth_wave,
        "n": n if n is not None else "未提供",
        **nums,
        "g1_score_pass": crit13 if card is not None else "未提供",
        "g1_criterion4": "未提供",
        "notes": note,
        "unmapped_cells": unmapped if unmapped is not None else "",
        "incomplete_persons": incomplete_persons if incomplete_persons is not None else "",
        "completeness": completeness,
        "artifact_path": artifact,
    }


def missing_row(suite, arm, model, reason, truth_wave="wave3"):
    return row_from_card(
        suite=suite, arm=arm, model=model, view="binary", truth_wave=truth_wave,
        n=None, card=None, completeness="未提供", notes=reason, artifact="",
    )


def main() -> int:
    pids, _ = load_sample_pids(SAMPLE93)
    assert len(pids) == 93
    w13 = load_csv(W13)
    w4 = load_csv(W4)
    truth = {"wave3": to_buy_matrix(w13, pids, PRICING_QIDS), "wave4": to_buy_matrix(w4, pids, PRICING_QIDS)}
    # Human matrices must be complete for the locked sample.
    for wave, y in truth.items():
        if np.isnan(y).any():
            raise SystemExit(f"human {wave} matrix has NaN on locked 93")

    anchors_w3, anchor_obj = _load_locked_anchors(ANCHORS)
    g4 = anchor_obj["secondary_wave_anchors"]["g1"]
    from gated_bench.g1 import G1Anchors
    anchors_w4 = G1Anchors(
        dmu_ceiling=float(g4["dmu_ceiling"]),
        dmu_floor=float(g4["dmu_floor"]),
        r_ceiling=float(g4["r_ceiling"]),
        r_floor=float(g4.get("r_floor", 0.0)),
        sdr_ceiling=float(g4["sdr_ceiling"]),
        sample=str(g4.get("sample") or "insample93"),
        truth_wave="wave4",
        source=str(g4.get("source") or "locked_datasheet"),
    )
    anchors = {"wave3": anchors_w3, "wave4": anchors_w4}

    rows: list[dict] = []
    inventory: list[dict] = []

    def add_scored(suite, arm, model, path, loader, extra_notes=""):
        rec = {
            "suite": suite, "arm": arm, "model": model, "path": str(path) if path else "",
            "exists": bool(path and Path(path).is_file()),
        }
        if not rec["exists"]:
            rec["status"] = "未提供"
            inventory.append(rec)
            for wave in ("wave3", "wave4"):
                rows.append(missing_row(suite, arm, model, extra_notes or "未找到可用的 responses.jsonl", wave))
            return
        mat, meta = loader(Path(path), pids)
        rec.update({
            "status": completeness_label(meta),
            "n_rows": meta.get("n_rows"),
            "missing_cells": meta.get("missing_cells"),
            "complete_persons": meta.get("complete_persons"),
            "incomplete_persons": meta.get("incomplete_persons"),
            "parser": meta.get("parser"),
            "skill_version": meta.get("skill_version"),
            "n_parse_error": meta.get("n_parse_error"),
            "n_missing_buy": meta.get("n_missing_buy"),
        })
        inventory.append(rec)
        for wave in ("wave3", "wave4"):
            card, completeness, n_used, gap_note = score_matrix(mat, truth[wave], anchors[wave], truth_wave=wave)
            notes = [extra_notes, gap_note]
            # shuffled S_r diagnostic only; criterion 4 still 未提供 (no official G0 increment on in-sample 93 as eval)
            if card is not None:
                psr = placebo_sr(mat, truth[wave], anchors[wave])
                if psr is not None:
                    notes.append(f"打乱配对 S_r={psr:.4f}（诊断，第 4 条仍因缺 G0 增量标未提供）")
            notes = "；".join(n for n in notes if n)
            rows.append(row_from_card(
                suite=suite, arm=arm, model=model, view="binary", truth_wave=wave,
                n=n_used, card=card, completeness=completeness, notes=notes,
                unmapped=meta.get("missing_cells"),
                incomplete_persons=meta.get("incomplete_persons"),
                artifact=str(path),
            ))

    # ---- baselines (not one of the six suites) ----
    for wave in ("wave3", "wave4"):
        other = "wave4" if wave == "wave3" else "wave3"
        # human retest: the other wave predicts this wave
        card, completeness, n_used, gap_note = score_matrix(truth[other], truth[wave], anchors[wave], truth_wave=wave)
        notes = "基线：人类重测（另一波预测本波），不是六套实验之一。" + (gap_note or "")
        rows.append(row_from_card(
            suite="baseline", arm="human-retest", model="human", view="binary",
            truth_wave=wave, n=n_used, card=card, completeness=completeness, notes=notes,
            unmapped=0, incomplete_persons=0, artifact=f"{other}_responses_as_pred",
        ))
        card, completeness, n_used, gap_note = score_matrix(
            np.zeros_like(truth[wave]), truth[wave], anchors[wave], truth_wave=wave
        )
        notes = "基线：全不买常数，不是六套实验之一。" + (gap_note or "")
        rows.append(row_from_card(
            suite="baseline", arm="all-nobuy", model="constant", view="binary",
            truth_wave=wave, n=n_used, card=card, completeness=completeness, notes=notes,
            unmapped=0, incomplete_persons=0, artifact="",
        ))
        card, completeness, n_used, gap_note = score_matrix(
            item_mean_loo(truth[wave]), truth[wave], anchors[wave], truth_wave=wave
        )
        notes = "基线：item-mean LOO（零个体化），不是六套实验之一。S_pos=100 是正确行为，不应当过关。" + (gap_note or "")
        rows.append(row_from_card(
            suite="baseline", arm="item-mean-LOO", model="item-mean", view="binary",
            truth_wave=wave, n=n_used, card=card, completeness=completeness, notes=notes,
            unmapped=0, incomplete_persons=0, artifact="",
        ))

    # ---- Suite 1: demographics-only (default two-option, basic-info-v2 cards) ----
    s1_note = (
        "套件 1：默认两选项 + basic-info-v2 仅人口学人物卡（demographics-only prompting）。"
        "买/不买由官方选项对齐解析器（popbench.evaluate.options）从 answer 文本映射；"
        "responses.jsonl 本身没有 buy 字段。"
    )
    for model in OFFICIAL7:
        path = SNAP / model / "twin2k_500" / "responses.jsonl"
        add_scored("1_demographics-only", "default-two-option", model, path, load_option_aligned, s1_note)
    # historical extra
    path = SNAP / "gpt-5.6-sol" / "twin2k_500" / "responses.jsonl"
    add_scored(
        "1_demographics-only", "default-two-option-historical-temp1", "gpt-5.6-sol",
        path, load_option_aligned,
        s1_note + "历史 8 模型表中的模型，温度为 1，后来停止调用。",
    )

    # ---- Suite 2: Arm A three-option ----
    a_reason = (
        "协议缺口：A 臂为同一批 40 道定价题，但选项是购买 / 不需要 / 太贵，不是官方二值 [答案]。"
        "G1 计分卡要求 1=买 / 2=不买。仓库正式 A 臂报告已去掉真人对照指标，并写明没有真人三选项数据，"
        "那些对照没有意义。本评测不发明二值投影，故 G1 分数标为未提供 / not applicable。"
        "磁盘上 7 个模型的 responses.jsonl 均为 93 人 × 40 题 = 3720 行。"
    )
    for model in OFFICIAL7:
        path = SNAP / f"{model}__three-option" / "twin2k_500" / "responses.jsonl"
        exists = path.is_file()
        nlines = 0
        if exists:
            with path.open() as f:
                nlines = sum(1 for line in f if line.strip())
        inventory.append({
            "suite": "2_arm-a-three-option", "arm": "three-option", "model": model,
            "path": str(path), "exists": exists, "n_rows": nlines,
            "status": "not_applicable_no_official_binary_projection" if exists else "未提供",
        })
        for wave in ("wave3", "wave4"):
            rows.append(missing_row(
                "2_arm-a-three-option", "three-option", model,
                a_reason + (f" 文件存在，行数={nlines}。" if exists else " 文件缺失。"),
                wave,
            ))

    # ---- Suite 3: Arm B need-inject (phase 1) + N1-N4 (phase 2 missing) ----
    s3_note = "套件 3 一期：B 臂需求状态注入（__need-inject）。使用官方解析字段 buy（1=买，0=不买）。确定性臂，S_sd*=S_sd。"
    for model in OFFICIAL7:
        path = SNAP / f"{model}__need-inject" / "twin2k_500" / "responses.jsonl"
        add_scored("3_need-inject", "need-inject-phase1", model, path, load_buy_field, s3_note)
    n4_reason = (
        "套件 3 二期 N1–N4：磁盘上没有 {model}__need-dose/twin2k_500/{arm}/responses.jsonl。"
        "Downloads/Twin-data-temp/B臂2实验 的 need_dose_checks.txt 写明 gemini-3.8-flash、deepseek-flash、"
        "deepseek-v4-flash 的 N1–N4 均为 93×40 完整且解析率 1.000，但原始回答未保存在本机，按约定标未提供，不填入报告里的引用数字。"
    )
    for model in DOSE_MODELS:
        for arm in ("N1", "N2", "N3", "N4"):
            expected = Path(__import__("os").environ.get("SIMXP_REF_RESPONSES", "/Users/shaneson/Github/BenchMarkForSimulation-ref-price/outputs/simulate")) / f"{model}__need-dose/twin2k_500/{arm}/responses.jsonl"
            inventory.append({
                "suite": "3_need-inject", "arm": arm, "model": model,
                "path": str(expected), "exists": expected.is_file(), "status": "未提供",
            })
            for wave in ("wave3", "wave4"):
                rows.append(missing_row("3_need-inject", arm, model, n4_reason.format(model=model, arm=arm), wave))

    # ---- Suite 4: reasoning on/off ----
    s4_note = "套件 4：显式 reasoning_effort。买/不买由官方选项对齐解析器映射。目录后缀 __reasoning-none / __reasoning-medium。"
    for model in REASONING4:
        for suffix, arm in (("__reasoning-none", "reasoning-none"), ("__reasoning-medium", "reasoning-medium")):
            path = SNAP / f"{model}{suffix}" / "twin2k_500" / "responses.jsonl"
            add_scored("4_reasoning-on-off", arm, model, path, load_option_aligned, s4_note)
        # default omitted-reasoning as a labeled reference to suite 1 artifacts
        path = SNAP / model / "twin2k_500" / "responses.jsonl"
        add_scored(
            "4_reasoning-on-off", "default-omitted-reasoning_effort", model, path, load_option_aligned,
            "套件 4 参照臂：省略 reasoning_effort 的默认目录，与套件 1 为同一份 artifacts，不是另一次运行。",
        )
    # models that could not run the switch
    for model in ("claude-opus-5-5", "deepseek-v4-flash", "MiniMax-M3.1-Flash"):
        reason = (
            "未提供开关对照：显式 reasoning_effort=none 返回 HTTP 400，当时未做 on/off。"
            "默认（省略该参数）的结果见套件 1。"
        )
        inventory.append({"suite": "4_reasoning-on-off", "arm": "reasoning-on-off", "model": model, "status": "未提供", "path": ""})
        for wave in ("wave3", "wave4"):
            for arm in ("reasoning-none", "reasoning-medium"):
                rows.append(missing_row("4_reasoning-on-off", arm, model, reason, wave))

    # ---- Suite 5: budget ----
    bud_reason = (
        "套件 5 预算约束臂：磁盘上没有 {model}__budget/twin2k_500/responses.jsonl。"
        "B臂2实验/need_dose_checks.txt 与 budget_contrast.csv 写明 gemini-3.8-flash、deepseek-flash、"
        "deepseek-v4-flash 的 BUD 为 93×40 完整，但原始回答未保存在本机，标未提供，不把汇总表数字填进 G1。"
    )
    for model in DOSE_MODELS:
        expected = Path(__import__("os").environ.get("SIMXP_REF_RESPONSES", "/Users/shaneson/Github/BenchMarkForSimulation-ref-price/outputs/simulate")) / f"{model}__budget/twin2k_500/responses.jsonl"
        inventory.append({
            "suite": "5_budget-constraint", "arm": "BUD", "model": model,
            "path": str(expected), "exists": expected.is_file(), "status": "未提供",
        })
        for wave in ("wave3", "wave4"):
            rows.append(missing_row("5_budget-constraint", "BUD", model, bud_reason.format(model=model), wave))

    # ---- Suite 6: skill optimization = dual-path M0 ----
    s6_note = (
        "套件 6：skill 优化，采用双路 skill 臂 M0（目录 {model}__dual-path，skill_version=M0）。"
        "不是后来的查表 T0/T1/T2 或概率抽样 P0（那些臂未计入本套件）。"
        "使用官方解析字段 buy。确定性臂，S_sd*=S_sd。"
    )
    for model in OFFICIAL7:
        path = DUAL / f"{model}__dual-path" / "twin2k_500" / "responses.jsonl"
        add_scored("6_skill-optimization", "M0-dual-path-skill", model, path, load_buy_field, s6_note)

    # write outputs
    csv_path = OUT / "g1_scorecard_insample93.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for rec in rows:
            w.writerow(rec)
    (OUT / "inventory.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=2))
    (OUT / "rows.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    print(f"wrote {csv_path} rows={len(rows)} inventory={len(inventory)}")
    # brief stdout table for wave3 official/diagnostic
    print("\n==== wave3 preview ====")
    for rec in rows:
        if rec["truth_wave"] != "wave3":
            continue
        print(
            f"{rec['suite']:24s} {rec['arm_condition']:36s} {rec['model']:22s} "
            f"n={rec['n']} S_gate={rec['S_gate']} pass13={rec['g1_score_pass']} {rec['completeness']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
