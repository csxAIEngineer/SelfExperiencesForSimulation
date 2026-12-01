"""Per-person between-subject assignment from wave4 human response columns."""

from __future__ import annotations

import csv
from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .catalog import csv_columns_for_entry, is_descriptive
from .constants import BETWEEN_SUBJECT_FAMILIES, CORE_WAVE13_BLOCKS, WAVE4_ALWAYS_BLOCKS


class AssignmentError(ValueError):
    """A person cannot be assigned a unique condition in a family."""


def nonempty(value: object) -> bool:
    return value is not None and str(value).strip() != ""


def load_csv_by_pid(path: Path, wanted: set[str]) -> dict[str, dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        found: dict[str, dict[str, str]] = {}
        for row in reader:
            pid = str(row.get("pid") or "").strip()
            if pid in wanted:
                found[pid] = row
    missing = sorted(wanted - set(found))
    if missing:
        raise AssignmentError(f"{path} is missing pids: {missing[:5]}")
    return found


def block_columns(catalog: Sequence[Mapping[str, Any]]) -> dict[str, list[str]]:
    mapping: dict[str, list[str]] = defaultdict(list)
    for entry in catalog:
        if is_descriptive(entry):
            continue
        block = str(entry["BlockName"])
        for column in csv_columns_for_entry(entry):
            if column not in mapping[block]:
                mapping[block].append(column)
    return dict(mapping)


def assigned_blocks_for_person(
    pid: str,
    wave4_row: Mapping[str, str],
    columns_by_block: Mapping[str, Sequence[str]],
) -> list[str]:
    assigned: list[str] = []
    for block in CORE_WAVE13_BLOCKS | WAVE4_ALWAYS_BLOCKS:
        assigned.append(block)
    for family, members in BETWEEN_SUBJECT_FAMILIES.items():
        hits = []
        for block in members:
            cols = columns_by_block.get(block) or []
            if any(nonempty(wave4_row.get(col, "")) for col in cols):
                hits.append(block)
        if len(hits) != 1:
            raise AssignmentError(f"pid {pid} family {family} assigned {hits}")
        assigned.append(hits[0])
    return assigned


def assign_all(
    subject_ids: Sequence[str],
    catalog: Sequence[Mapping[str, Any]],
    wave4_rows: Mapping[str, Mapping[str, str]],
) -> dict[str, list[str]]:
    columns = block_columns(catalog)
    return {
        pid: assigned_blocks_for_person(pid, wave4_rows[pid], columns)
        for pid in subject_ids
    }
