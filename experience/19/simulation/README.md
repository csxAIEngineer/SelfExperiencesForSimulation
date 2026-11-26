# 19 映射修好后的 atus_expanded，deepseek n=50（补充）


## 人物卡

从 `../persona/twin2k_500_pricing_subjects.jsonl` 读取科目表，运行时用 `atus_expanded` 合成人物卡。模板在 `historical/popbench_snapshot/popbench/models/atus_expanded/`。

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


本实验：QID 人口学映射修复后再跑同一方法，deepseek-v4-pro，历史上已完成。

## 本目录文件

- `run_twin2k_pricing_fixedcards_deepseek_n50.py`：仿真入口
- `pricing_models_cr.py`：共享常量（本实验运行时会把输出根改到下面的目录）

无单独评分脚本；指标写在运行输出的 manifest / 卡片结果里。

## 如何运行

```bash
cd experience/19/simulation
python3 run_twin2k_pricing_fixedcards_deepseek_n50.py
```

输出写到 `runs/twin2k-pricing-fixedcards-deepseek-n50/`。需要 `CR_API_KEY`。尚未在本仓库环境中跑通。
