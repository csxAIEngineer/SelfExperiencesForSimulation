"""Input-contract checks. Any missing item refuses the run."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from .constants import (
    B0_QIDS,
    DEMO_UNIQUE_COMBOS,
    DEMO_UNIQUE_RATE,
    INSAMPLE_N,
    N_CATALOG_QUESTIONS,
    N_PERSONS_REGISTERED,
    N_WAVE13_COLUMNS,
    N_WAVE4_COLUMNS,
    OOS_ALLOWED,
    PERSONA_ALLOWED_FIELDS,
)
from .errors import ContractError
from .io import b0_frame, load_catalog, load_csv, load_persona_parquets, load_sample_pids, sha256_file, unique_demo_combos


@dataclass
class ContractReport:
    ok: bool
    missing: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    file_hashes: dict = field(default_factory=dict)
    demo_unique_combos: int | None = None
    demo_unique_rate: float | None = None
    train_n: int | None = None
    eval_n: int | None = None
    train_eval_overlap: int | None = None

    def raise_if_failed(self) -> None:
        if not self.ok:
            raise ContractError(self.missing)


def check_contract(config: dict) -> ContractReport:
    missing: list[str] = []
    notes: list[str] = []
    hashes: dict = {}
    n_unique = None
    rate = None
    w13 = None

    paths = config.get("paths") or {}
    required = ("wave1_3_response", "wave4_response", "question_catalog", "triplets")
    for key in required:
        p = paths.get(key)
        if not p or not Path(p).is_file():
            missing.append(f"真人数据缺 {key}: {p!r}")
        else:
            hashes[key] = sha256_file(Path(p))

    if "wave1_3_response" in hashes:
        w13 = load_csv(Path(paths["wave1_3_response"]))
        if w13.shape != (N_PERSONS_REGISTERED, N_WAVE13_COLUMNS):
            missing.append(
                f"wave1_3_response.csv 形状为 {tuple(w13.shape)}，契约为 "
                f"{N_PERSONS_REGISTERED} × {N_WAVE13_COLUMNS}"
            )
        if "pid" not in w13.columns:
            missing.append("wave1_3_response.csv 缺少 pid")
        absent = [q for q in B0_QIDS if q not in w13.columns]
        if absent:
            missing.append(f"B0 信息集缺列（必须保留 QID11–QID24，无 _n 后缀）: {absent}")
        else:
            demo = b0_frame(w13, w13["pid"].astype(int).tolist())
            n_unique = unique_demo_combos(demo)
            rate = n_unique / len(demo) if len(demo) else float("nan")
            notes.append(
                f"14 题 demographics 唯一组合 {n_unique}/{len(demo)} "
                f"（契约 sanity: {DEMO_UNIQUE_COMBOS} / {N_PERSONS_REGISTERED} ≈ {DEMO_UNIQUE_RATE}）"
            )
            if n_unique != DEMO_UNIQUE_COMBOS or len(demo) != N_PERSONS_REGISTERED:
                missing.append(
                    f"demographics 唯一组合 sanity 未通过：得到 {n_unique}/{len(demo)}，"
                    f"契约为 {DEMO_UNIQUE_COMBOS}/{N_PERSONS_REGISTERED}"
                )
    else:
        w13 = None
        n_unique = None
        rate = None

    if "wave4_response" in hashes:
        w4 = load_csv(Path(paths["wave4_response"]))
        if w4.shape != (N_PERSONS_REGISTERED, N_WAVE4_COLUMNS):
            missing.append(
                f"wave4_response.csv 形状为 {tuple(w4.shape)}，契约为 "
                f"{N_PERSONS_REGISTERED} × {N_WAVE4_COLUMNS}"
            )
        if w13 is not None and "pid" in w13.columns and "pid" in w4.columns:
            overlap = set(w13["pid"].astype(int)).intersection(set(w4["pid"].astype(int)))
            if len(overlap) != N_PERSONS_REGISTERED:
                missing.append(f"wave1_3 与 wave4 的 pid 重叠为 {len(overlap)}，契约为 {N_PERSONS_REGISTERED}")

    if "question_catalog" in hashes:
        cat = load_catalog(Path(paths["question_catalog"]))
        if len(cat) != N_CATALOG_QUESTIONS:
            missing.append(f"question_catalog.json 有 {len(cat)} 题，契约为 {N_CATALOG_QUESTIONS} 题")

    if "triplets" in hashes:
        trip = _read_triplets(Path(paths["triplets"]))
        notes.append(_triplets_note(trip))
        # Official 93-person front is 3720 = 93 x 40, one price tier per person x product.
        # Scoring still keys answers by QID9_* slots in the human CSVs, not by product_id.
        if {"subject_id", "pid"} & set(map(str, trip.columns)) and _product_col(trip):
            bad = _triplet_duplicates(trip)
            if bad:
                missing.append(f"triplets.parquet 存在同一人×同一商品多个价格档: {bad}")

    # Personas
    persona_paths = paths.get("personas") or []
    if not persona_paths:
        missing.append("persona 未提供；只允许 wave1_3_persona_json / wave1_3_persona_text，禁止 full_persona")
    else:
        files = [Path(p) for p in persona_paths]
        if not all(p.is_file() for p in files):
            missing.append(f"persona 文件缺失: {[str(p) for p in files if not p.is_file()]}")
        else:
            pdf = load_persona_parquets(files)
            hashes["personas_concat_rows"] = int(len(pdf))
            if not any(c in pdf.columns for c in PERSONA_ALLOWED_FIELDS):
                missing.append("persona 未包含 wave1_3_persona_json / wave1_3_persona_text")
            dropped = pdf.attrs.get("dropped_forbidden_columns") or []
            if dropped:
                notes.append(f"已从 persona 载入中隔离 holdout 真值列: {dropped}")

    # Train / eval pid sets
    train_ids, eval_ids = [], []
    if paths.get("train_sample"):
        train_ids, _ = load_sample_pids(Path(paths["train_sample"]))
    else:
        missing.append("缺少估表人群 pid 集合 (paths.train_sample)")
    if paths.get("eval_sample"):
        eval_ids, eval_meta = load_sample_pids(Path(paths["eval_sample"]))
    else:
        missing.append("缺少评估人群 pid 集合 (paths.eval_sample)")
        eval_meta = {}

    overlap_n = len(set(train_ids).intersection(set(eval_ids))) if train_ids and eval_ids else None
    if train_ids and eval_ids and overlap_n:
        missing.append(f"估表人群与评估人群 pid 重叠 {overlap_n}，契约要求零重叠")
    if train_ids and len(train_ids) != INSAMPLE_N:
        notes.append(f"估表人群 n={len(train_ids)}（契约默认估表样本为 {INSAMPLE_N} 人，仅作样本内对照）")
    if eval_ids and len(eval_ids) not in OOS_ALLOWED:
        notes.append(
            f"评估人群 n={len(eval_ids)}；样本外只含 100 / 1865 / 1965 三组。"
            f"若这是 {INSAMPLE_N} 人估表样本，只能标为样本内对照。"
        )

    # Anchors must exist as a locked datasheet when scoring a model (checked by the CLI).
    if not config.get("allow_anchor_computation"):
        if not paths.get("locked_datasheet") or not Path(paths.get("locked_datasheet", "")).is_file():
            missing.append("缺少已锁定的锚点 datasheet（必须在看模型结果之前写入）")

    # Submission metadata is checked when a submission is provided.
    sub = config.get("submission")
    if sub:
        missing.extend(_check_submission_meta(sub))

    ok = not missing
    return ContractReport(
        ok=ok,
        missing=missing,
        notes=notes,
        file_hashes=hashes,
        demo_unique_combos=n_unique,
        demo_unique_rate=rate,
        train_n=len(train_ids) if train_ids else None,
        eval_n=len(eval_ids) if eval_ids else None,
        train_eval_overlap=overlap_n,
    )


def _check_submission_meta(sub: dict) -> list[str]:
    miss = []
    if not (sub.get("path") or sub.get("answers") or sub.get("matrix") or sub.get("records")):
        miss.append("被测输出缺失（需要答案矩阵或 records）")
    for key, label in (
        ("prompt_text", "完整 prompt 原文"),
        ("model", "模型版本"),
        ("call_date", "调用日期"),
        ("temperature", "temperature"),
        ("seeds", "seed 清单"),
    ):
        # also accept aliases already normalized by the caller
        if sub.get(key) in (None, "", []):
            miss.append(f"被测输出缺 {label} ({key})")
    return miss


def _read_triplets(path: Path) -> pd.DataFrame:
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


def _product_col(df: pd.DataFrame) -> str | None:
    for c in df.columns:
        if str(c).lower() in {"product", "product_id", "item", "category", "qid", "question_id"}:
            return str(c)
    return None


def _pid_col(df: pd.DataFrame) -> str:
    for c in df.columns:
        if str(c).lower() in {"pid", "subject_id", "id"}:
            return str(c)
    raise KeyError("triplets missing pid/subject_id")


def _triplet_duplicates(df: pd.DataFrame) -> int:
    pid = _pid_col(df)
    prod = _product_col(df)
    if not prod:
        return 0
    vc = df.groupby([pid, prod]).size()
    return int((vc > 1).sum())


def _triplets_note(df: pd.DataFrame) -> str:
    n = len(df)
    return (
        f"triplets 行数 {n}。"
        "契约 sanity：官方 93 人样本应为每人×每商品恰好 1 个价格档（3720/3720），wave4 为同条件重测。"
        "评分矩阵仍按人体答卷 / 提交里的 QID9_* 题槽对齐，不按 product_id 或商品+价格档重排。"
    )
