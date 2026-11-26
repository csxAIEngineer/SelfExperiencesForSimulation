# 14 同一套人物卡的全题模拟（已暂停）


## 人物卡

人物卡在 `../persona/`。`config.example.json` 的 `paths.cards` / `paths.sample` 已指向 `experience/14/persona/`。问卷金标仍从 `data/twin2k/` 读。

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


本实验：同一套 93 人 `basic-info-v2` 卡，跑全部非人口学作答单元（每人 16 批，每模型 1488 批）。因 CR 窗口预算超限已暂停，不要改暂停中的 `BenchmarkForSimulation2` 运行目录。

## 本目录文件

- `run.py`：入口，调用 `src/demo_sim`
- `config.example.json`：本仓库路径；输出目录是 `<repo>/outputs/demographics-only-93`，不是 BenchmarkForSimulation2

## 如何运行

```bash
cd experience/14/simulation
python3 run.py dry-run
python3 run.py build-plan
python3 run.py simulate --model gemini-3.5-flash-lite --limit-subjects 1
python3 run.py report
```

不传 `--config` 时自动使用本目录 `config.example.json`。断点续跑也只应写到本仓库 `outputs/demographics-only-93/`。需要 `CR_API_KEY`。尚未在本仓库环境中从头重跑。
