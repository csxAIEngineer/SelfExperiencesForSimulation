# 09 R 臂参考价干预


## 如何复现

```bash
cd experience/09
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 09   # 一键取回 raw（Release data-v2，7 模型 × R0/R1/R2）
cd simulation
python3 simulate.py
python3 ref_price_report.py --help
```

**raw 通道**：git 不含 `responses.jsonl`；本机镜像在 `output/responses/`（2026-11-27，21 套 = 7 模型 × R0/R1/R2，sha256 与源一致），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。离线跑时把配置 `responses_dir` 从 `outputs/simulate` 改指 `output/responses`。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

在题干中给出或操纵参考价 / 常规价信息，看模型的价格反应（尤其是斜率 β 与 P50）会不会像人类那样把常规价当作「偏贵、要打折才买」的起点。任务书预注册了若干预测；复核结论见 WorkBuddy `23_`。

## 样本

与 01 相同。只写新目录 `__ref-price/`，按任务书不得改写基线、`__three-option`、`__need-inject`。

## 人物卡

同 01。参考价写在题干，不改人物卡。推理与采样设置沿用该模型的基线（不显式开关、不改温度）。

## 模型

7 个模型（与 06/07 相同集合）。回答目录均在 ref-price 工作树的 `outputs/simulate/` 下。

## 状态

已完成。任务书：`/Users/shaneson/WorkBuddy/2026-11-06-15-39-01/20_R臂参考价干预_Agent任务书.md`。结论：`23_R臂结果与结论.md`。

## 复现

- **配置**：`experience/09/simulation/config.json`（`arm=ref-price`）。入口走 `popbench.simulate.run_ref`。7 个模型。
- **已放入的汇总**：`experience/09/output/ref_price_contrast.csv`、`ref_price_params.csv`、`ref_price_regular_prices.csv`。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 09`；逐文件 sha256 见 `release_manifest.json`。

## 原路径（本机权威落盘，不是 git 副本）


- 回答：`/Users/shaneson/Github/BenchMarkForSimulation-ref-price/outputs/simulate/<model>__ref-price/`
- 日志：`.../outputs/simulate/ref-price-logs/`
- 报告：`/Users/shaneson/Github/BenchMarkForSimulation-ref-price/reports/`（`ref_price_params.csv`、`ref_price_contrast.csv`、`ref_price_regular_prices.csv`、`ref_price_unmapped.csv`、`ref_price_checks.txt`）
- 代码：`scripts/ref_price_report.py`、`scripts/run_ref_price_all.sh`、`config/simulate_ref_price.json`、`src/popbench/simulate/ref_price.py`

**离线复现（2026-11-29 核）**：`python3 tools/stage_outputs.py --exp 09` → `python3 scripts/ref_price_report.py`。`ref_price_params.csv` 21 行、`contrast` 14 行、`regular_prices` 40 行与归档逐一致（≤1e-15）。**注意 exit 1 = `RESULT FAIL`**：预注册判据未全过（如 R2−R0 辅助对照），属结论语义而非运行错误。
