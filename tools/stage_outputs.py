#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 fetch_outputs 取回的 raw 镜像符号链接进各实验的运行时 outputs/simulate/，
使 06–09 的 report 脚本（硬编码 outputs/simulate 路径）可离线复现。

    python3 tools/stage_outputs.py --exp 06 07 09
    python3 tools/stage_outputs.py --exp 06 --prepare   # 另跑 06 prepare 生成 triplets

依赖：06 prepare 需 01 基线；07/08 需 01+06+07；09 需 06 产出的 triplets.parquet。
只创建符号链接，不复制数据；outputs/ 已被 gitignore。
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEPS = {
    "06": ["01", "06"],
    "07": ["01", "06", "07"],
    "08": ["01", "06", "07", "08"],
    "09": ["09"],
}
TRIPLETS_FROM = {"07": "06", "08": "06", "09": "06"}


def stage(exp: str) -> None:
    dst_root = ROOT / f"experience/{exp}/outputs/simulate"
    dst_root.mkdir(parents=True, exist_ok=True)
    n = 0
    for src_exp in DEPS.get(exp, [exp]):
        mirror = ROOT / f"experience/{src_exp}/output/responses"
        if not mirror.is_dir():
            print(f"  skip {src_exp}: no mirror (fetch first)")
            continue
        for storage in sorted(mirror.iterdir()):
            if not storage.is_dir():
                continue
            link = dst_root / storage.name
            if link.exists() or link.is_symlink():
                continue
            link.symlink_to(storage.resolve())
            n += 1
    print(f"exp{exp}: staged {n} storage symlinks -> {dst_root}")
    if exp in TRIPLETS_FROM:
        src = ROOT / f"experience/{TRIPLETS_FROM[exp]}/outputs/evaluate/triplets.parquet"
        dst = ROOT / f"experience/{exp}/outputs/evaluate/triplets.parquet"
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            if not dst.exists():
                dst.symlink_to(src.resolve())
            print(f"exp{exp}: triplets linked from {TRIPLETS_FROM[exp]}")
        else:
            print(f"exp{exp}: triplets missing — run 06 prepare first")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--exp", nargs="+", required=True)
    ap.add_argument("--prepare", action="store_true", help="also run 06 arm_a_report prepare")
    args = ap.parse_args()
    if args.prepare and "06" in args.exp:
        stage("06")
        r = subprocess.run([sys.executable, "scripts/arm_a_report.py", "prepare"],
                           cwd=ROOT / "experience/06")
        if r.returncode:
            return r.returncode
    for exp in args.exp:
        stage(exp)
    return 0


if __name__ == "__main__":
    sys.exit(main())