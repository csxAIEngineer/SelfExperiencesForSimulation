# 10 双路思考 M0（自由合并 skill）


## 如何复现

```bash
cd experience/10
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 10   # 一键取回 raw（Release data-v2，7 模型 __dual-path）
cd simulation
python3 simulate.py
```
skill 正文在本实验 `config/skills/` 与 `src/popbench/simulate/dual_path.py`。本机仍未找到官方 M0 汇总表。

**raw 通道**：git 不含 `responses.jsonl`；本机镜像在 `output/responses/`（2026-11-27，7 模型 `__dual-path`，sha256 与源一致），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。注意 zip 里只有 raw 回答，**官方 M0 汇总表缺口依旧**。离线跑时把配置 `responses_dir` 从 `outputs/simulate` 改指 `output/responses`。 离线评测入口 `simulation/evaluate.py`（2026-11-28 加入，config 见 `simulation/evaluate.json`）：复现归档口径 + G1 四分数 + 0–200% 曲线；干预臂经 `align_buy` 映射、06 经 `skip_benchmark` 保持不发明二值投影。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

给模型一套「需求–价格双路思考」skill（版本 M0：自由合并，不是查表），在同一锁定样本的 40 道两选项定价题上看曲线与个体结构是否改变。这是后来 T0/P0 的前置臂，也是 G1 六套件里的「skill 优化」套件。

## 样本

与 01 相同。

## 人物卡

同 01。M0 改变的是解题 skill，不是人物卡内容。

## 模型

7 个模型在 `.../outputs/simulate/<model>__dual-path/` 下都有 `responses.jsonl`。缓存文件数多为 93，MiniMax 缓存为 92（以 jsonl 为准，不以缓存文件数为准，这是后续 T0 报告也强调的口径）。

## 状态

已完成。Skill 原文：`/Users/shaneson/Github/BenchMarkForSimulation-dual-path/skills/需求价格双路思考.md` 与 `need-price-dual-path-skill-source.md`。分析笔记在 WorkBuddy `_analysis/dual_path_m0_*`、`m0_mean_curve_*`。

## 复现

- **配置**：`experience/10/simulation/config.json`（`arm=dual-path`）。Skill 文稿：`config/skills/需求价格双路思考.md`。
- **缺口**：未在预期报告目录找到可公开的 M0 官方汇总表，故 output/ 暂无指标 CSV。MiniMax 缓存 92 个，以 jsonl 为准。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 10`（原 worktree `__dual-path/` 的本机镜像 + Release zip）；逐文件 sha256 见 `release_manifest.json`。

## 原路径（本机权威落盘，不是 git 副本）


- 回答：`/Users/shaneson/Github/BenchMarkForSimulation-dual-path/outputs/simulate/<model>__dual-path/`
- 日志：`.../outputs/simulate/dual-path-logs/`
- 配置：`config/` 下 dual-path 相关 json（工作树内）
- 运行脚本：`scripts/run_dual_path_all.sh`
- 设计文稿：`/Users/shaneson/WorkBuddy/2026-11-06-15-39-01/26_需求价格双路思考_skill.md`

**evaluate 口径（2026-11-30 改）**：以 **benchmark 四分数（S_pos/S_r/S_sd/S_gate）为主输出**，并给 vs 01 默认臂的分数空间差（`--baseline-reports` 默认读 01 报告），判 skill 是否提升（|Δgate|>1 记提升/下降）。产出 `outputs/evaluate/experience10/benchmark_scores.csv`。**本文件故意偏离 01 通用 evaluate，勿同步覆盖**。核验：7 模型 S_gate 与 13 计分卡 suite 6 · wave4 逐一致。

| 模型 | S_pos | S_r | S_sd | S_gate | 01 gate | Δgate | 判定 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gemini-3.8-flash | 70.96 | 41.38 | 56.84 | 41.38 | 45.74 | −4.36 | 下降 |
| claude-opus-5-5 | 71.51 | 41.35 | 58.29 | 41.35 | 46.42 | −5.06 | 下降 |
| gemini-3.5-flash | 48.25 | 41.28 | 58.34 | 41.28 | 51.34 | −10.06 | 下降 |
| gemini-3.5-flash-lite | 41.78 | 17.08 | 58.87 | 17.08 | 33.05 | −15.97 | 下降 |
| deepseek-v4-flash | 60.22 | 28.18 | 66.42 | 28.18 | 37.84 | −9.66 | 下降 |
| MiniMax-M3.1-Flash | 34.60 | 31.01 | 73.55 | 31.01 | 29.23 | +1.78 | 提升 |
| deepseek-flash | 54.16 | 12.15 | 47.74 | 12.15 | 22.92 | −10.77 | 下降 |

结论：M0 自由合并 skill **6/7 模型门控分下降**（lite −15.97 最重），无人过 50 线；"分两路想再自由合并"不是保真解药，合并步需约束 → 催生 11（T0 查表）/12（P0 概率表）。
