# 19 映射修复后的 atus_expanded，deepseek n=50


## 如何复现

```bash
cd experience/19
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd simulation
python3 run_twin2k_pricing_fixedcards_deepseek_n50.py
```
本目录含运行所需的辅助脚本副本（不依赖 18 或 20）。科目表在 `../persona/`。

> **补充 15–20。** 时间早于主线，编号接在 01–14 之后，不重排主线。人物卡为合成 / 改写的叙事或 `atus_expanded` 模板卡，不是 `basic-info-v2`。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

在修好 Twin-2K QID 人口学映射之后，用同一方法 `atus_expanded`、同一模型 deepseek-v4-pro、同一 n=50 / seed 42 / 2000 题设置再跑定价块，并与 18 的 deepseek Twin-2K 结果对照。manifest 字段 `card_fix` = `twin2k_qid_mapped_atus_expanded`，`compare_to` 指向 18 的 deepseek Twin-2K 目录。

## 样本

Twin-2K 定价-only，50 人、2000 题，seed 42。`twin2k_sample.json` 在本实验目录下（不要复制 id 列表）。

## 人物卡

仍是 `atus_expanded` 模板卡，但使用修复后的 QID 映射。不要与 01–14 的 `basic-info-v2` 混淆。同目录有 `post-check/`（约 52 个文件，含 `*_persona.txt`），那是检查产物，可能含人物正文，本仓库不复制、不摘录。

## 模型

deepseek-v4-pro。

## 状态

已完成。`progress.json` 的 `status` 为 `all_done`（2026-11-06 07:59，Asia/Shanghai）。`responses.jsonl` 核为 2000 行、50 人。磁盘上没有名为 `ALL_DONE` 的独立文件，完成标记以 progress / manifest 为准。

## 已写入文件的指标

以下数字同时出现在：

- `/Users/shaneson/AI Agent/runs/twin2k-pricing-fixedcards-deepseek-n50/deepseek-v4-pro/twin2k_500/atus_expanded/run_summary_metrics.json`
- `/Users/shaneson/AI Agent/runs/twin2k-pricing-fixedcards-deepseek-n50/compare_models.json`

mean_tvd 0.103，mean_top1_acc 0.6，indiv_acc 0.694，fisher_z_corr 约 0.404，glass_delta 约 0.202，sd_ratio 约 1.006。

## 复现

- **数据**：与 18 类似的 Twin-2K n=50 / seed 42 / 2000 题，使用修复后的 QID 映射。
- **脚本**：`scripts/historical/run_twin2k_pricing_fixedcards_deepseek_n50.py`。
- **已放入的汇总**：`experience/19/output/run_summary_metrics.json`（mean_tvd 0.103，Top-1 0.6，indiv_acc 0.694 等）。

## 原路径（本机权威落盘，不是 git 副本）


- 运行：`/Users/shaneson/AI Agent/runs/twin2k-pricing-fixedcards-deepseek-n50/`
- 回答：`.../deepseek-v4-pro/twin2k_500/atus_expanded/responses.jsonl`
- 脚本（当前 `AI Agent/scripts/` 未找到）：`/Users/shaneson/AI-Agent-untracked-backup-20261106/scripts/run_twin2k_pricing_fixedcards_deepseek_n50.py`
