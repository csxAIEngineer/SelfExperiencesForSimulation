"""Load this experiment's scripts/ without name clashes."""

from __future__ import annotations

import importlib.util
import inspect
import sys
from pathlib import Path
from types import ModuleType

from simxp.paths import data_root, experiment_root, prepare_sys_path


def repo_root(start: Path | None = None) -> Path:
    """Return this experiment folder (kept name for older wrappers)."""
    return experiment_root(start)


def load_repo_script(name: str, *, root: Path | None = None) -> ModuleType:
    root = root or experiment_root()
    prepare_sys_path(root)
    path = root / "scripts" / name
    if not path.is_file():
        path = root / "simulation" / name
    if not path.is_file():
        raise SystemExit(f"missing experiment script: {name}")
    mod_name = f"simxp_scripts_{path.stem}"
    spec = importlib.util.spec_from_file_location(mod_name, path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


def run_repo_script(name: str, argv: list[str] | None = None, *, root: Path | None = None) -> int:
    root = root or experiment_root()
    mod = load_repo_script(name, root=root)
    if not hasattr(mod, "main"):
        raise SystemExit(f"{name} has no main()")
    main = mod.main
    argv = list(argv or [])
    try:
        params = inspect.signature(main).parameters
    except (TypeError, ValueError):
        params = {}
    if "argv" in params:
        result = main(argv)
    else:
        result = main()
    return int(result or 0)
