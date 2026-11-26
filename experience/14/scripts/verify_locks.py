#!/usr/bin/env python3
"""Verify locked sample identifiers and local data checksums.

This is the documented no-API reproduction entry.

    python3 scripts/verify_locks.py   # from this experiment folder

It always checks `data/locks/sample_pids.json` against the recorded pid hash.
If the local (gitignored) data files are present, it also checks their sha256
against `data/locks/hashes.json`. Missing local data is reported, not treated
as a hash failure.
"""

from __future__ import annotations

import hashlib
import json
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


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> int:
    locks = DATA_ROOT / "data" / "locks"
    pids_path = locks / "sample_pids.json"
    hashes_path = locks / "hashes.json"
    pids_doc = json.loads(pids_path.read_text(encoding="utf-8"))
    hashes = json.loads(hashes_path.read_text(encoding="utf-8"))

    pids = [str(x) for x in pids_doc["subject_ids"]]
    errors: list[str] = []
    warnings: list[str] = []

    if len(pids) != int(pids_doc["n"]) or len(pids) != 93:
        errors.append(f"pid count {len(pids)} != 93")
    if int(pids_doc.get("seed", -1)) != 42:
        errors.append("seed is not 42")
    got = sha256_text(",".join(pids))
    expected = pids_doc["pid_sha256"]
    if got != expected:
        errors.append(f"pid hash mismatch: got {got}")
    else:
        print(f"OK  locked 93 pids, seed 42, pid_sha256={got}")

    # check local files when present
    local_map = dict(hashes.get("local_only_files", {}))
    local_map.update(hashes.get("other_local_checksums", {}))
    present = 0
    missing = 0
    for rel, expected_hash in local_map.items():
        path = DATA_ROOT / rel
        if not path.is_file():
            missing += 1
            warnings.append(f"missing local file (ok for a public clone): {rel}")
            continue
        present += 1
        got_h = sha256_file(path)
        if got_h != expected_hash:
            errors.append(f"hash mismatch for {rel}: got {got_h}")
        else:
            print(f"OK  {rel}")

    print(f"local data files checked={present} missing={missing}")
    for w in warnings:
        print(f"WARN {w}")
    if errors:
        for e in errors:
            print(f"ERROR {e}", file=sys.stderr)
        return 1
    print("verify_locks: all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
