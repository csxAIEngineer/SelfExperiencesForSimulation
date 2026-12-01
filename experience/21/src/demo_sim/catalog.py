"""Load the Twin2K question catalog and classify entries."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .constants import (
    BLOCK_TO_FAMILY,
    CORE_WAVE13_BLOCKS,
    DEMOGRAPHICS_BLOCK,
    PRICING_BLOCK,
    WAVE4_ALWAYS_BLOCKS,
)


class CatalogError(ValueError):
    """The catalog cannot be used as written."""


def load_catalog(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list) or not payload:
        raise CatalogError("question catalog must be a non-empty list")
    for index, entry in enumerate(payload):
        if not isinstance(entry, dict) or not entry.get("QuestionID"):
            raise CatalogError(f"catalog entry {index} is missing QuestionID")
        if "BlockName" not in entry or "QuestionType" not in entry:
            raise CatalogError(f"{entry.get('QuestionID')} is missing BlockName or QuestionType")
    return payload


def selector(entry: Mapping[str, Any]) -> str | None:
    settings = entry.get("Settings") if isinstance(entry.get("Settings"), Mapping) else {}
    value = settings.get("Selector")
    return str(value) if value else None


def force_response(entry: Mapping[str, Any]) -> str:
    settings = entry.get("Settings") if isinstance(entry.get("Settings"), Mapping) else {}
    value = settings.get("ForceResponse")
    return str(value) if value else "MISSING"


def is_descriptive(entry: Mapping[str, Any]) -> bool:
    return bool(entry.get("is_descriptive")) or str(entry.get("QuestionType") or "") == "DB"


def wave_source(block: str) -> str:
    if block in CORE_WAVE13_BLOCKS:
        return "wave1_3"
    if block == DEMOGRAPHICS_BLOCK:
        return "demographics"
    if block in WAVE4_ALWAYS_BLOCKS or block in BLOCK_TO_FAMILY:
        return "wave4"
    if block.startswith("Economic preferences"):
        return "wave1_3" if block in CORE_WAVE13_BLOCKS else "instruction"
    return "unknown"


def item_ids_for_entry(entry: Mapping[str, Any]) -> list[str]:
    """Stable asked-item ids. MAVR/MAHR stay one item; matrix/slider/form expand."""
    question_id = str(entry["QuestionID"])
    typ = str(entry["QuestionType"])
    sel = selector(entry)
    if typ == "Matrix":
        rows = list(entry.get("RowsID") or [])
        if rows:
            return [f"{question_id}_{row_id}" for row_id in rows]
        cols = csv_columns_for_entry(entry)
        if not cols:
            raise CatalogError(f"{question_id} matrix has no RowsID or csv_columns")
        return [str(col) for col in cols]
    if typ == "Slider":
        statements = list(entry.get("StatementsID") or [])
        if len(statements) <= 1:
            cols = list(entry.get("csv_columns") or [question_id])
            return [str(cols[0])]
        return [f"{question_id}_{sid}" for sid in statements]
    if typ == "TE" and sel == "FORM":
        rows = list(entry.get("RowsID") or [])
        if rows:
            return [f"{question_id}_{row_id}" for row_id in rows]
        cols = csv_columns_for_entry(entry)
        if not cols:
            raise CatalogError(f"{question_id} TE FORM has no RowsID or csv_columns")
        return [str(col) for col in cols]
    if typ == "MC" and sel in {"MAVR", "MAHR"}:
        return [question_id]
    if typ == "TE":
        cols = list(entry.get("csv_columns") or [f"{question_id}_TEXT"])
        if len(cols) != 1:
            raise CatalogError(f"{question_id} TE expected one csv column, got {cols}")
        return [str(cols[0])]
    cols = list(entry.get("csv_columns") or [question_id])
    if typ == "MC" and sel in {"SAVR", "SAHR"} and len(cols) == 1:
        return [str(cols[0])]
    if typ == "MC" and len(cols) == 1:
        return [str(cols[0])]
    raise CatalogError(f"{question_id} type {typ}/{sel} is not supported")


def csv_columns_for_entry(entry: Mapping[str, Any]) -> list[str]:
    return [str(col) for col in (entry.get("csv_columns") or [])]


def csv_columns_for_item(entry: Mapping[str, Any], item_id: str) -> list[str]:
    typ = str(entry["QuestionType"])
    sel = selector(entry)
    if typ == "MC" and sel in {"MAVR", "MAHR"}:
        return csv_columns_for_entry(entry)
    cols = csv_columns_for_entry(entry)
    if item_id in cols:
        return [item_id]
    if typ == "TE" and sel != "FORM" and len(cols) == 1:
        return [cols[0]]
    if typ == "Slider" and len(cols) == 1:
        return [cols[0]]
    # Matrix / slider / form ids are constructed as QID_row and match csv columns.
    if item_id in cols:
        return [item_id]
    raise CatalogError(f"cannot map item {item_id} to csv columns of {entry['QuestionID']}")


def _label_from_ids(item_id: str, question_id: str, labels: list[str], label_ids: list[str], csv_columns: list[str]) -> str | None:
    suffix = item_id[len(question_id) + 1 :] if item_id.startswith(question_id + "_") else None
    if suffix is not None and suffix in label_ids and labels:
        return str(labels[label_ids.index(suffix)])
    if item_id in csv_columns and labels and len(labels) == len(csv_columns):
        return str(labels[csv_columns.index(item_id)])
    return None


def row_label(entry: Mapping[str, Any], item_id: str) -> str | None:
    typ = str(entry["QuestionType"])
    question_id = str(entry["QuestionID"])
    cols = csv_columns_for_entry(entry)
    if typ == "Matrix":
        return _label_from_ids(item_id, question_id, list(entry.get("Rows") or []), list(entry.get("RowsID") or []), cols)
    if typ == "Slider":
        statements = list(entry.get("Statements") or [])
        statement_ids = list(entry.get("StatementsID") or [])
        if len(statements) == 1 and not statement_ids:
            return str(statements[0]) if statements else None
        return _label_from_ids(item_id, question_id, statements, statement_ids, cols)
    if typ == "TE" and selector(entry) == "FORM":
        return _label_from_ids(item_id, question_id, list(entry.get("Rows") or []), list(entry.get("RowsID") or []), cols)
    return None


def blocks_in_catalog(catalog: Sequence[Mapping[str, Any]]) -> list[str]:
    seen: list[str] = []
    for entry in catalog:
        block = str(entry["BlockName"])
        if block not in seen:
            seen.append(block)
    return seen
