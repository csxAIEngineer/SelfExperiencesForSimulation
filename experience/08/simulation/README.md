# 08 B 臂二期 N1–N4 / BUD


## 人物卡

人物卡在 `../persona/`。`config.json` 的 `cards_dir` 为 `experience/08/persona`。

在本目录打开即可看到本实验的入口脚本和配置。本实验所需的库已放在本实验的 `src/` 或 `historical/`，不依赖仓库根目录或其它实验。

建议先在仓库根目录准备环境：

```bash
cd ..   # 到本实验目录 experience/NN/
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# 受控数据按 data/DATA.md 放到本机 data/（不入库）
# 在线调用需要仓库根目录 .env 中的 CR_API_KEY（不要提交）
```

也可在本目录直接运行（脚本会自动向上查找仓库根）。下列在线仿真或完整重评，**尚未在本仓库环境中从头重跑**；已有公开汇总见 `../output/`。


本实验：需求剂量臂 N1–N4 与预算臂 BUD，3 个模型。汇总已完成，但本机预期路径上**未见原始 `responses.jsonl`**，因此离线报告当前可能无法重跑。

## 本目录文件

- `simulate.py`：仿真入口；需指定 `--need-arm`
- `need_dose_report.py`：离线报告（包装 `scripts/need_dose_report.py`）
- `config.json`

## 如何运行

```bash
cd experience/08/simulation
python3 simulate.py --need-arm N1
python3 simulate.py --need-arm N2
python3 simulate.py --need-arm N3
python3 simulate.py --need-arm N4
python3 simulate.py --need-arm BUD
python3 need_dose_report.py --help
```

已有汇总表在 `../output/`。不要把本实验当成可从本仓库现有文件完整复现仿真结果。
