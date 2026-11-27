# 13 G1 门控基准与六套件评分


## 如何复现

本实验不调用模型。

```bash
cd experience/13
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 ../../fetch_outputs.py --exp 01 04 06 07 08 10   # 六套件 raw（08 仅汇总，缺口不变）
cd simulation
python3 score_g1.py
```
重评需要各套件原始 `responses.jsonl`（可用环境变量 `SIMXP_SNAP_RESPONSES` 等改路径，指向各实验 `output/responses/`）。新结果写到本实验 `outputs/evaluate/g1_six_suites/`，不覆盖 `output/` 已有分数表。

**raw 通道**：git 不含 `responses.jsonl`；六套件回答的本机镜像在 01/04/06/07/10 的 `output/responses/`（2026-11-27），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。08 的 zip 仅汇总，N1–N4/BUD 仍记「未提供」。本实验 `output/` 另含评分原始行 `rows.json` 与 `inventory.json`。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

用已经冻结的门控 harness，对六套既有 Twin-2K 定价实验在**样本内 93 人**上打 G1 分（个体稳定特征是否保真）。这是离线评分，不是一次新的模型施测。范围必须写「样本内」，不能写成样本外验证。

六套件（评分脚本 `score_six_suites.py` 的划分）：

1. 默认两选项 + basic-info-v2 仅人口学（即 01；另附历史 gpt-5.6-sol temp=1）
2. A 臂三选一（06）：G1 二元计分不适用，记为未提供 / not applicable
3. B 臂需求注入一期（07）；二期 N1–N4（08）因本机无 raw jsonl 记为未提供
4. 推理开/关（04）
5. 预算臂 BUD（08 的 BUD）：同样因缺少 raw jsonl 记为未提供
6. skill 优化 = 双路 M0（10）。明确不包括后来的 T0/T1/T2 或 P0

另外写入人的基线对照：人类重测、全不买常数、item-mean LOO。没有总分、没有排名；`S_gate` 只是 G1 层门控分。

## 样本

锁定 93 人，主真值波次 wave3，wave4 并列写在同一份 CSV。为满足「估表与评估零重叠」而填入的 `train_sample` 是 oos100，该 train 不参与 G1 锚点计算。

## 人物卡

评分不生产新卡。各套件沿用产生那些回答时的 basic-info-v2 卡（干预臂改的是题干或 skill）。

## 模型

随套件而异，见 `g1_scorecard_insample93.csv` 与 `REPORT.md`。不完整矩阵只作诊断，不作官方过关。

## 状态

评分已完成。没有改 harness 源码。协议与公式另在：

- `/Users/shaneson/Github/BenchmarkForSimulation2/PROTOCOL.md`
- `/Users/shaneson/Github/BenchmarkForSimulation2/gated_bench/`
- `/Users/shaneson/Github/BenchMarkForSimulation-dual-path/benchmark/`（本次实际调用的工作目录）

## 复现

- **范围**：样本内 93 人 G1 评分，不是样本外验证。无总分、无排名。
- **已放入的汇总**：`experience/13/output/g1_scorecard_insample93.csv`、`REPORT.md`。
- **缺口**：B 臂二期 N1–N4 与 BUD 因缺 raw jsonl 记为「未提供」；A 臂 G1 不适用。本仓库未重新跑 harness。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 01 04 06 07 08 10`；逐文件 sha256 见 `release_manifest.json`。

## 原路径（本机权威落盘，不是 git 副本）


- 输出：`/Users/shaneson/Github/BenchMarkForSimulation-ref-price/benchmark/output/six-suites-insample93/`（`README.md`、`REPORT.md`、`g1_scorecard_insample93.csv`、`inventory.json`、`rows.json`、`anchors/`、`configs/`、`score_six_suites.py`）
- 设计文稿：`/Users/shaneson/WorkBuddy/2026-11-06-15-39-01/31_Benchmark设计_门控式三层真实性评测.md`、`32_固定评分规则与分数.md`
