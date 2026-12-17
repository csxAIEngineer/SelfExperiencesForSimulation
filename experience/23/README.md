# 实验 23 — HumanSim ConceptTest-ZH（深访 profile → 概念测试量表）

把 atypica-ai/humansim-bench 的 **ConceptTest-ZH** 接进我们的仿真评测：用真人深访/自述的
**profile 原文当人物卡**，让模型扮演这个人，预测其对一批产品概念在一组量表题上的作答，
与真人真实答案对比。评分口径**移植自官方 harness**（`score.py`），并复现其 **others-mean 参照线**。

数据源：`external/humansim-bench/datasets/concept-test-zh/data/dev.jsonl`（公开 dev，holdout 不公开）。
本实验先跑 **biscuit-2022**（焦点小组热身 profile，~1k 字，4 概念 × 4 量表题）。

## 与 PSI/Twin-2K 的构念区别

| | 我们 PSI/Twin-2K | ConceptTest-ZH |
|---|---|---|
| profile | 人口学卡 / 叙述卡 | **深访/自述原文**（biscuit~1k、toothpaste~8k、phone~35k 字） |
| 任务 | 固定量表题、跨人保真 | 读人 → 预测此人对**多个产品概念**的反应 |
| 核心排序 | D2 cross-person（固定题上人与人） | **rank_corr within-person across-concepts**（此人把概念排得对不对） |
| 参照 | 人类重测/噪声底 | **others-mean**（他人均值，不知道人只知道概念） |

## 目录

```
23/
  scripts/prepare.py       # dev.jsonl -> outputs/<study>/rows.jsonl + meta.json
  scripts/simulate.py      # CR API 逐人逐概念施测（profile 原文当卡，单历史）
  scripts/score.py         # 移植官方 score.py：reward/mae/hit/logerr/top_hit/rank_corr/answered
  scripts/others_mean.py   # 参照线：同研究他人均值（无 profile）
  src/cr_api/              # 复用 22 的 CR 客户端
  outputs/biscuit-2022/    # rows.jsonl + meta.json（gitignore）
  output/responses/<model>__<study>/people/*.json
  output/scores__<model>__<study>.json
```

## 跑法

```bash
python3 scripts/prepare.py --study biscuit-2022
python3 scripts/simulate.py --model deepseek-v4-flash --study biscuit-2022 --workers 3
python3 scripts/score.py --model deepseek-v4-flash --study biscuit-2022
python3 scripts/others_mean.py --study biscuit-2022
```

## 首批结果：biscuit-2022（12 人 × 4 概念，primary=liking 1–9）

| 指标 | deepseek-v4-flash | others-mean 参照 | 判读 |
|---|---|---|---|
| answered | 1.000 | 1.000 | 都答全 |
| reward | 0.815 ± 0.023 | **0.849** ± 0.016 | 略低于参照 |
| mae_liking | 1.479 ± 0.183 | **1.208** ± 0.130 | 比参照差 |
| mae_novelty | 1.417 | 1.354 | 略差 |
| mae_purchase_intent | 0.854 | **0.646** | 差 |
| mae_times_of_10 | 1.312 | 1.167 | 略差 |
| top_hit | 0.250 ± 0.131 | **0.583** ± 0.149 | 明显差 |
| **rank_corr** | **−0.177** ± 0.142 | **+0.362** ± 0.141 | **远低于参照，且为负** |

### 结论（首批，deepseek-v4-flash）

1. **跑通了**：12 人 × 4 概念 = 48 张评分表全部答全（answered=1.0），CR deepseek 链路稳定。
2. **但没"读到人"**：核心判别量 rank_corr = **−0.177**，不仅远低于 others-mean 参照（+0.362），还是负的——
   说明 deepseek-v4-flash 用 biscuit 的短 profile（~1k 字转述）**没有恢复出这个人把 4 个饼干概念排序的偏好**，
   甚至不如"不知道人、只按概念大众均值"的参照线。top_hit 0.25 vs 参照 0.58 同样印证。
3. **数值接近度也偏弱**：reward/各 mae 均略逊于参照。即"扮演这个人"反而比"按大众平均答"更不准——
   典型的"profile 信息没用上 / 短转述卡信息不足"。
4. **样本极小**（n=12，rank_corr 可算 11 人），SE~0.14，结论需更多模型/更大样本佐证；但方向明确：
   **当前 deepseek-v4-flash + biscuit 短卡未通过"读人"检验**。

### 下一步
- 换更强模型（deepseek-v4-pro / gpt-6.1-terra / qwen4-max）对比，看 rank_corr 能否超过参照。
- 跑 toothpaste-2025（本人原话 ~8k 字）与 phone-2024（深访 ~35k 字，需压缩），检验"profile 越深是否越能读人"。
- 注意 biscuit profile 是**我方第三人称转述短文**，信息量本就低；phone 深访才是该 benchmark 的主考点。

## 评分口径（移植官方，详见 scripts/score.py）
- reward = Σ(1−dist/span)/应评数；缺失记 0；区间真值落在区间内距离=0。
- mae(scale)/hit(choice)/logerr(amount) 逐题；top_hit/rank_corr 仅在 primary 全答时算。
- 逐人算 → 对人 mean±SE；各研究分开，不跨研究平均。
## 01 官方模型横向对比（biscuit-2022，12 人 × 4 概念，primary=liking）

跑 01 的 official_eight 中除 gpt-5.6-sol（标注 do-not-call，新跑剔除）外的 7 个 + 参照线。
全部 answered=1.0（48/48 答全）。

| 模型 | reward | mae_liking | top_hit | **rank_corr** ± SE |
|---|---|---|---|---|
| **others-mean 参照** | **0.849** | **1.208** | **0.583** | **+0.362** ± 0.141 |
| claude-opus-5-5 | 0.841 | 1.271 | 0.500 | +0.068 ± 0.201 |
| gemini-3.5-flash-lite | 0.823 | 1.417 | 0.333 | +0.010 ± 0.182 |
| deepseek-flash | 0.859 | 1.125 | 0.250 | −0.218 ± 0.230 |
| gemini-3.8-flash | 0.820 | 1.438 | 0.250 | −0.143 ± 0.157 |
| deepseek-v4-flash | 0.815 | 1.479 | 0.250 | −0.177 ± 0.142 |
| gemini-3.5-flash | 0.771 | 1.833 | 0.167 | −0.186 ± 0.187 |
| MiniMax-M3.1-Flash | 0.760 | 1.917 | 0.250 | −0.222 ± 0.139 |

### 结论（横向）

1. **没有任何模型在 rank_corr 上超过 others-mean 参照（+0.362）**。最好的 claude-opus-5-5 也只有 +0.068，
   多数为负。即**用 biscuit 的短转述 profile（~1k 字），所有模型都没"读到人"**——扮演这个人反而不如按大众均值答。
2. **top_hit 同样全员低于参照**（参照 0.583；最高 claude 0.500，其余 0.167–0.333）。
3. **reward/mae 互有胜负但都贴近或略逊参照**：deepseek-flash reward 0.859 略高于参照 0.849、mae_liking 1.125 略好，
   但其 rank_corr −0.218 仍差——说明"数值接近大众均值"容易，"恢复个体概念排序"难。
4. **claude-opus-5-5 相对最好**（rank_corr +0.068、top_hit 0.500、reward 0.841 接近参照），是唯一 rank_corr 明显为正且 top_hit 较高的，但仍远未达参照。
5. **样本极小**（n=12，rank_corr 可算 8–11 人，SE 0.14–0.23），模型间差异多在噪声内；但"全员未超参照"这一方向性结论稳健。

### 解读
biscuit profile 是**第三人称转述短文**（信息量低），本就不是该 benchmark 的主考点。
"短卡读不到人"是数据限制 + 模型能力共同作用。真正检验要看 **phone-2024 深访（~35k 字）** 与 **toothpaste 本人原话（~8k）**。
