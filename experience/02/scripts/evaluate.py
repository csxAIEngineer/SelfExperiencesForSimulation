#!/usr/bin/env python3
"""Score local CR simulation responses against held-out human outcomes.

    python3 scripts/evaluate.py

Does not call a model. Writes the report to the path in ``config/evaluate.json``.
That path is under ``outputs/`` and is not committed.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

def _experiment_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _data_root(start: Path) -> Path:
    for p in [start, *start.parents]:
        if (p / "data" / "DATA.md").is_file() or (p / "data" / "locks").is_dir():
            return p
    raise SystemExit("cannot find shared data/ directory (expected the repo root that contains data/)")


ROOT = _experiment_root()  # this experiment folder (experience/NN)
DATA_ROOT = _data_root(ROOT)
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from popbench.evaluate.score import score_run  # noqa: E402


def _resolve_models(config: dict, cli_models: list[str] | None) -> list[str]:
    if cli_models:
        return cli_models
    if config.get("model"):
        return [str(config["model"])]
    if config.get("models"):
        return [str(m) for m in config["models"]]
    official = ROOT / "config" / "official_models.json"
    if official.is_file():
        payload = json.loads(official.read_text(encoding="utf-8"))
        return [str(m["id"]) for m in payload.get("official_eight", [])]
    return []


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Evaluate local simulation responses.")
    parser.add_argument("config", nargs="?", default=str(ROOT / "config" / "evaluate.json"))
    parser.add_argument("--model", action="append", default=None,
                        help="model id(s) to score; repeatable; overrides config model/models")
    parser.add_argument("--responses-dir", default=None,
                        help="override responses_dir, e.g. output/responses (fetched raw mirror)")
    args = parser.parse_args(argv)
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    if args.responses_dir:
        config["responses_dir"] = args.responses_dir
    models = _resolve_models(config, args.model)
    if not models:
        print("error: no model to score; add 'model'/'models' to the config or pass --model <id>",
              file=sys.stderr)
        return 1
    multi = len(models) > 1
    rc = 0
    for model in models:
        cfg = dict(config)
        cfg["model"] = model
        if multi:
            out = Path(str(cfg["output"]))
            cfg["output"] = str(out.with_name(f"{out.stem}__{model}{out.suffix}"))
        try:
            report = score_run(ROOT, cfg)
        except (OSError, ValueError, KeyError) as exc:
            print(f"error[{model}]: {exc}", file=sys.stderr)
            rc = 1
            continue
        if multi:
            ds = report["datasets"].get("twin2k_500", {})
            pp = ds.get("pricing_person") or {}
            micro = (pp.get("individual_accuracy_micro") or {}).get("value")
            tvd = (ds.get("categorical") or {}).get("mean_tvd")
            print(f"{model}: n_scored={ds.get('n_scored')} raw_mean_tvd={tvd} indiv_acc_micro={micro}")
        else:
            print(json.dumps(report, ensure_ascii=False, indent=2))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
