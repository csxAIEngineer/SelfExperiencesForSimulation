# -*- coding: utf-8 -*-
"""Package Tier-A experiment results (model responses + summaries) into versioned zips.

Outputs:
  release/expNN_v1.zip          (gitignored; upload to GitHub Releases / Zenodo / cloud)
  release_manifest.json         (tracked; sha256 + row counts + provenance per experiment)
  DATA_RELEASES.md              (tracked; pointer table + update workflow)

Results are PROVISIONAL: bump VERSION and re-run when experiments are updated;
old archives are kept for provenance (never overwrite a published version).
"""
import hashlib, json, os, zipfile
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERSION = "v2"
TZ = timezone(timedelta(hours=8))
NOW = datetime.now(TZ).strftime("%Y-%m-%d %H:%M %Z")
REL = os.path.join(ROOT, "release")
os.makedirs(REL, exist_ok=True)

EXPS = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14"]
SOURCES = {
    "01": "/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/{model}/twin2k_500/",
    "04": "/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/{model}__reasoning-{medium,none}/",
    "05": "/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/gemini-3.8-flash__reasoning-none{,__single-q}/",
    "06": "/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/{model}__three-option/",
    "07": "/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/{model}__need-inject/",
    "08": "raw 缺失；仅 /Users/shaneson/Downloads/Twin-data-temp/B臂2实验/ 汇总",
    "09": "/Users/shaneson/Github/BenchMarkForSimulation-ref-price/outputs/simulate/{model}__ref-price/",
    "10": "/Users/shaneson/Github/BenchMarkForSimulation-dual-path/outputs/simulate/{model}__dual-path/",
    "11": "/Users/shaneson/Github/BenchMarkForSimulation-dual-path/outputs/simulate/deepseek-flash__dual-path-T0/",
    "12": "/Users/shaneson/Github/BenchMarkForSimulation-dual-path/outputs/simulate/{model}__dual-path-P0*/",
    "13": "/Users/shaneson/Github/BenchMarkForSimulation-ref-price/benchmark/output/six-suites-insample93/",
    "14": "/Users/shaneson/Github/BenchmarkForSimulation2/outputs/demographics-only-93/{model}/",
}
NOTES = {
    "02": "离线重评，无自有 raw；归档为汇总表",
    "03": "离线免费档分析；归档为汇总表",
    "08": "本机无 raw responses；仅汇总（缺口已知）",
    "12": "含 oos1865/oos1965 的 front+tail 原始段；合并视图需本地重并",
    "14": "gemini-3.8-flash 源目录无编译 responses（仅 batches），未含",
}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


manifest = {"schema": 1, "version": VERSION, "generated_at": NOW, "status": "provisional",
            "tier": "A：模型模拟回答+汇总；不含真人作答/卡原文/prompt", "experiments": {}}

for exp in EXPS:
    outdir = os.path.join(ROOT, "experience", exp, "output")
    files = []
    for base, _dirs, names in os.walk(outdir):
        for n in sorted(names):
            if n == ".DS_Store" or n == "README.md":
                continue  # 文档以 git 为准，归档只装结果
            p = os.path.join(base, n)
            rel = os.path.relpath(p, outdir)
            if rel.startswith("responses" + os.sep) or exp == "13" or "/" not in rel.replace(os.sep, "/"):
                files.append((rel, p))
    files.sort()
    zname = f"exp{exp}_{VERSION}.zip"
    zpath = os.path.join(REL, zname)
    contents = []
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for rel, p in files:
            z.write(p, arcname=f"experience/{exp}/output/{rel}")
            entry = {"path": f"experience/{exp}/output/{rel}", "sha256": sha256(p), "bytes": os.path.getsize(p)}
            if p.endswith(".jsonl"):
                with open(p, "rb") as f:
                    entry["rows"] = sum(1 for _ in f)
            contents.append(entry)
    manifest["experiments"][exp] = {
        "archive": zname, "sha256": sha256(zpath), "bytes": os.path.getsize(zpath),
        "n_files": len(contents), "source": SOURCES.get(exp, ""), "note": NOTES.get(exp, ""),
        "contents": contents,
    }
    print(f"exp{exp}: {len(contents)} files -> {zname} {os.path.getsize(zpath)/1e6:.1f} MB")

with open(os.path.join(ROOT, "release_manifest.json"), "w", encoding="utf-8") as f:
    json.dump(manifest, f, ensure_ascii=False, indent=1)

lines = ["# 实验结果归档指针（A 层 · 版本化）", "",
         f"当前版本 **{VERSION}**（{NOW}）。**结果未定稿（provisional）**：实验更新后出新版本 zip，旧版保留不覆盖。",
         "zip 本体在 `release/`（gitignore，不入库）；上传 GitHub Releases / Zenodo / 云盘后，把链接填进下表。",
         "校验：`sha256sum release/expNN_v1.zip` 对照 [release_manifest.json](release_manifest.json)。", "",
         "| 实验 | 归档 | 大小 | sha256（前 12 位） | 下载链接 | 备注 |",
         "| --- | --- | --- | --- | --- | --- |"]
for exp in EXPS:
    e = manifest["experiments"][exp]
    lines.append(f"| {exp} | `{e['archive']}` | {e['bytes']/1e6:.1f} MB | `{e['sha256'][:12]}` | 待上传 | {e['note'] or '—'} |")
lines += ["", "## 历史版本", "",
          "| tag | 日期 | 说明 |",
          "| --- | --- | --- |",
          "| data-v1 | 2026-11-27 | 首版；包内含 output/README.md，与后续 git 文档不同步，已被 v2 取代 |",
          "", "## 更新流程（结果定稿或修订时）", "",
          "1. 重跑/修订实验，更新 `experience/NN/output/`；",
          "2. 改 `tools/build_release.py` 的 `VERSION`（v2、v3…），重跑生成新 zip 与 manifest；",
          "3. 新 zip 上传为**新** Release tag / Zenodo 新版本 / 云盘新文件夹，绝不覆盖旧版；",
          "4. 本表追加新版本行并填链接；git 内只提交汇总与指针的小改动；",
          "5. 引用数字时写明版本号与 sha256，避免把 provisional 当定稿。", "",
          "## 合规", "",
          "A 层仅模型产出与汇总；含 Twin-2K 派生数值刺激时按 CC BY 4.0 署名上游数据集。",
          "B 层（真人作答/卡原文/subjects/PSI）**不上云盘公开链接**，见 [data/DATA.md](data/DATA.md)。", ""]
with open(os.path.join(ROOT, "DATA_RELEASES.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("manifest + DATA_RELEASES.md written")