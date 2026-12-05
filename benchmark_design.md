# Twin-2K 四维 Benchmark 设计（v0.1 草案）

状态：设计稿（2026-12-01）。决策已定：D4 基础版；门控 = 关键维（D1+D2）；先文档后实现。
实现载体：`experience/21/`（`src/bench4/{core,anchors,cli}.py` + `scripts/evaluate.py` + `simulation/evaluate.py` 薄包装，与其他实验同构；2026-12-01 由 `tools/benchmark4.py` 原型移入）。本文档定义公式、表示、锚点与门控；与现行 G1 的迁移见 §6。

## 0. 范围与题型适用矩阵

Twin-2K 目录 246 个不重复 QuestionID，题型 MC / Matrix / Slider / TE / DB。DB（描述块）不评。
按测量尺度分四类表示（原则：指标必须对"不改变意义的重命名"不变）：

| 类 | 题型例 | 表示 | D1 | D2 | D3 | D4 | 锚点源 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B 二值 | 定价 QID9_1–40、yes/no MC | 0/1 购买码 | ✅ | ✅ | ✅ | ✅ | 人类重测（wave3↔wave4） |
| N 名义多选项 | MC 3–16 选项 | 选项标签 / 每人正确率 | ✅ | ✅ | ✅ | ✅ | D2 噪声底；D1 无锚→描述 |
| O 序数/数值 | Matrix Likert 行（O-A ≤5档 / O-B 6–9档）、Slider（O-D）、TE-SL 数值（O-E）；**O-C 二选一应归 B** | 秩 / 均分（声明等距假设） | ✅(±1 容差副报) | ✅ | ✅ | ✅ | D2 噪声底；D1 无锚→描述 |
| 明细与实测清点见 [data/twin2k_item_classes.md](data/twin2k_item_classes.md)。

| T 开放题 | TE / Forward Flow | 暂不纳入 | — | — | — | — | 单列解析/语义质量报告 |

**人口学排除**：QID11–24 在人物卡内（basic-info-v2），评测排除（否则测的是抄卡）；B/N/O 与锚点同口径排除后为 75/65/460 item。

非定价题**只有单次施测**（wave1_3 与 wave4 作答列零重叠）→ 无重测锚点；用 §4 的人类重抽样噪声底替代（D2），D1 在这些题型上只描述不门控。

## 1. D1 配对精度（Pairing）

定义：模型回答与**同一人、同一题**金标的匹配。

- B：exact 0/1 match。`unmapped/parse_error` 记**错**，不丢弃（进分母）。
- N：exact 选项 match（标签相等，置换不变）。
- O：主报 exact；副报 ±1 容差 match；Slider/数值另报 `1 − MAE/span`（span=量程）。
- 汇总：micro = 正确对 / 可评对（题加权）；macro = 人均匹配率的均值。分题型报 + 总 micro。
- 可评对 = 该题有人类金标且模型有回答（含 unmapped，记错）。冲突重复行剔除并计数。
- 完整个案政策：某人某题型映射率 < 80% 时，该人不进该题型的 D2/D4（D1 仍计），阈值声明可调。

## 2. D2 跨人相关（Ranking）

每人标量**按题型构造**（必须声明）：

- B：购买率 = 该人映射题上 0/1 均值。
- N：正确率 = 该人 exact match 比例；备选标量 = 所选选项真人热度均值 `mean log p_human(option)`（敏感性分析用）。
- O：均分（等距假设）或秩均值（仅保序）；主报秩表示，副报均分。

统计：Pearson r + Fisher z 95% CI（`z=atanh(r), se=1/sqrt(n−3)`）；O 另报 Spearman。
汇总：分题型报；跨题型 Fisher z 加权平均**仅作描述**（构念不同，不可当单一保真分）。
n = 该题型完整个案数；n<4 不报 r。

## 3. D3 分布保真（Distribution）

逐题（item-level，置换不变）：

- B/N：categorical TVD = ½Σ|p_model−p_human|（选项份额）；Top-1 = 众数选项是否一致。
- O：分箱 TVD（箱=刻度点）或 `1 − W1/span`（W1=一阶 Wasserstein）；主报分箱 TVD。
- 聚合子项（仅 B）：|Δμ| = |mean(模型人均率) − mean(真人人均率)|（= 聚合 TVD）。
- 汇总：mean over items；权重声明（题等权默认；产品等权作敏感性）。
- 报告逐题向量 + 均值 + bootstrap CI（重抽样人）。

## 4. D4 结构保真（Structure，基础版）

成分（不压单分）：

1. **SD 比** = sd(模型每人标量)/sd(真人每人标量)，ddof=1；<1 = 个体差异被压缩。
2. **分布距离**：模型 vs 真人每人标量分布的
   - KS 统计量（尺度-free，主报）；
   - energy distance（尺度依赖，除以真人 SD 标准化后副报）。
3. 报告按题型；B 的标量=购买率，N=正确率，O=秩均值。

（题间相关矩阵、行为结构检查为**已否决的扩展**，留待 v0.2 议题。）

## 5. 锚点与门控

### 5.1 锚点源

- **重测锚（仅 B）**：human wave3↔wave4 的 D1 exact-match、D2 r、D3 TVD、D4 SD比/KS，作为"人类自身噪声"参考（沿用 G1 锚点文件口径）。
- **噪声底锚（N/O，及 B 的敏感性）**：**题目随机半分**（item-split-half，B 次，默认 200、`--bootstrap` 可调）：人类 A 半题作"模型"、B 半题作人类：
  - D2：r(A 半标量, B 半标量) = 每人标量的**半分信度** → CI_low 为锚；
  - D3/D4：distance(A 半, B 半) 的分布 → CI_high 为锚（模型距离 ≤ CI_high = 与人类测量噪声不可区分）；
  - D1：人类自比恒为 1，**无信息** → N/O 的 D1 不设锚，只描述。
  - （不用"重抽样人"：同一人值不变，r/tvd/ks 会退化为 1/0/0。）
- 锚点缓存：`outputs/benchmark4/anchors.json`（含 seed、B、题型、CI；运行时产物，gitignore），可复算。

### 5.2 门控（关键维）

按题型：`pass_individual(type) = D1_pass AND D2_pass`，其中
- D1_pass：B 用重测锚（model acc ≥ 重测 acc 的 CI_low）；**N/O 的 exact-match 天花板无重测校准 → D1 完全不进 T2 门控**（只作描述，2026-12-05 实现回归本条；±1 容差口径与其 18/18 等价），并显式标注 d1_gates=False。
- D2_pass：model r ≥ 锚 CI_low（B 用重测 r 锚；N/O 用噪声底 r 锚）且 CI 不含 0。
- D3/D4 **只报告不否决**（带噪声底 CI 上下文）。
- 总体结论"个体级像真人"**只在有锚题型（B）上声明**；N/O 给描述性 profile。
- 默认**不排名、不给单一总分**；四维 profile + 适用矩阵为输出形态。

## 6. 与现行 G1 / 各实验 evaluate 的迁移

| 现行 | 新框架归属 |
| --- | --- |
| individual_accuracy_micro/macro | D1 |
| cross_person_pearson / r_person | D2 |
| matched_mean_tvd / top1 / \|Δμ\|(S_pos) | D3 |
| sd_ratio (S_sd) | D4 成分 1 |
| S_gate=min(S_r,S_sd*) | 废弃单 gate；改 §5.2 关键维门控 |
| G1 锚点文件 | B 的重测锚来源；N/O 换噪声底 |

各实验 evaluate（01–12）保留现状作"旧口径"；benchmark4 作为**新口径并行输出**，核对一致后逐步切换。07/10/11/12 的分歧 evaluate 不动。

## 7. 实现计划（tools/benchmark4.py）

1. 输入：responses 镜像 + outcomes + question_catalog（题型判定）+ sample；
2. 按题型切支持集 → 计算 D1–D4（公式见 §1–4）；
3. 锚点：B 读 G1 锚点；N/O 现算噪声底（B=1000, seed 42）并缓存；
4. 输出：`experience/21/outputs/benchmark4/profile__<exp>__<storage>.json` + `summary.csv` + `anchors.json`（已核汇总入库于 `experience/21/output/`；各实验 evaluate 保留旧口径并行）；
5. 自检：B 的 D2 r / D3 tvd / D4 sd 与 person.py / matched 块逐一致（≤1e-9）；
6. 验证集：01（8 模型）、10/11/12（skill 链）先跑 B；14 的 raw 到位后跑 N/O。

## 8. 开放议题（v0.2）

- TE 语义匹配方案；N 的 partial credit（选项语义距离）；
- D4 扩展：题间相关矩阵、行为结构检查（单调性/免费档理性/剂量形状）；
- 跨题型总分是否允许（默认否）；
- 14 全题的按题完整个案政策细化。