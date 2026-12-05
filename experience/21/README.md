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

## 全题 simulate（Qwen Token Plan，2026-12-01 新增）

21 现亦承载"Demographics-only 93 人全题（非人口学）模拟"（与 14 同设计）：`scripts/simulate.py`（provider=qwen，model=qwen3.6-flash，温度 0，8 并发），responses 落 `output/responses/qwen3.6-flash/`，评測同目录闭环（`--storages 21:qwen3.6-flash`）。
接口：`src/qwen_api/client.py`，prod host `https://token-plan.maas.qianwenaiapi.com`、key `TOKE_PLAN_QWEN_API_KEY`（.env，gitignore）、chat path `/compatible-mode/v1/chat/completions`（实测探测确定）；`config/qwen.json` env 优先于 QWEN_BASE_URL。
pilot（5 人）已验证：80 批 / 3,267 行 / 解析 ok 率 ~91%（批级）；全量 93 人后台运行中。
推理口径：**不传思考开关**（与 14"省略=默认"同哲学）；实证 qwen3.6-flash 默认非思考——缓存返回纯 JSON、usage 无 reasoning_tokens（2026-12-01 核）。显式 enable_thinking=false 会作废缓存，经决策保持现状。

## PSI 换卡对照（实验 22 的 benchmark 侧镜像，2026-12-02）

22 是独立完整实验（canonical）；21 保存同源镜像供 benchmark 侧分析：
- 代码：`scripts/psi_prepare.py` / `psi_simulate.py` / `psi_evaluate.py`（与 22 逐字节同源）、`scripts/psi_card_effect.py`（卡效应 Δ 分析）；
- 配置：`config/stimuli.json`（BFI-2 60 + Spector OCB/CWB 20，含 reverse 键与版权注明）、`config/psi_simulate.json`（三闸 fail-closed）；
- 已核 pilot 产物：`output/psi_pilot/`（两臂 profiles、summary、anchors、human_stats、**card_effect.json**）。

**pilot 卡效应（BFI-2 60 题 × 30 人，qwen4-max，0 解析错）**：Δ(narrative−demo) = S_D1 +8.2 / S_D2 +20.8 / S_D3 +19.6 / S_D4 +32.0；r 0.445→0.614、SD比 0.621→0.941 → 叙事卡全维提升个体保真，支持卡信息瓶颈假说；两臂仍 T3（卡在序数 exact 的 S_D1）。±1 容差两臂 0.81–0.83（narrative 略低）→ 叙事卡让回答更敢偏离模态且偏对方向。
许可：PSI approved=true（用户声明）；OCB/CWB 版权闸 scales_approved=false（待确认），`--blocks BFI2` 可避开。

## 目的

把"像不像真人"拆成四个不可互代的维度，并按题型（测量尺度）换估计量：

| 维度 | 构念 | B 二值 | N 名义多选项 | O 序数/滑条 |
| --- | --- | --- | --- | --- |
| D1 配对精度 | 答对本人 | exact 0/1（unmapped 记错） | exact 选项 | exact + ±1 容差 / 1−MAE/span |
| D2 跨人相关 | 排序像不像 | 购买率 Pearson+Fisher CI | 正确率 Pearson | 秩均值 Pearson+Spearman |
| D3 分布保真 | 逐题分布 | categorical TVD/Top-1 + \|Δμ\| | 同左 | 分箱 TVD |
| D4 结构保真 | 个体差异结构 | SD比 + KS + energy/真人SD | 同左（正确率标量） | 同左（秩标量） |

T（开放题）暂不纳入；X（多选 MAVR/MAHR）暂不纳入。**待修缺口**（见 [data/twin2k_item_classes.md](../../data/twin2k_item_classes.md)）：O-C 二选一 168 cols 误归 O（导致 O 的 chance 被抬到 0.309）、O-E 19 个数值 TE 题被当开放题排除、O-B 数字写法未归一化 → 修正后需重估锚点与 tier。**人口学（QID11–24）全类排除**：它们在 basic-info-v2 人物卡里已给模型，评它等于评"抄卡"而非模拟（2026-12-01 起，锚点同口径排除）。排除后目录支持：B 75 / N 65 / O 460 item。

## 样本

锁定 93 人（seed 42）；支持集 = 该存储实际回答且有人类金标的题。B 的跨人统计只用**双侧编码成功的完整个案**（与 person.py 同口径）；N/O 用 80% 映射阈值。金标 wave4 优先（定价留出），wave1_3 补非定价题。

## 人物卡

不施测新卡；沿用各被评实验的卡（主线 basic-info-v2）。`persona/` 仅 sample/cards 符号链接。

## 模型

被评存储：01 八模型默认臂；10 M0（gemini-3.8/deepseek）；11 T0（deepseek）；12 P0（deepseek）。N/O 的 model 侧待 14 全题 raw 到位后启用（锚点已就绪）。

## 四维打分（0–100，gate 暂挂）

`src/bench4/scores.py::four_scores`，越高越好；公式与锚：

| 分数 | 公式 | 锚/参照 |
| --- | --- | --- |
| S_D1 | 100·clip((acc−chance)/(ceil−chance)) | chance=逐题 1/选项数均值；ceil：B=重测 acc 0.833，N/O=1 |
| S_D2 | 100·clip(r/ceil) | ceil：B=重测 r 0.824，N/O=噪声底 CI 上界；**r 超 ceil 记 S_D2_over_ceiling=True**（clip 到 100 但标记可疑） |
| S_D3 | 100·clip(1−tvd) | 分布重叠度；人类噪声带另报 |
| S_D4 | 100·clip(sdr/ceil) | ceil：B=wave4 sdr_ceiling 0.929，N/O=1 |

读法示例：14 lite O = (25.8, 14.2, 65.3, 32.5) → 配对仅略高于 chance、排序几乎无、分布重叠 65%、离散压缩到 1/3。14 N 的 D2 标量已改为**非模态率**（两侧同构，去模态耦合；2026-12-01）：r 从混淆的 0.82–0.89 变为 **−0.13 / −0.01** → S_D2=0、gate=False、over_ceiling 消失；N 的 D4 也随之变为 0.26/0.35（强压缩）。限制：非模态率只测"偏离大众的程度"的排序，不测"偏离到哪个选项"，属粗粒度个体信号。N 锚点不变（1−x 线性变换不改变相关/信度）。gate 待讨论（当前仍并行输出旧 S_gate 与新关键维 gate 供对照）。

## G1 分数（B 类兼容旧口径）

B 类同时输出旧 G1 归一化分数（`src/bench4/scores.py`，与 01 evaluate.g1_scores 同公式、同 13 锚点，`--anchors-wave` 默认 wave4）：S_pos/S_r/S_sd/S_gate + criteria1–3。核验：12 存储 S_gate 与各自旧 evaluate 报告 ≤1e-14 一致。**新关键维门控与旧 S_gate 并行报告**，结论口径不同（旧只看排序/离散，新加 D1 答对本人）。

## 报数模板（孪生效果 = tier 标签）

运行时自动生成 `outputs/benchmark4/twin_report.md`（已核副本在 `output/twin_report.md`），每存储×题型一行：
`<模型> [<题型>] **T2/T1/T3** (T1=…, T2=…)；四维分 (…)；口径限定`。
纪律：T2 不蕴含 T1（3.5 即 T2✓T1✗，须显式注明）；T2 结论带"分数50+wave4锚"限定；T3≠实验失败（机制结论照报）。

## 门控 v2（2026-12-01 定稿：混合哲学 / T2=D1+D2+D4 / 按题型标签无总 gate）

`scores.py::tiers`，T1/T2 独立判定，tier=最高过者：

| Tier | 规则 | 含义 |
| --- | --- | --- |
| T1 分布级可用 | tvd ≤ 人类噪声带 CI 上界 ∧ ks ≤ CI 上界 | 聚合市场仿真够用 |
| T2 个体级孪生 | S_D1,S_D2,S_D4 ≥50 ∧ D2 Fisher CI 下界>0 ∧ 无 over_ceiling | person-level 数字孪生 |
| T3 描述级 | 其余 | 只报 profile，不下"像真人"结论 |

当前 standings：**01 gemini-3.5-flash (B) = T2**（57.9/51.3/67.3，但 T1=False：tvd 0.124>噪声带 0.091）；**12 P0 (B) = T1**（tvd 0.060≤0.091、ks 0.194≤0.250，个体维不足）；**其余全 T3**（含 14 全题 N/O）。旧关键维 gate 与旧 S_gate 仍并行输出供对照。

## 锚点与门控（锚点来源）

- **B**：人类重测（wave1_3↔wave4）锚：D1 acc 0.833 [0.812,0.854]、D2 r 0.824 [0.717,0.899]（列覆盖 ≥90% 过滤）。
- **N/O**：噪声底锚 = 题半split（D2 半分信度）+ 人半split（D3/D4 抽样噪声），B=200、seed 42。
- **门控 = 关键维**：`pass = D1_pass ∧ D2_pass`；N/O 的 D1 无锚 → 标注 N/A、门控退化为 D2。D3/D4 只报告不否决。默认不排名、无单一总分。

## 状态

已完成 B 类 12 存储评测（2026-12-01）；**14 全题（N/O）已评**（2026-12-01，3 存储：lite/3.5-flash 全量、deepseek-flash 仅 651 行部分）。

**14 全题结果（N/O；14:deepseek-flash 仅 651 行部分、n=1 完整个案，已排除不评；14:gpt-6.1-terra 于 2026-12-05 补跑满 1488 批、0 解析错）**

| 存储 | 类 | D1 | D2 r | D3 tvd | D4 SD比 | gate |
| --- | --- | --- | --- | --- | --- | --- |
| 14 lite | N | 0.504 | 0.825 | 0.429 | 0.815 | True* |
| 14 lite | O | 0.487 | 0.113 | 0.347 | 0.325 | False |
| 14 3.5-flash | N | 0.533 | 0.894 | 0.382 | 0.894 | True* |
| 14 3.5-flash | O | 0.503 | 0.126 | 0.306 | 0.321 | False |
| 14 deepseek-flash | N/O | 0.704/0.489 | n=1 不足 | 0.296/0.509 | — | False |

\* **N 的 gate=True 是构念混淆artifact，不可信**：模型标量=对金标正确率、人类标量=模态匹配自洽率，"像模态的人"既拿高人类标量又容易被模型答对 → r 被构造性抬高（0.82–0.89 远超噪声底 [0.519,0.721]）。N 的 D2 需换非混淆标量（见设计文档开放议题）后才能门控。
**O（序数）是真信号且更差**：r 0.11–0.13（远低于噪声底下界 0.400）、SD 比 0.32（强压缩）、D1 ≈0.49（4–5 选项近_chance）、tvd 0.31–0.35（噪声底 0.11–0.13 的 ~3 倍）→ **全题个体保真比定价更差**。**gate 全 False**：D1 0.59–0.71 低于人类重测 0.833；P0 的 D3/D4 最优（tvd 0.060、KS 0.194）但 D1/D2 仍不过。自检 12/12 与 person.py ≤1e-16；合成测试 5/5。

## 复现

- **配置**：`simulation/evaluate.json` / `config/evaluate.json`；`--storages exp:storage` 可单评；`--reanchor` 重估锚点；`--bootstrap N` 调噪声底次数。
- **已放入的汇总**：`output/summary.csv`、`output/anchors.json`。
- **代码**：`src/bench4/{core,anchors,cli}.py`；入口 `scripts/evaluate.py` + `simulation/evaluate.py` 薄包装（与 01 同构）。
- **缺口**：N/O model 侧空（14 raw 未到位）；T/X 未纳入；12 的 oos 存储不在 KNOWN（cohort≠93，锚点不适用）。

## 原路径（本机权威落盘，不是 git 副本）

- 原型：`tools/benchmark4.py`（2026-12-01，已移入本实验，tools 下删除）。
- 运行时产物：`experience/21/outputs/benchmark4/`。
- 被评 raw：各实验 `output/responses/`（Release 归档见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。