# 08 B 臂二期：N1–N4 剂量与 BUD 预算臂


## 如何复现

```bash
cd experience/08
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 08 07   # 08 归档仅汇总（raw 缺失）；07 供一期对照
cd simulation
python3 simulate.py --need-arm N1    # 以及 N2、N3、N4、BUD
python3 need_dose_report.py --help
```
本机预期路径上仍缺少原始 `responses.jsonl`，离线报告可能无法完整重跑。已有汇总在 `output/`；`fetch_outputs.py --exp 08` 取回的 zip **也只含汇总表**（与本机现状一致），不要误以为能取到 raw。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

在一期需求注入之后，补齐中间剂量句 N2、N3，形成 N1–N4 的剂量反应，并单加一条与 N4 近乎等长的预算约束句 BUD，检验需求是不是「价格门槛」以及预算句会不会把曲线修平。

## 样本

与 01 相同。

## 人物卡

同 01。剂量句 / 预算句仍只注入题干，不改 `basic-info-v2` 卡片。

## 模型

只跑了 3 个：gemini-3.8-flash、deepseek-flash、deepseek-v4-flash。其余 5 个模型未跑（WorkBuddy 结论里讨论过是否只跑 N1/N4 以节省预算）。

## 状态

汇总报告与结论已完成（见 WorkBuddy `22_B臂二期结果与结论.md`）。

重要缺口：代码期望的 raw 路径是

`{repo}/outputs/simulate/{model}__need-dose/twin2k_500/{N1-N4}/responses.jsonl`

以及 `{model}__budget/twin2k_500/responses.jsonl`

在 `/Users/shaneson/Github/BenchMarkForSimulation-ref-price` 与 `...-dual-path` 里都没有找到这些 jsonl。本机目前只有汇总表：`/Users/shaneson/Downloads/Twin-data-temp/B臂2实验/`。G1 六套件评分因此把二期各臂标为「未提供」。原始回答可能仍在当时的云端运行环境，或从未拷回这台 Mac。

## 复现

- **配置**：`experience/08/simulation/config.json`（`arm=need-dose`，示例 `need_arm=N1`；BUD 用 `--need-arm BUD`）。只跑过 3 个模型。
- **已放入的汇总**：`experience/08/output/need_dose_*.csv`、`budget_contrast.csv`。
- **缺口**：本机预期 worktree 路径上仍未见 raw `responses.jsonl`，因此无法在本仓库重新评分。不要把汇总表当成完整仿真落盘。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 08 07`（08 仅汇总）；逐文件 sha256 见 `release_manifest.json`；对外版本见 [DATA_RELEASES.md](../../DATA_RELEASES.md)。

## 原路径（本机权威落盘，不是 git 副本）


- 汇总表：`/Users/shaneson/Downloads/Twin-data-temp/B臂2实验/`（`need_dose_params.csv`、`need_dose_contrast.csv`、`need_dose_checks.txt`、`budget_contrast.csv`、`need_dose_replication.csv`、`need_dose_shape.csv`、`prompt_lengths.csv`）
- 设计：`/Users/shaneson/WorkBuddy/2026-11-06-15-39-01/21_B臂需求侧二期设计.md`
- 结论：`.../22_B臂二期结果与结论.md`
- 离线复核脚本（读取上述 Downloads 表）：`.../_analysis/b2_review.py`
- 代码：`/Users/shaneson/Github/BenchMarkForSimulation-ref-price/src/popbench/simulate/need_dose.py`、`scripts/need_dose_report.py`、`config/simulate_need_dose.json`

**复现阻塞（2026-11-29 核）**：`tools/stage_outputs.py --exp 08` 后跑 `need_dose_report.py` 仍失败：缺 raw `responses.jsonl`（`__need-dose/<臂>/`、`__budget/`）**且**缺 `/tmp/need_dose_phase1_snapshot.json`（已失）。缺口维持，汇总只能引用归档。
