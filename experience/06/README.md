# 06 A 臂三选一拒绝分解


## 如何复现

```bash
cd experience/06
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 01 06   # prepare 需 01 基线；score 需本臂 raw（Release data-v2）
cd simulation
python3 simulate.py
python3 arm_a_report.py prepare
python3 arm_a_report.py score
```
报告会使用 `../persona/sample.json`。需要本机回答文件。

**raw 通道与依赖链**：git 不含 `responses.jsonl`；本机镜像在 `output/responses/`（2026-11-27，7 模型 `__three-option`，sha256 与源一致），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。`prepare` 由 **01 基线**生成 `triplets.parquet`（3,720 行 + sha256），该文件又被 07/08 的评测复用；`score` 读本臂 `__three-option` 回答。离线跑时把配置 `responses_dir` 从 `outputs/simulate` 改指 `output/responses`。 离线评测入口 `simulation/evaluate.py`（2026-11-28 加入，config 见 `simulation/evaluate.json`）：复现归档口径 + G1 四分数 + 0–200% 曲线；干预臂经 `align_buy` 映射、06 经 `skip_benchmark` 保持不发明二值投影。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

把默认两选项改成三选一：购买 / 不需要 / 太贵，用来分解「不买」是需求不足还是价格过高。没有对应的真人三选项数据，因此正式表去掉了真人对照指标。

## 样本

与 01 相同。选项顺序做过排列平衡检查。

## 人物卡

同 01。本臂只改题干末尾选项，不向卡片注入新的个人信息。

## 模型

7 个模型（无 gpt-5.6-sol）：gemini-3.8-flash、claude-opus-5-5、gemini-3.5-flash、gemini-3.5-flash-lite、deepseek-v4-flash、MiniMax-M3.1-Flash、deepseek-flash。

## 状态

已完成。任务书：`/Users/shaneson/WorkBuddy/2026-11-06-15-39-01/18_A臂三选一_Agent任务书.md`。

## 复现

- **配置**：`experience/06/simulation/config.json`（`arm=three-option`），7 个模型（无 gpt-5.6-sol）。
- **已放入的汇总**：`experience/06/output/arm_A_metrics.csv` 等。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 01 06`；逐文件 sha256 见 `release_manifest.json`。

## 原路径（本机权威落盘，不是 git 副本）


- 正式表：`/Users/shaneson/download/AiAgent/reports/arm-a/arm_A_metrics.csv`（以 csv 为准；json 可能仍含后来去掉的列）
- 免费档三分类份额：`arm_A_free_tier_shares.csv`
- 回答：`/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/<model>__three-option/`
- 打包：`.../archives/armA__three-option.tar.gz`
- 代码：worktree 中 `scripts/arm_a_report.py`、`config/simulate_three_option.json`

**离线复现（2026-11-29 核）**：`python3 tools/stage_outputs.py --exp 06 --prepare`（解释器需 numpy+pyarrow，见 requirements）→ `python3 scripts/arm_a_report.py score --models <7 模型>`。`arm_A_metrics.csv` 7 行、`arm_A_permutation_balance.csv` 42 行与归档逐一致（≤1e-14）。**缺口**：`arm_A_free_tier_shares.csv` 为归档-only（现脚本不产），引用回原路径。
