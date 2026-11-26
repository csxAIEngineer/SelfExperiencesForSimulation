#!/usr/bin/env python3
"""Experience 14: demographics-only full-catalog simulation.

Uses src/demo_sim and config.example.json in this directory.
Writes under <repo>/outputs/demographics-only-93/ — never to the paused
BenchmarkForSimulation2 run. Requires CR_API_KEY for a live simulate.
This command has not been re-executed end-to-end in this repo environment.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _root() -> Path:
    for p in [HERE, *HERE.parents]:
        if not (p / "persona").is_dir():
            continue
        if (
            (p / "src" / "popbench").is_dir()
            or (p / "src" / "demo_sim").is_dir()
            or (p / "historical" / "popbench_snapshot" / "popbench").is_dir()
        ):
            return p
    raise SystemExit("cannot find this experiment folder")


ROOT = _root()
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from demo_sim.cli import main as _demo_main  # noqa: E402

DEFAULT_CONFIG = HERE / "config.example.json"


def _inject_config(argv: list[str]) -> list[str]:
    if "--config" in argv:
        return argv
    if not DEFAULT_CONFIG.is_file():
        raise SystemExit(f"missing {DEFAULT_CONFIG}")
    # insert after the subcommand if present
    if argv and not argv[0].startswith("-"):
        return [argv[0], "--config", str(DEFAULT_CONFIG), *argv[1:]]
    return ["--config", str(DEFAULT_CONFIG), *argv]


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        raise SystemExit(
            "usage: python3 run.py {build-plan|dry-run|simulate|report} [options]\n"
            "example: python3 run.py dry-run\n"
            "example: python3 run.py simulate --model gemini-3.5-flash-lite --limit-subjects 1"
        )
    return int(_demo_main(_inject_config(argv)) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
