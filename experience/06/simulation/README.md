# 06 A 臂三选一


## 人物卡

人物卡在 `../persona/`。`config.json` 的 `cards_dir` 为 `experience/06/persona`。`arm_a_report.py` 会传入 `--sample ../persona/sample.json`。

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


本实验：定价题改为三选一选项，7 个模型。

## 本目录文件

- `simulate.py`：仿真入口，默认 `config.json`
- `arm_a_report.py`：离线报告（包装 `scripts/arm_a_report.py`）
- `config.json`

## 如何运行

```bash
cd experience/06/simulation
python3 simulate.py
python3 simulate.py --model gemini-3.8-flash --limit-subjects 1
python3 arm_a_report.py --help
python3 arm_a_report.py prepare
python3 arm_a_report.py score
```

报告需要本机已有 `responses.jsonl`。已有汇总在 `../output/`。
