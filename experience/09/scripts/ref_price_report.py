#!/usr/bin/env python3
"""Official R-arm reports from the locked protocol in R臂_prompt.md. No model calls."""

from __future__ import annotations

import csv
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

def _experiment_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _data_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "data" / "DATA.md").is_file() or (p / "data" / "locks").is_dir():
            return p
    raise SystemExit("cannot find shared data/ directory (expected the repo root that contains data/)")


ROOT = _experiment_root()  # this experiment folder (experience/NN)
DATA_ROOT = _data_root(ROOT)
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from popbench.evaluate.arm_a import content_sha256, read_triplets  # noqa: E402
from popbench.evaluate.need_dose_stats import (  # noqa: E402
    HUMAN_BETA,
    arm_fit,
    bootstrap_arm,
    fit_logit,
    predict,
)
from popbench.simulate.ref_price import (  # noqa: E402
    PRICE_CLAUSE,
    inject_ref,
    r1_sentence,
    r2_sentence,
    ref_sentence,
    regular_price_diagnostics,
    validate_regular_prices,
    R0_SENTENCE,
)

LOCKED_SHA = "5ab41b0772a5b26e5802a2236e0e9ae955b6cf2e4b4a72e963a36c53ca853433"
MODELS = (
    "gemini-3.8-flash",
    "deepseek-flash",
    "gemini-3.5-flash",
    "deepseek-v4-flash",
    "claude-opus-5-5",
    "MiniMax-M3.1-Flash",
    "gemini-3.5-flash-lite",
)
ARMS = ("R0", "R1", "R2")
HUMAN = {"p0": 0.731, "p100": 0.381, "p200": 0.122, "beta": HUMAN_BETA}
GEMINI_MODELS = {"gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.5-flash-lite"}
PHASE1_SUFFIXES = ("", "__need-inject", "__three-option")
PR2_P100_LOW = 0.74
PR2_P100_HIGH = 0.93


def _load_jsonl(path: Path) -> list[dict]:
    rows = []
    if not path.is_file():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            payload = json.loads(line)
            if isinstance(payload, dict):
                rows.append(payload)
    return rows


def _arm_path(model: str, arm: str) -> Path:
    return ROOT / "outputs/simulate" / f"{model}__ref-price" / "twin2k_500" / arm / "responses.jsonl"


def _records(rows: list[dict]) -> list[dict]:
    return [row for row in rows if isinstance(row.get("buy"), int) and isinstance(row.get("tier"), int)]


def _by_person(rows: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in _records(rows):
        grouped[str(row.get("pid") or row.get("subject_id"))].append(row)
    return grouped


def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return float(ordered[0])
    position = (len(ordered) - 1) * fraction
    low = math.floor(position)
    high = math.ceil(position)
    if low == high:
        return float(ordered[low])
    weight = position - low
    return float(ordered[low] * (1 - weight) + ordered[high] * weight)


def bootstrap_contrast(
    left_rows: list[dict],
    right_rows: list[dict],
    *,
    seed: int = 42,
    replicates: int = 1000,
) -> dict[str, object]:
    """Right minus left for alpha, beta, p(0), p(100), p(200), joint person resample."""
    names = ("alpha", "beta", "p0", "p100", "p200")
    left = arm_fit(left_rows)
    right = arm_fit(right_rows)
    empty = {name: None for name in names}
    if left is None or right is None:
        result: dict[str, object] = {}
        for name in names:
            result[f"delta_{name}"] = None
            result[f"delta_{name}_ci_low"] = None
            result[f"delta_{name}_ci_high"] = None
        return result
    point = {name: float(right[name]) - float(left[name]) for name in names}
    grouped_left = _by_person(left_rows)
    grouped_right = _by_person(right_rows)
    people = sorted(set(grouped_left) | set(grouped_right))
    rng = random.Random(seed)
    clouds: dict[str, list[float]] = {name: [] for name in names}
    for _ in range(replicates):
        chosen = [people[rng.randrange(len(people))] for _ in people]
        fit_left = arm_fit([row for person in chosen for row in grouped_left.get(person, [])])
        fit_right = arm_fit([row for person in chosen for row in grouped_right.get(person, [])])
        if fit_left is None or fit_right is None:
            continue
        for name in names:
            clouds[name].append(float(fit_right[name]) - float(fit_left[name]))
    result = {}
    for name in names:
        result[f"delta_{name}"] = point[name]
        result[f"delta_{name}_ci_low"] = None if not clouds[name] else _percentile(clouds[name], 0.025)
        result[f"delta_{name}_ci_high"] = None if not clouds[name] else _percentile(clouds[name], 0.975)
        result[f"delta_{name}_replicates"] = len(clouds[name])
    return result


def _ci_includes_zero(low: float | None, high: float | None) -> bool | None:
    if low is None or high is None:
        return None
    return low <= 0 <= high


def _sig_neg(low: float | None, high: float | None) -> bool:
    return high is not None and high < 0


def _sig_pos(low: float | None, high: float | None) -> bool:
    return low is not None and low > 0


def expected_sentence(row: dict, arm: str) -> str:
    return ref_sentence(arm, regular_price=row.get("regular_price"), tier=row.get("tier"))


def _prompt_rows(model: str, arm: str, rows: list[dict], stems: dict[tuple[str, str], str]) -> list[dict]:
    found = []
    for row in rows:
        stem = stems.get((str(row["pid"]), str(row["question_id"])), "")
        try:
            prompt = inject_ref(
                stem,
                arm,
                regular_price=row.get("regular_price"),
                tier=row.get("tier"),
            ).rstrip()
        except ValueError:
            prompt = ""
        found.append(
            {
                "model": model,
                "pid": row["pid"],
                "price_clause_count": len(PRICE_CLAUSE.findall(prompt)) if prompt else 0,
                "prompt_chars": len(prompt) if prompt else None,
                "question_id": row["question_id"],
                "ref_arm": arm,
                "sentence_exact": row.get("sentence") == expected_sentence(row, arm),
            }
        )
    return found


def _length_model(r0_rows: list[dict], r1_rows: list[dict], *, seed: int = 42, replicates: int = 1000) -> dict[str, object]:
    """logit = a + b*pct + g*1[R1] + l*len + d*(pct*1[R1]); R0 is the reference."""

    def design(rows_r0: list[dict], rows_r1: list[dict]):
        stacked = []
        for flag, rows in ((0, rows_r0), (1, rows_r1)):
            for row in _records(rows):
                sentence = str(row.get("sentence") or "")
                stacked.append(
                    (
                        int(row["buy"]),
                        int(row["tier"]) * 20,
                        flag,
                        len(sentence),
                        str(row.get("pid") or row.get("subject_id")),
                    )
                )
        if len(stacked) < 8:
            return None, None, None
        y = [item[0] for item in stacked]
        matrix = [[1.0, float(item[1]), float(item[2]), float(item[3]), float(item[1] * item[2])] for item in stacked]
        pids = [item[4] for item in stacked]
        import numpy as np

        coef = fit_logit(__import__("numpy").array(y, dtype=float), __import__("numpy").array(matrix, dtype=float))
        return coef, stacked, pids

    import numpy as np

    point, stacked, _ = design(r0_rows, r1_rows)
    if point is None:
        return {"gamma": None, "lambda": None, "delta": None, "se_gamma": None, "gamma_ci_low": None, "gamma_ci_high": None, "replicates": 0}
    grouped: dict[str, list[tuple]] = defaultdict(list)
    for item in stacked:
        grouped[item[4]].append(item)
    people = sorted(grouped)
    rng = random.Random(seed)
    gammas: list[float] = []
    for _ in range(replicates):
        drawn = []
        for _person in people:
            drawn.extend(grouped[people[rng.randrange(len(people))]])
        y = np.array([item[0] for item in drawn], dtype=float)
        matrix = np.array(
            [[1.0, float(item[1]), float(item[2]), float(item[3]), float(item[1] * item[2])] for item in drawn],
            dtype=float,
        )
        coef = fit_logit(y, matrix)
        if coef is None:
            continue
        gammas.append(float(coef[2]))
    return {
        "alpha": float(point[0]),
        "beta": float(point[1]),
        "gamma": float(point[2]),
        "lambda": float(point[3]),
        "delta": float(point[4]),
        "se_gamma": None if len(gammas) < 2 else math.sqrt(sum((g - sum(gammas) / len(gammas)) ** 2 for g in gammas) / (len(gammas) - 1)),
        "gamma_ci_low": None if not gammas else _percentile(gammas, 0.025),
        "gamma_ci_high": None if not gammas else _percentile(gammas, 0.975),
        "replicates": len(gammas),
    }


def _four_cell(model: str, contrast: dict, r0: dict, r1: dict, mc_h: bool) -> tuple[str, str]:
    d_beta_lo, d_beta_hi = contrast.get("delta_beta_ci_low"), contrast.get("delta_beta_ci_high")
    d_alpha_lo, d_alpha_hi = contrast.get("delta_alpha_ci_low"), contrast.get("delta_alpha_ci_high")
    d_p0_lo, d_p0_hi = contrast.get("delta_p0_ci_low"), contrast.get("delta_p0_ci_high")
    d_p100_lo, d_p100_hi = contrast.get("delta_p100_ci_low"), contrast.get("delta_p100_ci_high")
    d_p200_lo, d_p200_hi = contrast.get("delta_p200_ci_low"), contrast.get("delta_p200_ci_high")
    alpha_zero = _ci_includes_zero(d_alpha_lo, d_alpha_hi)
    approx_r0 = all(
        _ci_includes_zero(lo, hi)
        for lo, hi in (
            (d_alpha_lo, d_alpha_hi),
            (d_beta_lo, d_beta_hi),
            (d_p0_lo, d_p0_hi),
            (d_p100_lo, d_p100_hi),
            (d_p200_lo, d_p200_hi),
        )
    )
    r1_p0 = r1.get("p0")
    r1_p100 = r1.get("p100")
    gemini_break = model in GEMINI_MODELS and r1_p0 is not None and r1_p0 < 0.95
    if _sig_neg(d_alpha_lo, d_alpha_hi) and (gemini_break or (model in GEMINI_MODELS and r1_p0 is not None and r1_p0 < 0.95)):
        return "3", "Δα significantly < 0 and gemini p(0) < 0.95; threatens the free-tier saturation rule"
    if _sig_neg(d_alpha_lo, d_alpha_hi) and model in GEMINI_MODELS and r1_p0 is not None and r1_p0 < 0.95:
        return "3", "Δα significantly < 0 and gemini p(0) < 0.95"
    # Cell 3 only if both conditions. If only alpha drops for non-gemini, do not call it cell 3 unless p0 also collapses.
    if _sig_neg(d_alpha_lo, d_alpha_hi) and r1_p0 is not None and r1_p0 < 0.95 and model in GEMINI_MODELS:
        return "3", "Δα significantly < 0 and gemini p(0) dropped below 0.95"
    if _sig_pos(d_beta_lo, d_beta_hi) and alpha_zero and r1_p100 is not None and PR2_P100_LOW <= r1_p100 <= PR2_P100_HIGH:
        return "2", "Δβ significantly > 0 (flatter, toward human) + Δα ≈ 0, and R1 p(100) in PR-2 band 74–93%"
    if _sig_neg(d_beta_lo, d_beta_hi) and alpha_zero:
        return "1", "Δβ significantly < 0 (steeper) + Δα ≈ 0; discount anchoring"
    if mc_h and approx_r0:
        return "4", "R1 ≈ R0 on Δα, Δβ, Δp(0/100/200) (MC-H passed); reference price unused"
    if _sig_neg(d_alpha_lo, d_alpha_hi) and model in GEMINI_MODELS:
        # alpha drop but p0 may not have broken 0.95
        if r1_p0 is not None and r1_p0 < 0.95:
            return "3", "Δα significantly < 0 and gemini p(0) < 0.95"
    reasons = []
    if not mc_h:
        reasons.append("MC-H failed; conclusions for this model are void")
    reasons.append(
        f"Δβ={'sig<' if _sig_neg(d_beta_lo, d_beta_hi) else 'sig>' if _sig_pos(d_beta_lo, d_beta_hi) else 'n.s.'}0, "
        f"Δα={'≈0' if alpha_zero else ('sig<0' if _sig_neg(d_alpha_lo, d_alpha_hi) else 'not ≈0')}, "
        f"R1 p(100)={None if r1_p100 is None else f'{r1_p100:.4f}'}"
    )
    return "unclassified", "; ".join(reasons)


def _write_regular_prices(path: Path, diagnostics: list[dict]) -> None:
    fieldnames = ["product_id", "regular_price", "n_obs", "mean", "sd", "cv", "min_implied", "max_implied"]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in diagnostics:
            writer.writerow(
                {
                    "product_id": row["product_id"],
                    "regular_price": f"{row['regular_price']:.2f}",
                    "n_obs": row["n_obs"],
                    "mean": f"{row['mean']:.6f}",
                    "sd": f"{row['sd']:.6f}",
                    "cv": f"{row['cv']:.8f}",
                    "min_implied": f"{row['min_implied']:.6f}",
                    "max_implied": f"{row['max_implied']:.6f}",
                }
            )


def _write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _cell(row.get(key)) for key in fields})


def _cell(value: object) -> object:
    if isinstance(value, float):
        return repr(value)
    return value


def _phase1_status() -> tuple[bool, str]:
    simulate = ROOT / "outputs/simulate"
    present = []
    for model in MODELS:
        for suffix in PHASE1_SUFFIXES:
            name = f"{model}{suffix}" if suffix else model
            if (simulate / name).exists():
                present.append(name)
    if present:
        return False, "phase-1 directories present in this worktree: " + ", ".join(present)
    return True, "phase-1 directories {model}/, {model}__need-inject/, {model}__three-option/ are absent from this isolated ref-price worktree and were not written"


def main() -> int:
    triplets = read_triplets(ROOT / "outputs/evaluate/triplets.parquet")
    locked = content_sha256(triplets)
    diagnostics = regular_price_diagnostics(triplets)
    try:
        validate_regular_prices(triplets)
        prices_ok = True
        prices_detail = (
            f"n={len(diagnostics)} range=${min(row['regular_price'] for row in diagnostics):.2f}"
            f"-${max(row['regular_price'] for row in diagnostics):.2f} "
            f"median_cv={sorted(float(row['cv']) for row in diagnostics)[len(diagnostics)//2] if diagnostics else 'na'}"
        )
    except ValueError as exc:
        prices_ok = False
        prices_detail = str(exc)
    if locked != LOCKED_SHA:
        prices_ok = False
        prices_detail = f"locked sha {locked} != {LOCKED_SHA}; {prices_detail}"

    outcomes = _load_jsonl(DATA_ROOT / "data/prepro/outcomes/twin2k_500/outcomes.jsonl")
    stems: dict[tuple[str, str], str] = {}
    for row in outcomes:
        subject_id = str(row.get("subject_id") or "")
        for item in row.get("items") or []:
            if isinstance(item, dict):
                stems[(subject_id, str(item.get("question_id") or ""))] = str(item.get("question_text") or "")

    phase1_ok, phase1_detail = _phase1_status()
    reports = ROOT / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    _write_regular_prices(reports / "ref_price_regular_prices.csv", diagnostics)

    params = []
    contrasts = []
    lengths = []
    unmapped_rows = []
    checks: list[str] = []
    checks.append("locked protocol: Desktop R臂_prompt.md; 7 models confirmed 2026-11-16")
    checks.append(f"triplet sha256 {locked} expected {LOCKED_SHA}")
    checks.append(f"{'PASS' if prices_ok else 'FAIL'} 5 regular prices: {prices_detail}")
    checks.append(f"{'PASS' if phase1_ok else 'FAIL'} 7 phase1 unchanged: {phase1_detail}")
    checks.append(
        "human baseline (fixed, humans never saw these sentences): "
        f"p(0)={HUMAN['p0']}, p(100)={HUMAN['p100']}, p(200)={HUMAN['p200']}, beta={HUMAN['beta']}"
    )
    checks.append("PR-1: no arm's alpha falls significantly; gemini p(0) >= 0.97")
    checks.append("PR-2: if R1 calibrates beta to human while alpha is locked, p(100) would rise to 74-93%")
    checks.append("")

    any_fail = False
    for model in MODELS:
        loaded = {arm: _load_jsonl(_arm_path(model, arm)) for arm in ARMS}
        checks.append(f"model {model}")
        model_fail = False
        fits = {}
        for arm, rows in loaded.items():
            keys = [(str(row.get("pid")), str(row.get("question_id"))) for row in rows]
            duplicate = len(keys) != len(set(keys))
            subjects = Counter(str(row.get("pid")) for row in rows)
            complete_subjects = sum(count == 40 for count in subjects.values())
            mapped = sum(row.get("buy") in (0, 1) for row in rows)
            parse_rate = mapped / len(rows) if rows else 0.0
            run_hash = content_sha256(rows) if rows else ""
            prompts = _prompt_rows(model, arm, rows, stems) if rows else []
            lengths.extend(
                {
                    "model": item["model"],
                    "ref_arm": item["ref_arm"],
                    "pid": item["pid"],
                    "prompt_chars": item["prompt_chars"],
                    "question_id": item["question_id"],
                }
                for item in prompts
            )
            sentence_hits = sum(item["sentence_exact"] for item in prompts)
            price_hits = sum(item["price_clause_count"] == 1 for item in prompts)
            blank_subjects = sorted(
                subject
                for subject, count in subjects.items()
                if count == 40
                and all(row.get("buy") not in (0, 1) for row in rows if str(row.get("pid")) == subject)
            )
            for row in rows:
                if row.get("buy") not in (0, 1):
                    unmapped_rows.append(
                        {
                            "model": model,
                            "ref_arm": arm,
                            "pid": row.get("pid"),
                            "question_id": row.get("question_id"),
                            "parse_error": row.get("parse_error"),
                            "raw_text": row.get("raw_text"),
                            "unmapped_reason": row.get("unmapped_reason"),
                        }
                    )
            arm_checks = [
                (
                    "1 coverage",
                    len(rows) == 3720 and complete_subjects == 93 and not duplicate and len(subjects) == 93,
                    f"rows={len(rows)} subjects={len(subjects)} complete40={complete_subjects} duplicate={duplicate}",
                ),
                ("2 triplet sha256", run_hash == locked == LOCKED_SHA, run_hash),
                ("3 sentence match", bool(prompts) and sentence_hits == len(prompts), f"{sentence_hits}/{len(prompts)}"),
                ("4 price clause once", bool(prompts) and price_hits == len(prompts), f"{price_hits}/{len(prompts)}"),
                ("5 regular prices", prices_ok, prices_detail),
                ("6 parse rate", parse_rate >= 0.99, f"{parse_rate:.6f} unmapped={len(rows) - mapped}"),
                ("7 phase1 unchanged", phase1_ok, phase1_detail),
                ("8 no fully unmapped subject", not blank_subjects, ",".join(blank_subjects) or "none"),
            ]
            checks.append(f"arm {arm}")
            for name, passed, detail in arm_checks:
                checks.append(f"{'PASS' if passed else 'FAIL'} {name}: {detail}")
                model_fail = model_fail or not passed
            fit = bootstrap_arm(rows, seed=42, replicates=1000)
            point = fit["fit"] or {}
            fits[arm] = point
            beta = point.get("beta")
            params.append(
                {
                    "model": model,
                    "ref_arm": arm,
                    "alpha": point.get("alpha"),
                    "beta": beta,
                    "se_alpha": fit["se_alpha"],
                    "se_beta": fit["se_beta"],
                    "beta_over_human": None if beta is None else (beta / HUMAN_BETA),
                    "p0": point.get("p0"),
                    "p100": point.get("p100"),
                    "p200": point.get("p200"),
                    "n": point.get("n"),
                }
            )

        r1_minus_r0 = bootstrap_contrast(loaded["R0"], loaded["R1"], seed=42, replicates=1000)
        r2_minus_r0 = bootstrap_contrast(loaded["R0"], loaded["R2"], seed=42, replicates=1000)
        for label, item in (("R1-R0", r1_minus_r0), ("R2-R0", r2_minus_r0)):
            contrasts.append({"model": model, "contrast": label, "primary": label == "R1-R0", **item})

        r0, r1, r2 = fits.get("R0") or {}, fits.get("R1") or {}, fits.get("R2") or {}
        mc_h = (
            r1.get("p200") is not None
            and r0.get("p200") is not None
            and r1["p200"] < r0["p200"]
        )
        checks.append(
            f"{'PASS' if mc_h else 'FAIL'} MC-H: R1 p(200)={r1.get('p200')} R0 p(200)={r0.get('p200')} "
            f"(point estimate must be lower on R1)"
        )
        if not mc_h:
            checks.append("MC-H failed: conclusions for this model are void")
            model_fail = True
        r1_p0 = r1.get("p0")
        if model in GEMINI_MODELS:
            mc_l = r1_p0 is not None and r1_p0 >= 0.97
            checks.append(
                f"{'PASS' if mc_l else 'FAIL'} MC-L: {model} R1 p(0)={r1_p0} (pre-registered >= 0.97)"
            )
            if not mc_l:
                model_fail = True
        elif model == "deepseek-flash":
            checks.append(
                f"RECORD MC-L: deepseek-flash R1 p(0)={r1_p0} (drop allowed; recorded only)"
            )
        else:
            checks.append(f"RECORD MC-L: {model} R1 p(0)={r1_p0} (pre-registration named gemini and deepseek-flash)")
        # also record other arms' p(0) for gemini PR-1
        if model in GEMINI_MODELS:
            for arm in ARMS:
                p0 = (fits.get(arm) or {}).get("p0")
                ok = p0 is not None and p0 >= 0.97
                checks.append(f"{'PASS' if ok else 'FAIL'} PR-1 {arm} p(0)={p0}")
                if not ok:
                    model_fail = True

        length = _length_model(loaded["R0"], loaded["R1"], seed=42, replicates=1000)
        gamma_sig = not _ci_includes_zero(length.get("gamma_ci_low"), length.get("gamma_ci_high")) if length.get("gamma") is not None else False
        checks.append(
            "DESC length covariate (R1 vs R0, not a criterion): "
            f"gamma={length.get('gamma')} se={length.get('se_gamma')} "
            f"CI=({length.get('gamma_ci_low')}, {length.get('gamma_ci_high')}) "
            f"lambda={length.get('lambda')} delta={length.get('delta')} "
            f"gamma_significant_after_length={gamma_sig}"
        )

        cell, reason = _four_cell(model, r1_minus_r0, r0, r1, mc_h)
        checks.append(f"CELL {cell}: {reason}")
        checks.append(
            f"R1-R0 Δα={r1_minus_r0.get('delta_alpha')} [{r1_minus_r0.get('delta_alpha_ci_low')}, {r1_minus_r0.get('delta_alpha_ci_high')}] "
            f"Δβ={r1_minus_r0.get('delta_beta')} [{r1_minus_r0.get('delta_beta_ci_low')}, {r1_minus_r0.get('delta_beta_ci_high')}] "
            f"Δp(0)={r1_minus_r0.get('delta_p0')} Δp(100)={r1_minus_r0.get('delta_p100')} Δp(200)={r1_minus_r0.get('delta_p200')}"
        )
        checks.append(
            f"R2-R0 (auxiliary) Δα={r2_minus_r0.get('delta_alpha')} Δβ={r2_minus_r0.get('delta_beta')} "
            f"Δp(0)={r2_minus_r0.get('delta_p0')} Δp(100)={r2_minus_r0.get('delta_p100')} Δp(200)={r2_minus_r0.get('delta_p200')}"
        )
        checks.append("RESULT " + ("FAIL" if model_fail else "PASS"))
        checks.append("")
        any_fail = any_fail or model_fail

    _write(reports / "ref_price_params.csv", params)
    _write(reports / "ref_price_contrast.csv", contrasts)
    _write(reports / "prompt_lengths.csv", lengths)
    if unmapped_rows:
        _write(reports / "ref_price_unmapped.csv", unmapped_rows)
    (reports / "ref_price_checks.txt").write_text("\n".join(checks) + "\n", encoding="utf-8")
    print("\n".join(checks))
    return 1 if any_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
