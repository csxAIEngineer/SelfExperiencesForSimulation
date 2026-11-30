#!/usr/bin/env python3
"""Experience 21 entry: four-dimension Twin-2K benchmark (see benchmark_design.md).

Offline; reads shared data/ + per-experiment output/responses mirrors.
    python3 scripts/evaluate.py [config.json] [--storages exp:storage ...] [--selfcheck]
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bench4.cli import main as _cli_main  # noqa: E402


def main(argv=None):
    return _cli_main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
