# 11 查表臂 T0 / T1（取消）/ T2（未跑）


## 如何复现

```bash
cd experience/11
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 11   # 一键取回 T0 raw（Release data-v2）
cd simulation
python3 simulate.py                 # 默认 T0
```
仅有已完成的 T0 入口；T1 已取消，T2 未跑。

**raw 通道**：git 不含 `responses.jsonl`；T0 本机镜像在 `output/responses/`（2026-11-27，deepseek-flash 93 人 3,720 行，sha256 与源一致），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。T1 仅 22 个缓存、T2 未跑，均不在归档内。离线跑时把配置 `responses_dir` 从 `outputs/simulate` 改指 `output/responses`。 离线评测入口 `simulation/evaluate.py`（2026-11-28 加入，config 见 `simulation/evaluate.json`）：复现归档口径 + G1 四分数 + 0–200% 曲线；干预臂经 `align_buy` 映射、06 经 `skip_benchmark` 保持不发明二值投影。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

把双路 skill 改成查表规则（T0），检验模型是否按表执行。计划中的 T1、T2 是查表规则的后续改版。三者放在同一编号，因为属于同一条迭代，且 T1/T2 都没有完成，不应各算一个已完成实验。

## 样本

与 01 相同。T0 正式统计强调：以 `responses.jsonl` 为准，不以 cache 文件数为准（T0 缓存曾为 92 个文件，但 jsonl 是 93 人、3,720 行）。

## 人物卡

同 01。查表写在 skill 里，不改人物卡。

## 模型

- T0：deepseek-flash，已完成。对照同一模型的 M0（10）和 01 默认两选项。
- T1：同一模型启动后因连接重置重试，随后在 2026-11-20 08:37（Asia/Shanghai）按用户要求停止（日志写 `STOP ... by user request (N2P3 change)`）。缓存 22 个文件，无完整 jsonl 评测。
- T2：有 skill 文稿与页脚实现草稿，未跑。

## 状态

T0 完成；T1 取消（部分缓存仍在，不要当成完整结果，也不要清理锁文件以外的「整理动作」去改源目录）；T2 未跑。T1 日志目录里仍有 `deepseek-flash.lock`，本仓库只记录，不去动它。

## 复现

- **配置**：`experience/11/simulation/config.T0.json`（`arm=dual-path-table`）。Skill：`config/skills/需求价格双路思考-查表.md`。
- **已放入的汇总**：`experience/11/output/dual_path_t0_params.csv`、`dual_path_t0_contrast.csv`、`dual_path_t0_summary.md` 等（已去掉逐人 raw 文本）。
- **缺口**：T1 于 2026-11-20 08:37（Asia/Shanghai）取消，缓存 22 个文件，不续跑除非另行决定；T2 未跑。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 11`；逐文件 sha256 见 `release_manifest.json`。

## 原路径（本机权威落盘，不是 git 副本）


- T0 回答：`/Users/shaneson/Github/BenchMarkForSimulation-dual-path/outputs/simulate/deepseek-flash__dual-path-T0/`
- T0 报告：`.../tmp-request-example/dual-path-T0-reports/dual_path_t0_summary.md`
- T0 日志：`.../outputs/simulate/dual-path-T0-logs/`
- T1 缓存：`.../outputs/simulate/cache/deepseek-flash__dual-path-T1/`（22 个文件）
- T1 日志：`.../outputs/simulate/dual-path-T1-logs/`
- Skill：`skills/需求价格双路思考-查表.md`、`...-查表-T1.md`、`...-查表-T2.md` 及对应 `*-source.md`、`tmp-request-example/t1-impl/`、`t2-impl/`

**evaluate 口径（2026-11-30 改）**：以 benchmark 四分数为主输出（单模型也如此），并给 vs M0(10) 与 vs 01 的 gate 差（`--m0-reports` / `--baseline-reports`）；`--json` 可另 dump 完整报告。产出 `outputs/evaluate/experience11/benchmark_scores.csv`。**故意偏离通用 evaluate，勿同步覆盖**。

| 臂 | S_pos | S_r | S_sd | S_gate | pass(1–3) |
| --- | --- | --- | --- | --- | --- |
| T0 (11) | 42.88 | 27.42 | 62.86 | 27.42 | False |
| M0 (10) | 54.16 | 12.15 | 47.74 | 12.15 | False |
| 默认 (01) | 33.07 | 22.92 | 58.81 | 22.92 | False |

T0−M0 = **+15.27**、T0−01 = **+4.50** → 查表约束在门控分上优于自由合并与默认，但三者均 <50 未过门；T0 的 S_pos 低于 M0（中价过买是表自身偏差），提升主要来自 S_r（12.15→27.42）。
