# 17 ATUS 叙事卡职业路径改写（workpath_fixed），deepseek 中途停止


## 如何复现

```bash
cd experience/17
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd simulation
python3 run_atus_user50_workpath_fixed_qid9_deepseek.py
```
历史上在约 22 人处被叫停，不能和完整 50 人直接比。

> **补充 15–20。** 时间早于主线，编号接在 01–14 之后，不重排主线。人物卡为合成 / 改写的叙事或 `atus_expanded` 模板卡，不是 `basic-info-v2`。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

在 16 的 income_fixed 卡上，把收入为 `over $50,000` 的 31 张卡的 Work path 再改写（进度文件注明改为金融 / IT 等职业），检验职业叙事会不会改变定价模拟。≤50k 的 19 张不改 Work path。

## 样本

同一 50 个 id。完整设计仍是每人 40 题；本次只完成一部分。

## 人物卡

`/Users/shaneson/AI Agent/data/atus_qid9/user_50_personas_income_fixed_workpath_fixed.jsonl`

核验：50 行，id 顺序与 16 相同；`demographics.personal_income` 仍是 19 / 31。相对 income_fixed：19 条记录完全相同，另外 31 条只改了 `text`，且这 31 条的差异都在 Work path 行，收入行未再改。不要复制卡片。

## 模型

deepseek-v4-pro。

## 状态

用户叫停，**不可与完整 n=50 直接比较**。目录存在。没有 `responses.jsonl`；缓存 22 个文件。`progress.json` 与 `progress.partial_stop.json` 一致：`status=stopped_partial`，`batches_done=22`，`batches_total=50`，`cases_done=880`，更新于 2026-11-06 14:27（Asia/Shanghai）。写入的 `mean_tvd` = 0.409306（注明只对已完成部分计分）。来源：上述两个进度文件。对应 pid 已不存在。

## 复现

- **数据**：本机 `data/atus_qid9/user_50_personas_income_fixed_workpath_fixed.jsonl`（不入库）。
- **脚本**：`scripts/historical/run_atus_user50_workpath_fixed_qid9_deepseek.py`。
- **已放入的汇总**：部分 `mean_tvd=0.409306`（22/50，不可与完整 50 人直接比）。

## 原路径（本机权威落盘，不是 git 副本）


- 卡：`/Users/shaneson/AI Agent/data/atus_qid9/user_50_personas_income_fixed_workpath_fixed.jsonl`
- 输出：`/Users/shaneson/AI Agent/runs/atus-qid9-user50-workpath-fixed-deepseek/`
- 脚本（当前 `AI Agent/scripts/` 未找到）：`/Users/shaneson/AI-Agent-untracked-backup-20261106/scripts/run_atus_user50_workpath_fixed_qid9_deepseek.py`
