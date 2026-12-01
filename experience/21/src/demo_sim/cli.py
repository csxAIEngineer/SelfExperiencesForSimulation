"""Command-line entry for the demographics-only Twin2K simulation."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .constants import OFFICIAL_MODELS
from .leak import dry_run_plan
from .locks import acquire_model_lock
from .plan import build_plan, write_plan
from .runner import run_model


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_config(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def cmd_build_plan(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    plan = build_plan(config)
    written = write_plan(plan, Path(args.out_dir))
    summary = {
        "n_people": plan["n_people"],
        "n_items_min": plan["n_items_min"],
        "n_items_max": plan["n_items_max"],
        "n_items_values": plan["n_items_values"],
        "n_batches_min": plan["n_batches_min"],
        "n_batches_max": plan["n_batches_max"],
        "hashes": plan["hashes"],
        "written": written,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


def cmd_dry_run(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    plan = build_plan(config)
    write_plan(plan, Path(args.out_dir) / "plan")
    result = dry_run_plan(plan)
    Path(args.out_dir).mkdir(parents=True, exist_ok=True)
    path = Path(args.out_dir) / "dry_run.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "issues"} | {"issues_preview": result["issues"][:10], "written": str(path)}, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


def cmd_simulate(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    plan = build_plan(config)
    write_plan(plan, Path(config["output_dir"]) / "plan")
    models = list(config.get("models") or OFFICIAL_MODELS)
    if args.model:
        models = [item for item in models if item["id"] == args.model]
        if not models:
            print(f"error: model {args.model} is not in the approved config list", file=sys.stderr)
            return 2
    subjects = None
    if args.subjects:
        subjects = [part.strip() for part in args.subjects.split(",") if part.strip()]
    if args.limit_subjects:
        subjects = (subjects or list(plan["subject_ids"]))[: int(args.limit_subjects)]
    manifests = []
    output_root = Path(config["output_dir"])
    for item in models:
        model_id = str(item["id"])
        lock = acquire_model_lock(output_root, model_id)
        try:
            manifest = run_model(
                plan,
                model=model_id,
                temperature=float(item["temperature"]),
                output_root=output_root,
                ai_agent_root=Path(config["ai_agent_root"]),
                env_path=Path(config["env_path"]),
                timeout=float(config.get("timeout") or 300),
                attempts=int(config.get("attempts") or 3),
                parse_retries=int(config.get("parse_retries") or 1),
                sleep_seconds=float(config.get("sleep_seconds") or 1.0),
                subject_ids=subjects,
                dry_run=bool(args.dry_run),
                provider=str(config.get("provider") or "cr"),
                workers=int(config.get("workers") or 1),
            )
        finally:
            lock.close()
        manifests.append({k: v for k, v in manifest.items() if k != "subject_ids"} | {"n_subjects": manifest["n_subjects"]})
        print(json.dumps(manifests[-1], ensure_ascii=False, indent=2), flush=True)
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    config = load_config(Path(args.config))
    output_root = Path(config["output_dir"])
    report_dir = Path(config["report_dir"])
    report_dir.mkdir(parents=True, exist_ok=True)
    models = [item["id"] for item in (config.get("models") or OFFICIAL_MODELS)]
    rows = []
    for model in models:
        manifest_path = output_root / model / "manifest.json"
        if not manifest_path.is_file():
            rows.append({"model": model, "status": "not_started"})
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        rows.append({"model": model, "status": "written", **{k: manifest.get(k) for k in (
            "n_subjects", "n_rows", "n_error_rows", "n_people_complete_ok",
            "n_people_with_errors_or_missing", "api_calls", "cache_hits", "usage", "temperature"
        )}})
    payload = {"models": rows}
    path = report_dir / "run_status.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Demographics-only Twin2K full-catalog simulation")
    default_config = repo_root() / "simulation" / "config.json"
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("build-plan")
    p_plan.add_argument("--config", default=str(default_config))
    p_plan.add_argument("--out-dir", default=str(repo_root() / "outputs" / "demographics-only-93" / "plan"))
    p_plan.set_defaults(func=cmd_build_plan)

    p_dry = sub.add_parser("dry-run")
    p_dry.add_argument("--config", default=str(default_config))
    p_dry.add_argument("--out-dir", default=str(repo_root() / "outputs" / "demographics-only-93"))
    p_dry.set_defaults(func=cmd_dry_run)

    p_sim = sub.add_parser("simulate")
    p_sim.add_argument("--config", default=str(default_config))
    p_sim.add_argument("--model", default=None)
    p_sim.add_argument("--subjects", default=None, help="comma-separated subject ids")
    p_sim.add_argument("--limit-subjects", type=int, default=None)
    p_sim.add_argument("--dry-run", action="store_true")
    p_sim.set_defaults(func=cmd_simulate)

    p_rep = sub.add_parser("report")
    p_rep.add_argument("--config", default=str(default_config))
    p_rep.set_defaults(func=cmd_report)

    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
