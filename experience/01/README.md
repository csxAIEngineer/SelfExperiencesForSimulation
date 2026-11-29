# 01 官方 demographics-only 定价 40 题 8 模型基线


## 如何复现

在本实验目录 `experience/01/` 下操作（不要依赖仓库根的 `src/` 或 `scripts/`）。共享数据在 `../../data/`，人物卡在 `persona/`。

```bash
cd experience/01
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 01   # 一键取回 raw（Release data-v2，sha256 校验）到 output/responses/
cd simulation
python3 simulate.py                 # 需要 .env 中的 CR_API_KEY；尚未在本仓库从头重跑
python3 evaluate.py                 # 离线；responses_dir 见下方说明
```

默认配置是 `simulation/config.json`（`cards_dir=persona`，outcomes 为 `../../data/prepro/outcomes`）。新结果写到本实验的 `outputs/`（不入库，也不覆盖 `output/` 里已整理的汇总表）。

**离线评测（2026-11-28 已修好开箱即用）**：`simulation/evaluate.json` 的 `responses_dir` 已指 `output/responses`（子结构 `{model}/twin2k_500/`）。`evaluate.py` 支持 `--model <id>`（可重复）与 `--responses-dir` 覆盖；配置缺 `model`/`models` 时自动回退 `config/official_models.json` 的 official_eight 并逐模型评分，报告写 `outputs/evaluate/experience01/report__<model>.json`。单模型时仍打印完整 JSON。已核：8 模型个体准确率与 `output/twin_pricing_person_8models.csv` 逐一致（<1e-12）。

**benchmark 三指标与需求曲线（2026-11-28 新增）**：每模型报告含 `benchmark` 块——① 均值偏移 `dmu_abs_aggregate_tvd` = |Δμ|（完整个案人均购买率均值差；二值下等于聚合版 TVD，与 G1 `dmu_aggregate` 同口径）② `r_person`（跨人 Pearson）③ `sd_ratio`；②③ 与官方表逐一致，另附独立重算值自校。`python3 evaluate.py --curve [PNG]` 额外产出价格档位×购买率折线图（产品等权、8 模型+真人粗黑线）与 `output/demand_by_tier.csv`；默认图路径 `output/demand_curve_tiers.png`。**档位以常规价为分母，0–200%、步长 20%**（已核 40 产品最高价恒等于 2×常规价；旧版以最高价为分母的 0–100% 标注已废弃）。

**matched 块（2026-11-29 新增）**：报告另含 `matched.mean_tvd / mean_top1_acc`（选项对齐逐题口径，**unmapped 模型回复记第三类**），复现归档表 `matched_mean_*` 列；01/02/04 共 12+8 行核验逐一致。

**G1 归一化分数（2026-11-28 新增）**：`benchmark` 块另含 `S_pos / S_r / S_sd / S_sd_star / S_gate`（0–100），按 `gated_bench.g1` 公式用 13 已入库锚点归一（`--anchors`、`--anchors-wave` 可改；默认 wave4 副锚点），附 r 的 Fisher z 置信区间、判据 1–3 与 `g1_official_pass`（不完整矩阵 n<93 只作诊断，不算官方过关；判据 4 placebo 未提供）。已核：8 模型 S_pos/S_r/S_sd/S_gate 与 `13/output/g1_scorecard_insample93.csv`（suite 1 · wave4）逐一致（4 位小数），CI 一致到 6 位。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

在锁定的 Twin-2K-500 样本上，只用 basic-info-v2 人口学人物卡，按官方两选项（购买 / 不购买）批量询问 40 道定价题，得到 8 个模型的基线回答。这是后续 A/B/R/M0/T/P/G1 对照的默认臂。

## 样本

- 数据集：Twin-2K-500（总体 2,058 人）
- n=93，seed 42
- 40 道定价题，共 3,720 条报价
- 份额类指标用观测等权；P50 与免费档跃升用产品等权（免费档细节见 03）

## 人物卡

`basic-info-v2`，仅 14 项人口学。详见 `persona/README.md`。

## 模型与设置

正式八模型：gemini-3.8-flash、claude-opus-5-5、gemini-3.5-flash、gemini-3.5-flash-lite、gpt-5.6-sol、deepseek-v4-flash、MiniMax-M3.1-Flash、deepseek-flash。

共同设定（归档说明）：只跑 Twin，批量 40 题一次请求，温度 0，默认**不传** `reasoning_effort`（这是 API 默认，不是已证明的「推理关闭」）。gpt-5.6-sol 当时温度为 1，后来被要求删除、不再调用，但历史回答仍在归档中。GLM 一直暂停，未纳入正式表。归档里还有 gpt-6-sol 的完整 93 人回答，不是这张官方 8 模型表的正式成员。

## 状态

已完成。原始回答在 2026-11 从云端虚拟机打包到本机 `download/AiAgent`；2026-11-27 拷贝到本实验 `output/responses/`（8 模型各 3,720 行，sha256 与源逐一致，**不入库**）。对外分发走版本化归档 [DATA_RELEASES.md](../../DATA_RELEASES.md)（data-v1/v2），读者用仓库根 `fetch_outputs.py` 一键取回。

## 复现

- **数据**：`data/prepro/twin2k_500/{sample.json,cards.jsonl}` 与 `data/prepro/outcomes/twin2k_500/outcomes.jsonl`（本地、不入库）。校验：`python3 scripts/verify_locks.py`。
- **配置**：`experience/01/simulation/config.json`；官方模型名单见 `config/official_models.json`。默认批量 40 题、温度 0、省略 `reasoning_effort`。
- **命令（需 CR 密钥，尚未在本仓库环境跑通）**：`python3 scripts/simulate.py experience/01/simulation/config.json --model <id>`，再 `python3 scripts/evaluate.py`。
- **本仓库已放入的汇总**：`experience/01/output/twin_pricing_person_8models.csv`（及 `.json`）。
- **raw 通道**：git 不含 `responses.jsonl`；本机副本在 `output/responses/`，对外为 Release zip（`release_manifest.json` 逐文件 sha256）；`python3 ../../fetch_outputs.py --exp 01` 取回。
- **缺口**：历史 gpt-5.6-sol 温度 1，后来不再调用；GLM 未纳入。

## 原路径（本机权威落盘，不是 git 副本）


- 归档说明：`/Users/shaneson/download/AiAgent/README.md`
- 原始回答：`/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/<model>/twin2k_500/responses.jsonl`（本实验 `output/responses/` 为其 2026-11-27 本机镜像）
- 打包：`/Users/shaneson/download/AiAgent/raw/archives/default__two-option.tar.gz`
- 正式评测表（含后来不再调用的 gpt-5.6-sol）：`/Users/shaneson/download/AiAgent/reports/default-evaluate/`
- 结果文稿：`/Users/shaneson/download/AiAgent/writeup/twin2k-pricing-results.md`
- 仿真 / 评测代码后来收在 `/Users/shaneson/AI Agent`（及两个 worktree）的 `scripts/simulate.py`、`scripts/evaluate.py`、`src/popbench/`
