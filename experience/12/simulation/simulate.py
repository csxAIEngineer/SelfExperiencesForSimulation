#!/usr/bin/env python3
"""Experience 12: P0 probability-arm simulation. Override --arm for oos100 / oos1865 / oos1965 variants.

Thin entry that uses the this experiment's src/popbench and scripts/simulate.py.
Default config is the JSON file in this directory. Requires CR_API_KEY for a live run.
This script has not been re-executed end-to-end in this repo environment.
"""

from __future__ import annotations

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
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from simxp.launch import run_repo_script  # noqa: E402

DEFAULT_CONFIG = HERE / 'config.P0.json'


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    argv = _maybe_inject_config(argv)
    return run_repo_script("simulate.py", argv, root=ROOT)


def _maybe_inject_config(argv: list[str]) -> list[str]:
    if argv and not argv[0].startswith("-") and argv[0].endswith(".json"):
        return argv
    cfg = DEFAULT_CONFIG
    if not cfg.is_file():
        raise SystemExit(f"missing default config: {cfg}")
    return [str(cfg), *argv]


if __name__ == "__main__":
    raise SystemExit(main())
