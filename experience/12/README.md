# 12 概率臂 P0（样本内、oos100、oos1865）


## 如何复现

```bash
cd experience/12
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 12   # 一键取回 raw（Release data-v2，12 套含 tail）
cd simulation
python3 simulate.py
python3 simulate.py --arm dual-path-table-P0-oos100   # 代码要求全名，README 旧简写 P0-oos100 不被识别
```

**raw 通道与口径**：git 不含 `responses.jsonl`；本机镜像在 `output/responses/`（2026-11-27，sha256 与源一致），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。归档含 deepseek-flash 的 P0/oos100/oos1865(+tail) 与两个 Gemini 的 P0/oos1965(+tail)。**oos1965 的"合并视图"原在 /tmp 已不存在**；归档给的是 front+tail 原始段，需本地重并（oos100+oos1865 front = deepseek 的 1965 视图）。不要把 oos1865 与 oos1965 写成同一次施测。 离线评测入口 `simulation/evaluate.py`（2026-11-28 加入，config 见 `simulation/evaluate.json`）：复现归档口径 + G1 四分数 + 0–200% 曲线；干预臂经 `align_buy` 映射、06 经 `skip_benchmark` 保持不发明二值投影。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

把查表决策改成概率抽样臂 P0，在锁定的 93 人样本内评估，并做样本外推广：oos100，以及更大规模的 oos1865。同编号收录这些范围，因为研究问题相同，只是评估人群不同。

本机实际还存在 Gemini 模型的 **oos1965** 目录（2058−93=1965，即除锁定 93 人以外的全体）。deepseek-flash 的大样本外目录名是 **oos1865**（并有 `*-tail` 续跑目录）。文档同时记录两者，避免把 1865 与 1965 混写成同一次施测。

## 样本

- 样本内：锁定 n=93、seed 42、40 题
- oos100：100 人样本外（G1 六套件里也曾把 oos100 标为与评估集零重叠的 `train_sample`，该 train 不参与 G1 锚点计算）
- oos1865：deepseek-flash 的大规模样本外
- oos1965：gemini-3.5-flash、gemini-3.8-flash 的大规模样本外

人物卡构建规则仍是 basic-info-v2；样本外人群不是那 93 人名单，但卡片格式相同。样本外具体名单以各次运行的 sample / manifest 为准，本仓库不复制。

## 人物卡

同系列的 `basic-info-v2` 定义。样本外是同一规则下的其他人，不是另一种 persona 语言风格。

## 模型

- 样本内 P0 有完整 jsonl：deepseek-flash、gemini-3.5-flash、gemini-3.8-flash
- oos100 / oos1865：deepseek-flash（含 `...-tail` 目录）
- oos1965：两个 Gemini（含 tail）
- deepseek-v4-flash 的 `__dual-path-P0` 缓存仅 21 个文件，视为不完整，不是正式完成臂

## 状态

主结果已完成。报告在 `tmp-request-example/dual-path-P0*-reports/`。WorkBuddy `30_论文框架_完整实验流程与思路.md` 记录了 2026-11-21 的官方 P0 / wave4 样本外核对。

## 复现

- **配置**：`experience/12/simulation/config.P0.json`（`arm=dual-path-table-P0`）。样本外还使用 `dual-path-table-P0-oos100` / `oos1865` / `oos1965` 等 arm 名。
- **已放入的汇总**：`experience/12/output/{insample,oos100,oos1865,oos1965}/` 下的 params / six_metrics / summary。
- **缺口**：deepseek-v4-flash 的 P0 仅 21 个缓存，不完整。不要把 oos1865 与 oos1965 写成同一次施测。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 12`；逐文件 sha256 见 `release_manifest.json`。

## 原路径（本机权威落盘，不是 git 副本）


- 回答：`/Users/shaneson/Github/BenchMarkForSimulation-dual-path/outputs/simulate/` 下 `deepseek-flash__dual-path-P0`、`...-P0-oos100`、`...-P0-oos1865`、`...-P0-oos1865-tail`，以及 `gemini-3.*__dual-path-P0`、`...-P0-oos1965`、对应 tail
- 报告：`tmp-request-example/dual-path-P0-reports/`、`dual-path-P0-oos100-reports/`、`dual-path-P0-oos1865-reports/`、`dual-path-P0-oos1965-reports/`，以及按模型拆开的 `dual-path-P0-gemini-*-reports`
- Skill：`skills/需求价格双路思考-查表-P0.md`
- 分析表：WorkBuddy `_analysis/p0_*`、`p0_oos100_*`、`p0_wave4_*`

**evaluate 口径（2026-11-30 改）**：以 benchmark 四分数为主输出，并给 vs T0(11)/M0(10)/01 的 gate 差（`--t0-reports/--m0-reports/--baseline-reports`）；oos 臂 G1 不适用（cohort≠93）只给 r/SD/|Δμ|。产出 `outputs/evaluate/experience12/benchmark_scores.csv`。**故意偏离通用 evaluate，勿同步覆盖**。

| 模型 (insample P0) | S_pos | S_r | S_sd | S_gate | Δvs T0 | Δvs M0 | Δvs 01 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| deepseek-flash | 95.66 | 24.40 | 63.26 | 24.40 | −3.02 | +12.25 | +1.48 |
| gemini-3.5-flash | 99.79 | 27.89 | 56.57 | 27.89 | n/a | −13.39 | −23.45 |
| gemini-3.8-flash | 86.85 | 26.02 | 54.66 | 26.02 | n/a | −15.37 | −19.73 |

P0 把 S_pos推到 86.9–99.8（分布水平近满分），但 S_r 24–28 → 三模型 gate 全 <50；对 deepseek 略优于默认/T0 之下、对 gemini 反而低于默认（默认 gemini-3.5 gate 51.34 本就最高）→ **概率表修水平不修个体，且效果模型依赖**。oos 个体 r 0.08–0.16 进一步衰减。
