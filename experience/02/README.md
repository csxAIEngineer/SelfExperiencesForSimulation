# 02 四项个体指标离线重评


## 如何复现

本实验不对模型重新调用。在 `experience/02/` 下：

```bash
cd experience/02
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 01   # 本实验无自有 raw：取 01 的回答（Release data-v2，sha256 校验）
cd simulation
python3 evaluate.py                 # 离线；responses_dir 见下方说明
```

**raw 通道与评测入口**：git 不含 `responses.jsonl`；01 的本机镜像在 `experience/01/output/responses/`，对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。`simulation/evaluate.json` 的 `responses_dir` 已指 `../01/output/responses`；`evaluate.py` 支持 `--model`（可重复）/`--responses-dir`，缺 model 时回退 official_eight 逐模型评分（2026-11-28 修复，开箱即用）；2026-11-29 起另含 `matched` 块（选项对齐逐题 TVD/Top-1，unmapped 记第三类）与 G1 四分数，8/8 与官方表及 13 计分卡逐一致。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

不对模型重新提问，只把 01 的默认两选项回答按官方选项对齐后，重评四项个体指标：个体准确率、跨人相关、Glass Δ、SD 比。这是把「群体 Top-1 / 未对齐 TVD」从正式口径里拿掉之后的官方人物级指标。

拆分依据：这是一次独立的评测口径修订，没有新的仿真。与 01 共用回答，但问题不同（指标与对齐规则，而不是「模型会怎么买」）。

## 样本

与 01 相同：n=93、seed 42、40 题。不完整的人仍可进入个体准确率，但被排除在跨人聚合之外（见 `person.py` 文档字符串）。

## 人物卡

评测不修改人物卡。人物卡仍是 01 的 basic-info-v2。

## 模型

与 01 的正式 8 模型表相同（含历史 gpt-5.6-sol）。GLM 未纳入。

## 状态

已完成。离线重评，无新的模型调用。

## 复现

- **数据**：与 01 相同，不新跑模型。
- **命令**：对已有默认臂 `responses.jsonl` 运行 `python3 scripts/evaluate.py`（口径在 `src/popbench/evaluate/person.py`）。本仓库环境未重新评分。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 01`；逐文件 sha256 见 `release_manifest.json`。
- **本仓库已放入的汇总**：`experience/02/output/twin_pricing_person_8models.csv`。

## 原路径（本机权威落盘，不是 git 副本）


- 结果表：`/Users/shaneson/download/AiAgent/reports/default-evaluate/twin_pricing_person_8models.csv`
- 口径代码：`/Users/shaneson/AI Agent/src/popbench/evaluate/person.py`（worktree 中有副本）
- 选项对齐：`/Users/shaneson/AI Agent/src/popbench/evaluate/options.py`
- 指标结构讨论（六指标归并为更少自由度，含 TVD 与 Glass Δ 的关系）：`/Users/shaneson/WorkBuddy/2026-11-06-15-39-01/08_六指标结构诊断与三维归并.md`
