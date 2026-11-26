"""Load registered human files, personas, samples, and submissions.

Pricing answers are aligned to the QID9_* columns stored in the human
CSVs and the submission matrix. Those QIDs are question slots, not
fixed products; see README.md.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Mapping

import numpy as np
import pandas as pd

from .constants import (
    B0_QIDS,
    BUY_CODE,
    NOBUY_CODE,
    PERSONA_ALLOWED_FIELDS,
    PERSONA_FORBIDDEN_FIELDS,
    PRICING_QIDS,
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_pids(pids: Iterable[int]) -> str:
    blob = ",".join(str(int(p)) for p in pids).encode()
    return hashlib.sha256(blob).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def load_catalog(path: Path) -> list[dict]:
    data = json.loads(Path(path).read_text())
    if not isinstance(data, list):
        raise ValueError(f"question_catalog.json must be a list, got {type(data)}")
    return data


def load_sample_pids(path: Path) -> tuple[list[int], dict]:
    obj = json.loads(Path(path).read_text())
    meta = obj if isinstance(obj, dict) else {"source": str(path)}
    if isinstance(obj, dict) and "subject_ids" in obj:
        pids = [int(x) for x in obj["subject_ids"]]
    elif isinstance(obj, list):
        if obj and isinstance(obj[0], dict):
            pids = [int(x.get("subject_id", x.get("pid"))) for x in obj]
        else:
            pids = [int(x) for x in obj]
    else:
        raise ValueError(f"cannot read subject ids from {path}")
    return pids, meta


def load_persona_parquets(paths: list[Path]) -> pd.DataFrame:
    frames = [pd.read_parquet(p) for p in paths]
    df = pd.concat(frames, ignore_index=True)
    forbidden = [c for c in df.columns if c in PERSONA_FORBIDDEN_FIELDS or "full_persona" in c.lower()]
    # Keep forbidden columns out of the persona payload used as model input.
    allowed = [c for c in df.columns if c == "pid" or c in PERSONA_ALLOWED_FIELDS]
    out = df[allowed].copy()
    out.attrs["dropped_forbidden_columns"] = forbidden
    out.attrs["source_columns"] = list(df.columns)
    return out


def persona_hashes(df: pd.DataFrame) -> dict:
    rec = {}
    for field in PERSONA_ALLOWED_FIELDS:
        if field in df.columns:
            rec[f"{field}_sha256"] = sha256_text("\n".join(df[field].fillna("").astype(str)))
    rec["n"] = int(len(df))
    rec["pid_sha256"] = sha256_pids(df["pid"].tolist())
    return rec


def to_buy_matrix(df: pd.DataFrame, pids: list[int], qids: tuple[str, ...] = PRICING_QIDS) -> np.ndarray:
    """Map 1 → buy (1.0), 2 → not buy (0.0). Unknown codes become NaN.

    Columns are the QID9_* slots as stored in the human CSVs (and the
    matching submission matrix). A given QID is a survey slot, not a
    unique product: different people may see different products and
    prices in the same QID column. This keying is the locked protocol
    behavior; the harness does not reindex by product_id or product+tier.
    """
    sub = df.set_index("pid").reindex(pids)
    missing = [q for q in qids if q not in sub.columns]
    if missing:
        raise KeyError(f"missing question columns: {missing[:8]}")
    raw = sub.loc[:, list(qids)].to_numpy()
    out = np.full(raw.shape, np.nan, dtype=float)
    out[raw == BUY_CODE] = 1.0
    out[raw == NOBUY_CODE] = 0.0
    # already 0/1 floats are kept
    is_float_01 = np.isin(raw, [0, 0.0, 1, 1.0]) & ~np.isin(raw, [BUY_CODE, NOBUY_CODE])
    out[is_float_01] = raw[is_float_01].astype(float)
    return out


def b0_frame(df: pd.DataFrame, pids: list[int]) -> pd.DataFrame:
    return df.set_index("pid").reindex(pids).loc[:, list(B0_QIDS)].copy()


def unique_demo_combos(demo: pd.DataFrame) -> int:
    return int(demo.drop_duplicates().shape[0])


@dataclass
class Submission:
    """One system-under-test output. The ruler does not define the method."""

    name: str
    pred: np.ndarray  # n x k, usually buy probabilities or 0/1
    pred_derandomized: np.ndarray | None = None
    condition: str = "B1"  # B0, B1, D0, or a registered variant
    prompt_text: str | None = None
    prompt_sha256: str | None = None
    model: str | None = None
    call_date: str | None = None
    temperature: float | None = None
    seeds: list[int] | None = None
    metadata: dict = field(default_factory=dict)

    @classmethod
    def from_json(cls, path: Path, pids: list[int], qids: tuple[str, ...] = PRICING_QIDS) -> "Submission":
        obj = json.loads(Path(path).read_text())
        return cls.from_obj(obj, pids, qids, source=str(path))

    @classmethod
    def from_obj(cls, obj: Mapping[str, Any], pids: list[int], qids: tuple[str, ...], source: str = "") -> "Submission":
        name = str(obj.get("name") or obj.get("condition") or Path(source).stem or "submission")
        matrix = obj.get("answers") or obj.get("matrix") or obj.get("pred")
        if matrix is None and "records" in obj:
            matrix = _records_to_matrix(obj["records"], pids, qids)
        if matrix is None:
            raise ValueError("submission must include answers / matrix / pred / records")
        pred = np.asarray(matrix, dtype=float)
        if pred.shape[0] != len(pids):
            raise ValueError(f"submission has {pred.shape[0]} rows, expected {len(pids)} pids")
        der = obj.get("pred_derandomized") or obj.get("answers_derandomized")
        der_arr = np.asarray(der, dtype=float) if der is not None else None
        prompt = obj.get("prompt_text") or obj.get("prompt")
        return cls(
            name=name,
            pred=pred,
            pred_derandomized=der_arr,
            condition=str(obj.get("condition") or "B1"),
            prompt_text=prompt,
            prompt_sha256=sha256_text(prompt) if isinstance(prompt, str) else obj.get("prompt_sha256"),
            model=obj.get("model") or obj.get("model_version"),
            call_date=obj.get("call_date") or obj.get("date"),
            temperature=obj.get("temperature"),
            seeds=list(obj.get("seeds") or obj.get("seed_list") or []),
            metadata={k: obj.get(k) for k in ("notes", "arm", "table_tag") if k in obj},
        )


def _records_to_matrix(records: list[dict], pids: list[int], qids: tuple[str, ...]) -> np.ndarray:
    by = {}
    for rec in records:
        pid = int(rec.get("pid", rec.get("subject_id")))
        qid = str(rec.get("qid") or rec.get("question_id"))
        ans = rec.get("buy", rec.get("answer", rec.get("value")))
        by.setdefault(pid, {})[qid] = ans
    out = np.full((len(pids), len(qids)), np.nan, dtype=float)
    for i, pid in enumerate(pids):
        row = by.get(int(pid), {})
        for j, q in enumerate(qids):
            if q in row:
                v = row[q]
                if v in (True, 1, 1.0, "1", "buy", "Yes"):
                    out[i, j] = 1.0
                elif v in (False, 0, 0.0, 2, 2.0, "0", "2", "nobuy", "No"):
                    out[i, j] = 0.0
                else:
                    out[i, j] = float(v)
    return out


def load_responses_jsonl(
    path: Path,
    pids: list[int],
    qids: tuple[str, ...] = PRICING_QIDS,
    *,
    buy_field: str = "buy",
) -> np.ndarray:
    """Load a simulate.py responses.jsonl into an n x 40 buy matrix.

    Rows follow the given pid order; columns follow qids (default
    PRICING_QIDS). Records are matched by question_id / qid string,
    which is a QID slot, not a product_id.
    """
    by: dict[int, dict[str, float]] = {}
    with Path(path).open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            pid = int(rec.get("subject_id") or rec.get("pid"))
            qid = str(rec.get("question_id") or rec.get("qid"))
            buy = rec.get(buy_field)
            if buy is None and "parsed" in rec:
                buy = rec["parsed"].get("buy") if isinstance(rec["parsed"], dict) else None
            if buy is None:
                continue
            by.setdefault(pid, {})[qid] = 1.0 if buy in (True, 1, "1", "buy") else 0.0
    out = np.full((len(pids), len(qids)), np.nan, dtype=float)
    for i, pid in enumerate(pids):
        row = by.get(int(pid), {})
        for j, q in enumerate(qids):
            if q in row:
                out[i, j] = row[q]
    return out
