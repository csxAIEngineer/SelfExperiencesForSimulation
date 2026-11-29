# 04 reasoning_effort 开 / 关对照


## 如何复现

```bash
cd experience/04
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 04 01   # 取 04 八臂 + 01 默认臂 raw（Release data-v2，sha256 校验）
cd simulation
python3 evaluate.py                 # 离线：12 行口径 + G1 四分数 + 曲线（无需密钥）
python3 simulate.py --reasoning medium   # 在线：需 CR_API_KEY
python3 simulate.py --reasoning none
python3 probe_reasoning.py          # 会调用 API 做短探测
```
在线仿真需要 `CR_API_KEY`，尚未在本仓库从头重跑。**离线评测已可完全复现**（2026-11-29 核）：`evaluate.py` 复现归档 12 行的 `individual_accuracy_micro / matched_mean_tvd / matched_mean_top1_acc`（12/12 逐一致，含默认臂），并产出 G1 四分数（与 13 计分卡 suite 4 · wave4 逐一致）与 0–200% 需求曲线。matched 口径注意：**unmapped 模型回复记为第三类**（不丢弃、不强制 0），按"丢弃"算会差 0.0007–0.0127。

**raw 通道**：git 不含 `responses.jsonl`；本机镜像在 `output/responses/`（2026-11-27，4 模型 × medium/none，sha256 与源一致），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。`simulation/evaluate.json` 的 `responses_dir` 已指 `output/responses`，无需手改。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

对能够显式开关推理的模型，比较三种请求：显式 `reasoning_effort=medium`、显式 `none`，以及 01 中省略该字段的默认目录。用来检查基线行为是否被「开着推理」解释掉。

## 样本

与 01 相同。

## 人物卡

同 01。本实验只改请求里的 `reasoning_effort` 字段，不改人物卡。

## 模型

完成开关对照的 4 个：gemini-3.8-flash、gemini-3.5-flash、gemini-3.5-flash-lite、deepseek-flash。

claude-opus-5-5、deepseek-v4-flash、MiniMax-M3.1-Flash 因显式 `none` 返回 HTTP 400，未做开关对照。

附属整理：gemini-3.5-flash-lite 在 medium 臂有未映射输出抽查，结论写在 `reports/lite-unmapped-audit/`，不单开编号。

## 状态

已完成（4 模型对照）。接口探测记录见 `reasoning_probe.json`。离线复现于 2026-11-29 核验通过（23 个单元测试 passed；12/12 行口径复现）。

## 结论（G1 分数空间，wave4 锚点）

12 个臂的 `S_gate` 全部等于 `S_r`（`S_sd` 处处更高）——**门控完全被个体区分卡住**。S_gate 矩阵：

| 模型 | 默认省略 | 显式 none | 显式 medium |
| --- | --- | --- | --- |
| gemini-3.8-flash | 45.74 | 42.87 | 36.94 |
| gemini-3.5-flash | **51.34**（n=89，诊断级） | 43.73 | 35.68 |
| gemini-3.5-flash-lite | 33.05 | 27.12 | 22.32 |
| deepseek-flash | 22.92 | 20.82 | 19.05 |

- **S_r 排序四模型一致：默认 > none > medium**。开思考交"S_r 税"：medium −3.9~−15.7 分、none −2.1~−7.6 分；无一臂官方过 50 线。
- **省略 ≠ 关思考**：默认省略臂 S_r 最优，API 默认仍在做某种推理；把默认当 none 会低估 2.9–7.6 分个体区分。
- **S_pos 涨跌救不了门控**：deepseek none 臂 S_pos +14.7 但 gate −2.1；lite medium 臂 S_pos −26.1（均值也错，含 unmapped 成分）属全维度坏。
- 结论：**推理设置不是基线个体保真失败的替罪羊**；瓶颈在卡信息/需求/参考价机制（06–12 继续检验）。
- 边界：温度 0 单次、n=93、差值未做显著性检验；lite medium 跌幅含接口/unmapped 成分（抽查报告在原路径 `reports/lite-unmapped-audit/`）。

## 复现

- **配置**：`experience/04/simulation/config.reasoning-medium.json` 与 `config.reasoning-none.json`；离线评测配置 `simulation/evaluate.json`（models = 8 个臂存储名，`responses_dir=output/responses`）。
- **命令**：在线 `python3 scripts/simulate.py <config> --model <可开关模型>`；离线 `cd simulation && python3 evaluate.py`（可加 `--model <存储名>`、`--curve`、`--anchors-wave`）。可开关模型为 gemini-3.8-flash、gemini-3.5-flash、gemini-3.5-flash-lite、deepseek-flash。另 3 个模型显式 `none` 会 HTTP 400。
- **已放入的汇总**：`experience/04/output/reasoning_on_off_4models.csv`；raw 镜像在 `output/responses/`（不入库），对外 Release zip 见 [DATA_RELEASES.md](../../DATA_RELEASES.md)。
- **复现核验**：12/12 行 matched/indiv 列与归档逐一致；G1 四分数与 13 计分卡 suite 4 · wave4 逐一致；`pytest tests -q` 23 passed。

## 原路径（本机权威落盘，不是 git 副本）


- 评测：`/Users/shaneson/download/AiAgent/reports/reasoning-on-off/`
- 回答：`/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/<model>__reasoning-medium/` 与 `__reasoning-none/`
- 打包：`/Users/shaneson/download/AiAgent/raw/archives/reasoning__on-off.tar.gz`
- 探测脚本：`/Users/shaneson/AI Agent/scripts/probe_reasoning.py`
- 文稿：`/Users/shaneson/WorkBuddy/2026-11-06-15-39-01/13_推理开关的影响评估.md`、`16_推理开关实验数据核对与结构发现.md`
