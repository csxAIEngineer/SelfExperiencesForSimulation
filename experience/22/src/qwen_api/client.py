# -*- coding: utf-8 -*-
"""Qwen Token Plan client (spec mirrored from AI/qwen_api/client.py).

Env selection:
  config/qwen.json `env` field ("test" | "prod") takes precedence over QWEN_BASE_URL.
  prod = Token Plan: host https://token-plan.maas.qianwenaiapi.com, key TOKE_PLAN_QWEN_API_KEY
  test = QWEN_API_KEY, host from QWEN_BASE_URL (fallback dashscope compatible-mode).

Chat path defaults to /v1/chat/completions (OpenAI-compatible); override QWEN_CHAT_PATH.
Stdlib only (urllib); retries with backoff; temperature 0 by default.
"""
from __future__ import annotations

import http.client
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

QWEN_ENVS = {
    "prod": "https://token-plan.maas.qianwenaiapi.com",
    "test": os.environ.get("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
}
QWEN_KEY_VARS = {
    "prod": "TOKE_PLAN_QWEN_API_KEY",
    "test": "QWEN_API_KEY",
}


def _config_env() -> str | None:
    p = ROOT / "config" / "qwen.json"
    if p.is_file():
        try:
            return str(json.loads(p.read_text(encoding="utf-8")).get("env") or "") or None
        except (OSError, ValueError):
            return None
    return None


def resolve_qwen_env() -> str:
    env = _config_env() or os.environ.get("QWEN_ENV") or "test"
    if env not in QWEN_ENVS:
        raise ValueError(f"unknown qwen env {env!r}")
    return env


def resolve_qwen_host() -> str:
    env = resolve_qwen_env()
    if env == "test" and os.environ.get("QWEN_BASE_URL"):
        return os.environ["QWEN_BASE_URL"].rstrip("/")
    return QWEN_ENVS[env].rstrip("/")


def qwen_key_var() -> str:
    return QWEN_KEY_VARS[resolve_qwen_env()]


def qwen_api_key() -> str:
    var = qwen_key_var()
    key = os.environ.get(var, "")
    if not key:
        raise RuntimeError(f"{var} is not set (env={resolve_qwen_env()}); cannot call Qwen")
    return key


def chat_payload(messages, model="qwen3.6-flash", temperature=0.0, max_tokens=4096,
                 retries=6, timeout=180):
    """Full response payload (for usage/cost extraction)."""
    return _call(messages, model, temperature, max_tokens, retries, timeout)


def chat(messages, model="qwen3.6-flash", temperature=0.0, max_tokens=4096,
         retries=6, timeout=180):
    return _call(messages, model, temperature, max_tokens, retries, timeout)["choices"][0]["message"]["content"]


def _call(messages, model, temperature, max_tokens, retries, timeout):
    host = resolve_qwen_host()
    path = os.environ.get("QWEN_CHAT_PATH", "/compatible-mode/v1/chat/completions")
    url = host + path
    payload = {"model": model, "messages": messages,
               "temperature": temperature, "max_tokens": max_tokens}
    # qwen4-max defaults thinking ON; disable to match the non-thinking caliber
    # of qwen3.6-flash / experience 14 (verified 2026-12-01 via reasoning_tokens)
    if model.startswith("qwen4"):
        payload["enable_thinking"] = False
    body = json.dumps(payload).encode("utf-8")
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {qwen_api_key()}",
        })
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, urllib.error.HTTPError, KeyError, ValueError, TimeoutError, OSError, http.client.HTTPException) as exc:
            last = exc
            if isinstance(exc, urllib.error.HTTPError) and exc.code in (400, 401, 403, 404):
                raise RuntimeError(f"qwen HTTP {exc.code}: {exc.read().decode('utf-8', 'ignore')[:300]}") from exc
            time.sleep(min(30, 2 ** attempt))
    raise RuntimeError(f"qwen call failed after {retries} retries: {last}")