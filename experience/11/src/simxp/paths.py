"""Locate this experiment folder and the shared repo-root data/ directory."""

from __future__ import annotations

import sys
from pathlib import Path


def experiment_root(start: Path | None = None) -> Path:
    here = (start or Path.cwd()).resolve()
    if here.is_file():
        here = here.parent
    for p in [here, *here.parents]:
        if not (p / "persona").is_dir():
            continue
        if (
            (p / "src" / "popbench").is_dir()
            or (p / "src" / "demo_sim").is_dir()
            or (p / "historical" / "popbench_snapshot" / "popbench").is_dir()
        ):
            return p
    raise SystemExit(
        "cannot find this experiment folder (looked for persona/ plus vendored src or historical popbench)"
    )


def data_root(start: Path | None = None) -> Path:
    exp = experiment_root(start) if start is None or not _is_data_root(start) else start
    for p in [exp, *exp.parents]:
        if _is_data_root(p):
            return p
    raise SystemExit("cannot find shared data/ (expected the repo root that contains data/DATA.md or data/locks)")


def _is_data_root(path: Path) -> bool:
    return (path / "data" / "DATA.md").is_file() or (path / "data" / "locks").is_dir()


def prepare_sys_path(exp: Path) -> None:
    items = [
        str(exp / "historical" / "popbench_snapshot"),
        str(exp / "simulation"),
        str(exp / "scripts"),
        str(exp / "src"),
        str(exp),
    ]
    for item in items:
        if Path(item).exists() and item not in sys.path:
            sys.path.insert(0, item)
