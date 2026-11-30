# 21 四维 Twin-2K benchmark（配对 / 跨人 / 分布 / 结构）

## 如何复现

在本实验目录 `experience/21/` 下操作（不依赖仓库根的 `src/` 或 `scripts/`）。共享数据在 `../../data/`，各实验 raw 镜像在 `experience/NN/output/responses/`（先 `python3 ../../fetch_outputs.py --exp 01 10 11 12`）。

```bash
cd experience/21
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
cd simulation
python3 evaluate.py                 # 离线：四维 profile + 锚点 + 关键维门控 + 自检
```

默认配置 `simulation/evaluate.json`（`all_known=true` 跑 01/10/11/12 共 12 存储；`bootstrap=200`、`seed=42`、`selfcheck=true`）。产出在 `outputs/benchmark4/`（gitignore）：`profile__<exp>__<storage>.json`、`summary.csv`、`anchors.json`。已核汇总入库在 `output/`。

> **评测基础设施，不是新施测。** 21 不模拟模型，只把既有实验的回答按四维 benchmark 重评。设计公式见仓库根 [benchmark_design.md](../../benchmark_design.md)。

## 目的

把"像不像真人"拆成四个不可互代的维度，并按题型（测量尺度）换估计量：

| 维度 | 构念 | B 二值 | N 名义多选项 | O 序数/滑条 |
| --- | --- | --- | --- | --- |
| D1 配对精度 | 答对本人 | exact 0/1（unmapped 记错） | exact 选项 | exact + ±1 容差 / 1−MAE/span |
| D2 跨人相关 | 排序像不像 | 购买率 Pearson+Fisher CI | 正确率 Pearson | 秩均值 Pearson+Spearman |
| D3 分布保真 | 逐题分布 | categorical TVD/Top-1 + \|Δμ\| | 同左 | 分箱 TVD |
| D4 结构保真 | 个体差异结构 | SD比 + KS + energy/真人SD | 同左（正确率标量） | 同左（秩标量） |

T（开放题）暂不纳入；X（多选 MAVR/MAHR）暂不纳入。

## 样本

锁定 93 人（seed 42）；支持集 = 该存储实际回答且有人类金标的题。B 的跨人统计只用**双侧编码成功的完整个案**（与 person.py 同口径）；N/O 用 80% 映射阈值。金标 wave4 优先（定价留出），wave1_3 补非定价题。

## 人物卡

不施测新卡；沿用各被评实验的卡（主线 basic-info-v2）。`persona/` 仅 sample/cards 符号链接。

## 模型

被评存储：01 八模型默认臂；10 M0（gemini-3.8/deepseek）；11 T0（deepseek）；12 P0（deepseek）。N/O 的 model 侧待 14 全题 raw 到位后启用（锚点已就绪）。

## 锚点与门控

- **B**：人类重测（wave1_3↔wave4）锚：D1 acc 0.833 [0.812,0.854]、D2 r 0.824 [0.717,0.899]（列覆盖 ≥90% 过滤）。
- **N/O**：噪声底锚 = 题半split（D2 半分信度）+ 人半split（D3/D4 抽样噪声），B=200、seed 42。
- **门控 = 关键维**：`pass = D1_pass ∧ D2_pass`；N/O 的 D1 无锚 → 标注 N/A、门控退化为 D2。D3/D4 只报告不否决。默认不排名、无单一总分。

## 状态

已完成 B 类 12 存储评测（2026-12-01）。**gate 全 False**：D1 0.59–0.71 低于人类重测 0.833；P0 的 D3/D4 最优（tvd 0.060、KS 0.194）但 D1/D2 仍不过。自检 12/12 与 person.py ≤1e-16；合成测试 5/5。

## 复现

- **配置**：`simulation/evaluate.json` / `config/evaluate.json`；`--storages exp:storage` 可单评；`--reanchor` 重估锚点；`--bootstrap N` 调噪声底次数。
- **已放入的汇总**：`output/summary.csv`、`output/anchors.json`。
- **代码**：`src/bench4/{core,anchors,cli}.py`；入口 `scripts/evaluate.py` + `simulation/evaluate.py` 薄包装（与 01 同构）。
- **缺口**：N/O model 侧空（14 raw 未到位）；T/X 未纳入；12 的 oos 存储不在 KNOWN（cohort≠93，锚点不适用）。

## 原路径（本机权威落盘，不是 git 副本）

- 原型：`tools/benchmark4.py`（2026-12-01，已移入本实验，tools 下删除）。
- 运行时产物：`experience/21/outputs/benchmark4/`。
- 被评 raw：各实验 `output/responses/`（Release 归档见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。