"""Persona card plus batch questions. Human answers stay out of the prompt."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from .constants import SYSTEM_PROMPT
from .stimuli import render_batch_questions


def build_messages(card_text: str, items: Sequence[Mapping[object, object]]) -> list[dict[str, str]]:
    if not str(card_text).strip():
        raise ValueError("persona card text is empty")
    questions = render_batch_questions(items)
    if not questions:
        raise ValueError("a simulation request needs at least one question")
    lines = ["## Persona", str(card_text).rstrip(), "", "## Questions"]
    seen: set[str] = set()
    for question_id, body in questions:
        if not question_id or question_id in seen:
            raise ValueError(f"duplicate or empty question_id: {question_id!r}")
        seen.add(question_id)
        if not body.strip():
            raise ValueError(f"{question_id} prompt is empty")
        lines.extend((f"question_id: {question_id}", body.rstrip(), ""))
    user = "\n".join(lines).rstrip() + "\n"
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]
