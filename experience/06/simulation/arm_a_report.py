#!/usr/bin/env python3
"""Experience 06: A-arm metrics, checks, and permutation balance.

Does not call a model. Uses this experiment's src/ and scripts/arm_a_report.py.
This scoring command has not been re-executed end-to-end in this repo environment
(it needs local responses.jsonl, which are not committed).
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


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--sample" not in argv:
        argv = [*argv, "--sample", str((HERE / "../persona/sample.json").resolve())]
    return run_repo_script('arm_a_report.py', argv, root=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
