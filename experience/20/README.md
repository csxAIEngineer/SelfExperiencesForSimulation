# 20 skill-compare：atus_expanded vs atus_expanded_skill


## 如何复现

```bash
cd experience/20
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd simulation
python3 run_skill_compare_cr.py
python3 score_cr_skill_compare_tvd.py
python3 score_cr_skill_compare_metrics.py
```
人物卡在运行时合成。本脚本从 `../../data/` 按 popbench 缓存布局加载受试者；本机可能还没有 `data/twin2k_500/subjects.jsonl` 等缓存。没有链接 353MB 的 pricing subjects（本入口不读它）。变体目录没有单独入口。

> **补充 15–20。** 时间早于主线，编号接在 01–14 之后，不重排主线。人物卡为合成 / 改写的叙事或 `atus_expanded` 模板卡，不是 `basic-info-v2`。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

在同一套模板人物卡上，比较无 skill 的 `atus_expanded` 与带 skill 的 `atus_expanded_skill`。主实验是收入分层 n=50、模型 deepseek-v4-flash。Twin-2K 这边的题集更宽：清单写 twin2k_500 为 50 人、**4350** 题，不是纯 QID9 的 2000 题。另外还有 BDM lettuce（350 题）和 twin2k_mega_study（208 题）。

变体放在同一编号，因为研究问题相同，只是优化方向或样本量不同；是否完成以各目录的 progress / manifest 为准。磁盘上没有名为 `ALL_DONE` 的文件。

## 样本与人物卡

人物卡方法：`atus_expanded` / `atus_expanded_skill`（后者是在同一模板卡上加 skill，不是 `basic-info-v2`，也不是 Twin-2K 原文 persona_text）。当前源码目录 `src/popbench/models/atus_expanded/` 与 `atus_expanded_skill/` 都只剩 `__pycache__`，未见 `.py`。

主样本 n=50、seed 42。n=6 变体是更小的试点。

## 主目录（income50）

路径：`/Users/shaneson/AI Agent/runs/cr-skill-compare-income50/`

`progress.json`（2026-11-05 13:32）`status=finished`。模型：deepseek-v4-flash。

各臂 `responses.jsonl` 均存在。manifest / `compare_vs_human.json` 记录的计分（来源即这两份文件）：

| 数据集 | 题数 | atus_expanded | atus_expanded_skill | 备注 |
| --- | --- | --- | --- | --- |
| twin2k_500 | 4350 | n_scored 4345，accuracy 0.52796 | n_scored 4259，accuracy 0.44729，delta −0.0807 | parse_errors 5 / 91 |
| bdm_lettuce | 350 | n_scored 350，accuracy 0.17429 | n_scored 336，accuracy 0.18155，delta +0.0073 | |
| twin2k_mega_study | 208 | n_scored 0，accuracy 空 | 同样 n_scored 0 | 有 responses，但评分为空 |

另有一套后写的六指标（来源：`compare_vs_human_metrics.json` 与各臂 `run_summary_metrics.json`），与上面 manifest 里的 accuracy 口径不同，不要混用。twin2k_500 上 atus_expanded：indiv_acc 0.73129，fisher_z_corr 0.19105，glass_delta 0.08267，sd_ratio 0.58252，mean_tvd 0.32124，mean_top1_acc 0.62393。atus_expanded_skill：indiv_acc 0.65020，fisher_z_corr 0.05107，glass_delta −0.03112，sd_ratio 1.05543，mean_tvd 0.22090，mean_top1_acc 0.58120。

## 变体（均未当作主结果的完整替代）

1. `runs/cr-skill-compare-income50-field-tendency/`：计划两种 method，但 manifest 只登录了 twin2k_500 的 `atus_expanded` 基线（且 `out` 指向主目录 income50 的同一路径）。磁盘上未见本目录的 skill 臂输出。`progress.json` 仍写 `status=running`（job 为 twin2k_500__atus_expanded_skill，2026-11-03 21:43）。**未完成。**

2. `runs/cr-skill-compare-income50-fisher-first-mega-only/`：范围只针对 mega。manifest 里 atus_expanded 基线是从主目录 skipped/拷贝而来（n_scored 仍为 0）。`progress.json` 仍写 `status=running`（job 为 mega 的 skill 臂，2026-11-04 16:04）。未见 skill 臂完整完成记录。**未完成。**

3. `runs/cr-skill-compare-income6-field-tendency/`：n=6 试点。twin2k_500 与 bdm 两臂的 responses 都在。`progress.json` 仍写 `status=running`（停在 mega 的 atus_expanded，2026-11-03 22:51），且本目录未见 mega 输出。**不完全。** twin2k_500 的 accuracy 等见该目录 manifest（base 0.56571 / skill 0.44272 等），仅在需要引用该试点时使用，并注明来源文件。

4. `runs/cr-skill-compare-income6-fisher-first/`：n=6。`progress.json` `status=finished`（2026-11-04 08:44）。twin2k_500、bdm、mega 的两臂 responses 都在；mega 的 n_scored 仍为 0。compare 中 twin2k_500：base accuracy 0.56571（n_scored 525），skill 0.47909（n_scored 526），delta −0.0866；bdm：0.19048 vs 0.14286。来源：该目录 `progress.json` / `compare_vs_human.json`。

## 脚本

当前 `/Users/shaneson/AI Agent/scripts/` **未找到** `run_skill_compare_cr.py`。备份：`/Users/shaneson/AI-Agent-untracked-backup-20261106/scripts/run_skill_compare_cr.py`。

## 复现

- **数据**：`data/pricing_only/`；twin2k_500 题集为 4350 题，不是纯 QID9 的 2000 题。
- **脚本**：`scripts/historical/run_skill_compare_cr.py`。
- **已放入的汇总**：`experience/20/output/compare_vs_human.json` 与 `compare_vs_human_metrics.json`（两套口径不要混用）。
- **缺口**：mega 评分为空；若干变体未完成。历史脚本尚未在本仓库环境跑通。

## 原路径（本机权威落盘，不是 git 副本）


见上列各 `runs/cr-skill-compare-*` 目录。
