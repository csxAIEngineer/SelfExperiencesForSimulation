"""Model-level exclusive locks so two workers cannot bill the same model at once.

The lock is held for the whole simulate process. It is released when the
file descriptor closes (process exit included). A later official-queue
process for the same model blocks until this worker finishes, then resumes
from existing batch files without overwriting them.
"""

from __future__ import annotations

import fcntl
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import TextIO


def lock_path(output_root: Path, model: str) -> Path:
    return Path(output_root) / "locks" / f"{model}.lock"


def acquire_model_lock(output_root: Path, model: str) -> TextIO:
    path = lock_path(output_root, model)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+")
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        waited = False
    except BlockingIOError:
        print(f"waiting for exclusive lock: {path}", flush=True)
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        waited = True
    payload = {
        "model": model,
        "pid": os.getpid(),
        "acquired_at": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %z"),
        "waited": waited,
    }
    handle.seek(0)
    handle.truncate()
    handle.write(json.dumps(payload, ensure_ascii=False) + "\n")
    handle.flush()
    return handle
