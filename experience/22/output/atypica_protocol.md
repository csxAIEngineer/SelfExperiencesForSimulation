# Atypica 问法协议对照：batch vs onebyone（PSI BFI-2，narrative 臂，10 人 × 60 题）

运行 2026-12-09。两协议各跑一次，**全部原始响应体逐字落盘**（gitignore）：
- `outputs/atypica_proto/batch/raw/narrative__p0*_raw.jsonl`（366 行）
- `outputs/atypica_proto/onebyone/raw/narrative__p0*_raw.jsonl`（360 行）
每行 = 服务器响应体原样（id/model/output/stop_reason/usage）。

| 协议 | 问法 | S_D1 | S_D2 | S_D3 | S_D4 | exact | ±1 | r | SD比 | tvd | think | say | tier | 成本 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **batch** | 一个 stimulus 列全部 60 题，逐 action 回传 | 12.1 | 0.0 | 62.2 | 19.9 | 0.297 | 0.663 | **−0.478** | 0.199 | 0.378 | **0** | **0** | T3 | $0.48 |
| **onebyone** | 每题一个 stimulus，60 个 stimulus 单场完成 | 12.3 | 7.0 | 64.3 | 23.4 | 0.298 | 0.667 | **+0.057** | 0.234 | 0.357 | **0** | **0** | T3 | $0.54 |

参照（同 10 人同 60 题，直接 Likert，qwen4-max narrative）：r = **+0.784**，SD比 1.18。

## 三个结论

1. **问法能改变排序符号，但救不了保真**：batch 的 r=−0.478（反转）在 onebyone 下变成 +0.057（≈无信号，CI 含 0）。逐题单独问消除了"60 题一起呈现"带来的某种系统性倒序，但**没有产生真正的个体排序能力**（+0.06 vs 直接 Likert 的 +0.78）。
2. **离散压缩与问法无关**：两协议 SD比 0.199 / 0.234，几乎相同，都只有真人的 1/5 左右 → "答中间"是 atypica-persona-1 的稳定倾向，不是批量呈现的产物。S_D4 19.9/23.4 ≪ 50 → 两协议均 T3。
3. **言语化与问法无关，只与"是否被邀请"有关**：batch 与 onebyone 的 think/say 计数都是 **0/600**；而早前单题探针（明确写了"think aloud and speak freely…no one will judge"）2/3 的人产出了 think。→ 该模型默认沉默编码，只有显式邀请才言语化。

## 口径

- 评分复用 21 的 `bench4`（O 类）+ PSI 噪声底锚；`--dir atypica_proto/{batch,onebyone}`。
- 逐题明细见 `output/atypica_batch_scores.md` / `output/atypica_onebyone_scores.md`。
- n=10，CI 宽；结论为方向性。
