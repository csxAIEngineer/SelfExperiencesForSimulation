# 07 B 臂一期：需求状态注入


## 如何复现

```bash
cd experience/07
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 01 06 07   # 评测链：01 基线 → 06 prepare 的 triplets → 本臂 raw
cd simulation
python3 simulate.py
python3 arm_b_report.py --help
```

**raw 通道与依赖链**：git 不含 `responses.jsonl`；本机镜像在 `output/responses/`（2026-11-27，7 模型 `__need-inject`，sha256 与源一致），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。`arm_b_report.py score` 读 **06 prepare 产出的 `triplets.parquet`** 与本臂回答；先跑 06 的 prepare（需 01 raw）。离线跑时把配置 `responses_dir` 从 `outputs/simulate` 改指 `output/responses`。 离线评测入口 `simulation/evaluate.py`（2026-11-28 加入，config 见 `simulation/evaluate.json`）：复现归档口径 + G1 四分数 + 0–200% 曲线；干预臂经 `align_buy` 映射、06 经 `skip_benchmark` 保持不发明二值投影。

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

## 原路径（本机权威落盘，不是 git 副本）


- 评测：`/Users/shaneson/download/AiAgent/reports/arm-b/`
- 回答：`/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/<model>__need-inject/`
- 打包：`.../archives/armB__need-inject.tar.gz`
- 代码：`scripts/arm_b_report.py`、`config/simulate_need_inject.json`（ref-price / dual-path 工作树）

**离线复现（2026-11-29 核）**：`python3 tools/stage_outputs.py --exp 07`（triplets 自 06 传递）→ `python3 scripts/arm_b_report.py --models <7 模型>`。`arm_B_metrics.csv` 21 行、`arm_B_e7.csv` 7 行与归档逐一致（≤1e-14）。
