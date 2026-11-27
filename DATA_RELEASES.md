# 实验结果归档指针（A 层 · 版本化）

当前版本 **v2**（2026-11-27 22:52 UTC+08:00）。**结果未定稿（provisional）**：实验更新后出新版本 zip，旧版保留不覆盖。
zip 本体在 `release/`（gitignore，不入库）；上传 GitHub Releases / Zenodo / 云盘后，把链接填进下表。
校验：`sha256sum release/expNN_v1.zip` 对照 [release_manifest.json](release_manifest.json)。

| 实验 | 归档 | 大小 | sha256（前 12 位） | 下载链接 | 备注 |
| --- | --- | --- | --- | --- | --- |
| 01 | `exp01_v2.zip` | 0.1 MB | `ad8c86de4704` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp01_v2.zip) | — |
| 02 | `exp02_v2.zip` | 0.0 MB | `f537abbc5677` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp02_v2.zip) | 离线重评，无自有 raw；归档为汇总表 |
| 03 | `exp03_v2.zip` | 0.0 MB | `c01a1581194c` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp03_v2.zip) | 离线免费档分析；归档为汇总表 |
| 04 | `exp04_v2.zip` | 0.1 MB | `29d94d067fb3` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp04_v2.zip) | — |
| 05 | `exp05_v2.zip` | 0.0 MB | `6988581ef575` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp05_v2.zip) | — |
| 06 | `exp06_v2.zip` | 0.5 MB | `e0dc991c8f83` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp06_v2.zip) | — |
| 07 | `exp07_v2.zip` | 0.4 MB | `95ec0e003a12` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp07_v2.zip) | — |
| 08 | `exp08_v2.zip` | 0.0 MB | `5fdc9ba7e315` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp08_v2.zip) | 本机无 raw responses；仅汇总（缺口已知） |
| 09 | `exp09_v2.zip` | 1.5 MB | `96ee7d704768` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp09_v2.zip) | — |
| 10 | `exp10_v2.zip` | 1.5 MB | `65de53c8b959` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp10_v2.zip) | — |
| 11 | `exp11_v2.zip` | 0.2 MB | `528582478483` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp11_v2.zip) | — |
| 12 | `exp12_v2.zip` | 33.5 MB | `3ecdacc319ae` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp12_v2.zip) | 含 oos1865/oos1965 的 front+tail 原始段；合并视图需本地重并 |
| 13 | `exp13_v2.zip` | 0.0 MB | `239eb63f3fee` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp13_v2.zip) | — |
| 14 | `exp14_v2.zip` | 2.6 MB | `979fa678a75e` | [下载](https://github.com/csxAIEngineer/SelfExperiencesForSimulation/releases/download/data-v2/exp14_v2.zip) | gemini-3.8-flash 源目录无编译 responses（仅 batches），未含 |

## 历史版本

| tag | 日期 | 说明 |
| --- | --- | --- |
| data-v1 | 2026-11-27 | 首版；包内含 output/README.md，与后续 git 文档不同步，已被 v2 取代 |

## 更新流程（结果定稿或修订时）

1. 重跑/修订实验，更新 `experience/NN/output/`；
2. 改 `tools/build_release.py` 的 `VERSION`（v2、v3…），重跑生成新 zip 与 manifest；
3. 新 zip 上传为**新** Release tag / Zenodo 新版本 / 云盘新文件夹，绝不覆盖旧版；
4. 本表追加新版本行并填链接；git 内只提交汇总与指针的小改动；
5. 引用数字时写明版本号与 sha256，避免把 provisional 当定稿。

## 合规

A 层仅模型产出与汇总；含 Twin-2K 派生数值刺激时按 CC BY 4.0 署名上游数据集。
B 层（真人作答/卡原文/subjects/PSI）**不上云盘公开链接**，见 [data/DATA.md](data/DATA.md)。
