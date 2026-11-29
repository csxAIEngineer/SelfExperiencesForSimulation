# 07 B 臂一期：需求状态注入


## 如何复现

```bash
cd experience/07
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 01 06 07   # 取 01 基线 + 06 + 07 raw
cd simulation
python3 evaluate.py --baseline ../01/output/responses   # 离线分档位 P_buy + d_buy CI + fill−基线（需 venv：arm_b→arm_a 依赖 pyarrow）
python3 simulate.py                 # 在线：需 CR_API_KEY
cd ../..
python3 tools/stage_outputs.py --exp 06 --prepare   # 前置：06 prepare 产 triplets.parquet（运行时产物，不入库）
python3 tools/stage_outputs.py --exp 07             # 镜像链接进 outputs/simulate + 传递 triplets
cd experience/07/simulation
python3 arm_b_report.py --models gemini-3.8-flash deepseek-flash gemini-3.5-flash deepseek-v4-flash claude-opus-5-5 MiniMax-M3.1-Flash gemini-3.5-flash-lite
```

路径语义：`--baseline ../01/output/responses` 相对**实验目录**（脚本按 ROOT 解析），故在 `simulation/` 下写 `../01` 正确；stage/prepare 命令相对**仓库根**。

**raw 通道与依赖链**：git 不含 `responses.jsonl`；本机镜像在 `output/responses/`（2026-11-27，7 模型 `__need-inject`，sha256 与源一致），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。两条离线通道路径不同：`evaluate.py` 读 config 的 `responses_dir=output/responses`（镜像，无需手改）；`arm_b_report.py` 硬编码运行时 `outputs/simulate`，需先 `python3 tools/stage_outputs.py --exp 07` 把镜像链接进去（triplets 自 06 prepare 传递）。离线评测入口 `simulation/evaluate.py`：**2026-11-30 起改为分需求档位口径**（见下），不再算池化保真/G1。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

在人物卡本身没有库存 / 近期购买信息的前提下，向题干注入需求状态句（high / low / filler），看模型会不会使用这条信息。格式仍是与 01 同构的两选项。

与 08 拆分的依据：一期是 3 条文案、7 个模型；二期换成 N1–N4 剂量刻度并增加 BUD，且只跑了 3 个模型。

## 样本

与 01 相同。需求句按任务书在人 / 题上分配。

## 人物卡

同 01。需求信息写在题干里，不写进 `cards.jsonl`。这是 prompting 干预，不是新的 persona 版本。

## 模型

7 个模型（与 06 相同集合）。

## 状态

已完成。任务书：`/Users/shaneson/WorkBuddy/2026-11-06-15-39-01/19_B臂需求注入_Agent任务书.md`。

## 复现

- **配置**：`experience/07/simulation/config.json`（`arm=need-inject`），7 个模型。需求句在题干，不进人物卡。
- **已放入的汇总**：`experience/07/output/arm_B_metrics.csv`、`arm_B_e7.csv`。未放入逐人 `arm_B_sentences.csv`。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 01 06 07`；逐文件 sha256 见 `release_manifest.json`。
- **离线评测**：`cd simulation && python3 evaluate.py --baseline ../01/output/responses` → 分状态 P_buy / d_buy CI / e7 / fill−基线；产出 `outputs/evaluate/experience07/need_state__*.json` 与 `need_state_p_buy.csv`。

## 原路径（本机权威落盘，不是 git 副本）


- 评测：`/Users/shaneson/download/AiAgent/reports/arm-b/`
- 回答：`/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/<model>__need-inject/`
- 打包：`.../archives/armB__need-inject.tar.gz`
- 代码：`scripts/arm_b_report.py`、`config/simulate_need_inject.json`（ref-price / dual-path 工作树）

**离线复现（2026-11-29 核，2026-11-30 补前置）**：先 `python3 tools/stage_outputs.py --exp 06 --prepare`（**必需前置**：triplets.parquet 是 06 prepare 的运行时产物，不入库；零克隆直接跑 07 会缺它），再 `--exp 07`，再 `python3 scripts/arm_b_report.py --models <7 模型>`。`arm_B_metrics.csv` 21 行、`arm_B_e7.csv` 7 行与归档逐一致（≤1e-14）。**exit 语义**：0=全检查过；1=硬失败。检查 8（baseline mtimes 溯源锁）在零克隆下为 SKIP+警告（锁是运行时产物、不入库），不再导致 exit 1；锁存在时仍硬校验（2026-11-30 修）。**另一个 exit 1 来源是真实质量信号**：检查 6 要求 parse rate ≥0.98，MiniMax-M3.1-Flash 为 0.9677（90/93 完整）未达标 → 该模型 RESULT FAIL、整体 exit 1；与 13 计分卡 suite 3 记 incomplete 一致，属结论而非流程错误。

**evaluate 口径变更（2026-11-30）**：加了需求句后，"整臂池化像不像真人"不是 07 的问题，故 `scripts/evaluate.py` **重写为分状态干预效应**：直接输出 high/low/fill 的 `P_buy`（观测等权）、`d_buy=high−low` + 受试者聚类 bootstrap CI、`e7_pass`，加 `--baseline ../01/output/responses` 时另给 `fill−基线`（中性对照是否中性的检查）。产出 `outputs/evaluate/experience07/need_state__<storage>.json` 与长表 `need_state_p_buy.csv`。**本文件故意偏离 01 的通用 evaluate，勿用同步覆盖**；07 的保真分数只在 13 计分卡（suite 3 · need-inject-phase1）里看。核验：7 模型 × 3 状态 P_buy 与 `arm_B_metrics.csv`、d_buy/CI 与 `arm_B_e7.csv` 逐一致（≤1e-9）；fill−基线复现"填充句不中性"发现（3.8 −0.184、3.5 −0.215、claude −0.089、deepseek-v4 −0.077，其余 ±0.09 内）。
