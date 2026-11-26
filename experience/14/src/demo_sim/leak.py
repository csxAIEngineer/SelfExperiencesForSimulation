"""Leak and contract checks for demographics-only prompts."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from .constants import DEMO_QIDS
from .prompt import build_messages

_QID = re.compile(r"QID\d+")


def card_issues(card: Mapping[str, Any]) -> list[str]:
    issues: list[str] = []
    fields = card.get("basic_info")
    if not isinstance(fields, list) or len(fields) != 14:
        issues.append("card does not have 14 basic_info fields")
        return issues
    qids = [str(field.get("qid")) for field in fields]
    if qids != list(DEMO_QIDS):
        issues.append(f"card qid order is {qids}")
    text = str(card.get("text") or "")
    if _QID.search(text) or "evidence" in text.lower():
        issues.append("card text contains a question id or the word evidence")
    forbidden = ("Childhood:", "Work path:", "Turning point:", "Life history", "tendency")
    for token in forbidden:
        if token.lower() in text.lower():
            issues.append(f"card text contains forbidden token {token!r}")
    return issues


def _human_free_text_leaks(items: Sequence[Mapping[str, Any]], prompt: str) -> list[str]:
    """Flag distinctive free-text human answers if they were copied into the prompt."""
    issues: list[str] = []
    for item in items:
        if item.get("kind") not in {"te", "te_form"}:
            continue
        for value in (item.get("human_answers") or {}).values():
            if not isinstance(value, str):
                continue
            text = value.strip()
            if len(text) < 12:
                continue
            # Short or option-like strings are not distinctive enough.
            if text in prompt and text not in str(item.get("question_text") or "") and text not in str(item.get("preamble") or ""):
                issues.append(f"{item['item_id']} human free text appears in the prompt")
    return issues


def prompt_issues(card_text: str, items: Sequence[Mapping[str, Any]]) -> list[str]:
    messages = build_messages(card_text, items)
    prompt = "\n".join(message["content"] for message in messages)
    issues: list[str] = []
    lowered = prompt.lower()
    for token in ("selectedtext", "answer_position", "human_answers", "\"answers\":"):
        # The system prompt itself contains the JSON schema with an "answers" key.
        if token == "\"answers\":" and token in messages[0]["content"].lower():
            continue
        if token in lowered and token not in messages[0]["content"].lower():
            # Schema word "answers" appears only as the required output shape in the system prompt
            # and in the instruction "Put only the answer in answer." Check for leaked source keys.
            if token in {"selectedtext", "answer_position", "human_answers"}:
                issues.append(f"prompt contains source key {token}")
    issues.extend(_human_free_text_leaks(items, prompt))
    # Never include the audit/human maps in the rendered item body.
    if "human_answers" in prompt:
        issues.append("prompt contains human_answers")
    return issues


def dry_run_plan(plan: Mapping[str, Any]) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    n_prompts = 0
    max_chars = 0
    for person in plan["people"]:
        card_text = person["card_text"]
        if not card_text.strip().endswith("\n") and "\n" not in card_text:
            issues.append({"subject_id": person["subject_id"], "issues": ["card text is not multi-line"]})
        for batch in person["batches"]:
            found = prompt_issues(card_text, batch["items"])
            messages = build_messages(card_text, batch["items"])
            n_prompts += 1
            chars = sum(len(message["content"]) for message in messages)
            if chars > max_chars:
                max_chars = chars
            asked = {item["item_id"] for item in batch["items"]}
            if len(asked) != len(batch["items"]):
                found.append("duplicate item in batch")
            if found:
                issues.append(
                    {
                        "subject_id": person["subject_id"],
                        "batch_id": batch["batch_id"],
                        "issues": found,
                    }
                )
    return {
        "ok": not issues,
        "n_prompts": n_prompts,
        "max_prompt_chars": max_chars,
        "issues": issues[:50],
        "n_issues": len(issues),
    }
