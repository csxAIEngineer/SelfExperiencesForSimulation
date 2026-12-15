# 重大更正：Atypica 在 PSI 序数题上的"压缩/排序丢失"是我方计分 bug（漏反向计分），不是 Atypica 的问题

日期：2026-12-15。触发：用户质疑"Atypica 基于 gpt-terra，PSI 不可能差这么多"，遂用 Agent Teams（5 路 DeepSeek-V4.1-Flash 子 Agent）分析 Atypica 源码 `external/atypica-llm-app`，并做直连消融。

## 一句话结论

**之前所有"Atypica 序数题方差压到 1/5、跨人排序≈0、模型级失败、T3"的结论全部作废。** 真实原因是：PSI 的 gold 已反向编码（30/60 题为反向题），CR/Qwen 基线（simulate.py）做了反向计分，**唯独 Atypica 系列脚本存的是原始同意度、评分时没反向**，导致一半题目方向与 gold 相反，人为摧毁相关并压缩方差。补上反向计分到 Atypica 数据后，Atypica 与直连 terra 表现一致甚至更好。

## 证据链（三层互相印证）

### 1. 源码 5 路分析：没有任何压缩机制
- **底座确证 = gpt-6.1-terra**（`persona/types.ts:11-14`，2026-12-01 从 gpt-6-luna 换入），三端点同模型。
- **sampling 路**：未设 temperature/top_p/seed；无多次采样/投票/平均；默认 single；Verbalized Sampling 只在评测、未上线。
- **pipeline 路**：action.arguments 原样返回；Ajv `coerceTypes:false / useDefaults:false`；无 clamp/round/default/归一；重试（MAX_RETRIES=2）复用同一提示词，无"更保守"诱导。
- **prompts 路**：profile 原样注入 system，无摘要/截断；stimulus 不改写；无量表专用提示。
- **moderator 路**：无历史摘要/截断，profile 每轮完整重发；Persona 端点无主持人。
- **evals 路**：团队优化"说话像真人 + 同人设稳定"，明确"分布不归这个模型管"；81% 是同人自我一致性，非跨人分布保真。
→ 源码里找不到会把 1–5 压到 1/5 的机制。

### 2. 直连消融：同底座 + 同包装不压缩（n=30，同批人同题）
| 条件 | r | SD比 | 均值 |
|---|---|---|---|
| 基线：中性提示 + JSON + effort 省略 + temp0 | +0.568 | 1.013 | 3.68 |
| 仅改 reasoning_effort=low | +0.594 | 0.971 | 3.68 |
| 忠实复刻 Atypica 包装（personaSystem 原文 + 工具输出 + effort low + 不设温度 + 卡放 system），Chat Completions | +0.625 | 1.015 | 3.66 |
| 同上，**Responses 端点（= Atypica 实际用的接口）** | +0.662 | 1.021 | 3.66 |
| 换更轻的 gpt-6-luna + 同包装（Responses） | +0.490 | 0.875 | 3.57 |
| **真实 Atypica API q60（旧计分，未反向）** | **+0.142** | **0.194** | 3.13 |

→ effort 单独不是主因；personaSystem/工具/端点都不是主因；连更轻的 luna 也只 mild。**用源码里的包装 + 同底座，复现不出重压缩。**

### 3. 定位真因：反向计分缺失
- `outputs/psi/gold.json` 是 reverse-coded（`prepare.py:7`）；BFI-2 有 **30/60 反向题**（`config/stimuli.json` reverse 标记）。
- `simulate.py:172` 对 CR/Qwen 做 `scored = 6 - int(v) if reverse`；**Atypica 系列脚本（atypica_psi_qpb.py 等）存 `int(a[cid])` 原始分，未反向**；`atypica_score.py` / bench4 也未反向。
- 对同一份 Atypica q60 原始数据补反向：

| Atypica q60 narrative | r | SD比 | 均值 | exact |
|---|---|---|---|---|
| 未反向（旧） | +0.142 | 0.194 | 3.13 | 0.303 |
| **补反向（正确）** | **+0.640** | **1.044** | 3.65 | 0.398 |

补反向后与直连 terra 复刻（0.662 / 1.021）几乎相同。**bug 确证。**

## 修复

`scripts/atypica_score.py` 的 `load_ratings` 现按 `config/stimuli.json` 的 reverse 标记对原始分做 `6 - v`，与 gold 对齐（simulate.py 对 CR/Qwen 早已如此）。Atypica 运行脚本仍存原始同意度，反向统一在评分端做，避免双重反向。

## 更正后的 PSI 结果（n=30，正确反向计分）

| 施测 | 臂 | S_D1 | S_D2 | S_D3 | S_D4 | r | SD比 | tier |
|---|---|---|---|---|---|---|---|---|
| q1（60 请求/人） | narrative | 27.1 | 74.6 | 70.2 | 100 | +0.609 | 1.018 | **T2** |
| q30（2 请求/人） | narrative | 26.2 | 77.5 | 69.9 | 100 | +0.633 | 1.017 | **T2** |
| q60（1 请求/人） | narrative | 24.7 | **78.4** | 69.4 | 100 | +0.640 | 1.044 | **T2** |
| q1 | demo | 18.8 | 49.2 | 42.4 | 22.0 | +0.402 | 0.220 | T3 |
| q30 | demo | 22.1 | 53.3 | 50.5 | 40.6 | +0.435 | 0.406 | T3 |
| q60 | demo | 23.3 | 69.7 | 54.3 | 53.9 | +0.569 | 0.539 | **T2** |
| onebyone（旧协议） | narrative | 25.3 | 71.7 | 69.8 | 100 | +0.585 | 1.008 | **T2** |
| onebyone+邀请 | narrative | 24.8 | 72.5 | 69.1 | 100 | +0.591 | 1.027 | **T2** |

参照（22 主实验直接 Likert，n=30 narrative）：r +0.493~+0.629、S_D2 60.4~77.1、S_D4 73~100，10/10 T2。

## 更正后的结论

1. **Atypica 在 PSI 序数题上并不差**：narrative 臂 r 0.585~0.640、SD≈1.0、S_D2 71.7~78.4，**全部 T2**，与最好的直接 LLM 同档；q60 narrative 的 S_D2=78.4 是全 PSI 最高。用户的直觉正确。
2. **"施测方式（1/30/60 题、think、邀请、主持人）改变序数保真"的旧结论作废**：正确计分后各协议 narrative 都 T2、SD≈1.0，差异在噪声内。
3. **demo 臂仍弱于 narrative**（只有 14 项人口学）：q1/q30 demo T3、q60 demo 勉强 T2；这条方向性结论保留（卡信息量影响排序），但幅度远小于旧报告。
4. **Twin-2K 不受影响**：B/N 是分类标签题、无 Likert 反向计分；B 类 T2（S_D2 58.3）与 N 类全库 S_D2≈0 的结论照旧。
5. **n=10 的旧 Atypica 数据**（atypica_persona / atypica simulation）补反向后 narrative r 0.78~0.81、SD 1.42（过冲），但 n=10 CI 宽，不作准；以 n=30 qpb 为准。

## 教训

- **跨接口比较必须共用同一套计分口径**（尤其反向计分）。本 bug 使 Atypica 被系统性低估，且因"压缩在所有协议下恒定"而被误读为"模型级固有缺陷"——一个测量伪影恰好表现出跨条件不变性，极具迷惑性。
- 源码分析（5 路）+ 直连消融正确地排除了所有引擎层机制，最终把矛头引回我方测量，是有效的归因路径。

## 受影响的历史文档（结论以本文件为准）

`atypica_findings.md`、`atypica_wording.md`、`atypica_psi_qpb.md`、`atypica_test.md`、`atypica_persona_test.md`、`atypica_think_ablation.md` 中所有关于"Atypica PSI 序数压缩/排序丢失/模型级失败"的表述均已被本更正取代。