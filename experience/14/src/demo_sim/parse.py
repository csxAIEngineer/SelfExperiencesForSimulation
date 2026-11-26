"""Parse model JSON and validate answers against original options or ranges."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

from .constants import PRICING_ALIASES, PRICING_BLOCK, PRICING_NO, PRICING_YES


def parse_object(raw: str) -> tuple[dict[str, Any] | None, str | None]:
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:].strip()
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return None, "model reply does not contain a JSON object"
    try:
        payload = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return None, "model reply contains malformed JSON"
    if not isinstance(payload, dict):
        return None, "model reply JSON must be an object"
    return payload, None


def _as_answer_list(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip() != ""]
    if isinstance(value, str):
        text = value.strip()
        if text.startswith("[") and text.endswith("]"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip() != ""]
            except json.JSONDecodeError:
                pass
        return [text] if text else []
    return [str(value).strip()] if str(value).strip() else []


def _match_option(answer: str, options: Sequence[str], *, pricing: bool) -> tuple[str | None, str | None]:
    stripped = answer.strip()
    if not stripped:
        return None, "empty answer"
    for option in options:
        if stripped == option:
            return option, None
    lowered = {option.lower(): option for option in options}
    if stripped.lower() in lowered:
        return lowered[stripped.lower()], None
    # 1-based position, only if unambiguous.
    if re.fullmatch(r"\d+", stripped):
        position = int(stripped)
        if 1 <= position <= len(options):
            return options[position - 1], None
    if pricing:
        alias = PRICING_ALIASES.get(stripped.lower())
        if alias in options:
            return alias, None
        # Official short forms already covered; also accept the two canonical sentences' tails.
        if "would not purchase" in stripped.lower() and PRICING_NO in options:
            return PRICING_NO, None
        if "would purchase" in stripped.lower() and PRICING_YES in options:
            return PRICING_YES, None
    return None, "answer is not an official option"


def _match_slider(answer: str, range_spec: Mapping[str, Any] | None) -> tuple[str | None, str | None]:
    text = answer.strip()
    if not text:
        return None, "empty answer"
    try:
        number = float(text.rstrip("%"))
    except ValueError:
        return None, "answer is not a number"
    if range_spec:
        lo = range_spec.get("Min")
        hi = range_spec.get("Max")
        if lo is not None and number < float(lo):
            return None, f"answer {number} is below {lo}"
        if hi is not None and number > float(hi):
            return None, f"answer {number} is above {hi}"
    if number.is_integer():
        return str(int(number)), None
    return str(number), None


def normalize_item_answer(item: Mapping[str, Any], raw_value: object) -> dict[str, Any]:
    kind = str(item["kind"])
    forced = str(item.get("force_response") or "ON") != "OFF"
    values = _as_answer_list(raw_value)
    error: str | None = None
    normalized: Any = None
    if kind == "mc_multi":
        options = list(item.get("options") or [])
        matched: list[str] = []
        seen: set[str] = set()
        for value in values:
            option, opt_error = _match_option(value, options, pricing=False)
            if opt_error or option is None:
                error = opt_error or "answer is not an official option"
                break
            if option in seen:
                continue
            seen.add(option)
            matched.append(option)
        if error is None:
            normalized = matched
    elif kind in {"mc_single", "matrix_row"}:
        options = list(item.get("options") or item.get("scale") or [])
        if not values:
            error = "empty answer" if forced else None
            normalized = None if forced else ""
        elif len(values) > 1:
            error = "single-choice item received multiple answers"
        else:
            option, opt_error = _match_option(
                values[0],
                options,
                pricing=item.get("block") == PRICING_BLOCK,
            )
            if opt_error:
                error = opt_error
            else:
                normalized = option
    elif kind == "slider":
        if not values:
            error = "empty answer" if forced else None
            normalized = None if forced else ""
        else:
            normalized, error = _match_slider(values[0], item.get("range"))
    else:
        text = "" if raw_value is None else str(raw_value).strip()
        if not text:
            error = "empty answer" if forced else None
            normalized = "" if not forced else None
        else:
            normalized = text
    csv_values: dict[str, object] = {}
    if error is None:
        if kind == "mc_multi":
            selected = set(normalized or [])
            options = list(item.get("options") or [])
            columns = list(item.get("csv_columns") or [])
            for index, column in enumerate(columns):
                option = options[index] if index < len(options) else None
                csv_values[column] = option if option in selected else None
        else:
            columns = list(item.get("csv_columns") or [item["item_id"]])
            if len(columns) == 1:
                csv_values[columns[0]] = normalized
    return {
        "raw_answer": raw_value if raw_value is None or isinstance(raw_value, (str, int, float, list)) else str(raw_value),
        "normalized_answer": normalized,
        "parse_error": error,
        "csv_values": csv_values,
    }


def parse_batch(raw: str, items: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    parsed, error = parse_object(raw)
    by_id: dict[str, object] = {}
    if error is None and parsed is not None:
        answers = parsed.get("answers")
        if not isinstance(answers, list):
            error = "model reply has no answers list"
        else:
            for entry in answers:
                if not isinstance(entry, dict) or "question_id" not in entry:
                    continue
                by_id[str(entry["question_id"])] = entry.get("answer")
    rows: list[dict[str, Any]] = []
    for item in items:
        item_id = str(item["item_id"])
        if error is not None:
            rows.append(
                {
                    "item_id": item_id,
                    "raw_answer": None,
                    "normalized_answer": None,
                    "parse_error": error if item_id in by_id or error != "missing answer" else error,
                    "csv_values": {},
                }
            )
            if error.startswith("model reply"):
                rows[-1]["parse_error"] = error
            continue
        if item_id not in by_id:
            rows.append(
                {
                    "item_id": item_id,
                    "raw_answer": None,
                    "normalized_answer": None,
                    "parse_error": f"missing answer for {item_id}",
                    "csv_values": {},
                }
            )
            continue
        result = normalize_item_answer(item, by_id[item_id])
        result["item_id"] = item_id
        rows.append(result)
    return rows
