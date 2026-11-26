# 18 映射修复前的 atus_expanded 多模型 n=50（补充）


## 人物卡

本实验没有预先生好的卡片文件。`pricing_models_cr.py` 从 `../persona/` 读取 Twin2K / BDM 科目表（符号链接，非拷贝），再在运行时用 `atus_expanded` 合成人物卡。模板在 `historical/popbench_snapshot/popbench/models/atus_expanded/`。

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


本实验：方法 `atus_expanded`，定价 CR 多模型 n=50（Twin2K QID9 + BDM lettuce）。总任务历史上未全部完成。使用历史 popbench 快照。

## 本目录文件

- `run_pricing_models_cr.py`：仿真入口
- `score_pricing_models_cr.py`：离线对照表（不调用模型）
- `pricing_models_cr.py`：本实验共享常量和路径

## 如何运行

```bash
cd experience/18/simulation
python3 run_pricing_models_cr.py
python3 score_pricing_models_cr.py
```

输出写到 `runs/cr-pricing-models-n50/`。仿真需要 `CR_API_KEY`。评分需要该目录下已有结果。尚未在本仓库环境中跑通。
