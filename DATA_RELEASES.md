# 实验结果归档指针（A 层 · 版本化）

当前版本 **v1**（2026-11-27 22:29 UTC+08:00）。**结果未定稿（provisional）**：实验更新后出新版本 zip，旧版保留不覆盖。
zip 本体在 `release/`（gitignore，不入库）；上传 GitHub Releases / Zenodo / 云盘后，把链接填进下表。
校验：`sha256sum release/expNN_v1.zip` 对照 [release_manifest.json](release_manifest.json)。

| 实验 | 归档 | 大小 | sha256（前 12 位） | 下载链接 | 备注 |
| --- | --- | --- | --- | --- | --- |
| 01 | `exp01_v1.zip` | 0.1 MB | `e2b6623a8445` | 待上传 | — |
| 02 | `exp02_v1.zip` | 0.0 MB | `334231cfad3c` | 待上传 | 离线重评，无自有 raw；归档为汇总表 |
| 03 | `exp03_v1.zip` | 0.0 MB | `8155e2211349` | 待上传 | 离线免费档分析；归档为汇总表 |
| 04 | `exp04_v1.zip` | 0.1 MB | `8a40f228c898` | 待上传 | — |
| 05 | `exp05_v1.zip` | 0.0 MB | `b372060e99c4` | 待上传 | — |
| 06 | `exp06_v1.zip` | 0.5 MB | `d25cfbc8fa1f` | 待上传 | — |
| 07 | `exp07_v1.zip` | 0.4 MB | `b6beb3218487` | 待上传 | — |
| 08 | `exp08_v1.zip` | 0.0 MB | `272dbec0e967` | 待上传 | 本机无 raw responses；仅汇总（缺口已知） |
| 09 | `exp09_v1.zip` | 1.5 MB | `694ff3cb5464` | 待上传 | — |
| 10 | `exp10_v1.zip` | 1.5 MB | `7e79ab48fa55` | 待上传 | — |
| 11 | `exp11_v1.zip` | 0.2 MB | `2c42eeb3f341` | 待上传 | — |
| 12 | `exp12_v1.zip` | 33.5 MB | `a5e5c78b1a2f` | 待上传 | 含 oos1865/oos1965 的 front+tail 原始段；合并视图需本地重并 |
| 13 | `exp13_v1.zip` | 0.0 MB | `d8487b648a9d` | 待上传 | — |
| 14 | `exp14_v1.zip` | 2.6 MB | `7a08f1de2a2a` | 待上传 | gemini-3.8-flash 源目录无编译 responses（仅 batches），未含 |

## 更新流程（结果定稿或修订时）

1. 重跑/修订实验，更新 `experience/NN/output/`；
2. 改 `tools/build_release.py` 的 `VERSION`（v2、v3…），重跑生成新 zip 与 manifest；
3. 新 zip 上传为**新** Release tag / Zenodo 新版本 / 云盘新文件夹，绝不覆盖旧版；
4. 本表追加新版本行并填链接；git 内只提交汇总与指针的小改动；
5. 引用数字时写明版本号与 sha256，避免把 provisional 当定稿。

## 合规

A 层仅模型产出与汇总；含 Twin-2K 派生数值刺激时按 CC BY 4.0 署名上游数据集。
B 层（真人作答/卡原文/subjects/PSI）**不上云盘公开链接**，见 [data/DATA.md](data/DATA.md)。
