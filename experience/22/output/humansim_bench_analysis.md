# HumanSim Bench 数据分析（atypica-ai/humansim-bench）

克隆：`external/humansim-bench`（公开库，MIT 代码 + 数据 CC BY-NC 4.0，gitignore 不入公开库）。
分析日期 2026-12-15。仓库定位：**给定一个人的已知信息，预测他对未见事物的真实作答**，与真人对比。

## 1. 仓库结构

| 路径 | 内容 |
|---|---|
| `datasets/concept-test-zh/` | 主基准 ConceptTest-ZH（HF 布局：README 卡 + `data/dev.jsonl`） |
| `extras/twin2k-purchase/` | Twin2K 购买预测（**Harbor 任务形态**，非 jsonl 数据集；见 §5） |
| `harness/` | Harbor 跑测：任务生成、agents（atypica Persona API / 普通模型）、评分、汇总 |
| `leaderboard/` | 官方计分口径 + 参照线（holdout 不公开） |
| `build/` | 原始素材→公开行的脚本（原始素材私有） |

## 2. ConceptTest-ZH 总览（dev 25 行 / 3 研究；holdout 72 不公开）

每行 = 同一人同一研究里「先看概念前的自述(profile)」+「随后对每个概念的独立作答(responses)」。模拟器拿 profile+setting+questions+stimuli 预测 responses。

| 研究 | 采集方式 | 公开/holdout | profile 字符(min/med/max) | 概念/人 | 题数 | primary |
|---|---|---|---|---|---|---|
| biscuit-2022 | 焦点小组(6人×8组,4城) | 12 / 36 | 557 / 1046 / 1513（**我方第三人称转述**） | 4 | 4 | liking 1–9 |
| toothpaste-2025 | 9天线上社区书面 | 10 / 30 | 5921 / 7532 / 12626（**本人原话**） | 8 | 3 | score 1–5(step0.5) |
| phone-2024 | ~3小时一对一深访 | 3 / 6 | 29287 / 35996 / 40533（**访谈本身**） | 8–9 | 3 | attraction 0–10 |

**三个研究 profile 形态/长度差异极大**：biscuit 是转述短文(~1k)、toothpaste 是本人原话(~8k)、phone 是完整访谈(~35k，**超 Atypica 20k 上限**，官方先用 gpt-6.1-sol 压到 15–18k)。

### 题目类型
- biscuit：全 scale ×4 — liking(1–9)、novelty(1–9)、purchase_intent(1–5)、times_of_10(0–10)。
- toothpaste：scale+choice+amount ×3 — score(1–5,step0.5)、would_try(yes/maybe/no)、price_120g(元,amount)。
- phone：全 scale ×3 — attraction/novelty/usefulness(均 0–10)。

### 城市/分组
- biscuit：太原6/上海6；office_worker6/student6；g4/g5 各6。
- toothpaste：北京4/上海4/成都1/广州1。
- phone：成都2/南京1（女大学生，多用旧/二手 iPhone）。

## 3. 作答矩阵与数据质量

- **154 个概念-作答对，504 个实填答案格，6 个缺失，48 个区间答案。**
- **缺失 6 格全是 toothpaste 的 would_try**（p01/02/04/08/09/10 各漏一个概念）——评分需按"未答剔除"处理。
- **区间答案 48 个全是 biscuit 的 times_of_10**（评分表给的是区间，如 `{min:1,max:2}`）——取中点或按区间处理。
- toothpaste score 有 **0.5 步长**（存在 4.5）。
- would_try 分布：yes 47 / maybe 13 / no 14。
- **概念跨人共享**：同研究内同 id 同文本（biscuit A/B/C/S；toothpaste CA–CH；phone F01–F10）；**呈现顺序按组变化**（biscuit g4 全为 B,A,C,S）。

### primary 题答案分布（真人）
| 研究 | n | mean | sd | 分布要点 |
|---|---|---|---|---|
| biscuit liking | 48 | 5.38 | 1.47 | 集中 4–7，几乎无 1/9 极端 |
| toothpaste score | 80 | 3.63 | 1.11 | 集中 3–4，5 有 20 个 |
| phone attraction | 26 | 7.54 | 1.80 | 偏高 6–10 |

## 4. 官方计分口径（leaderboard）

**逐人计算再对人平均；各研究分开报，绝不跨研究平均**（题目不同）。
| 指标 | 含义 |
|---|---|
| `mae_<q>` | 预测与真答案在该题量表上的平均距离 |
| `top_hit` | 预测 primary 最高的概念是否命中真人最高之一 |
| `rank_corr` | **同一人 across 概念**的 primary 预测 vs 真值 Spearman（任一侧全同分则剔除） |
| `hit_<q>` | choice 题命中率 |
| `logerr_<q>` | amount 题 mean\|ln(预测/真值)\| |

**参照线 = 同研究他人均值**（无 profile，知道概念但不知道人）。**`rank_corr` 是"是否读到了这个人"的首要指标**。
官方 holdout 参照：biscuit mae1.22/top0.58/rank0.29；toothpaste 0.83/0.60/0.31；phone 1.55/0.11/−0.07。

**我在 dev 上复算的他人均值参照**（小样本，与 holdout 不同人）：
| 研究 | mae | top_hit | rank_corr |
|---|---|---|---|
| biscuit | 1.08 | 0.58 | 0.39 |
| toothpaste | 0.84 | 0.50 | 0.39 |
| phone | 1.17 | 0.67 | 0.60 |

> ⚠️ 关键区别：这里的 `rank_corr` 是**within-person across-concepts**（这个人把概念排序排得对不对），**与我们 benchmark 的 D2（cross-person on a fixed item，固定题上人与人排序）是不同构念**。两者互补，不可混用。

## 5. Twin2K（extras/twin2k-purchase）—— 与我们 Twin-2K B 类定价任务同源

- **形态不同**：是 Harbor 任务模板（`template/` + `generate.py`），不是 ConceptTest 那种 jsonl。用户说"同样格式放进去了"，但实际 Twin2K 在 extras 里是任务形态，**尚未转成 ConceptTest 的 jsonl 行格式**。
- 任务：profile=三波在线调查（人口学/人格/价值观/认知/经济偏好），预测同一人对 **40 个杂货产品在各价格下买/不买**（逐题、按文件顺序、按所示价格）。**正是我们 Twin-2K B 类的定价 40 题**。
- `split.json`（冻结 2026-10-12）：development **100** 人 / holdout **300** 人 / unassigned 1408 / excluded 2 / consumed 0。holdout 含 '93','125','977'…（我们的 93 人锁定样本与之相关，需核对是否子集）。
- `product_price_lookup.json`：40 产品、349 个价格档、fittedOn 1658；yes 189 / no 251。

## 6. 对我们仿真工作的含义

1. **ConceptTest-ZH 是全新构念**：考"读人后预测其对具体产品概念的反应"，含 scale/choice/amount 三类题、within-person 概念排序。我们现有四维（D1 配对/D2 跨人/D3 分布/D4 结构）需扩展或新设指标对齐其 mae/top_hit/rank_corr/hit/logerr。
2. **phone 长 profile 是真实考点**：35k 字符超 Atypica 20k 上限，"如何处理长 profile"本身被测量。我们若跑 Atypica 需复现其 gpt-6.1-sol 压缩步骤。
3. **数据质量陷阱**（评分必须处理）：would_try 6 缺失、times_of_10 全区间、score 0.5 步长、概念顺序按组变。
4. **参照线很强**：他人均值 rank_corr 已有 0.29–0.60，模拟器要证明"读到了人"必须显著超过它（尤其 phone holdout 参照 −0.07，但 dev 0.60，小样本波动大）。
5. **Twin2K 定价任务可直接复用我们的 B 类管线**，但需对齐其 split（dev100/holdout300）与逐题价格呈现。
6. **样本极小**（phone 公开仅 3 人）：官方明言"差异要很大才显现"，任何结论需 CI/谨慎。

## 7. 待办建议
- 若要把 Twin2K 转成 ConceptTest jsonl 格式：需把 40 定价题写成 questions(choice yes/no)+stimuli(产品×价格)+responses，profile 用三波调查卡。
- 跑 ConceptTest-ZH dev：用 harness（需 Python3.12+Docker+Harbor），或我方直连先做 others-mean 与简单模型基线。
- 核对 our 93 人样本与 twin2k holdout300 的关系。
---

## 8. ConceptTest-ZH 评分指标精读（源码级，2026-12-17）

来源：`harness/concept_test/template/tests/score.py`（逐人评分）、`harness/summarize.py`（聚合）、`harness/agents/concept_test.py`（施测）。

### 8.1 主分 reward（Harbor 奖励，逐人）

```
reward = Σ_已答概念 (1 − dist(预测, 真值) / span) / 应评概念数
span = primary 题的 max − min
dist：真值是区间 {min,max} 时，预测落在区间内距离=0，否则到最近端点的距离；否则 |p−g|
```
- **缺失/不可读答案记 0 分**（分母仍是全部应评概念）→ 不答=重罚。
- 例：biscuit liking span=8，预测差 2 分 → 该概念得 0.75。

### 8.2 逐题指标（按题型分派）

| 指标 | 适用题型 | 定义 |
|---|---|---|
| `mae_<q>` | scale | 已答概念上平均绝对距离（题目自身单位；区间真值用区间距离） |
| `hit_<q>` | choice | 已答概念上选对的比例 |
| `logerr_<q>` | amount | mean \|ln(预测/真值)\|（对数误差，价格类） |

### 8.3 概念排序指标（primary 题，within-person across-concepts）

- `top_hit`：预测最高的概念是否命中真人最高之一（**并列都算对**）。
- `rank_corr`：预测 vs 真值的 **Spearman**（并列取平均秩）。
- **门控**：只有当**所有应评概念都有可读预测**时才计算这两个；任一侧全同分（flat）则 rank_corr 剔除。真值区间取中点参与排序。
- ⚠️ 这是「**这个人把概念排得对不对**」，不是我们 D2 的「固定题上人与人排得对不对」。

### 8.4 合法性与容错（read()）

- choice 必须 ∈ options；scale 必须 min≤x≤max（NaN 拒）；amount 必须 >0；bool 不算数值。
- 任一题非法 → **整张评分表作废**（read_sheet 返回 None），该概念最多重试 MAX_ATTEMPTS=3 次，仍失败则该概念未答（reward 记 0、排序指标被门控掉）。

### 8.5 聚合（summarize.py）

- **逐人算指标 → 对人取均值 ± 标准误**（stdev/√n），附 n。
- **各研究分开报，绝不跨研究平均**（题目不同）。
- 崩溃/超时的 trial 计入 errors，**不进任何均值与 n**。
- 成本：Persona API 行用 API 实收 `usage.cost`；bare-model 行按牌价折算（terra $1/$5、sol $2/$10、claude-opus-5 $5/$25 每 1M in/out）。

### 8.6 官方排行榜行（run.sh）与参照线

4 行并发：`atypica-persona-1`（PersonaApi agent）、`gpt-6.1-terra`、`gpt-6.1-sol`（BareModel）、`others-mean`（oracle）。
- **others-mean 参照线**：同研究他人均值（scale/amount 取均值、choice 取众数），无 profile、知道概念不知道人 → 对所有人给同一套概念排序。**模拟器要证明"读到了人"，首要看 rank_corr 是否超过它。**
- 官方 holdout 参照：biscuit mae1.22/top0.58/rank0.29；toothpaste 0.83/0.60/0.31；phone 1.55/0.11/−0.07。

### 8.7 施测协议（深访 profile 的处理）

- **逐概念、单历史**：setting.first → 概念1+评分表 → 作答 → setting.next → 概念2…（顺序=task.json，按组变化）。
- **PersonaApi**：tools=[think, fill_score_sheet]（一题一字段+enum，正是我们 qpb 用的官方 schema）；profile>20k 先用 **gpt-6.1-sol 压到 15–18k**（压缩指令保留原话/事实/习惯，删寒暄与主持人铺垫，第一人称），压缩成本计入该行、按 hash 缓存。
- **BareModel**：中文 system「你就是资料里的这个人…不要按一般人平均水平答」+ `<profile>`，逐概念回 JSON；GPT 走 Responses 端点 reasoning.effort=low。
- 两者都最多重试 3 次，失败概念留空。

### 8.8 与我们四维 benchmark 的对照

| HumanSim 指标 | 构念 | 对应我们的维度 |
|---|---|---|
| reward / mae | 逐概念数值接近度 | ≈ D1 配对精度（但连续距离而非 exact） |
| rank_corr / top_hit | **同人 across 概念**排序 | **新构念**（我们 D2 是 cross-person，互补不重合） |
| hit_<choice> | 分类命中 | ≈ D1（choice） |
| logerr_<amount> | 价格对数误差 | 新（我们 amount 未单独建维） |
| answered | 作答完整率 | 我们无（需补） |

**结论**：ConceptTest-ZH 考的是「读深访 profile → 预测此人对多个产品概念的反应」，核心判别量是 within-person 概念排序（rank_corr）能否超过他人均值参照线；与我们 PSI/Twin-2K 的 cross-person 保真是两套互补构念。
