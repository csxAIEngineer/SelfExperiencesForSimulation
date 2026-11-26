#!/usr/bin/env python3
"""Run a pricing simulation through the CR API.

Reads a JSON config (see config/ and experience/*/simulation/).
Requires CR_API_KEY in the environment or a gitignored .env.
Cards and outcomes must already exist (see data/DATA.md).
"""

from __future__ import annotations

import fcntl
import json
import os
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

from cr_api import CRError  # noqa: E402


def _acquire_dual_path_lock(root: Path, config: dict) -> object | None:
    arm = str(config.get("arm") or "")
    if not arm.startswith("dual-path"):
        return None
    model = str(config.get("model") or "")
    if not model:
        return None
    lock_dir = root / "outputs" / "simulate" / f"{arm}-logs"
    lock_dir.mkdir(parents=True, exist_ok=True)
    handle = open(lock_dir / f"{model}.lock", "a+")
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(f"skip: {model} already has a running {arm} job", file=sys.stderr)
        handle.close()
        raise SystemExit(0)
    handle.seek(0)
    handle.truncate()
    handle.write(str(os.getpid()))
    handle.flush()
    return handle


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Simulate pricing answers through the CR API.")
    parser.add_argument("config", nargs="?", default=str(ROOT / "config" / "simulate.json"))
    parser.add_argument("--limit-subjects", type=int, default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--need-arm", default=None, help="Dose arm N1, N2, N3, N4, or BUD")
    parser.add_argument("--ref-arm", default=None, help="Reference-price arm R1, R2, or R0")
    parser.add_argument("--arm", default=None, help="Override config arm")
    args = parser.parse_args(argv)
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    if args.limit_subjects is not None:
        config["limit_subjects"] = args.limit_subjects
    if args.model:
        config["model"] = args.model
    if args.need_arm:
        config["need_arm"] = args.need_arm
    if args.ref_arm:
        config["ref_arm"] = args.ref_arm
        config.setdefault("arm", "ref-price")
    if args.arm:
        config["arm"] = args.arm

    arm = str(config.get("arm") or "")
    if arm == "ref-price" or config.get("ref_arm"):
        from popbench.simulate.run_ref import run_simulation
    else:
        from popbench.simulate.run import run_simulation

    lock = _acquire_dual_path_lock(ROOT, config)
    try:
        summary = run_simulation(ROOT, config)
    except (OSError, ValueError, KeyError, CRError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    finally:
        if lock is not None:
            lock.close()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
