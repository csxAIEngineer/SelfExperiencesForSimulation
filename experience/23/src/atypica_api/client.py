# -*- coding: utf-8 -*-
"""Minimal Atypica Simulation API client (stdlib only).

Spec: https://atypica.ai/docs/simulation  (fetched 2026-12-06)
POST /v1/simulation/responses  -> moderated session; caller keeps `items`,
appends `output` each turn, repeats until stop_reason == "end_simulation".
Key env var: ATYPICA_API_KEY (Bearer). Model: atypica-persona-1.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

BASE_URL = os.environ.get("ATYPICA_BASE_URL", "https://atypica.ai")
MODEL = "atypica-persona-1"


class AtypicaError(RuntimeError):
    pass


def api_key(env_path: Path | None = None) -> str:
    key = os.environ.get("ATYPICA_API_KEY", "")
    if not key and env_path is not None and env_path.is_file():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("ATYPICA_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    if not key:
        raise AtypicaError("ATYPICA_API_KEY is not set")
    return key


def simulation_turn(payload: dict, *, key: str, timeout: float = 300, retries: int = 4) -> dict:
    """One moderator turn. Returns the parsed response body."""
    body = json.dumps(payload).encode("utf-8")
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(
            BASE_URL + "/v1/simulation/responses", data=body,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "ignore")[:400]
            if exc.code in (500, 503):
                last = AtypicaError(f"HTTP {exc.code}: {detail}")
                time.sleep(min(30, 2 ** attempt))
                continue
            raise AtypicaError(f"HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = AtypicaError(f"{type(exc).__name__}: {exc}")
            time.sleep(min(30, 2 ** attempt))
    raise last or AtypicaError("unknown failure")


def persona_turn(payload: dict, *, key: str, timeout: float = 300, retries: int = 4) -> dict:
    """One Persona API request (no moderator). Same retry policy as simulation_turn."""
    body = json.dumps(payload).encode("utf-8")
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(
            BASE_URL + "/v1/persona/responses", data=body,
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "ignore")[:400]
            if exc.code in (500, 503):
                last = AtypicaError(f"HTTP {exc.code}: {detail}")
                time.sleep(min(30, 2 ** attempt))
                continue
            raise AtypicaError(f"HTTP {exc.code}: {detail}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = AtypicaError(f"{type(exc).__name__}: {exc}")
            time.sleep(min(30, 2 ** attempt))
    raise last or AtypicaError("unknown failure")


def run_session(*, profile_personas, goal, guide, tools, opening_stimulus,
                key: str, max_turns: int = 14, on_item=None) -> tuple[list, list, dict]:
    """Drive an interview to completion. Returns (items, ratings, usage_total).

    ratings = list of {persona, item_id, score} taken from `rate` actions.
    """
    items = [{"type": "stimulus", "content": opening_stimulus}]
    ratings = []
    usage = {"input_tokens": 0, "output_tokens": 0, "cost": 0.0, "turns": 0}
    for _ in range(max_turns):
        payload = {"model": MODEL, "format": "interview", "goal": goal,
                   "guide": guide, "personas": profile_personas,
                   "tools": tools, "items": items}
        resp = simulation_turn(payload, key=key)
        usage["turns"] += 1
        u = resp.get("usage") or {}
        usage["input_tokens"] += int(u.get("input_tokens") or 0)
        usage["output_tokens"] += int(u.get("output_tokens") or 0)
        usage["cost"] += float(u.get("cost") or 0.0)
        out = resp.get("output") or []
        for it in out:
            if on_item:
                on_item(it)
            if it.get("type") == "action" and it.get("name") == "rate":
                args = it.get("arguments") or {}
                ratings.append({"persona": it.get("persona"),
                                "item_id": args.get("item_id"),
                                "score": args.get("score")})
        items.extend(out)
        stop = resp.get("stop_reason")
        if stop == "action":
            act = out[-1]
            items.append({"type": "action_result", "action_id": act["id"],
                          "content": "Recorded. Please continue with the next statement."})
            continue
        if stop in ("end_simulation", "refusal"):
            break
        # end_turn / max_items: in the Simulation API the moderator speaks next turn
    return items, ratings, usage