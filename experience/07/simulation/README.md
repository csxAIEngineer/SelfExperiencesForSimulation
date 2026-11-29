# 07 B 臂一期 need-inject


## 人物卡

人物卡在 `../persona/`。`config.json` 的 `cards_dir` 为 `experience/07/persona`。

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


本实验：在提示中注入需求信息，7 个模型。

## 本目录文件

- `simulate.py`：仿真入口，默认 `config.json`
- `evaluate.py`：离线评测入口（包装 `scripts/evaluate.py`），默认 `evaluate.json`。**2026-11-30 起为分需求档位口径**：high/low/fill 的 P_buy、d_buy + 聚类 CI、e7、`--baseline` 时 fill−基线；不算池化保真/G1（那些看 13 计分卡）。该脚本故意偏离 01 通用版，勿同步覆盖。
- `evaluate.json`：评测配置（models = 7 个 `__need-inject` 存储，`responses_dir=output/responses`）
- `arm_b_report.py`：离线完整报告（包装 `scripts/arm_b_report.py`；需先 `tools/stage_outputs.py --exp 07`）
- `config.json`

## 如何运行

```bash
cd experience/07/simulation
python3 simulate.py
python3 simulate.py --model gemini-3.8-flash --limit-subjects 1
python3 arm_b_report.py --help
```

报告需要本机已有回答。已有汇总在 `../output/`。
