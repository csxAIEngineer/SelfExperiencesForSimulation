#!/usr/bin/env python3
"""Experience 04: explicit reasoning_effort medium vs none.

Uses this experiment's scripts/simulate.py and src/popbench. Requires CR_API_KEY for a live run.
Not re-executed end-to-end in this repo environment.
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


def _maybe_inject_config(argv: list[str]) -> list[str]:
    reasoning = None
    rest: list[str] = []
    i = 0
    while i < len(argv):
        if argv[i] in {"--reasoning", "--reasoning-effort"} and i + 1 < len(argv):
            reasoning = argv[i + 1]
            i += 2
            continue
        rest.append(argv[i])
        i += 1
    if rest and not rest[0].startswith("-") and rest[0].endswith(".json"):
        return rest
    if reasoning is None:
        raise SystemExit(
            "choose a config: python3 simulate.py --reasoning medium|none "
            "[--model ID]  (or pass a .json path first)"
        )
    if reasoning not in {"medium", "none"}:
        raise SystemExit("--reasoning must be medium or none")
    cfg = HERE / f"config.reasoning-{reasoning}.json"
    if not cfg.is_file():
        raise SystemExit(f"missing config: {cfg}")
    return [str(cfg), *rest]


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    argv = _maybe_inject_config(argv)
    return run_repo_script("simulate.py", argv, root=ROOT)


if __name__ == "__main__":
    raise SystemExit(main())
