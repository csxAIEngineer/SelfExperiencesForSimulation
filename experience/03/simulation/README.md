# 03 免费档复现


## 人物卡

锁定样本在 `../persona/sample.json`。`free_price.json` 的 `sample` 已改为 `experience/03/persona/sample.json`。outcomes 仍从 `data/` 读。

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


本实验：在 01 的回答上统计免费档（tier 0 / 价格 `0.00`）需求，不调用模型。

## 本目录文件

- `free_price_demand.py`：入口（包装 `scripts/free_price_demand.py`）
- `free_price.json`：默认配置

## 如何运行

```bash
cd experience/03/simulation
python3 free_price_demand.py
```

需要本机已有 01 的回答文件。已有汇总在 `../output/`。
