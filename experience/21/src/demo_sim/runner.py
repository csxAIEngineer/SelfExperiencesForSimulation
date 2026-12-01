"""CR API runner with resume, cache, retry limits, and isolated outputs."""

from __future__ import annotations

import json
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from .cache import cache_key, read_cache, write_cache
from .constants import OFFICIAL_MODELS, PAUSED_MODELS, UNAUTHORIZED_MODELS
from .hashes import sha256_json, sha256_text
from .parse import parse_batch
from .prompt import build_messages


class RunnerError(ValueError):
    """The run cannot proceed without inventing a model, path, or setting."""


def _usage_from_raw(raw: object) -> dict[str, Any] | None:
    if not isinstance(raw, Mapping):
        return None
    usage = raw.get("usage")
    if not isinstance(usage, Mapping):
        return None
    kept = {}
    for key in ("prompt_tokens", "completion_tokens", "total_tokens", "input_tokens", "output_tokens"):
        if key in usage:
            kept[key] = usage[key]
    return kept or None


def _cost_from_raw(raw: object) -> object | None:
    if not isinstance(raw, Mapping):
        return None
    for key in ("cost", "usage_cost", "price"):
        if key in raw:
            return raw[key]
    usage = raw.get("usage")
    if isinstance(usage, Mapping) and "cost" in usage:
        return usage["cost"]
    return None


class QwenError(RuntimeError):
    pass


class _QwenAdapter:
    """CRClient-shaped adapter over qwen_api.client (Token Plan prod)."""

    def chat(self, messages, *, model, temperature, timeout):
        from types import SimpleNamespace
        from qwen_api.client import chat_payload as _qpayload
        try:
            payload = _qpayload(messages, model=model, temperature=temperature, timeout=timeout)
        except Exception as exc:
            raise QwenError(str(exc) or type(exc).__name__) from exc
        return SimpleNamespace(content=payload["choices"][0]["message"]["content"], raw=payload)


def load_cr_client(ai_agent_root: Path, env_path: Path, provider: str = "cr"):
    if provider == "qwen":
        return _QwenAdapter(), QwenError, {"qwen3.6-flash", "qwen4-max"}
    root = Path(ai_agent_root)
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        from cr_api import CRClient, CRError
        from cr_api.client import TEXT_MODELS
    except ImportError as exc:  # pragma: no cover
        raise RunnerError(f"cannot import cr_api from {root}") from exc
    known = {model for family in TEXT_MODELS.values() for model in family}
    client = CRClient(env_path=str(env_path))
    return client, CRError, known


def validate_model(model: str, known: set[str], provider: str = "cr") -> None:
    if provider == "qwen":
        if model not in known:
            raise RunnerError(f"{model} is not an authorized qwen model")
        return
    if model in PAUSED_MODELS:
        raise RunnerError(f"{model} is paused and will not be called")
    if model in UNAUTHORIZED_MODELS:
        raise RunnerError(f"{model} is not authorized for this run")
    if model not in known:
        raise RunnerError(f"{model} is not in cr_api.TEXT_MODELS; refusing to invent a model id")
    official = {item["id"] for item in OFFICIAL_MODELS}
    if model not in official:
        raise RunnerError(f"{model} is not one of the approved 8 official models")


def batch_result_path(model_dir: Path, subject_id: str, batch_id: str) -> Path:
    return model_dir / "batches" / f"{subject_id}__{batch_id}.json"


def load_batch_result(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict) and payload.get("status") in {"ok", "parse_error", "failed"}:
        return payload
    return None


def write_batch_result(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return
    path.write_text(json.dumps(dict(payload), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def append_jsonl(path: Path, row: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(dict(row), ensure_ascii=False, sort_keys=True) + "\n")


def complete_with_retries(
    client: Any,
    messages: list[dict[str, str]],
    *,
    model: str,
    temperature: float,
    timeout: float,
    attempts: int,
    sleep: Callable[[float], None],
    cr_error: type[Exception],
) -> Any:
    last: Exception | None = None
    for index in range(attempts):
        try:
            return client.chat(
                messages,
                model=model,
                temperature=temperature,
                timeout=timeout,
            )
        except cr_error as exc:
            last = exc
            message = str(exc)
            retryable = ("网络错误" in message or "timeout" in message.lower() or "timed out" in message.lower()
                     or "remote end" in message.lower() or "connection" in message.lower())
            if (not retryable) or index + 1 == attempts:
                raise
            sleep(0.5 * (2**index))
    assert last is not None
    raise last


def run_batch(
    *,
    client: Any | None,
    cr_error: type[Exception] | None,
    person: Mapping[str, Any],
    batch: Mapping[str, Any],
    model: str,
    temperature: float,
    cache_dir: Path,
    model_dir: Path,
    timeout: float,
    attempts: int,
    parse_retries: int,
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    subject_id = str(person["subject_id"])
    batch_id = str(batch["batch_id"])
    existing = load_batch_result(batch_result_path(model_dir, subject_id, batch_id))
    if existing is not None:
        return existing
    messages = build_messages(str(person["card_text"]), batch["items"])
    key = cache_key(messages, model=model, temperature=temperature, reasoning_effort=None)
    cached = read_cache(cache_dir, key)
    raw = None
    from_cache = False
    usage = None
    cost = None
    api_model = None
    n_api_calls = 0
    if cached is not None:
        raw = str(cached["content"])
        from_cache = True
        usage = cached.get("usage")
        cost = cached.get("cost")
        api_model = cached.get("api_model")
    else:
        if client is None or cr_error is None:
            raise RunnerError("CR client is required for an uncached batch")
        tries = attempts
        last_raw = ""
        last_error = None
        # One extra parse retry at most, still bound by parse_retries.
        remaining_parse = max(0, int(parse_retries))
        while True:
            result = complete_with_retries(
                client,
                messages,
                model=model,
                temperature=temperature,
                timeout=timeout,
                attempts=tries,
                sleep=sleep,
                cr_error=cr_error,
            )
            n_api_calls += 1
            last_raw = str(result.content or "")
            usage = _usage_from_raw(getattr(result, "raw", None))
            cost = _cost_from_raw(getattr(result, "raw", None))
            api_model = getattr(result, "model", None)
            parsed_rows = parse_batch(last_raw, batch["items"])
            structural = any(
                row.get("parse_error")
                and str(row["parse_error"]).startswith("model reply")
                for row in parsed_rows
            )
            if structural and remaining_parse > 0:
                remaining_parse -= 1
                last_error = "malformed JSON"
                sleep(0.5)
                continue
            raw = last_raw
            break
        write_cache(
            cache_dir,
            key,
            {
                "content": raw,
                "model": model,
                "temperature": temperature,
                "usage": usage,
                "cost": cost,
                "api_model": api_model,
            },
        )
    rows = parse_batch(str(raw), batch["items"])
    status = "ok" if all(row.get("parse_error") is None for row in rows) else "parse_error"
    payload = {
        "status": status,
        "subject_id": subject_id,
        "batch_id": batch_id,
        "model": model,
        "temperature": temperature,
        "reasoning_effort": "omitted",
        "cache_key": key,
        "from_cache": from_cache,
        "n_api_calls": n_api_calls,
        "usage": usage,
        "cost": cost,
        "api_model": api_model,
        "prompt_sha256": sha256_json(messages),
        "raw_sha256": sha256_text(str(raw)),
        "n_items": len(batch["items"]),
        "item_ids": [item["item_id"] for item in batch["items"]],
        "rows": rows,
    }
    write_batch_result(batch_result_path(model_dir, subject_id, batch_id), payload)
    return load_batch_result(batch_result_path(model_dir, subject_id, batch_id)) or payload


def compile_responses(model_dir: Path, plan: Mapping[str, Any], model: str) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    people_ok = 0
    people_error = 0
    usage_totals = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0, "n_usage_batches": 0, "cost_sum": 0, "n_cost_batches": 0}
    for person in plan["people"]:
        sid = person["subject_id"]
        person_errors = 0
        for batch in person["batches"]:
            result = load_batch_result(batch_result_path(model_dir, sid, batch["batch_id"]))
            if result is None:
                person_errors += len(batch["items"])
                errors.append({"subject_id": sid, "batch_id": batch["batch_id"], "error": "missing batch result"})
                continue
            if result.get("usage"):
                usage = result["usage"]
                for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
                    if isinstance(usage.get(key), int):
                        usage_totals[key] += usage[key]
                usage_totals["n_usage_batches"] += 1
            if result.get("cost") is not None:
                try:
                    usage_totals["cost_sum"] += float(result["cost"])
                    usage_totals["n_cost_batches"] += 1
                except (TypeError, ValueError):
                    pass
            by_id = {row["item_id"]: row for row in result.get("rows") or []}
            for item in batch["items"]:
                parsed = by_id.get(item["item_id"]) or {
                    "item_id": item["item_id"],
                    "raw_answer": None,
                    "normalized_answer": None,
                    "parse_error": "missing parsed row",
                    "csv_values": {},
                }
                if parsed.get("parse_error"):
                    person_errors += 1
                    errors.append(
                        {
                            "subject_id": sid,
                            "batch_id": batch["batch_id"],
                            "item_id": item["item_id"],
                            "parse_error": parsed.get("parse_error"),
                        }
                    )
                rows.append(
                    {
                        "dataset": "twin2k_500",
                        "model": model,
                        "subject_id": sid,
                        "batch_id": batch["batch_id"],
                        "item_id": item["item_id"],
                        "parent_qid": item["parent_qid"],
                        "block": item["block"],
                        "kind": item["kind"],
                        "wave_source": item["wave_source"],
                        "answer": parsed.get("normalized_answer"),
                        "raw_answer": parsed.get("raw_answer"),
                        "parse_error": parsed.get("parse_error"),
                        "csv_values": parsed.get("csv_values") or {},
                        "csv_columns": item["csv_columns"],
                    }
                )
        if person_errors:
            people_error += 1
        else:
            people_ok += 1
    responses_path = model_dir / "responses.jsonl"
    errors_path = model_dir / "errors.jsonl"
    tmp_responses = model_dir / "responses.jsonl.tmp"
    with tmp_responses.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    tmp_responses.replace(responses_path)
    with errors_path.open("w", encoding="utf-8") as handle:
        for row in errors:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    return {
        "n_rows": len(rows),
        "n_error_rows": len(errors),
        "n_people_complete_ok": people_ok,
        "n_people_with_errors_or_missing": people_error,
        "usage": usage_totals,
        "responses": str(responses_path),
        "errors": str(errors_path),
    }


def run_model(
    plan: Mapping[str, Any],
    *,
    model: str,
    temperature: float,
    output_root: Path,
    ai_agent_root: Path,
    env_path: Path,
    timeout: float = 300,
    attempts: int = 3,
    parse_retries: int = 1,
    sleep_seconds: float = 1.0,
    subject_ids: Sequence[str] | None = None,
    dry_run: bool = False,
    sleep: Callable[[float], None] = time.sleep,
    client: Any | None = None,
    provider: str = "cr",
    workers: int = 1,
) -> dict[str, Any]:
    if dry_run:
        client = None
        cr_error = None
        known = {item["id"] for item in OFFICIAL_MODELS}
    else:
        if client is None:
            client, cr_error, known = load_cr_client(ai_agent_root, env_path, provider)
        else:
            _, cr_error, known = load_cr_client(ai_agent_root, env_path, provider)
    validate_model(model, known, provider)
    model_dir = output_root / model
    cache_dir = output_root / "cache" / model
    model_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    wanted = list(subject_ids) if subject_ids is not None else list(plan["subject_ids"])
    by_id = {person["subject_id"]: person for person in plan["people"]}
    progress_path = model_dir / "progress.json"
    started = time.time()
    completed_batches = 0
    cache_hits = 0
    api_calls = 0
    import threading
    from concurrent.futures import ThreadPoolExecutor
    lock = threading.Lock()
    tasks = [(sid, batch) for sid in wanted for batch in by_id[sid]["batches"]]

    def _one(task):
        nonlocal completed_batches, cache_hits, api_calls
        sid, batch = task
        person = by_id[sid]
        if dry_run:
            messages = build_messages(str(person["card_text"]), batch["items"])
            key = cache_key(messages, model=model, temperature=temperature)
            with lock:
                completed_batches += 1
            return
        result = run_batch(
            client=client,
            cr_error=cr_error,
            person=person,
            batch=batch,
            model=model,
            temperature=temperature,
            cache_dir=cache_dir,
            model_dir=model_dir,
            timeout=timeout,
            attempts=attempts,
            parse_retries=parse_retries,
            sleep=sleep,
        )
        with lock:
            completed_batches += 1
            if result.get("from_cache"):
                cache_hits += 1
            api_calls += int(result.get("n_api_calls") or 0)
            progress = {
                "model": model,
                "temperature": temperature,
                "last_subject_id": sid,
                "last_batch_id": batch["batch_id"],
                "completed_batches": completed_batches,
                "cache_hits": cache_hits,
                "api_calls": api_calls,
                "elapsed_seconds": round(time.time() - started, 2),
            }
            progress_path.write_text(json.dumps(progress, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if sleep_seconds and not result.get("from_cache") and result.get("n_api_calls"):
            sleep(sleep_seconds)

    if workers > 1 and not dry_run:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            list(ex.map(_one, tasks))
    else:
        for task in tasks:
            _one(task)
    compiled = compile_responses(model_dir, {"people": [by_id[sid] for sid in wanted], "subject_ids": wanted}, model)
    manifest = {
        "dataset": "twin2k_500",
        "model": model,
        "temperature": temperature,
        "reasoning_effort": "omitted",
        "provider": provider,
        "n_subjects": len(wanted),
        "subject_ids": wanted,
        "plan_sha256": plan.get("hashes", {}).get("plan_sha256"),
        "sample_sha256": plan.get("hashes", {}).get("sample_sha256"),
        "cards_sha256": plan.get("hashes", {}).get("cards_sha256"),
        "outcomes_sha256": plan.get("hashes", {}).get("outcomes_sha256"),
        "catalog_sha256": plan.get("hashes", {}).get("catalog_sha256"),
        "dry_run": dry_run,
        "completed_batches": completed_batches,
        "cache_hits": cache_hits,
        "api_calls": api_calls,
        **compiled,
    }
    manifest_path = model_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest
