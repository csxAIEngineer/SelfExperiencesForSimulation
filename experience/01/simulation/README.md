# 01 官方 demographics-only 定价基线


## 人物卡

人物卡在 `../persona/`（`cards.jsonl`、`sample.json`，符号链接到共享 `data/prepro`）。本目录 `config.json` 的 `cards_dir` 为 `experience/01/persona`。outcomes 仍从 `data/prepro/outcomes` 读。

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


本实验：锁定 Twin-2K 93 人、`basic-info-v2` 仅人口学卡，官方 8 模型、QID9 共 40 题两选项基线。

## 本目录文件

- `simulate.py`：仿真入口（包装仓库 `scripts/simulate.py`）
- `evaluate.py`：离线评测入口（包装 `scripts/evaluate.py`）
- `config.json`、`evaluate.json`：默认配置

## 如何运行

```bash
cd experience/01/simulation
python3 simulate.py
python3 simulate.py --model gemini-3.8-flash --limit-subjects 1
python3 evaluate.py
```

不传配置时自动使用本目录的 JSON。新结果写到仓库根 `outputs/`（已 gitignore）。评测需要本机已有 `responses.jsonl`，该文件不入库。
