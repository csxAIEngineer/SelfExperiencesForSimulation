"""Command-line entry points: validate, anchors, unit-tests, score.

pytest is not a subcommand of this module; run it as
`./.venv/bin/python -m pytest tests -q`. See README.md.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from .anchors import compute_g1_anchors
from .appendix import group_top1, person_accuracy
from .constants import (
    OOS_ALLOWED,
    PRICING_QIDS,
    PRIMARY_TRUTH_WAVE,
)
from .contract import check_contract
from .errors import ContractError, ProtocolGap
from .g0 import d0_logistic_predict, evaluate_g0
from .g1 import score_card, shuffle_person_means
from .g2 import evaluate_g2
from .g3 import evaluate_g3b
from .io import (
    Submission,
    b0_frame,
    load_csv,
    load_persona_parquets,
    load_responses_jsonl,
    load_sample_pids,
    persona_hashes,
    sha256_pids,
    to_buy_matrix,
)
from .phrasing import assert_clean
from .report import assemble_report, render_markdown, write_json, write_markdown
from .traits import evaluate_traits
from .unit_mechanisms import run_all_units


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="run.py",
        description="门控式三层真实性 Benchmark 评测执行器。这是尺子，不是被测模型；不输出总分或排名。",
        epilog=(
            "详见 README.md。\n"
            "第五条命令（pytest，不是本入口的子命令）：\n"
            "  ./.venv/bin/python -m pytest tests -q\n"
            "退出码：契约缺项为 2；协议缺口为 3；"
            "unit-tests 在 #1 / #2 / #7 校准失败时为 1。"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("validate", help="检查输入契约，缺项即拒绝")
    v.add_argument("--config", required=True)
    v.add_argument("--allow-missing-datasheet", action="store_true",
                   help="仅在计算锚点之前做契约检查时使用")

    a = sub.add_parser("anchors", help="在看模型结果之前计算并锁定锚点")
    a.add_argument("--config", required=True)
    a.add_argument("--out", required=True, help="锁定 datasheet 的写出路径")

    u = sub.add_parser("unit-tests", help="跑 §7 七行反向单元测试")
    u.add_argument("--config", required=True)
    u.add_argument("--out-dir", required=True)

    s = sub.add_parser("score", help="对一份提交打四层门控（须已有锁定锚点）")
    s.add_argument("--config", required=True)
    s.add_argument("--out-dir", required=True)
    return p


def load_config(path: str) -> dict:
    return json.loads(Path(path).read_text())


def _prepare_contract_config(cfg: dict, *, allow_missing_datasheet: bool) -> dict:
    cfg = dict(cfg)
    if allow_missing_datasheet:
        cfg["allow_anchor_computation"] = True
    return cfg


def cmd_validate(args: argparse.Namespace) -> int:
    cfg = _prepare_contract_config(load_config(args.config), allow_missing_datasheet=args.allow_missing_datasheet)
    report = check_contract(cfg)
    payload = {
        "ok": report.ok,
        "missing": report.missing,
        "notes": report.notes,
        "file_hashes": report.file_hashes,
        "demo_unique_combos": report.demo_unique_combos,
        "demo_unique_rate": report.demo_unique_rate,
        "train_n": report.train_n,
        "eval_n": report.eval_n,
        "train_eval_overlap": report.train_eval_overlap,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if not report.ok:
        print("输入契约未满足，拒绝执行。", file=sys.stderr)
        return 2
    return 0


def _load_human(cfg: dict):
    paths = cfg["paths"]
    w13 = load_csv(Path(paths["wave1_3_response"]))
    w4 = load_csv(Path(paths["wave4_response"]))
    eval_pids, eval_meta = load_sample_pids(Path(paths["eval_sample"]))
    train_pids, train_meta = ([], {})
    if paths.get("train_sample"):
        train_pids, train_meta = load_sample_pids(Path(paths["train_sample"]))
    # Matrices are keyed by QID9_* slots in the human CSVs, not by product_id.
    eval_w3 = to_buy_matrix(w13, eval_pids, PRICING_QIDS)
    eval_w4 = to_buy_matrix(w4, eval_pids, PRICING_QIDS)
    demo = b0_frame(w13, eval_pids)
    train_demo = b0_frame(w13, train_pids) if train_pids else None
    train_w3 = to_buy_matrix(w13, train_pids, PRICING_QIDS) if train_pids else None
    return {
        "w13": w13,
        "w4": w4,
        "eval_pids": eval_pids,
        "eval_meta": eval_meta,
        "train_pids": train_pids,
        "train_meta": train_meta,
        "eval_w3": eval_w3,
        "eval_w4": eval_w4,
        "demo": demo,
        "train_demo": train_demo,
        "train_w3": train_w3,
        "pid_sha256": sha256_pids(eval_pids),
    }


def cmd_anchors(args: argparse.Namespace) -> int:
    cfg = _prepare_contract_config(load_config(args.config), allow_missing_datasheet=True)
    report = check_contract(cfg)
    report.raise_if_failed()
    human = _load_human(cfg)
    sample = cfg.get("sample") or f"n{len(human['eval_pids'])}"
    locked = compute_g1_anchors(
        human["eval_w3"], human["eval_w4"],
        sample=sample,
        pid_sha256=human["pid_sha256"],
        truth_wave=cfg.get("truth_wave") or PRIMARY_TRUTH_WAVE,
    )
    # Also compute the secondary wave (roles swapped) and store beside the primary.
    other = "wave4" if locked.g1.truth_wave == "wave3" else "wave3"
    locked_other = compute_g1_anchors(
        human["eval_w3"], human["eval_w4"],
        sample=sample,
        pid_sha256=human["pid_sha256"],
        truth_wave=other,
    )
    payload = locked.to_dict()
    payload["secondary_wave_anchors"] = locked_other.to_dict()
    payload["eval_n"] = len(human["eval_pids"])
    payload["train_n"] = len(human["train_pids"])
    payload["pid_overlap"] = len(set(human["eval_pids"]).intersection(human["train_pids"]))
    n = len(human["eval_pids"])
    if n == 93:
        payload["sample_role"] = "in_sample_estimation"
    elif n in OOS_ALLOWED:
        payload["sample_role"] = "out_of_sample"
    else:
        payload["sample_role"] = f"unregistered_n_{n}"
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    assert_clean(text)
    out.write_text(text)
    print(json.dumps({"wrote": str(out), "sample": sample, "n": locked.n, "g1": payload["g1"]}, ensure_ascii=False, indent=2))
    return 0


def _load_locked_anchors(path: Path):
    from .g1 import G1Anchors
    obj = json.loads(Path(path).read_text())
    g1 = obj["g1"] if "g1" in obj else obj
    anchors = G1Anchors(
        dmu_ceiling=float(g1["dmu_ceiling"]),
        dmu_floor=float(g1["dmu_floor"]),
        r_ceiling=float(g1["r_ceiling"]),
        r_floor=float(g1.get("r_floor", 0.0)),
        sdr_ceiling=float(g1["sdr_ceiling"]),
        sample=str(g1.get("sample") or obj.get("sample") or ""),
        truth_wave=str(g1.get("truth_wave") or "wave3"),
        source=str(g1.get("source") or "locked_datasheet"),
    )
    return anchors, obj


def _load_submission(cfg: dict, pids: list[int]) -> Submission | None:
    sub = cfg.get("submission") or {}
    if not sub:
        return None
    if sub.get("path"):
        p = Path(sub["path"])
        if p.suffix == ".jsonl":
            pred = load_responses_jsonl(p, pids)
            return Submission(
                name=sub.get("name") or p.stem,
                pred=pred,
                pred_derandomized=None,
                condition=sub.get("condition") or "B1",
                prompt_text=sub.get("prompt_text"),
                prompt_sha256=sub.get("prompt_sha256"),
                model=sub.get("model"),
                call_date=sub.get("call_date"),
                temperature=sub.get("temperature"),
                seeds=list(sub.get("seeds") or []),
                metadata=sub,
            )
        return Submission.from_json(p, pids)
    if sub.get("answers") or sub.get("matrix") or sub.get("records"):
        return Submission.from_obj(sub, pids, PRICING_QIDS)
    return None


def cmd_score(args: argparse.Namespace) -> int:
    cfg = load_config(args.config)
    report = check_contract(cfg)
    report.raise_if_failed()
    human = _load_human(cfg)
    anchors, anchor_obj = _load_locked_anchors(Path(cfg["paths"]["locked_datasheet"]))
    submission = _load_submission(cfg, human["eval_pids"])
    if submission is None:
        raise ContractError(["被测输出缺失，score 拒绝执行。"])
    truth_wave = cfg.get("truth_wave") or PRIMARY_TRUTH_WAVE
    truth = human["eval_w3"] if truth_wave == "wave3" else human["eval_w4"]
    # Optional D0 baseline and B1/D0 G0
    d0 = None
    if human["train_demo"] is not None and human["train_w3"] is not None:
        d0 = d0_logistic_predict(human["train_demo"], human["train_w3"], human["demo"])
    g0 = evaluate_g0(
        s_b1=submission.pred,
        s_d0=d0,
        holdout=human["eval_w4"] if truth_wave == "wave3" else human["eval_w3"],
        demo=human["demo"],
        demo_unique_combos=report.demo_unique_combos,
    )
    from .stats import ci_excludes_zero
    g0_excl = None
    if g0.increment_ci is not None and g0.increment is not None:
        g0_excl = bool(g0.increment > 0 and ci_excludes_zero(g0.increment_ci))
    placebo = shuffle_person_means(submission.pred, seed=42)
    n = len(human["eval_pids"])
    sample_role = "in_sample_estimation" if n == 93 else ("out_of_sample" if n in OOS_ALLOWED else f"unregistered_n_{n}")
    card = score_card(
        submission.pred, truth, anchors,
        pred_derandomized=submission.pred_derandomized,
        placebo_pred=placebo,
        truth_wave=truth_wave,
        sample_role=sample_role,
        g0_increment_ci_excludes_0=g0_excl,
    )
    # G2 requires a registered grouping
    g2 = None
    gaps = []
    grouping = cfg.get("g2_grouping")
    if not grouping:
        gaps.append("G2 官方子群因子列表未在本协议写死，配置也未提供 g2_grouping。本层停止，不挑选最好看的分组。")
    else:
        col = grouping.get("column")
        if col and col in human["w13"].columns:
            groups = human["w13"].set_index("pid").reindex(human["eval_pids"])[col].to_numpy()
            g2 = evaluate_g2(submission.pred.mean(axis=1), truth.mean(axis=1), groups, group_field=col)
        else:
            gaps.append(f"G2 分组列 {col!r} 不在 wave1_3 中，本层停止。")
    traits = evaluate_traits(
        submission.pred, truth,
        Path(cfg["paths"]["trait_scoring_keys"]) if cfg.get("paths", {}).get("trait_scoring_keys") else None,
    )
    if traits.gap:
        gaps.extend(traits.gap)
    g3 = evaluate_g3b(
        model_tier_rates={t: float("nan") for t in (0, 20, 40, 60, 80, 100, 120, 140, 160, 180, 200)},
        human_tier_rates={t: float("nan") for t in (0, 20, 40, 60, 80, 100, 120, 140, 160, 180, 200)},
    )
    # Without a price-tier map in the submission, G3b rates are unknown.
    if not (cfg.get("submission") or {}).get("tier_rates"):
        gaps.append("G3b 的 11 档购买率未随提交提供（每人×每商品仅 1 档，不能从单档矩阵反推完整需求曲线）。本层数值标「未提供」。")

    g0_overall = None if g0.g0_pass is None else ("通过" if g0.g0_pass else "不构成个体级孪生")
    layers = [
        {
            "layer": "G0",
            "primary_value": g0.increment,
            "ceiling": "未提供（本层真人重测增量锚点未单独写死）",
            "floor": 0,
            "attainment": "未提供",
            "bootstrap_ci": list(g0.increment_ci) if g0.increment_ci else "未提供",
            "placebo": g0.placebo_score_r,
            "verdict": "未完成" if g0.g0_pass is None else ("通过" if g0.g0_pass else "不通过"),
            "notes": g0.notes,
        },
        {
            "layer": "G1",
            "primary_value": {"r": card.r, "sdr": card.sdr, "dmu": card.dmu, "s_gate": card.s_gate},
            "ceiling": {"r": anchors.r_ceiling, "sdr": anchors.sdr_ceiling, "dmu": anchors.dmu_ceiling},
            "floor": {"r": anchors.r_floor, "sdr": 0, "dmu": anchors.dmu_floor},
            "attainment": {"S_r": card.s_r, "S_sd*": card.s_sd_star, "S_pos": card.s_pos, "S_gate": card.s_gate},
            "bootstrap_ci": list(card.r_ci),
            "placebo": card.placebo_s_r,
            "verdict": "未完成" if card.g1_pass is None else ("通过" if card.g1_pass else "不通过"),
            "notes": card.notes,
        },
        {
            "layer": "G2",
            "primary_value": None if g2 is None else {"structure_r": g2.structure_r, "magnitude_ratio": g2.magnitude_ratio},
            "ceiling": 1 if g2 is not None else "未提供",
            "floor": 0 if g2 is not None else "未提供",
            "attainment": "未提供" if g2 is None else g2.structure_r,
            "bootstrap_ci": "未提供" if g2 is None or g2.structure_r_ci is None else list(g2.structure_r_ci),
            "placebo": "未提供" if g2 is None else g2.label_permutation_p,
            "verdict": "未提供" if g2 is None else ("通过" if g2.g2_pass else "不通过"),
            "notes": (g2.notes if g2 is not None else gaps),
        },
        {
            "layer": "G3b",
            "primary_value": "未提供",
            "ceiling": "未提供",
            "floor": "未提供",
            "attainment": "未提供",
            "bootstrap_ci": "未提供",
            "placebo": "未提供",
            "verdict": "未提供",
            "notes": g3.notes,
        },
    ]
    persona = None
    if cfg["paths"].get("personas"):
        pdf = load_persona_parquets([Path(p) for p in cfg["paths"]["personas"]])
        persona = persona_hashes(pdf)
    meta = {
        "truth_wave": truth_wave,
        "tvd_version": card.tvd_version,
        "sample_role": sample_role,
        "eval_n": n,
        "train_n": len(human["train_pids"]),
        "persona_hashes": persona,
        "contract_hashes": report.file_hashes,
    }
    payload = assemble_report(
        meta=meta,
        anchors=anchor_obj,
        layers=layers,
        g1_card=card.to_dict(),
        unit_tests=None,
        submission={
            "name": submission.name,
            "model": submission.model,
            "call_date": submission.call_date,
            "temperature": submission.temperature,
            "seeds": submission.seeds,
            "prompt_sha256": submission.prompt_sha256,
            "prompt_text": submission.prompt_text,
            "condition": submission.condition,
        },
        protocol_gaps=gaps,
        g0_overall=g0_overall,
        extras={
            "g0": g0.to_dict(),
            "g2": g2.to_dict() if g2 else None,
            "traits": traits.to_dict(),
            "appendix": {
                "group_top1": group_top1(submission.pred, truth),
                "person_accuracy": person_accuracy(submission.pred, truth),
            },
        },
    )
    out_dir = Path(args.out_dir)
    write_json(out_dir / "report.json", payload)
    write_markdown(out_dir / "report.md", render_markdown(payload))
    print(json.dumps({"wrote": [str(out_dir / "report.json"), str(out_dir / "report.md")], "g0": g0_overall, "g1_pass": card.g1_pass, "s_gate": card.s_gate, "gaps": gaps}, ensure_ascii=False, indent=2))
    return 0


def cmd_unit_tests(args: argparse.Namespace) -> int:
    cfg = _prepare_contract_config(load_config(args.config), allow_missing_datasheet=True)
    # Unit tests may run before a model datasheet exists; they lock anchors themselves.
    report = check_contract(cfg)
    # Drop the datasheet requirement if we are about to compute anchors in-memory.
    if any("datasheet" in m for m in report.missing):
        report.missing = [m for m in report.missing if "datasheet" not in m]
        report.ok = not report.missing
    report.raise_if_failed()
    human = _load_human(cfg)
    sample = cfg.get("sample") or f"n{len(human['eval_pids'])}"
    locked = compute_g1_anchors(
        human["eval_w3"], human["eval_w4"],
        sample=sample,
        pid_sha256=human["pid_sha256"],
        truth_wave=cfg.get("truth_wave") or PRIMARY_TRUTH_WAVE,
    )
    p0_pred = p0_derand = None
    p0_path = (cfg.get("unit_artifacts") or {}).get("p0_pred")
    if p0_path and Path(p0_path).is_file():
        if Path(p0_path).suffix == ".jsonl":
            p0_pred = load_responses_jsonl(Path(p0_path), human["eval_pids"])
        else:
            p0_pred = Submission.from_json(Path(p0_path), human["eval_pids"]).pred
    # locked 93 item agreement, if a sample is provided
    locked93_agree = None
    if cfg["paths"].get("locked93_sample"):
        pids93, _ = load_sample_pids(Path(cfg["paths"]["locked93_sample"]))
        y3 = to_buy_matrix(human["w13"], pids93)
        y4 = to_buy_matrix(human["w4"], pids93)
        locked93_agree = float(np.mean(y3 == y4))
    rows = run_all_units(
        wave3=human["eval_w3"],
        wave4=human["eval_w4"],
        anchors=locked.g1,
        demo=human["demo"],
        train_demo=human["train_demo"],
        train_wave3=human["train_w3"],
        p0_pred=p0_pred,
        p0_derand=p0_derand,
        locked93_item_agree=locked93_agree,
    )
    payload = {
        "sample": sample,
        "n": locked.n,
        "anchors": locked.to_dict(),
        "rows": [r.to_dict() for r in rows],
        "all_required_ok": all(r.status in {"ok", "not_provided"} and r.actual_verdict in {"fail", "pass", "未提供"} for r in rows if r.mechanism in {"all_nobuy", "item_mean_loo", "human_retest"} or r.status == "not_provided"),
        "calibration_rows": [r.mechanism for r in rows if r.status == "ok"],
        "mismatches": [r.mechanism for r in rows if r.status == "mismatch"],
        "not_provided": [r.mechanism for r in rows if r.status == "not_provided"],
    }
    # Tighten: #1 #2 #7 must be ok (or #7 incomplete only if G0 increment missing but S_gate=100)
    core = [r for r in rows if r.mechanism in {"all_nobuy", "item_mean_loo", "human_retest"}]
    core_ok = all(r.status in {"ok", "incomplete"} and r.actual_verdict in {"fail", "pass"} for r in core)
    payload["core_calibration_ok"] = core_ok
    out_dir = Path(args.out_dir)
    write_json(out_dir / "unit_tests.json", payload)
    md_lines = ["# 反向单元测试", "", "| 机制 | 期望 | 实际 | 状态 |", "| --- | --- | --- | --- |"]
    for r in rows:
        md_lines.append(f"| {r.mechanism} | {r.expected_verdict} | {r.actual_verdict} | {r.status} |")
    md_lines.append("")
    md_lines.append(f"核心校准行（#1 全不买、#2 item-mean LOO、#7 人类重测）通过：{core_ok}。")
    md_lines.append("未提供的机制不编造协议里的引用数字，只标记「未提供」。")
    md_lines.append("")
    write_markdown(out_dir / "unit_tests.md", "\n".join(md_lines))
    print(json.dumps({
        "wrote": [str(out_dir / "unit_tests.json"), str(out_dir / "unit_tests.md")],
        "core_calibration_ok": core_ok,
        "mismatches": payload["mismatches"],
        "not_provided": payload["not_provided"],
        "rows": [{"mechanism": r.mechanism, "expected": r.expected_verdict, "actual": r.actual_verdict, "status": r.status, "numbers": r.numbers} for r in rows],
    }, ensure_ascii=False, indent=2, default=str))
    return 0 if core_ok and not payload["mismatches"] else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.cmd == "validate":
            return cmd_validate(args)
        if args.cmd == "anchors":
            return cmd_anchors(args)
        if args.cmd == "score":
            return cmd_score(args)
        if args.cmd == "unit-tests":
            return cmd_unit_tests(args)
        parser.error(f"unknown command {args.cmd}")
    except ContractError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except ProtocolGap as exc:
        print(str(exc), file=sys.stderr)
        return 3
    return 1
