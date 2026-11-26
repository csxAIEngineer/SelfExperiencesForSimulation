# 13 G1 六套件样本内评分


## 人物卡

锁定样本在 `../persona/sample.json`。`score_g1.py` 从这里读 93 人名单；wave 问卷与 outcomes 仍从 `data/` 读。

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


本实验：对六套已有仿真做 G1 门控样本内评分，不调用模型。二期因缺部分原始回答，历史上记为未提供。

## 本目录文件

- `score_g1.py`：已改为使用本仓库 `src/gated_bench` 与 `data/` 路径的评分脚本（来源：原 six-suites scorer，去掉写死的仓库路径）

锚点文件（只有样本哈希与门控阈值，无人级原文）在 `../output/anchors/insample93_wave3_anchors.json`。已发表的分数表在 `../output/g1_scorecard_insample93.csv`。

## 如何运行

```bash
cd experience/13/simulation
python3 score_g1.py
```

重评需要各套件的原始 `responses.jsonl`。默认会在本机以下目录查找，也可用环境变量改写：

- `SIMXP_SNAP_RESPONSES`（默认 `/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate`）
- `SIMXP_DUAL_RESPONSES`（默认 dual-path 工作树 `outputs/simulate`）
- `SIMXP_REF_RESPONSES`（默认 ref-price 工作树 `outputs/simulate`）
- `SIMXP_G1_ANCHORS`（默认本实验 `../output/anchors/insample93_wave3_anchors.json`）

新结果写到仓库根 `outputs/evaluate/g1_six_suites/`，不会覆盖 `../output/` 里已整理的分数表。该命令尚未在本仓库环境中重跑。
