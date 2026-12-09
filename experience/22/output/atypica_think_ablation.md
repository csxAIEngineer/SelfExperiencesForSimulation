# 为什么我们的 Atypica 运行里 think=0（措辞消融）

原始证据（对 `outputs/**/*_raw.jsonl` 直接 grep `"type": "think"`，不经任何处理）：

| 设置 | 措辞 | think | say | item 数 |
|---|---|---|---|---|
| Persona API · 60 题一次列出 | 命令式 + "say nothing else that is not needed" | **0** | 0 | 600 |
| 协议 batch | 命令式（"one action per reply"） | **0** | 0 | 600 |
| 协议 onebyone | 命令式（"the only one to answer now"） | **0** | 0 | 600 |
| 单题探针（第一次） | **邀请式**："Think aloud and speak freely… no rush and no one will judge" | **2/3 人** | 0 | 3 |
| 单题探针（复跑，同措辞） | 邀请式 | **1/3 人** | 0 | 3 |
| 单题探针（对照） | 命令式（terse） | **0/3** | 0 | 3 |

## 结论

1. **think 不是被接口关掉，是被我们的提示词关掉的**：`tools` 里 think/say 始终打开；只有当 stimulus **显式邀请自由思考/发言**时才出现 think；命令式措辞（我们所有批量/逐题运行）一律 0。
2. **think 还是概率性的**：同一套邀请措辞两次运行分别得 2/3 与 1/3 → 不能把"某次没出 think"当作证据。
3. **say 在所有设置下都是 0**（含邀请式）→ 该模型在此类自评任务里不对外表态，只有内部 think。
4. 若要规模化拿到言语化：在 stimulus 里加邀请句即可；但注意 **think 会占用 round 配额**（Persona API 每 round ≤30 个 think/say/action），言语化越多、`max_items` 打断越频繁 → 请求数与成本上升。

原始逐轮响应：`outputs/atypica_single/narrative__p00*__Item1__{invite,terse}_raw.jsonl`（gitignore）。
