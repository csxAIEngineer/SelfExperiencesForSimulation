# 18 atus_expanded 定价 CR 多模型 n=50（映射修复前）


## 如何复现

```bash
cd experience/18
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd simulation
python3 run_pricing_models_cr.py
python3 score_pricing_models_cr.py
```
科目表在 `../persona/`（符号链接，非拷贝）。人物卡由本实验 `historical/popbench_snapshot/popbench/models/atus_expanded/` 在运行时合成。总任务历史上未全部完成。

> **补充 15–20。** 时间早于主线，编号接在 01–14 之后，不重排主线。人物卡为合成 / 改写的叙事或 `atus_expanded` 模板卡，不是 `basic-info-v2`。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

用方法 `atus_expanded`（人口学 + 固定模板合成 `## Basics` / `## Life history`，不用 Twin-2K 的 `persona_text` / `persona_summary`，也不用 BDM 购物偏好长文）在定价任务上跑多个 CR 模型。样本来自 `data/pricing_only/`：Twin-2K QID9 n=50（2000 题）+ BDM lettuce n=50（350 题），seed 42。

这是 QID 人口学映射修复**之前**的一轮。manifest 未写 ALL_DONE；`progress.json` 的 `status` 为 `incomplete`。不要把本实验写成全部模型都完成。

## 样本

- Twin-2K：50 人 × 40 题 = 2000
- BDM lettuce：50 人 × 7 题 = 350
- 清单排除 `twin2k_mega_study`（「no structured pricing items」）
- 科目名单在 `runs/cr-pricing-models-n50/twin2k_sample.json`、`bdm_sample.json`（不要把 id 列表拷进本仓库）

## 人物卡

方法：`atus_expanded`。渲染代码：当前 `/Users/shaneson/AI Agent/src/popbench/models/atus_expanded/` **只剩 `__pycache__`，未见 `.py` 源文件**。科目输入：`/Users/shaneson/AI Agent/data/pricing_only/`（`twin2k_500_pricing_subjects.jsonl`、`bdm_lettuce_pricing_subjects.jsonl` 等）。本轮被事后称为映射修复前的「坏卡」；具体字段对齐问题以 19 的对照为准，这里不重叙卡片原文。

## 模型与状态

来源：`/Users/shaneson/AI Agent/runs/cr-pricing-models-n50/progress.json` 与 `manifest.json`（2026-11-05 21:04，Asia/Shanghai）。磁盘核验如下。

| 模型 | 数据集 | 状态（核验） |
| --- | --- | --- |
| deepseek-v4-pro | Twin-2K | 完成。`responses.jsonl` 2000 行 / 50 人 |
| deepseek-v4-pro | BDM | 完成。`responses.jsonl` 350 行 / 50 人 |
| gpt-5.5 | Twin-2K | 失败。无 responses；`batch_errors.json` 含 150 条错误 |
| gpt-5.5 | BDM | 失败。无 responses；`batch_errors.json` 含 50 条错误 |
| glm-5.3 | Twin-2K | 未全完。progress 记 `n_results=1985` / 2000，`failed_batches=1`。磁盘上无 `responses.jsonl`，有 `batch_errors.json`（1 条：subject 141，错误为「CR API 网络错误：Remote end closed connection without response」）以及 132 个缓存文件 |
| glm-5.3 | BDM | 完成。`responses.jsonl` 350 行 / 50 人 |

gpt-5.5 的错误类型（两条数据集的 `batch_errors.json` 首行均为此类）：CR API 返回 400，`code=unsupported_capability`，大意为 temperature=0 与当时生效的 reasoning 不兼容。本仓库不保存完整报错正文。

总任务未完成（`status=incomplete`）。磁盘上没有名为 `ALL_DONE` 的文件。对应 pid 已不存在。

## 已写入文件的指标（deepseek Twin-2K / BDM）

来源：`.../deepseek-v4-pro/twin2k_500/atus_expanded/run_summary_metrics.json`（文件中有 `partial_experiment: true`）：

- mean_tvd 0.086，mean_top1_acc 0.675，indiv_acc 0.702，fisher_z_corr 约 0.412，glass_delta 约 0.134，sd_ratio 约 1.010

来源：`.../deepseek-v4-pro/bdm_lettuce/atus_expanded/run_summary_metrics.json`（同样标记 `partial_experiment: true`）：

- mean_tvd 约 0.851，mean_top1_acc 约 0.143，indiv_acc 约 0.852，fisher_z_corr 约 0.084，glass_delta 约 −0.002，sd_ratio 约 0.552

glm-5.3 的 BDM 有 `run_summary.json`（ok、350 行），该目录下**未见** `run_summary_metrics.json`，因此这里不写 glm 的 TVD 等指标。

## 复现

- **数据**：本机 `data/pricing_only/`（大体量 jsonl 不入库）。
- **脚本**：`scripts/historical/run_pricing_models_cr.py`。映射修复前的 `atus_expanded`。
- **已放入的汇总**：`experience/18/output/deepseek_twin2k_metrics.json`（mean_tvd 0.086 等）、`deepseek_bdm_metrics.json`。
- **缺口**：总任务 incomplete；gpt-5.5 两套 CR 400；glm Twin-2K 未全完。历史脚本尚未在本仓库环境跑通。

## 原路径（本机权威落盘，不是 git 副本）


- 运行：`/Users/shaneson/AI Agent/runs/cr-pricing-models-n50/`
- 输入：`/Users/shaneson/AI Agent/data/pricing_only/`
- 脚本（当前 `AI Agent/scripts/` 未找到）：`/Users/shaneson/AI-Agent-untracked-backup-20261106/scripts/run_pricing_models_cr.py`
