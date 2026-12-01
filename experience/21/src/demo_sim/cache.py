"""Request cache keyed by model, parameters, and the complete prompt."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .hashes import sha256_json


def cache_key(
    messages: Sequence[Mapping[str, str]],
    *,
    model: str,
    temperature: float | None,
    reasoning_effort: str | None = None,
) -> str:
    payload: dict[str, Any] = {
        "messages": list(messages),
        "model": model,
        "temperature": temperature,
    }
    if reasoning_effort is not None:
        payload["reasoning_effort"] = reasoning_effort
    return sha256_json(payload)


def cache_path(cache_dir: Path, key: str) -> Path:
    return cache_dir / f"{key}.json"


def read_cache(cache_dir: Path, key: str) -> dict[str, Any] | None:
    path = cache_path(cache_dir, key)
    if not path.is_file():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict) and isinstance(payload.get("content"), str):
        return payload
    return None


def write_cache(cache_dir: Path, key: str, payload: Mapping[str, Any]) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    path = cache_path(cache_dir, key)
    if path.exists():
        # Never overwrite an existing cache file.
        return path
    path.write_text(json.dumps(dict(payload), ensure_ascii=False) + "\n", encoding="utf-8")
    return path
