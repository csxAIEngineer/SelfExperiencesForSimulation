"""Build original-wording stimuli for each asked item. Human answers stay out."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from .catalog import (
    CatalogError,
    csv_columns_for_item,
    force_response,
    is_descriptive,
    item_ids_for_entry,
    row_label,
    selector,
    wave_source,
)
from .constants import DEMOGRAPHICS_BLOCK, PRICING_BLOCK, PRICING_NO, PRICING_YES


class StimulusError(ValueError):
    """A question cannot be rendered from the catalog or person-specific text."""


def collect_preambles(catalog: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """Map a catalog index of an answerable entry to the latest prior DB in that block."""
    current: dict[str, str] = {}
    preambles: dict[int, str] = {}
    for index, entry in enumerate(catalog):
        block = str(entry["BlockName"])
        if is_descriptive(entry):
            text = str(entry.get("QuestionText") or "").strip()
            current[block] = text
            continue
        if block == DEMOGRAPHICS_BLOCK:
            continue
        preamble = current.get(block) or ""
        preambles[index] = preamble
    return preambles


def kind_for_entry(entry: Mapping[str, Any]) -> str:
    typ = str(entry["QuestionType"])
    sel = selector(entry) or ""
    if typ == "MC" and sel in {"MAVR", "MAHR"}:
        return "mc_multi"
    if typ == "MC":
        return "mc_single"
    if typ == "Matrix":
        return "matrix_row"
    if typ == "Slider":
        return "slider"
    if typ == "TE" and sel == "FORM":
        return "te_form"
    if typ == "TE":
        return "te"
    raise StimulusError(f"{entry.get('QuestionID')} unsupported type {typ}/{sel}")


def format_note(kind: str, *, options: Sequence[str] | None, range_spec: Mapping[str, Any] | None) -> str:
    if kind == "mc_multi":
        return (
            "Select every statement that applies. Put the selected option text in answer "
            "as a JSON array of strings. Use [] if none apply."
        )
    if kind == "mc_single":
        return "Choose one option. Put the exact option text in answer."
    if kind == "matrix_row":
        return "Choose one scale point. Put the exact scale label in answer."
    if kind == "slider":
        bounds = range_spec or {}
        lo = bounds.get("Min")
        hi = bounds.get("Max")
        if lo is not None and hi is not None:
            return f"Put a number from {lo} to {hi} in answer."
        return "Put a number in answer."
    if kind in {"te", "te_form"}:
        return "Put your text or number in answer."
    raise StimulusError(f"unknown kind {kind}")


def build_items_for_entry(
    entry: Mapping[str, Any],
    *,
    catalog_index: int,
    preamble: str,
    pricing_texts: Mapping[str, str] | None = None,
) -> list[dict[str, Any]]:
    if is_descriptive(entry) or str(entry["BlockName"]) == DEMOGRAPHICS_BLOCK:
        return []
    kind = kind_for_entry(entry)
    question_id = str(entry["QuestionID"])
    block = str(entry["BlockName"])
    stem = str(entry.get("QuestionText") or "").strip()
    options = [str(opt) for opt in (entry.get("Options") or [])]
    columns = [str(col) for col in (entry.get("Columns") or [])]
    range_spec = entry.get("Range") if isinstance(entry.get("Range"), Mapping) else None
    items: list[dict[str, Any]] = []
    for item_id in item_ids_for_entry(entry):
        text = stem
        if block == PRICING_BLOCK:
            if not pricing_texts or item_id not in pricing_texts:
                raise StimulusError(f"missing person-specific pricing text for {item_id}")
            text = str(pricing_texts[item_id]).strip()
            if not text:
                raise StimulusError(f"empty person-specific pricing text for {item_id}")
            if not options:
                options = [PRICING_YES, PRICING_NO]
        elif kind in {"mc_single", "mc_multi"} and not text:
            # BDI items have empty stems; options and the DB preamble carry the wording.
            if not options:
                raise StimulusError(f"{item_id} has no question text and no options")
        elif kind in {"te", "te_form", "slider", "matrix_row"} and not text:
            raise StimulusError(f"{item_id} has no question text")
        item = {
            "item_id": item_id,
            "parent_qid": question_id,
            "block": block,
            "kind": kind,
            "question_type": str(entry["QuestionType"]),
            "selector": selector(entry),
            "wave_source": wave_source(block),
            "catalog_index": catalog_index,
            "preamble": preamble,
            "question_text": text,
            "row_label": row_label(entry, item_id),
            "options": options if kind in {"mc_single", "mc_multi"} else None,
            "scale": columns if kind == "matrix_row" else None,
            "range": dict(range_spec) if range_spec else None,
            "csv_columns": csv_columns_for_item(entry, item_id),
            "force_response": force_response(entry),
            "format_note": format_note(kind, options=options, range_spec=range_spec),
            "instrument_key": f"{block}::{question_id}",
        }
        items.append(item)
    return items


def render_item_body(item: Mapping[str, Any], *, include_preamble: bool, include_shared_stem: bool) -> str:
    lines: list[str] = []
    if include_preamble and str(item.get("preamble") or "").strip():
        lines.append("Instruction:")
        lines.append(str(item["preamble"]).rstrip())
        lines.append("")
    kind = str(item["kind"])
    if include_shared_stem and str(item.get("question_text") or "").strip():
        if kind in {"matrix_row", "slider", "te_form"}:
            lines.append(str(item["question_text"]).rstrip())
            lines.append("")
        elif kind in {"mc_single", "mc_multi", "te"}:
            lines.append(str(item["question_text"]).rstrip())
            lines.append("")
    if kind == "matrix_row":
        if item.get("row_label"):
            lines.append(f"Item: {item['row_label']}")
        if item.get("scale"):
            lines.append("Scale: " + " | ".join(str(x) for x in item["scale"]))
    elif kind == "slider":
        if item.get("row_label"):
            lines.append(f"Statement: {item['row_label']}")
        if item.get("range"):
            bounds = item["range"]
            lines.append(f"Range: {bounds.get('Min')} to {bounds.get('Max')}")
    elif kind == "te_form":
        if item.get("row_label"):
            lines.append(f"Field: {item['row_label']}")
    elif kind in {"mc_single", "mc_multi"}:
        if item.get("options"):
            lines.append("Options:")
            for option in item["options"]:
                lines.append(f"- {option}")
    if item.get("format_note"):
        lines.append(str(item["format_note"]))
    body = "\n".join(lines).strip()
    if not body:
        raise StimulusError(f"{item.get('item_id')} rendered an empty stimulus")
    return body


def render_batch_questions(items: Sequence[Mapping[str, Any]]) -> list[tuple[str, str]]:
    """Return (question_id, prompt) pairs, sharing stems within an instrument."""
    rendered: list[tuple[str, str]] = []
    last_preamble: str | None = None
    last_instrument: str | None = None
    last_stem: str | None = None
    for item in items:
        preamble = str(item.get("preamble") or "")
        instrument = str(item.get("instrument_key") or "")
        stem = str(item.get("question_text") or "")
        include_preamble = preamble.strip() != "" and preamble != last_preamble
        include_shared = True
        if instrument == last_instrument and stem == last_stem and item["kind"] in {"matrix_row", "slider", "te_form"}:
            include_shared = False
        body = render_item_body(
            item,
            include_preamble=include_preamble,
            include_shared_stem=include_shared,
        )
        rendered.append((str(item["item_id"]), body))
        if include_preamble:
            last_preamble = preamble
        last_instrument = instrument
        last_stem = stem
    return rendered
