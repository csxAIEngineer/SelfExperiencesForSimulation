# 15 ATUS 50 张叙事卡（原卡）+ deepseek-v4-pro


## 如何复现

```bash
cd experience/15
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 scripts/verify_locks.py      # 校验共享 data/ 哈希（若本机有这些文件）
cd simulation
python3 run_atus_user50_qid9_deepseek.py
```
人物卡在 `../persona/user_50_personas.jsonl`。题目录从 `../../data/atus_qid9/` 读取。输出写到本实验 `runs/`。需要 `CR_API_KEY`。历史脚本尚未在本仓库环境跑通。

> **补充 15–20。** 时间早于主线，编号接在 01–14 之后，不重排主线。人物卡为合成 / 改写的叙事或 `atus_expanded` 模板卡，不是 `basic-info-v2`。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

用用户提供的 50 张 ATUS 成人叙事人物卡，模拟 Twin-2K 定价块 QID9_1–QID9_40 的买 / 不买。方法名是 `user_persona_card`：卡片 text 原样送入模型，不是后来的 `basic-info-v2` 仅人口学卡，也不是源表逐字段原文摘录。

金标说明：这些人物是 ATUS 成人，不能按「同一人」去对个体 Twin-2K 答案。评测是把模型在这 50 人上的选择分布，与 Twin-2K 人类份额对照（分布指标）。见 `/Users/shaneson/AI Agent/data/atus_qid9/README.md`。

## 样本

50 张卡，每人 40 题，共 2000 题。进度文件记录 seed 42，每受试者一次请求（batch_size=40）。

## 人物卡

方法：`user_persona_card`。文件：`/Users/shaneson/AI Agent/data/atus_qid9/user_50_personas.jsonl`（50 行，字段为 `id`、`TUCASEID`、`demographics`、`household`、`text`）。核验：50 张卡的 `text` 均含 Typical day、Life history、Work path 以及 `## Basics` / `## Life history` 小节；「Personal income」行全部为 `$50,000 or less`。本仓库不复制、不摘录卡片正文。

这是用户提供的叙事卡，不是本仓库生成的；后续 16、17 才是在这套卡上的事后改写。

## 模型

deepseek-v4-pro，温度 0（见该次 `manifest.json`）。

## 状态

已完成。`progress.json` 的 `status` 为 `complete`（更新于 2026-11-05 23:41，Asia/Shanghai）。`responses.jsonl` 核为 2000 行、50 个 `subject_id`；缓存 50 个文件，与人数一致。

从 `progress.json` 读到的指标（不是重新计算）：`mean_tvd` = 0.4263，`n_results` = 2000。同源文件也写了耗时 6678.8 秒。

## 复现

- **数据**：本机 `data/atus_qid9/user_50_personas.jsonl`（叙事卡原文，不入库）及同目录题目指南 / 人类份额文件。
- **脚本**：`scripts/historical/run_atus_user50_qid9_deepseek.py`，历史包在 `historical/popbench_snapshot/`。模型 deepseek-v4-pro，seed 42，batch 40。
- **已放入的汇总**：`experience/15/output/progress_metrics.json`（`mean_tvd=0.4263`，2000/50）。
- **缺口**：历史脚本**尚未在本仓库环境跑通**。金标是 Twin-2K 人类份额，不是同一人答案。约 8382 人 subjects 包未拷入。

## 原路径（本机权威落盘，不是 git 副本）


- 卡：`/Users/shaneson/AI Agent/data/atus_qid9/user_50_personas.jsonl`
- 输出：`/Users/shaneson/AI Agent/runs/atus-qid9-user50-deepseek/`
- 回答：`.../deepseek-v4-pro/atus_qid9_user50/user_persona_card/responses.jsonl`
- 进度 / 清单：`.../progress.json`，`.../deepseek-v4-pro/atus_qid9_user50/user_persona_card/manifest.json`
- 脚本：当前 `/Users/shaneson/AI Agent/scripts/` **未找到** `run_atus_user50_qid9_deepseek.py`。同名脚本在备份目录：`/Users/shaneson/AI-Agent-untracked-backup-20261106/scripts/run_atus_user50_qid9_deepseek.py`（其中 `OUT_ROOT` 指向本实验的 runs 目录）
