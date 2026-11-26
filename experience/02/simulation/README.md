# 02 对 01 的四项个体指标离线重评


## 人物卡

人物卡（锁定 93 人样本）在 `../persona/sample.json` 与 `cards.jsonl`。本实验只做离线重评，脚本主要读已有回答和 `data/` 里的 outcomes；样本名单与卡片在 `../persona/` 可见。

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


本实验：不对模型重新调用，只用 01 的已有回答，按官方四项个体指标重评。

## 本目录文件

- `evaluate.py`：离线评测入口（包装 `scripts/evaluate.py`）
- `evaluate.json`：默认配置

无仿真脚本，这是设计如此。

## 如何运行

```bash
cd experience/02/simulation
python3 evaluate.py
```

需要 01 的本机 `responses.jsonl`（不入库）。已有汇总表在 `../output/`。
