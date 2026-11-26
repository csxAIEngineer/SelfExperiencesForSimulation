# 04 reasoning_effort 开/关对照


## 人物卡

人物卡在 `../persona/`。两份 reasoning 配置的 `cards_dir` 均为 `experience/04/persona`。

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


本实验：对可开关模型分别跑 `reasoning_effort=medium` 与显式 `none`。历史上 3 个模型对显式 `none` 返回 400。

## 本目录文件

- `simulate.py`：仿真入口
- `probe_reasoning.py`：短对话探测 API 是否接受该参数（会调用接口）
- `config.reasoning-medium.json`、`config.reasoning-none.json`

## 如何运行

```bash
cd experience/04/simulation
python3 simulate.py --reasoning medium
python3 simulate.py --reasoning none
python3 simulate.py --reasoning medium --model gemini-3.8-flash --limit-subjects 1
# 或直接给出配置路径
python3 simulate.py config.reasoning-medium.json
python3 probe_reasoning.py
```

必须用 `--reasoning medium|none` 或显式 JSON，避免误用默认配置。
