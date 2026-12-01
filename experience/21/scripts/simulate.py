#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Experience 21 full-question simulate (Demographics-only 93, non-demographic items).

Same design as experience 14; provider=qwen (Token Plan prod) via src/qwen_api.
Run from experience/21 root:
    python3 scripts/simulate.py --limit-subjects 5     # pilot
    python3 scripts/simulate.py                        # full 93
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

env = ROOT / ".env"
if env.is_file():
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

from demo_sim.cli import main as _cli_main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(_cli_main(["simulate", "--config", str(ROOT / "config" / "simulate.json"),
                                *sys.argv[1:]]))