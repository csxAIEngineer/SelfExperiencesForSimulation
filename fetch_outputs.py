#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一键把版本化实验结果（A 层 zip）下载并解包到各 experience/NN/output/。

用法（仓库根目录，仅需 Python3 标准库，无需登录）：
    python3 fetch_outputs.py                 # 下载默认版本全部 14 个实验
    python3 fetch_outputs.py --exp 01 06 12  # 只取指定实验
    python3 fetch_outputs.py --tag data-v3   # 取其它版本（需该版本已发布）
    python3 fetch_outputs.py --verify-only   # 只校验本机已有文件，不下载
    python3 fetch_outputs.py --force         # 本地文件与归档不一致时强制覆盖

流程：先取该 Release 的 release_manifest.json（逐文件 sha256）→ 下载 zip 到
release/ 缓存（gitignore）→ 校验 zip sha256 → 解包到 experience/NN/output/ →
逐文件复核 sha256。已存在且哈希一致的文件自动跳过；不一致默认跳过并警告。
zip 内路径均限制在仓库根内（防 zip-slip）。结果未定稿：版本以 Release tag 为准。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEFAULT_REPO = "csxAIEngineer/SelfExperiencesForSimulation"
DEFAULT_TAG = "data-v2"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(url, timeout=120) as r:
        total = int(r.headers.get("Content-Length") or 0)
        done = 0
        with open(tmp, "wb") as f:
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if total:
                    pct = done * 100 // total
                    if pct % 10 == 0:
                        print(f"\r    {dest.name}: {pct}%", end="", flush=True)
    if total:
        print()
    tmp.replace(dest)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tag", default=DEFAULT_TAG, help="Release tag（默认 data-v1）")
    ap.add_argument("--exp", nargs="*", default=None, help="只处理指定实验编号，如 01 06 12")
    ap.add_argument("--repo", default=DEFAULT_REPO, help="GitHub owner/repo")
    ap.add_argument("--base-url", default=None, help="下载基址镜像（默认 GitHub Releases）")
    ap.add_argument("--cache-dir", default=str(ROOT / "release"), help="zip 缓存目录（默认 release/）")
    ap.add_argument("--force", action="store_true", help="本地与归档不一致时强制覆盖")
    ap.add_argument("--verify-only", action="store_true", help="只校验本机文件，不下载不解包")
    args = ap.parse_args()

    base = args.base_url or f"https://github.com/{args.repo}/releases/download/{args.tag}"
    cache = Path(args.cache_dir)
    cache.mkdir(parents=True, exist_ok=True)

    mpath = cache / f"release_manifest_{args.tag}.json"
    if not mpath.exists():
        print(f"[1/4] 获取清单 {args.tag}/release_manifest.json")
        fetch(f"{base}/release_manifest.json", mpath)
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    print(f"      版本 {manifest['version']} · 状态 {manifest['status']} · {len(manifest['experiments'])} 个实验")

    exps = args.exp or sorted(manifest["experiments"])
    bad = 0
    for exp in exps:
        e = manifest["experiments"].get(exp)
        if e is None:
            print(f"[!] 清单中无实验 {exp}"); bad += 1; continue
        zpath = cache / e["archive"]
        print(f"[2/4] 实验 {exp}: {e['archive']} ({e['bytes']/1e6:.1f} MB)")
        if not args.verify_only:
            if zpath.exists() and sha256_file(zpath) == e["sha256"]:
                print("      缓存命中，跳过下载")
            else:
                fetch(f"{base}/{e['archive']}", zpath)
            if sha256_file(zpath) != e["sha256"]:
                print(f"[!] zip sha256 不符：{exp}"); bad += 1; continue
        elif not zpath.exists():
            print("      （verify-only：无缓存 zip，仅校验已解包文件）")

        need = []
        for c in e["contents"]:
            target = ROOT / c["path"]
            if target.exists() and sha256_file(target) == c["sha256"]:
                continue
            need.append(c)
        if not need:
            print(f"[3/4] 本机 {len(e['contents'])} 个文件均已一致，跳过解包")
            continue
        if args.verify_only:
            print(f"[!] {exp}: {len(need)} 个文件缺失或不一致"); bad += len(need); continue
        print(f"[3/4] 解包 {len(need)} 个文件到 experience/{exp}/output/")
        with zipfile.ZipFile(zpath) as z:
            for c in need:
                member = c["path"]  # zip arcname 即 experience/NN/output/...
                target = (ROOT / member).resolve()
                if not str(target).startswith(str(ROOT.resolve()) + os.sep):
                    print(f"[!] 非法路径跳过: {member}"); bad += 1; continue
                if target.exists() and not args.force:
                    print(f"      跳过（本地不一致，--force 可覆盖）: {c['path']}")
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                with z.open(member) as src, open(target, "wb") as dst:
                    dst.write(src.read())
        ok = 0
        for c in e["contents"]:
            target = ROOT / c["path"]
            if target.exists() and sha256_file(target) == c["sha256"]:
                ok += 1
            else:
                print(f"[!] 复核失败: {c['path']}"); bad += 1
        print(f"[4/4] 实验 {exp} 复核 {ok}/{len(e['contents'])} 一致")
    print("完成。" if bad == 0 else f"完成，但有 {bad} 处问题（见上）。")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())