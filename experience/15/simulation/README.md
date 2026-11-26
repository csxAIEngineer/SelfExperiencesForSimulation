# 15 ATUS 50 张叙事原卡（补充）


## 人物卡

人物卡在 `../persona/user_50_personas.jsonl`。脚本从该路径读取；题目录与人类份额仍从 `data/atus_qid9/` 读。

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


本实验：方法 `user_persona_card`，50 张 ATUS 叙事原卡，模型 deepseek-v4-pro，对照 Twin-2K 人类份额（QID9_1–40）。依赖历史 popbench 快照 `historical/popbench_snapshot/`，不是当前主线 `src/popbench`。

## 本目录文件

- `run_atus_user50_qid9_deepseek.py`：原实验入口（已改为以本仓库为根）

人物卡与题目录在本机 `data/atus_qid9/`（gitignore，需按 `data/DATA.md` 自行获取）。

## 如何运行

```bash
cd experience/15/simulation
python3 run_atus_user50_qid9_deepseek.py
```

输出写到仓库根 `runs/atus-qid9-user50-deepseek/`（已 gitignore）。需要 `CR_API_KEY`。历史脚本尚未在本仓库环境中跑通。
