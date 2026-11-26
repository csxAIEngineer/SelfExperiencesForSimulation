# 17 Work path 改写（补充）


## 人物卡

人物卡在 `../persona/user_50_personas_income_fixed_workpath_fixed.jsonl`。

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


本实验：在收入改写卡上，再改 >$50k 的 31 张 Work path。deepseek 在约 22 人处被叫停，不能和完整 50 人直接比较。

## 本目录文件

- `run_atus_user50_workpath_fixed_qid9_deepseek.py`

卡在本机 `data/atus_qid9/user_50_personas_income_fixed_workpath_fixed.jsonl`。

## 如何运行

```bash
cd experience/17/simulation
python3 run_atus_user50_workpath_fixed_qid9_deepseek.py
```

输出写到 `runs/atus-qid9-user50-workpath-fixed-deepseek/`。需要 `CR_API_KEY`。尚未在本仓库环境中跑通。
