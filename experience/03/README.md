# 03 免费档（$0→10%）复现


## 如何复现

本实验不调用模型。在 `experience/03/` 下：

```bash
cd experience/03
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 01   # 本实验无自有 raw：取 01 的回答（Release data-v2，sha256 校验）
cd simulation
python3 free_price_demand.py
```

**raw 通道与配置坑**：git 不含 `responses.jsonl`；01 的本机镜像在 `experience/01/output/responses/`，对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。`simulation/free_price.json` 的 `responses_dir` 默认是运行时目录 `outputs/simulate`，用取回的 raw 时改指 01 的 `output/responses`；归档 `free_price.json` **缺 `models` 非空列表**，按 `scripts/free_price_demand.py` 要求需补（如八模型名单）再跑。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

在 01 的默认两选项需求曲线上，检查免费档（相对价 0%）到 10% 档是否出现上行跃升，并与真人曲线对照。这是形状 / 单调性问题，不是「模型是否拒绝免费商品」的水平比较。

## 样本

与 01 相同。免费档定义为 `tier==0` 且价格为 `0.00`，共 341 条（产品等权时每产品约 8.5 个免费观测）。不要用「`tier or -1`」这类把 0 当成假值的写法。

## 人物卡

同 01，basic-info-v2。本实验不改卡、不新跑模型。

## 模型

01 的默认两选项模型。归档结论：样本内确认 `$0→10%` 上升的只有 gemini-3.5-flash-lite（+0.184）；真人对应跃升为负，未确认上升。

## 状态

已完成（离线，无新的模型调用）。

## 复现

- **数据**：与 01 相同（免费档 341 条、$0.00）。
- **命令**：`python3 scripts/free_price_demand.py`（需 01 的回答；尚未在本仓库环境跑通）。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 01`；逐文件 sha256 见 `release_manifest.json`。
- **已放入的汇总**：`experience/03/output/free_price_summary.csv`、`demand_curves.csv`、`upward_jumps.csv`。归档结论：仅 lite 样本内确认 `$0→10%` 上升（+0.184）。

## 原路径（本机权威落盘，不是 git 副本）


- `/Users/shaneson/download/AiAgent/reports/free-price/`（`free_price_summary.csv`、`demand_curves.csv` / `.png`、`free_price_demand.json`、`upward_jumps.csv`）
- 代码：`/Users/shaneson/AI Agent/scripts/free_price_demand.py`、`config/free_price.json`
- 分析文稿：`/Users/shaneson/WorkBuddy/2026-11-06-15-39-01/10_免费档异常复现分析.md`、`12_免费档数据核对与全曲线诊断.md`
