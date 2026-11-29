# 05 单题请求 vs 批量 40 题


## 如何复现

```bash
cd experience/05
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 05   # 一键取回 raw（Release data-v2，sha256 校验）到 output/responses/
cd simulation
python3 evaluate.py                 # 离线：两协议六列指标 + G1 四分数（无需密钥）
python3 simulate.py                 # 在线：默认单题配置 config.single-q.json（需 CR_API_KEY）
```
批量对照使用与 01 相同的批量设置（见 01 的 `simulation/config.json`）。需要 `CR_API_KEY`。

**raw 通道**：git 不含 `responses.jsonl`；本机镜像在 `output/responses/`（2026-11-27，单题 + 批量两臂，sha256 与源一致），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。

**配置字段漂移（重跑前必读）**：归档 `config.single-q.json` 写的是 `single_question=true`，但共享 `run.py` 只认 `questions_per_request`（1 或 "all"）——按归档配置直接重跑实际会走**批量**臂。单题逻辑在 `_run_single_questions`（按题缓存、目录 `__reasoning-none__single-q`）；重跑单题臂需把配置改为 `questions_per_request: 1`。**离线评测不受此漂移影响**（评的是已落盘的两套存储）。

**离线评测（2026-11-29 核）**：`simulation/evaluate.py` + `evaluate.json`（models = 单题/批量两存储名）复现归档表六列（indiv / matched tvd / matched top1 / 跨人 r / Glass Δ / SD 比）**2/2 协议逐一致**，并产 G1 四分数。归档表的 `free_to_first_positive / free_endpoint_call` 两列属需求曲线分析（03 口径），不在 evaluate 内。

**分数空间的细化结论**：归档 headline"批量优于单题"指**个体准确率**（70.91 vs 68.58）与位置分（S_pos 73.92 vs 65.38）；但**跨人相关与门控相反**：单题 S_r 44.78 / S_gate 44.78 > 批量 42.87 / 42.87。即批量赢"答对本人"，单题赢"排对人"——两者都未过 50 线。引用"批量更好"时须写明是哪个指标。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

在显式关闭推理（`reasoning_effort=none`）的前提下，比较「一题一请求」与「一次批量 40 题」对同一模型的影响。

## 样本

与 01 相同。单题臂按题缓存，完整跑完应有 3,720 个缓存文件。

## 人物卡

同 01。只改请求切分方式，不改卡。

## 模型

只正式跑了 gemini-3.8-flash（显式 none）。后两个模型按当时要求未跑。gemini-3.5-flash 残留 136 个单题缓存、没有 `responses.jsonl`，未评测，也不应续跑除非另行决定。

归档结论：该模型上批量优于单题（个体准确率 70.91% 对 68.58% 等，详见原报告）。

## 状态

gemini-3.8-flash 已完成；其余计划中的模型未跑。

## 复现

- **配置**：`experience/05/simulation/config.single-q.json`（显式 `none`，`single_question=true`）。只正式跑过 gemini-3.8-flash。
- **已放入的汇总**：`experience/05/output/single_q_none_vs_batched_none.csv`（个体准确率 70.91% 对 68.58%）。
- **缺口**：其余模型未跑；gemini-3.5-flash 残留 136 个单题缓存，未评测。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 05`；逐文件 sha256 见 `release_manifest.json`。

## 原路径（本机权威落盘，不是 git 副本）


- 对照表：`/Users/shaneson/download/AiAgent/reports/single-q/`
- 完整单题回答：`.../outputs/simulate/gemini-3.8-flash__reasoning-none__single-q/`
- 打包：`/Users/shaneson/download/AiAgent/raw/archives/singleq__gemini-3.8-flash.tar.gz`
- 配置名（worktree）：`simulate_single_q_none.json`
