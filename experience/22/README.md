# 22 PSI 换卡对照：叙事卡 vs 仅人口学（80 序数单选题）

## 状态（2026-12-02）

**prep 完成；已按用户声明的 PSI 学术批准跑 BFI-2-only 试点（10 模型 × 两卡臂 × 30 人）。** simulate 三闸 fail-closed（PSI 批准 + stimuli + OCB/CWB 版权）。

已完成（2026-12-05）：CR API 九模型（gemini-3.8-flash / gemini-3.5-flash / gemini-3.5-flash-lite / claude-opus-5-5 / gpt-5.6-sol@T1 / **gpt-6.1-terra** / deepseek-v4-flash / deepseek-flash / MiniMax-M3.1-Flash）+ Qwen Token Plan（qwen4-max）× {narrative, demo} 两臂，各 30 人 × 60 道 BFI-2，共 1,200 批、72,000 条回答。
**核心结果**：gate v2 下**叙事卡臂 10/10 达 T2（个体级孪生）、demo 臂 3/10、T1 全不过**；叙事卡臂 8/10 进入人类半分信度带 [0.555, 0.816]（六模型 r 收敛到 0.567–0.629，跨五个厂商家族）；**仅人口学臂 0/9 进入**，其中 gpt 与 lite 为**负相关**（−0.077 / −0.075）。详见 [output/card_effect_models.md](output/card_effect_models.md)。注：22 只在可评行上算（与 21 的 unmapped 记错口径不同）。deepseek-v4-flash 首轮因 CR 返回**空 content**（非格式错）导致可评率 67.3%，已用「空响应重试 + 拆小批补齐」修复至 99.4%，其 Δr 由 −0.061 修正为 +0.091 → **九模型卡效应全部为正**。
未跑：OCB/CWB 20 题（版权闸）、全量 357 人。

**模型名单注意**：`gpt-6.1-terra` 不在共享 `cr_api.TEXT_MODELS` 内但活体可用，而名单内的 `gpt-6.1-sol`/`gpt-5.6-terra` 返回 400 → 本地名单已过时。共享包须与 01–12 逐字节一致，故用 22 本地扩展 `config/simulate.json: cr_extra_models` 放行。

## 设计

- **Persona 两臂**：narrative = 6 人口学 + Q1–Q32 原文问答；demo = 仅 6 人口学。同一批人、同一批题，只换卡 → 卡信息对个体保真的因果对照。
- **目标**：BFI-2 Item1–60 + OCB1–10 + CWB1–10 = 80 个 O 类序数单选（1–5）；金标 = 本人同卷（已 reverse-coded）；357 人 × 80 = 28,560 题，2 批 × 40/人。
- **评测**：21 的四维（D1 exact+±1 / D2 秩均值 r / D3 分箱 TVD / D4 SD+KS）+ 噪声底锚（单次施测 → item-split/person-split）+ gate v2。
- **读法**：Δ(narrative − demo) 的 S_D2/S_D4 = 卡信息因果贡献；若两臂仍全 T3 → 瓶颈不止卡信息。

## 两个数据事实（prep 已核实）

1. **量表题干不在数据集里**（只有 instrument 名：BFI-2、Spector 2010 OCB/CWB）→ stimuli 须从公开量表源获取（`config/stimuli.json`，含 text + reverse 键），未备好前 simulate 拒绝运行。
2. **上游 responses 已 reverse-coded** → simulate 对模型原始回答按 stimuli.reverse 反编码后再与金标比（raw_answer 与 csv_values 双落盘）。

## Stimuli 来源与版权（2026-12-02 补）

`config/stimuli.json` 80 题措辞 + reverse 键已备：
- **BFI-2 60 题**：Soto & John (2017) PsycTESTS 记录（doi:10.1037/t64008-000）原文；reverse 键 30 个（3,4,5,8,9,11,12,16,17,22,23,24,25,26,28,29,30,31,36,37,42,44,45,47,48,49,50,51,55,58），与 ShinyItemAnalysis 文档交叉一致。**许可明确允许非商业研究转载（须署名）**。
- **OCB 10 / CWB 10**：Spector, Bauer & Fox (2010) 附录 C/B 措辞（公开学位论文转载）。**OCB-C 标注 copyright 2009 Fox & Spector, All rights reserved** → 独立于 PSI 的版权闸 `scales_approved`（默认 false）。
- 闸：simulate 需 `approved`（PSI，用户 2026-12-02 声明默认已批准=true）**且**（跑 OCB/CWB 时）`scales_approved`；`--blocks BFI2` 可只跑 60 题避开版权闸。
- 假设记录：Item1–60 顺序 = BFI-2 发表顺序；OCB/CWB 无 reverse 键；gold 已 reverse-coded（上游注明）。

## 许可纪律

来源 isle-dev/PSI；论文 arXiv:2502.12109；**学术使用须事先批准、禁商用**；无独立数据 LICENSE；开放题含可识别信息 → 卡文件只落 gitignore 的 `outputs/psi/`，**不入库**；`PSI_dataset.json` 不入库。

## 复现

```bash
cd experience/22
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements-dev.txt
python3 scripts/prepare.py          # 人类侧：items/gold/plan/cards + 锚点（无模型调用）
python3 -m pytest tests -q
python3 scripts/evaluate.py         # 人类基线 + 已有 responses 的四维/gate
# 批准后：置 approved=true、备好 config/stimuli.json，再
python3 scripts/simulate.py --arm narrative --limit-subjects 30
```

## 已入库汇总

`output/human_stats.json`（块覆盖/取值分布/人均分均值与 SD）、`output/anchors.json`（O 类噪声底锚）。
运行时：`outputs/psi/`（items/gold/plan/cards）、`outputs/benchmark4/`（profiles/summary）、`output/responses/`（raw，gitignore）。
