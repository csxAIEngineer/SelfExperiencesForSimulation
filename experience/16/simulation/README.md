# 16 收入改写卡（补充）


## 人物卡

人物卡在 `../persona/user_50_personas_income_fixed.jsonl`。两个运行脚本都从 `../persona/` 读卡。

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


本实验：同一批卡只改收入分布。deepseek-v4-pro 已完成；MiniMax 在约 25 人处被叫停，不能当 n=50 完整结果。

## 本目录文件

- `run_atus_user50_income_fixed_qid9_deepseek.py`
- `run_atus_user50_income_fixed_qid9_minimax.py`

卡在本机 `data/atus_qid9/user_50_personas_income_fixed.jsonl`。

## 如何运行

```bash
cd experience/16/simulation
python3 run_atus_user50_income_fixed_qid9_deepseek.py
python3 run_atus_user50_income_fixed_qid9_minimax.py
```

输出分别写到 `runs/atus-qid9-user50-income-fixed-deepseek/` 与 `runs/atus-qid9-user50-income-fixed-minimax/`。需要 `CR_API_KEY`。尚未在本仓库环境中跑通。
