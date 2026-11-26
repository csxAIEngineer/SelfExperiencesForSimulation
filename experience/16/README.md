# 16 ATUS 叙事卡收入改写（income_fixed）：deepseek 完成，MiniMax 中途停止


## 如何复现

```bash
cd experience/16
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd simulation
python3 run_atus_user50_income_fixed_qid9_deepseek.py
python3 run_atus_user50_income_fixed_qid9_minimax.py
```
MiniMax 历史上在约 25 人处被叫停，不能当 n=50 完整结果。

> **补充 15–20。** 时间早于主线，编号接在 01–14 之后，不重排主线。人物卡为合成 / 改写的叙事或 `atus_expanded` 模板卡，不是 `basic-info-v2`。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

在 15 的原卡上只调整收入分布，再跑同一套 QID9 40 题，看与 Twin-2K 人类份额的偏差是否下降。这是明确的合成改写，不是新抽 50 人。

拆分依据：15 是原卡；16 是同一批人、同一方法 `user_persona_card`，但人物卡经过收入改写。两个模型共用这一套改写卡，因此放在同一编号；MiniMax 不是完整 n=50，不能与 deepseek 的 50/50 直接并列当成完成结果。

## 样本

同一 50 个 id（与 15 的卡顺序一致，已核）。每人 40 题。

## 人物卡

`/Users/shaneson/AI Agent/data/atus_qid9/user_50_personas_income_fixed.jsonl`

元数据 `/Users/shaneson/AI Agent/data/atus_qid9/user_50_personas_income_fixed.meta.json` 写明：源文件是 15 的原卡；`income_counts` 为 `$50,000 or less` 19 张、`over $50,000` 31 张；`changed_text_rows` = 31；并与 Twin-2K 映射修复后 n=50 样本的收入分布对齐（`matched_twin2k_fixed_postcheck_order: true`）。

本次按卡文件核验：`demographics.personal_income` 确为 19 / 31；原卡没有该字段，其 text 中「Personal income」行则全部是 `$50,000 or less`。income_fixed 相对原卡，50 条记录的 `demographics` 都有改动，text 中收入行改了 31 条，Work path 行未改。不要复制卡片。

## 模型与状态

1. **deepseek-v4-pro**：已完成。`progress.json`（2026-11-06 11:44，Asia/Shanghai）`status=complete`，`n_results=2000`。`responses.jsonl` 核为 2000 行、50 人；缓存 50 个文件。写入的 `mean_tvd` = 0.398461。来源：`/Users/shaneson/AI Agent/runs/atus-qid9-user50-income-fixed-deepseek/progress.json`（清单中同行数字一致）。

2. **MiniMax-M3.1-Flash**：用户叫停，**不是 n=50 完整结果**。目录 `runs/atus-qid9-user50-income-fixed-minimax/` 存在。没有 `responses.jsonl`；缓存 25 个文件。`progress.partial_stop.json` 写 `status=stopped_partial`，`batches_done=25`，`batches_total=50`，`cases_done=1000`，`note_stop` 为用户约在 25/50 停止并对已完成部分计分，`mean_tvd` = 0.396942675。来源即该 `progress.partial_stop.json`（2026-11-06 13:23）。其后 13:34 的 `progress.json` 仍写 `status=running`，但对应 pid 已不存在，不以「仍在跑」为准。

## 复现

- **数据**：本机 `data/atus_qid9/user_50_personas_income_fixed.jsonl`（不入库）。
- **脚本**：`scripts/historical/run_atus_user50_income_fixed_qid9_deepseek.py` 与 `..._minimax.py`。
- **已放入的汇总**：deepseek `mean_tvd=0.398461`（完成）；MiniMax 部分 `mean_tvd=0.396942675`（25/50，不当完整结果）。

## 原路径（本机权威落盘，不是 git 副本）


- 卡与元数据：见上
- deepseek 输出：`/Users/shaneson/AI Agent/runs/atus-qid9-user50-income-fixed-deepseek/`
- MiniMax 输出：`/Users/shaneson/AI Agent/runs/atus-qid9-user50-income-fixed-minimax/`
- 脚本（当前 `AI Agent/scripts/` 未找到）：
  - `/Users/shaneson/AI-Agent-untracked-backup-20261106/scripts/run_atus_user50_income_fixed_qid9_deepseek.py`
  - `/Users/shaneson/AI-Agent-untracked-backup-20261106/scripts/run_atus_user50_income_fixed_qid9_minimax.py`
