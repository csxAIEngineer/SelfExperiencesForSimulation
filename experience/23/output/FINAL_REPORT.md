# 实验 23 最终报告：HumanSim ConceptTest-ZH 仿真评测

## 1. 任务与范式

**范式**：用真人的开放问答/深访原文当 profile → 模型扮演这个人 → 预测其对一批新产品概念的量表反应 → 与真人真实答案对比。

- profile 与量表题来自同一人同一研究的前后两段；前段建人设，后段测反应，答案不泄露。
- 三个研究（公开 dev）：

| 研究 | 人数 | profile | 概念/人 | 题型 | primary |
|---|---|---|---|---|---|
| biscuit-2022 | 12 | ~1k 转述短文 | 4 | 全 scale | liking 1–9 |
| toothpaste-2025 | 10 | ~8k 本人原话 | 8 | scale+choice+amount | score 1–5 |
| phone-2024 | 3 | ~35k 深访逐字稿 | 8–9 | 全 scale | attraction 0–10 |

## 2. 评测指标

**主指标 within-person（读一个人）**，100 分制：
- S_rank = (rank_corr+1)/2×100（这人把概念排得对不对，50=瞎排）
- S_top = top_hit×100（抓没抓住最爱）
- S_reward = reward×100（逐概念数值接近度）

**基线**：真人均值（others-mean，其他真人 gold 均值，不读人）；真人本人=上限100。
**模型需 S_rank 超过真人均值才算读到人。** S_rank 稳(sd小)为主，S_top 飘仅作参考。

辅助 cross-person bench4 四维（D1配对/D2跨人/D3分布/D4结构），但小样本(n=3/10/12)下 D2/D3/D4 不可靠，仅方向参考。

## 3. 主结果：三研究 within-person 10次平均（mean±sd）


### biscuit-2022

| 来源 | S_rank | S_top | S_reward |
|---|---|---|---|
| **真人均值**(基线) | 69.7 | 58.3 | 86.5 |
| claude | 56.4±4.0 | 47.5±7.9 | 84.7±0.6 |
| **atypica** | 51.3±3.4 | 31.7±8.6 | 80.8±0.7 |
| minimax | 50.2±9.5 | 35.8±19.3 | 77.6±1.1 |
| **terra** | 50.2±4.0 | 36.7±9.0 | 79.1±0.4 |
| ds-flash | 46.9±6.7 | 30.8±7.9 | 84.6±0.7 |
| g3.5 | 44.6±2.4 | 23.3±7.7 | 79.0±1.4 |
| g3.5L | 44.6±5.5 | 30.0±11.2 | 80.9±0.5 |
| g3.8 | 44.0±3.5 | 31.7±11.7 | 81.0±0.9 |
| ds-v4 | 41.9±4.3 | 26.7±6.6 | 81.4±1.7 |

### toothpaste-2025

| 来源 | S_rank | S_top | S_reward |
|---|---|---|---|
| **真人均值**(基线) | 69.6 | 50.0 | 78.9 |
| claude | 68.3±2.2 | 16.0±8.4 | 78.2±0.6 |
| g3.5 | 66.6±1.7 | 26.0±12.6 | 76.8±1.0 |
| g3.8 | 64.4±3.0 | 11.0±7.4 | 75.3±1.3 |
| **terra** | 62.0±1.6 | 17.0±6.7 | 76.1±1.0 |
| ds-flash | 59.2±5.8 | 11.0±7.4 | 78.4±1.5 |
| ds-v4 | 57.5±5.6 | 6.0±8.4 | 78.6±1.3 |
| g3.5L | 57.5±2.2 | 38.0±11.4 | 73.5±0.9 |
| **atypica** | 56.7±3.2 | 5.0±5.3 | 77.6±0.7 |
| minimax | 54.3±4.3 | 30.0±16.3 | 73.7±1.5 |

### phone-2024

| 来源 | S_rank | S_top | S_reward |
|---|---|---|---|
| **真人均值**(基线) | 80.0 | 66.7 | 88.3 |
| g3.8 | 75.6±2.0 | 40.0±14.1 | 81.5±1.3 |
| g3.5 | 75.3±2.7 | 33.3±0.0 | 83.4±1.4 |
| ds-v4 | 75.1±4.7 | 36.7±18.9 | 85.9±2.4 |
| g3.5L | 71.4±2.0 | 36.7±10.5 | 78.2±2.2 |
| ds-flash | 69.2±4.8 | 33.3±22.2 | 82.1±1.4 |
| claude | 68.5±2.0 | 36.7±10.5 | 82.5±1.2 |
| minimax | 68.4±5.1 | 46.7±23.3 | 86.5±1.0 |
| **atypica** | 68.3±0.9 | 56.7±16.1 | 87.5±0.6 |
| **terra** | 66.2±4.6 | 40.0±14.9 | 82.3±5.2 |

## 4. 核心结论

1. **三研究全员 S_rank < 真人均值基线**：10次平均后仍无一模型稳定超过『不读人』基线。当前模型从开放问答提取个体偏好、映射到量表反应的能力不足，读 profile 的增益尚未体现。
2. **S_rank 是可靠主指标**（sd 1.6–9.5）；S_top 飘（sd 5–34）只作参考。terra phone 单次 S_top=100 确证是运气（10次平均 40）。
3. **没有全能冠军**：claude 在 biscuit/toothpaste 领先，g3.8/g3.5/ds-v4 在 phone 领先。
4. **Atypica（包装后的 terra）最稳但偏弱**：三研究 S_rank 中下（51/57/68），sd 最小；包装带来确定性、牺牲排序。底座 terra 中游，无突出。
5. **保守趋中是弱模型主因**：claude 打分压缩（toothpaste 全4、phone 不敢打10），削弱个体区分→S_top/rank_corr 受损。
6. **profile 深度关键**：biscuit 短转述卡全员失败；phone 深访相对好但仍不及基线。

## 5. profile 预处理 A/B（phone）

A=原始全文；B-extract=只留受访者话轮（去主持人噪声）。10次平均 S_rank：

| 模型 | A-full | B-extract | Δ |
|---|---|---|---|
| ds-v4 | 75.1 | 77.7 | +2.6 |
| g3.5 | 75.3 | 75.8 | +0.5 |
| g3.8 | 75.6 | 74.6 | -1.0 |
| ds-flash | 69.2 | 72.3 | +3.1 |
| minimax | 68.4 | 72.1 | +3.7 |
| claude | 68.5 | 70.4 | +1.9 |
| g3.5L | 71.4 | 69.6 | -1.8 |
| atypica | 68.3 | 67.9 | -0.4 |
| terra | 66.2 | 67.3 | +1.1 |

**结论**：extract 有温和普遍增益（+1~+4），但远小于单次表象（claude 单次+8 实为运气，10次仅+1.9）。去噪是改进非银弹，无法弥补保守趋中根本倾向。

## 6. 局限与待办

- **样本极小**（n=12/10/3）：10次平均只降运行噪声，降不了样本噪声；phone n=3 基线本身虚高。定论需 holdout 更大样本。
- **cross-person 四维在小样本不可靠**：phone D2≈1 是 3 点伪高；应 n≥30 才用（Twin-2K/PSI 场景）。
- **top_hit 定义宽松**（并列都算）+概念少→虚高，需配合 rank_corr。
- 待办：extract 普适性验证（toothpaste/biscuit）；更强个体偏好建模；holdout 扩样。

## 7. 复现

```bash
python3 scripts/prepare.py --study <study>
python3 scripts/simulate.py --model <m> --study <s> [--run N] [--profile-mode extract]
python3 scripts/atypica_concept.py --study <s> [--run N] [--profile-mode extract]
python3 scripts/within_person.py            # 单次 within-person
python3 scripts/average_runs.py --study <s> [--profile-mode extract]  # 10次平均
python3 scripts/bench4_all.py               # cross-person 四维
```
数据：external/humansim-bench（公开库）；结果 output/averaged__*.json、bench4_all.json。
