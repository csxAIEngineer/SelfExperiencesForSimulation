# 04 reasoning_effort 开 / 关对照


## 如何复现

```bash
cd experience/04
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 04   # 一键取回 raw（Release data-v2，sha256 校验）到 output/responses/
cd simulation
python3 simulate.py --reasoning medium
python3 simulate.py --reasoning none
python3 probe_reasoning.py          # 会调用 API 做短探测
```
需要 `CR_API_KEY`。尚未在本仓库从头重跑。

**raw 通道**：git 不含 `responses.jsonl`；本机镜像在 `output/responses/`（2026-11-27，4 模型 × medium/none，sha256 与源一致），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。离线评测若用取回的 raw，把配置 `responses_dir` 从运行时目录 `outputs/simulate` 改指 `output/responses`。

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

已完成（4 模型对照）。接口探测记录见 `reasoning_probe.json`。

## 复现

- **配置**：`experience/04/simulation/config.reasoning-medium.json` 与 `config.reasoning-none.json`。
- **命令**：`python3 scripts/simulate.py <config> --model <可开关模型>`。可开关模型为 gemini-3.8-flash、gemini-3.5-flash、gemini-3.5-flash-lite、deepseek-flash。另 3 个模型显式 `none` 会 HTTP 400。
- **已放入的汇总**：`experience/04/output/reasoning_on_off_4models.csv`。

## 原路径（本机权威落盘，不是 git 副本）


- 评测：`/Users/shaneson/download/AiAgent/reports/reasoning-on-off/`
- 回答：`/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/<model>__reasoning-medium/` 与 `__reasoning-none/`
- 打包：`/Users/shaneson/download/AiAgent/raw/archives/reasoning__on-off.tar.gz`
- 探测脚本：`/Users/shaneson/AI Agent/scripts/probe_reasoning.py`
- 文稿：`/Users/shaneson/WorkBuddy/2026-11-06-15-39-01/13_推理开关的影响评估.md`、`16_推理开关实验数据核对与结构发现.md`
