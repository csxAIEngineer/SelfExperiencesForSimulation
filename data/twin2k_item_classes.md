# Twin-2K 题目分类（按测量尺度，供四维 benchmark 用）

数据源：`data/twin2k/question_catalog_and_human_response_csv/question_catalog.json`（256 条记录 / **246** 个不重复 QuestionID / `csv_columns` 去重 760 列）。
分类原则：**指标必须对"不改变意义的重命名"不变**——名义→置换不变量，序数→单调不变量，等距→正线性不变量。
金标：非定价题取 `wave1_3_response_label.csv`（Wave 4 只含 QID9 定价与部分区块），定价取 `wave4_response_label.csv`。

## 1. 六类总表

| 类 | 含义 | qid | cols | 打分维度实现 | 现状 |
| --- | --- | --- | --- | --- | --- |
| **B** | 二值（0/1 语义固定） | 75 | 75 | D1 exact（编码对齐）/ D2 购买率 / D3 categorical TVD / D4 SD比 | 已实现；**应追加 181 cols（见 §3）** |
| **N** | 名义多选项（>2 选项，无顺序） | 65 | 65 | 同 B 但标签置换不变 | 已实现（14 支持 4,718 行） |
| **O** | 序数 / 连续数值 | 460 | 460 | D1 exact+±1+1−MAE/span / D2 秩均值 / D3 分箱 TVD / D4 SD比 | 已实现；**混入 168 个二值、漏 19 个数值（见 §3）** |
| **T** | 开放题（无选项结构） | 9 | 43 | 暂不纳入，单列解析/语义质量 | 已排除；**其中 19 个实为数值题** |
| **X** | 多选（MAVR/MAHR） | 21 | 84 | 暂不纳入（答案是被选集合） | 已排除 |
| **DB** | 描述块（无作答列） | 14 | 0 | 不评 | 已排除 |

## 2. O 类五个子形态（本次补齐）

`QuestionType × Selector × Columns` 决定形态；**同一 O 类内部尺度差异极大，估计量必须分形态选**。

### O-A 命名 Likert（≤5 档文本标签）— 14 qid / 211 cols
真序数。答案=标签文本。

| qid | 区块 | cols | 刻度 |
| --- | --- | --- | --- |
| QID25 | Personality（BFI 式特质） | 44 | 5 档 `Disagree strongly … Agree strongly` |
| QID125 | Personality | 21 | 4 档 |
| QID232 / QID26 / QID233 / QID238 / QID35 / QID234 / QID237 / QID235 / QID236… | Personality | 20/18/16/15/12/12/12/6/… | 5 档 |
| QID287 | False consensus | 10 | 5 档 `Strongly oppose … Strongly support` |
| **QID27** | Personality | 13 | **2 档 → 应移入 B** |

估计量：D1 exact（主）+ ±1 容差（副，按 `Columns` 序位距离）；D2 秩均值 Pearson+Spearman；D3 分箱=刻度点；D4 秩均值 SD比+KS/energy。

### O-B 长刻度 Likert（6–9 档）— 8 qid / 69 cols
序数偏等距（自评重要性/可能性）。**答案存法混杂**：同一列既有 `'7'` 也有 `'Quite Important to me 5'` → 需先归一化到档位数字。

| qid | 区块 | cols | 刻度 |
| --- | --- | --- | --- |
| QID29 | Personality（24 项价值观重要性） | 24 | 9 档 `Not Important to me 1 … Highly Important to me 9` |
| QID236 | Personality | 13 | 6 档 |
| QID28 | Personality | 10 | 7 档 |
| QID30 | Personality | 8 | 9 档 |
| QID288 / QID289 | Non-experimental heuristics | 4/4 | 7 档 |
| QID159 / QID160 | Linda（无/含合取） | 3/3 | 6 档 |

⚠️ 当前 `options.index()` 对纯数字写法（`'7'`）匹配失败 → 这些 item 在 D2/D4 里被静默跳过、D1 记错。**需补档位归一化**。

### O-C 二选一强制选择（`Columns=["1","2"]`）— 14 qid / 168 cols　**误分在 O**
不是序数，是**二值选择任务**（经济偏好逐行在 A/B 间选，答案编码 `1`/`2`）。

| qid | 区块 | cols |
| --- | --- | --- |
| QID250 / QID251 / QID252 / QID276 / QID277 / QID278 / QID279 | Economic preferences | 各 14 |
| QID245 / QID248 | Economic preferences | 各 11 |
| QID244 / QID247 | Economic preferences | 各 10 |
| QID246 / QID250 余项 | Economic preferences | 9 |
| QID198 | Probability matching（Selector=Likert 但刻度 1\|2） | 10 |

→ **应归 B**：D2 标量是"选第 2 项的比例"（合法），D1 chance=0.5，D3 是 2 类别 TVD。留在 O 会污染 O 的 chance 基准。

### O-D 连续滑条（Range 0–100）— 3 qid / 12 cols
等距数值。当前处理正确（`numeric` + `span`）。

| qid | 区块 | cols | Range |
| --- | --- | --- | --- |
| QID290 | Non-experimental heuristics（公众支持率百分比估计） | 10 | 0–100 |
| QID154 / QID156 | Base-rate 30/70 engineers | 1/1 | 0–100 |

估计量：D1 exact 主报 + `1−MAE/span` 副报；D2 均分 Pearson；D3 10 分箱 TVD；D4 SD比+KS。

### O-E TE/SL 数值题 — 19 qid / 19 cols　**现被当 T 排除，应归 O**
`QuestionType=TE` 但 `Selector=SL`，人类答案 numeric 占比 ≥0.9 → 是**数值输入**，不是开放文本。

| qid | 区块 | 内容 |
| --- | --- | --- |
| QID44–QID51、QID53–QID55、QID123、QID124 | Cognitive tests | 数字类认知题（计数/推算/回忆数字） |
| QID164 / QID166 | Anchoring – African countries low/high | 比例估计（锚定效应核心因变量） |
| QID168 / QID170 | Anchoring – redwood low/high | 高度估计 |
| QID181 / QID182 | Sunk cost yes/no | 金额估计 |

→ 这批正是**测数值推断与锚定敏感性**的题，排除掉是浪费。归 O-D 同款估计量（有 Range 用 Range，无则用人类分布的 min/max 作 span 并声明）。

## 3. 两个缺口与对已有结果的影响

**缺口 1：O-C（168 cols）被归在 O 而不是 B。**
后果：21 里 O 类的 `chance` 实测 **0.309**（纯 5 档应为 0.20）——大量 2 选项题把瞎猜基准抬高了；14 的 O 类支持集里 Economic preferences 占 14,647 行（vs Personality 22,973），即**近 4 成 O 结果是二选一任务**。所以"O 类个体保真差"的结论方向不变（Personality 子集同样差），但**分数不可跨数据集直比**，且 S_D1 在 O 上被 chance 抬高而虚高。

**缺口 2：O-E（19 个数值题）被当开放题排除。**
后果：B/N/O 之外白丢 19 个可评项，包括锚定实验的核心数值因变量（QID164/166/168/170）。

**顺带发现的实现问题（O-B）**：`options.index` 对数字写法失败 → QID28/29/30/288/289 等 69 cols 在 D2/D4 被静默跳过、D1 记错。需补"档位数字归一化"（取标签里的数字，或按标签序位映射）。

## 4. 修正方案（待确认后实施）

| 动作 | 影响面 |
| --- | --- |
| O-C 168 cols → B 类；QID27 13 cols（2 档）→ B | B: 75 → **256** cols |
| O-E 19 数值题 → O 类（数值子类） | O: 460 → **298**（OA 198 + OB 69 + OD 12 + OE 19） |
| O-B 加档位归一化 | O 类有效项 +69，D2/D4 不再静默丢 |
| 重估三类噪声底锚（chance/tvd/D2 信度都会变） | 21 全部 tier 需重算 |
| 报告按子形态分层（OA/OB/OD/OE 各一列） | 新 profile 结构 |

**注意**：修正会改变 B/O 的 chance 与锚点 → **已有 tier 标签需重算**，但不会推翻方向性结论（B 类 3.5=T2 是纯定价口径，不受 O-C 迁入影响；14 的 O 结论会在"真序数子集"上重验）。

## 5. 不纳入项与原因

- **T 真开放（9 qid / 43 cols）**：Forward Flow 20 词联想（QID10）、经济偏好文本 QID271/272/275（18）、QID52 姓名回忆、QID268–270 长段自述 → 无选项结构，四维无定义；需语义/编码方案（v0.2 议题）。
- **X 多选（21 qid / 84 cols）**：全在 Personality（MAVR 自述 + MAHR），答案是被选集合 → 需集合距离（Jaccard/子集 TVD），另行设计。
- **DB（14）**：说明块，无作答列。
- **组间条件题**（Anchoring/Linda/Sunk cost/Probability matching 等各条件）：每人只答分配到的条件 → 完整个案政策下 D2/D4 支持集变小，噪声底估时已按"≥90% 覆盖"过滤。

## 6. 一句话

**Twin-2K 的"O 类"其实是四个不同尺度的混合体（真 5 档 Likert / 6–9 档长刻度 / 连续滑条 / 被误分的二选一），而 19 个数值 TE 题还漏在 T 里。** 补齐分类后，序数类分数才真正对应"序数量表"，二值强制选择回到 B，数值估计回到 O。