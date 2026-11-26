# 20 atus_expanded 与 skill 对照（补充）


## 人物卡

没有预先生好的卡片，本目录 `persona/` 也没有链接 353MB 的 pricing subjects（本脚本不读它）。运行时从仓库 `data/` 加载数据集缓存，再用 `atus_expanded` / `atus_expanded_skill` 合成。详见 `../persona/README.md`。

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


本实验：`atus_expanded` vs `atus_expanded_skill`，模型 deepseek-v4-flash。主目录历史上已结束；部分变体未完成。两套指标口径不同，不要把 manifest 里的 accuracy 和后来的六指标文件混用。

## 本目录文件

- `run_skill_compare_cr.py`：仿真入口（主目录 `cr-skill-compare-income50`）
- `score_cr_skill_compare_tvd.py`：TVD / Top-1 离线评分
- `score_cr_skill_compare_metrics.py`：六指标离线评分

变体目录（field-tendency、fisher-first 等）没有单独入口脚本；如需复现，要改 `OUT_ROOT` 或在原备份脚本上运行。不要把未完成变体当成主结果。

## 如何运行

```bash
cd experience/20/simulation
python3 run_skill_compare_cr.py
python3 score_cr_skill_compare_tvd.py
python3 score_cr_skill_compare_metrics.py
```

输出写到 `runs/cr-skill-compare-income50/`。仿真需要 `CR_API_KEY`。评分需要该目录下已有结果。尚未在本仓库环境中跑通。
