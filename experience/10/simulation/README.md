# 10 双路思考 M0


## 人物卡

人物卡在 `../persona/`。`config.json` 的 `cards_dir` 为 `experience/10/persona`。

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


本实验：需求–价格双路思考 skill（M0），7 个模型。仿真配置在 `config.json`（`arm: dual-path`）。skill 正文在仓库 `config/skills/需求价格双路思考.md`。

**缺口：** 本机未找到官方 M0 汇总表，因此 `../output/` 可能没有可对照的完整指标文件。

## 本目录文件

- `simulate.py`：仿真入口，默认 `config.json`
- `config.json`

无单独报告脚本；评测可走仓库根目录的 `scripts/evaluate.py`（需本机回答文件）。

## 如何运行

```bash
cd experience/10/simulation
python3 simulate.py
python3 simulate.py --model gemini-3.8-flash --limit-subjects 1
```
