# 12 概率臂 P0


## 人物卡

人物卡在 `../persona/`。`config.P0.json` 的 `cards_dir` 为 `experience/12/persona`。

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


本实验：概率臂 P0。默认配置为样本内；样本外变体用 `--arm` 覆盖。历史上 `deepseek-v4-flash` 不完整。

## 本目录文件

- `simulate.py`：仿真入口，默认 `config.P0.json`
- `config.P0.json`

## 如何运行

```bash
cd experience/12/simulation
python3 simulate.py
# 默认 config.P0.json 的 arm 是 dual-path-table-P0（样本内）
python3 simulate.py --limit-subjects 1
# 样本外：用 --arm 覆盖（历史名称）
python3 simulate.py --arm P0-oos100
python3 simulate.py --arm P0-oos1865
python3 simulate.py --arm P0-oos1965
```

已有主结果汇总在 `../output/`。
