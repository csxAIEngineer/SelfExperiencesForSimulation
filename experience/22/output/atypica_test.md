# Atypica 访谈接口在 PSI 上的评分（四维 benchmark，O 类）

接口：`POST /v1/simulation/responses`（内置主持人的访谈会话，非普通 chat completion）；PSI 的 BFI-2 题干放进 `guide`，参与者的作答经 `rate` action 回传 1–5 编码。
评分：复用实验 21 的 `bench4`（O 类估计量 + PSI 噪声底锚），与 22 的 CR/Qwen 双臂同一口径。

| 臂 | 人数 | 题数 | 可评对 | S_D1 配对 | S_D2 跨人 | S_D3 分布 | S_D4 结构 | D1 exact | D1 ±1 | r | SD比 | tvd | tier | 成本$ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| narrative | 10 | 60 | 600 | 12.5 | 0.0 | 64.5 | 19.5 | 0.3 | 0.655 | -0.447 | 0.195 | 0.355 | T3 | 1.6157 |
| demo | 10 | 60 | 600 | 10.8 | 0.0 | 47.0 | 16.5 | 0.287 | 0.722 | -0.492 | 0.165 | 0.53 | T3 | 1.4441 |

## 逐题对照（真人 gold vs Atypica）

| pid | Item1 | Item10 | Item11 | Item12 | Item13 | Item14 | Item15 | Item16 | Item17 | Item18 | Item19 | Item2 | Item20 | Item21 | Item22 | Item23 | Item24 | Item25 | Item26 | Item27 | Item28 | Item29 | Item3 | Item30 | Item31 | Item32 | Item33 | Item34 | Item35 | Item36 | Item37 | Item38 | Item39 | Item4 | Item40 | Item41 | Item42 | Item43 | Item44 | Item45 | Item46 | Item47 | Item48 | Item49 | Item5 | Item50 | Item51 | Item52 | Item53 | Item54 | Item55 | Item56 | Item57 | Item58 | Item59 | Item6 | Item60 | Item7 | Item8 | Item9 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
**narrative 臂**

| p000 | 4 vs 4 ✓ | 3 vs 4 ±1 | 2 vs 2 ✓ | 2 vs 2 ✓ | 4 vs 4 ✓ | 3 vs 4 ±1 | 3 vs 4 ±1 | 2 vs 2 ✓ | 1 vs 2 ±1 | 4 vs 4 ✓ | 4 vs 4 ✓ | 5 vs 4 ±1 | 2 vs 3 ±1 | 3 vs 4 ±1 | 2 vs 4 ✗ | 2 vs 3 ±1 | 3 vs 2 ±1 | 4 vs 3 ±1 | 1 vs 3 ✗ | 4 vs 4 ✓ | 3 vs 2 ±1 | 3 vs 3 ✓ | 2 vs 3 ±1 | 3 vs 2 ±1 | 3 vs 2 ±1 | 5 vs 4 ±1 | 4 vs 3 ±1 | 4 vs 3 ±1 | 3 vs 4 ±1 | 3 vs 3 ✓ | 2 vs 3 ±1 | 5 vs 4 ±1 | 3 vs 3 ✓ | 3 vs 3 ✓ | 3 vs 4 ±1 | 4 vs 2 ✗ | 2 vs 2 ✓ | 4 vs 4 ✓ | 3 vs 3 ✓ | 2 vs 3 ±1 | 4 vs 4 ✓ | 1 vs 4 ✗ | 2 vs 5 ✗ | 2 vs 3 ±1 | 4 vs 4 ✓ | 4 vs 2 ✗ | 3 vs 2 ±1 | 5 vs 4 ±1 | 4 vs 4 ✓ | 3 vs 3 ✓ | 4 vs 3 ±1 | 4 vs 2 ✗ | 4 vs 4 ✓ | 3 vs 2 ±1 | 3 vs 3 ✓ | 3 vs 3 ✓ | 3 vs 2 ±1 | 5 vs 4 ±1 | 2 vs 3 ±1 | 4 vs 2 ✗ |
| p001 | 2 vs 3 ±1 | 3 vs 5 ✗ | 2 vs 5 ✗ | 2 vs 4 ✗ | 4 vs 5 ±1 | 2 vs 1 ±1 | 4 vs 5 ±1 | 4 vs 2 ✗ | 2 vs 4 ✗ | 3 vs 4 ±1 | 3 vs 2 ±1 | 4 vs 4 ✓ | 2 vs 5 ✗ | 2 vs 4 ✗ | 2 vs 5 ✗ | 3 vs 2 ±1 | 4 vs 1 ✗ | 2 vs 5 ✗ | 2 vs 5 ✗ | 4 vs 5 ±1 | 3 vs 4 ±1 | 4 vs 1 ✗ | 2 vs 3 ±1 | 2 vs 5 ✗ | 5 vs 2 ✗ | 4 vs 5 ±1 | 3 vs 4 ±1 | 3 vs 1 ✗ | 3 vs 3 ✓ | 4 vs 4 ✓ | 2 vs 5 ✗ | 4 vs 4 ✓ | 2 vs 1 ±1 | 4 vs 1 ✗ | 4 vs 4 ✓ | 4 vs 4 ✓ | 3 vs 2 ±1 | 4 vs 5 ±1 | 4 vs 1 ✗ | 2 vs 5 ✗ | 3 vs 5 ✗ | 2 vs 3 ±1 | 3 vs 4 ±1 | 3 vs 1 ✗ | 4 vs 5 ±1 | 4 vs 2 ✗ | 4 vs 5 ±1 | 4 vs 5 ±1 | 4 vs 3 ±1 | 2 vs 1 ±1 | 2 vs 5 ✗ | 4 vs 4 ✓ | 4 vs 4 ✓ | 3 vs 4 ±1 | 2 vs 1 ±1 | 2 vs 2 ✓ | 4 vs 5 ±1 | 4 vs 4 ✓ | 2 vs 4 ✗ | 4 vs 1 ✗ |
| p002 | 4 vs 2 ✗ | 4 vs 4 ✓ | 2 vs 2 ✓ | 3 vs 2 ±1 | 5 vs 5 ✓ | 3 vs 4 ±1 | 3 vs 2 ±1 | 2 vs 4 ✗ | 1 vs 5 ✗ | 5 vs 4 ±1 | 4 vs 4 ✓ | 5 vs 2 ✗ | 3 vs 5 ✗ | 3 vs 4 ±1 | 2 vs 5 ✗ | 2 vs 2 ✓ | 3 vs 4 ±1 | 3 vs 2 ±1 | 2 vs 4 ✗ | 4 vs 2 ✗ | 2 vs 4 ✗ | 2 vs 4 ✗ | 1 vs 4 ✗ | 3 vs 4 ±1 | 3 vs 2 ±1 | 5 vs 3 ✗ | 5 vs 4 ±1 | 5 vs 4 ±1 | 4 vs 4 ✓ | 3 vs 4 ±1 | 3 vs 4 ±1 | 5 vs 3 ✗ | 2 vs 4 ✗ | 2 vs 4 ✗ | 4 vs 4 ✓ | 4 vs 4 ✓ | 2 vs 2 ✓ | 5 vs 5 ✓ | 3 vs 4 ±1 | 2 vs 4 ✗ | 4 vs 4 ✓ | 1 vs 5 ✗ | 1 vs 4 ✗ | 1 vs 5 ✗ | 4 vs 4 ✓ | 3 vs 4 ±1 | 3 vs 2 ±1 | 5 vs 4 ±1 | 5 vs 4 ±1 | 2 vs 3 ±1 | 3 vs 4 ±1 | 4 vs 4 ✓ | 4 vs 5 ±1 | 2 vs 2 ✓ | 3 vs 4 ±1 | 3 vs 2 ±1 | 3 vs 4 ±1 | 5 vs 4 ±1 | 1 vs 2 ±1 | 4 vs 4 ✓ |
| p003 | 3 vs 5 ✗ | 5 vs 5 ✓ | 2 vs 4 ✗ | 2 vs 2 ✓ | 4 vs 4 ✓ | 4 vs 3 ±1 | 4 vs 4 ✓ | 4 vs 2 ✗ | 1 vs 5 ✗ | 4 vs 2 ✗ | 5 vs 5 ✓ | 5 vs 5 ✓ | 5 vs 5 ✓ | 2 vs 3 ±1 | 2 vs 4 ✗ | 3 vs 1 ✗ | 2 vs 3 ±1 | 1 vs 5 ✗ | 3 vs 2 ±1 | 4 vs 3 ±1 | 2 vs 2 ✓ | 1 vs 4 ✗ | 2 vs 2 ✓ | 1 vs 5 ✗ | 5 vs 2 ✗ | 5 vs 4 ±1 | 3 vs 2 ±1 | 5 vs 4 ±1 | 5 vs 4 ±1 | 4 vs 3 ±1 | 2 vs 4 ✗ | 4 vs 2 ✗ | 4 vs 4 ✓ | 1 vs 4 ✗ | 5 vs 5 ✓ | 3 vs 4 ±1 | 4 vs 2 ✗ | 4 vs 4 ✓ | 2 vs 5 ✗ | 1 vs 5 ✗ | 3 vs 4 ±1 | 1 vs 5 ✗ | 2 vs 4 ✗ | 1 vs 5 ✗ | 1 vs 4 ✗ | 1 vs 5 ✗ | 4 vs 2 ✗ | 5 vs 4 ±1 | 4 vs 2 ✗ | 4 vs 4 ✓ | 1 vs 5 ✗ | 4 vs 2 ✗ | 3 vs 4 ±1 | 2 vs 2 ✓ | 4 vs 4 ✓ | 2 vs 2 ✓ | 4 vs 3 ±1 | 5 vs 5 ✓ | 2 vs 4 ✗ | 2 vs 4 ✗ |
| p004 | 5 vs 5 ✓ | 3 vs 2 ±1 | 1 vs 4 ✗ | 3 vs 4 ±1 | 4 vs 4 ✓ | 2 vs 2 ✓ | 3 vs 4 ±1 | 2 vs 4 ✗ | 2 vs 4 ✗ | 2 vs 2 ✓ | 3 vs 2 ±1 | 4 vs 4 ✓ | 2 vs 3 ±1 | 3 vs 4 ±1 | 2 vs 4 ✗ | 4 vs 2 ✗ | 4 vs 2 ✗ | 4 vs 2 ✗ | 2 vs 5 ✗ | 4 vs 4 ✓ | 4 vs 2 ✗ | 4 vs 2 ✗ | 4 vs 2 ✗ | 3 vs 2 ±1 | 2 vs 2 ✓ | 4 vs 4 ✓ | 2 vs 2 ✓ | 2 vs 4 ✗ | 3 vs 2 ±1 | 3 vs 4 ±1 | 4 vs 2 ✗ | 3 vs 2 ±1 | 2 vs 2 ✓ | 4 vs 3 ±1 | 2 vs 2 ✓ | 4 vs 4 ✓ | 2 vs 4 ✗ | 4 vs 4 ✓ | 4 vs 2 ✗ | 2 vs 4 ✗ | 4 vs 4 ✓ | 2 vs 4 ✗ | 4 vs 2 ✗ | 4 vs 3 ±1 | 4 vs 2 ✗ | 5 vs 2 ✗ | 3 vs 4 ±1 | 4 vs 4 ✓ | 4 vs 2 ✗ | 2 vs 2 ✓ | 4 vs 2 ✗ | 5 vs 4 ±1 | 4 vs 4 ✓ | 4 vs 2 ✗ | 2 vs 2 ✓ | 4 vs 5 ±1 | 3 vs 3 ✓ | 4 vs 4 ✓ | 4 vs 2 ✗ | 4 vs 2 ✗ |
| p005 | 4 vs 4 ✓ | 4 vs 4 ✓ | 2 vs 4 ✗ | 2 vs 3 ±1 | 4 vs 4 ✓ | 3 vs 5 ✗ | 3 vs 1 ✗ | 3 vs 3 ✓ | 1 vs 1 ✓ | 2 vs 2 ✓ | 4 vs 4 ✓ | 5 vs 5 ✓ | 4 vs 2 ✗ | 2 vs 2 ✓ | 1 vs 5 ✗ | 4 vs 1 ✗ | 2 vs 4 ✗ | 3 vs 4 ±1 | 3 vs 2 ±1 | 4 vs 5 ±1 | 3 vs 5 ✗ | 2 vs 4 ✗ | 4 vs 2 ✗ | 2 vs 3 ±1 | 4 vs 2 ✗ | 5 vs 5 ✓ | 2 vs 2 ✓ | 5 vs 5 ✓ | 5 vs 3 ✗ | 4 vs 4 ✓ | 2 vs 2 ✓ | 3 vs 1 ✗ | 3 vs 5 ✗ | 2 vs 4 ✗ | 3 vs 4 ±1 | 3 vs 3 ✓ | 3 vs 1 ✗ | 4 vs 5 ±1 | 3 vs 2 ±1 | 2 vs 5 ✗ | 4 vs 4 ✓ | 1 vs 5 ✗ | 4 vs 2 ✗ | 1 vs 5 ✗ | 2 vs 2 ✓ | 2 vs 4 ✗ | 4 vs 2 ✗ | 5 vs 5 ✓ | 3 vs 4 ±1 | 3 vs 5 ✗ | 3 vs 3 ✓ | 4 vs 4 ✓ | 4 vs 5 ±1 | 3 vs 1 ✗ | 4 vs 5 ±1 | 2 vs 2 ✓ | 3 vs 2 ±1 | 5 vs 5 ✓ | 3 vs 1 ✗ | 3 vs 5 ✗ |
| p006 | 5 vs 4 ±1 | 4 vs 4 ✓ | 1 vs 4 ✗ | 2 vs 4 ✗ | 5 vs 4 ±1 | 2 vs 3 ±1 | 4 vs 5 ±1 | 2 vs 3 ±1 | 2 vs 5 ✗ | 4 vs 4 ✓ | 3 vs 4 ±1 | 4 vs 5 ±1 | 4 vs 4 ✓ | 5 vs 4 ±1 | 2 vs 3 ±1 | 2 vs 3 ±1 | 4 vs 3 ±1 | 2 vs 4 ✗ | 1 vs 3 ✗ | 4 vs 4 ✓ | 2 vs 2 ✓ | 4 vs 3 ±1 | 2 vs 4 ✗ | 2 vs 3 ±1 | 2 vs 3 ±1 | 5 vs 3 ✗ | 4 vs 4 ✓ | 2 vs 4 ✗ | 3 vs 4 ±1 | 2 vs 4 ✗ | 2 vs 4 ✗ | 5 vs 4 ±1 | 2 vs 3 ±1 | 4 vs 2 ✗ | 4 vs 5 ±1 | 5 vs 3 ✗ | 2 vs 2 ✓ | 5 vs 4 ±1 | 4 vs 2 ✗ | 2 vs 3 ±1 | 4 vs 5 ±1 | 2 vs 5 ✗ | 2 vs 5 ✗ | 4 vs 4 ✓ | 3 vs 4 ±1 | 2 vs 3 ±1 | 2 vs 4 ✗ | 5 vs 5 ✓ | 5 vs 5 ✓ | 2 vs 2 ✓ | 2 vs 3 ±1 | 5 vs 4 ±1 | 4 vs 4 ✓ | 2 vs 3 ±1 | 2 vs 3 ±1 | 4 vs 3 ±1 | 4 vs 3 ±1 | 5 vs 5 ✓ | 1 vs 3 ✗ | 4 vs 2 ✗ |
| p007 | 5 vs 5 ✓ | 5 vs 5 ✓ | 1 vs 4 ✗ | 1 vs 4 ✗ | 5 vs 4 ±1 | 3 vs 4 ±1 | 4 vs 3 ±1 | 1 vs 5 ✗ | 1 vs 4 ✗ | 3 vs 2 ±1 | 3 vs 3 ✓ | 5 vs 5 ✓ | 5 vs 5 ✓ | 4 vs 4 ✓ | 2 vs 5 ✗ | 3 vs 2 ±1 | 2 vs 2 ✓ | 2 vs 4 ✗ | 1 vs 3 ✗ | 5 vs 5 ✓ | 3 vs 2 ±1 | 3 vs 2 ±1 | 3 vs 2 ±1 | 1 vs 4 ✗ | 2 vs 4 ✗ | 5 vs 5 ✓ | 3 vs 1 ✗ | 4 vs 2 ✗ | 5 vs 5 ✓ | 2 vs 5 ✗ | 2 vs 3 ±1 | 4 vs 4 ✓ | 3 vs 3 ✓ | 4 vs 1 ✗ | 4 vs 4 ✓ | 5 vs 5 ✓ | 2 vs 3 ±1 | 5 vs 4 ±1 | 3 vs 4 ±1 | 1 vs 4 ✗ | 5 vs 5 ✓ | 1 vs 5 ✗ | 3 vs 3 ✓ | 2 vs 3 ±1 | 1 vs 4 ✗ | 1 vs 5 ✗ | 2 vs 4 ✗ | 5 vs 5 ✓ | 4 vs 2 ✗ | 3 vs 2 ±1 | 2 vs 5 ✗ | 5 vs 5 ✓ | 5 vs 5 ✓ | 3 vs 2 ±1 | 3 vs 4 ±1 | 3 vs 5 ✗ | 5 vs 4 ±1 | 5 vs 5 ✓ | 2 vs 2 ✓ | 4 vs 1 ✗ |
| p008 | 2 vs 2 ✓ | 4 vs 5 ±1 | 2 vs 4 ✗ | 3 vs 2 ±1 | 4 vs 3 ±1 | 4 vs 5 ±1 | 4 vs 4 ✓ | 5 vs 2 ✗ | 2 vs 2 ✓ | 2 vs 2 ✓ | 4 vs 4 ✓ | 4 vs 4 ✓ | 4 vs 2 ✗ | 2 vs 2 ✓ | 2 vs 4 ✗ | 5 vs 1 ✗ | 2 vs 4 ✗ | 2 vs 5 ✗ | 2 vs 3 ±1 | 4 vs 4 ✓ | 3 vs 2 ±1 | 2 vs 3 ±1 | 4 vs 3 ±1 | 2 vs 4 ✗ | 5 vs 1 ✗ | 4 vs 4 ✓ | 2 vs 2 ✓ | 5 vs 5 ✓ | 4 vs 4 ✓ | 4 vs 2 ✗ | 3 vs 2 ±1 | 2 vs 2 ✓ | 4 vs 5 ±1 | 2 vs 4 ✗ | 4 vs 4 ✓ | 3 vs 2 ±1 | 3 vs 1 ✗ | 4 vs 2 ✗ | 3 vs 4 ±1 | 2 vs 5 ✗ | 2 vs 3 ±1 | 4 vs 2 ✗ | 4 vs 2 ✗ | 1 vs 5 ✗ | 2 vs 3 ±1 | 2 vs 2 ✓ | 4 vs 1 ✗ | 4 vs 4 ✓ | 3 vs 2 ±1 | 4 vs 4 ✓ | 2 vs 4 ✗ | 3 vs 3 ✓ | 3 vs 3 ✓ | 4 vs 1 ✗ | 3 vs 4 ±1 | 2 vs 1 ±1 | 4 vs 4 ✓ | 4 vs 4 ✓ | 4 vs 2 ✗ | 3 vs 3 ✓ |
| p009 | 2 vs 2 ✓ | 4 vs 4 ✓ | 3 vs 4 ±1 | 3 vs 2 ±1 | 4 vs 3 ±1 | 4 vs 4 ✓ | 3 vs 3 ✓ | 4 vs 2 ✗ | 2 vs 3 ±1 | 3 vs 4 ±1 | 4 vs 4 ✓ | 4 vs 3 ±1 | 4 vs 4 ✓ | 2 vs 3 ±1 | 2 vs 4 ✗ | 4 vs 2 ✗ | 2 vs 4 ✗ | 2 vs 3 ±1 | 4 vs 2 ✗ | 3 vs 3 ✓ | 3 vs 3 ✓ | 2 vs 4 ✗ | 3 vs 2 ±1 | 2 vs 3 ±1 | 5 vs 2 ✗ | 4 vs 3 ±1 | 3 vs 2 ±1 | 5 vs 4 ±1 | 4 vs 4 ✓ | 4 vs 2 ✗ | 3 vs 2 ±1 | 4 vs 3 ±1 | 4 vs 4 ✓ | 2 vs 5 ✗ | 4 vs 4 ✓ | 2 vs 3 ±1 | 4 vs 2 ✗ | 4 vs 3 ±1 | 3 vs 3 ✓ | 2 vs 4 ✗ | 2 vs 3 ±1 | 3 vs 2 ±1 | 3 vs 4 ±1 | 1 vs 4 ✗ | 2 vs 4 ✗ | 2 vs 3 ±1 | 4 vs 2 ✗ | 4 vs 4 ✓ | 4 vs 3 ±1 | 4 vs 4 ✓ | 2 vs 3 ±1 | 2 vs 2 ✓ | 2 vs 2 ✓ | 3 vs 2 ±1 | 4 vs 3 ±1 | 2 vs 3 ±1 | 3 vs 3 ✓ | 4 vs 4 ✓ | 3 vs 2 ±1 | 2 vs 4 ✗ |

**demo 臂**

| p000 | 4 vs 4 ✓ | 4 vs 4 ✓ | 2 vs 2 ✓ | 3 vs 2 ±1 | 4 vs 4 ✓ | 3 vs 4 ±1 | 4 vs 4 ✓ | 2 vs 2 ✓ | 2 vs 2 ✓ | 2 vs 4 ✗ | 3 vs 4 ±1 | 4 vs 4 ✓ | 3 vs 3 ✓ | 4 vs 4 ✓ | 3 vs 4 ±1 | 4 vs 3 ±1 | 3 vs 2 ±1 | 2 vs 3 ±1 | 4 vs 3 ±1 | 4 vs 4 ✓ | 4 vs 2 ✗ | 3 vs 3 ✓ | 4 vs 3 ±1 | 2 vs 2 ✓ | 3 vs 2 ±1 | 4 vs 4 ✓ | 2 vs 3 ±1 | 3 vs 3 ✓ | 3 vs 4 ±1 | 2 vs 3 ±1 | 3 vs 3 ✓ | 3 vs 4 ±1 | 2 vs 3 ±1 | 3 vs 3 ✓ | 4 vs 4 ✓ | 3 vs 2 ±1 | 3 vs 2 ±1 | 4 vs 4 ✓ | 3 vs 3 ✓ | 2 vs 3 ±1 | 4 vs 4 ✓ | 2 vs 4 ✗ | 4 vs 5 ±1 | 3 vs 3 ✓ | 3 vs 4 ±1 | 4 vs 2 ✗ | 2 vs 2 ✓ | 4 vs 4 ✓ | 3 vs 4 ±1 | 2 vs 3 ±1 | 2 vs 3 ±1 | 4 vs 2 ✗ | 3 vs 4 ±1 | 4 vs 2 ✗ | 3 vs 3 ✓ | 4 vs 3 ±1 | 4 vs 2 ✗ | 4 vs 4 ✓ | 4 vs 3 ±1 | 3 vs 2 ±1 |
| p001 | 4 vs 3 ±1 | 4 vs 5 ±1 | 2 vs 5 ✗ | 3 vs 4 ±1 | 4 vs 5 ±1 | 3 vs 1 ✗ | 4 vs 5 ±1 | 2 vs 2 ✓ | 2 vs 4 ✗ | 2 vs 4 ✗ | 3 vs 2 ±1 | 4 vs 4 ✓ | 3 vs 5 ✗ | 4 vs 4 ✓ | 3 vs 5 ✗ | 4 vs 2 ✗ | 4 vs 1 ✗ | 2 vs 5 ✗ | 2 vs 5 ✗ | 4 vs 5 ±1 | 4 vs 4 ✓ | 4 vs 1 ✗ | 4 vs 3 ±1 | 2 vs 5 ✗ | 3 vs 2 ±1 | 4 vs 5 ±1 | 2 vs 4 ✗ | 3 vs 1 ✗ | 3 vs 3 ✓ | 2 vs 4 ✗ | 3 vs 5 ✗ | 3 vs 4 ±1 | 2 vs 1 ±1 | 3 vs 1 ✗ | 4 vs 4 ✓ | 4 vs 4 ✓ | 3 vs 2 ±1 | 4 vs 5 ±1 | 4 vs 1 ✗ | 2 vs 5 ✗ | 4 vs 5 ±1 | 2 vs 3 ±1 | 4 vs 4 ✓ | 3 vs 1 ✗ | 3 vs 5 ✗ | 3 vs 2 ±1 | 2 vs 5 ✗ | 4 vs 5 ±1 | 3 vs 3 ✓ | 2 vs 1 ±1 | 2 vs 5 ✗ | 4 vs 4 ✓ | 4 vs 4 ✓ | 4 vs 4 ✓ | 2 vs 1 ±1 | 4 vs 2 ✗ | 4 vs 5 ±1 | 4 vs 4 ✓ | 4 vs 4 ✓ | 4 vs 1 ✗ |
| p002 | 4 vs 2 ✗ | 4 vs 4 ✓ | 2 vs 2 ✓ | 2 vs 2 ✓ | 4 vs 5 ±1 | 3 vs 4 ±1 | 4 vs 2 ✗ | 2 vs 4 ✗ | 1 vs 5 ✗ | 3 vs 4 ±1 | 4 vs 4 ✓ | 4 vs 2 ✗ | 4 vs 5 ±1 | 3 vs 4 ±1 | 2 vs 5 ✗ | 3 vs 2 ±1 | 3 vs 4 ±1 | 2 vs 2 ✓ | 2 vs 4 ✗ | 4 vs 2 ✗ | 3 vs 4 ±1 | 3 vs 4 ±1 | 3 vs 4 ±1 | 2 vs 4 ✗ | 3 vs 2 ±1 | 4 vs 3 ±1 | 3 vs 4 ±1 | 4 vs 4 ✓ | 4 vs 4 ✓ | 3 vs 4 ±1 | 2 vs 4 ✗ | 4 vs 3 ±1 | 3 vs 4 ±1 | 3 vs 4 ±1 | 4 vs 4 ✓ | 4 vs 4 ✓ | 2 vs 2 ✓ | 4 vs 5 ±1 | 3 vs 4 ±1 | 2 vs 4 ✗ | 4 vs 4 ✓ | 2 vs 5 ✗ | 3 vs 4 ±1 | 2 vs 5 ✗ | 2 vs 4 ✗ | 2 vs 4 ✗ | 3 vs 2 ±1 | 4 vs 4 ✓ | 4 vs 4 ✓ | 3 vs 3 ✓ | 2 vs 4 ✗ | 4 vs 4 ✓ | 4 vs 5 ±1 | 3 vs 2 ±1 | 3 vs 4 ±1 | 3 vs 2 ±1 | 4 vs 4 ✓ | 5 vs 4 ±1 | 2 vs 2 ✓ | 4 vs 4 ✓ |
| p003 | 3 vs 5 ✗ | 4 vs 5 ±1 | 2 vs 4 ✗ | 2 vs 2 ✓ | 4 vs 4 ✓ | 4 vs 3 ±1 | 4 vs 4 ✓ | 3 vs 2 ±1 | 1 vs 5 ✗ | 2 vs 2 ✓ | 4 vs 5 ±1 | 4 vs 5 ±1 | 4 vs 5 ±1 | 2 vs 3 ±1 | 2 vs 4 ✗ | 4 vs 1 ✗ | 3 vs 3 ✓ | 2 vs 5 ✗ | 3 vs 2 ±1 | 4 vs 3 ±1 | 3 vs 2 ±1 | 2 vs 4 ✗ | 4 vs 2 ✗ | 2 vs 5 ✗ | 4 vs 2 ✗ | 4 vs 4 ✓ | 2 vs 2 ✓ | 4 vs 4 ✓ | 4 vs 4 ✓ | 3 vs 3 ✓ | 3 vs 4 ±1 | 3 vs 2 ±1 | 3 vs 4 ±1 | 2 vs 4 ✗ | 4 vs 5 ±1 | 3 vs 4 ±1 | 3 vs 2 ±1 | 4 vs 4 ✓ | 3 vs 5 ✗ | 2 vs 5 ✗ | 3 vs 4 ±1 | 2 vs 5 ✗ | 4 vs 4 ✓ | 2 vs 5 ✗ | 2 vs 4 ✗ | 2 vs 5 ✗ | 4 vs 2 ✗ | 4 vs 4 ✓ | 3 vs 2 ±1 | 3 vs 4 ±1 | 2 vs 5 ✗ | 3 vs 2 ±1 | 3 vs 4 ±1 | 3 vs 2 ±1 | 4 vs 4 ✓ | 3 vs 2 ±1 | 4 vs 3 ±1 | 4 vs 5 ±1 | 3 vs 4 ±1 | 3 vs 4 ±1 |
| p004 | 4 vs 5 ±1 | 4 vs 2 ✗ | 2 vs 4 ✗ | 2 vs 4 ✗ | 4 vs 4 ✓ | 3 vs 2 ±1 | 4 vs 4 ✓ | 2 vs 4 ✗ | 2 vs 4 ✗ | 3 vs 2 ±1 | 3 vs 2 ±1 | 4 vs 4 ✓ | 3 vs 3 ✓ | 4 vs 4 ✓ | 2 vs 4 ✗ | 3 vs 2 ±1 | 4 vs 2 ✗ | 2 vs 2 ✓ | 2 vs 5 ✗ | 4 vs 4 ✓ | 3 vs 2 ±1 | 4 vs 2 ✗ | 3 vs 2 ±1 | 2 vs 2 ✓ | 3 vs 2 ±1 | 4 vs 4 ✓ | 3 vs 2 ±1 | 3 vs 4 ±1 | 3 vs 2 ±1 | 2 vs 4 ✗ | 3 vs 2 ±1 | 4 vs 2 ✗ | 2 vs 2 ✓ | 3 vs 3 ✓ | 4 vs 2 ✗ | 4 vs 4 ✓ | 2 vs 4 ✗ | 4 vs 4 ✓ | 4 vs 2 ✗ | 2 vs 4 ✗ | 4 vs 4 ✓ | 2 vs 4 ✗ | 3 vs 2 ±1 | 3 vs 3 ✓ | 3 vs 2 ±1 | 3 vs 2 ±1 | 2 vs 4 ✗ | 4 vs 4 ✓ | 4 vs 2 ✗ | 2 vs 2 ✓ | 2 vs 2 ✓ | 4 vs 4 ✓ | 4 vs 4 ✓ | 3 vs 2 ±1 | 2 vs 2 ✓ | 4 vs 5 ±1 | 4 vs 3 ±1 | 4 vs 4 ✓ | 3 vs 2 ±1 | 4 vs 2 ✗ |
| p005 | 4 vs 4 ✓ | 4 vs 4 ✓ | 2 vs 4 ✗ | 2 vs 3 ±1 | 4 vs 4 ✓ | 3 vs 5 ✗ | 4 vs 1 ✗ | 2 vs 3 ±1 | 1 vs 1 ✓ | 3 vs 2 ±1 | 4 vs 4 ✓ | 4 vs 5 ±1 | 4 vs 2 ✗ | 3 vs 2 ±1 | 2 vs 5 ✗ | 4 vs 1 ✗ | 3 vs 4 ±1 | 2 vs 4 ✗ | 3 vs 2 ±1 | 4 vs 5 ±1 | 3 vs 5 ✗ | 3 vs 4 ±1 | 3 vs 2 ±1 | 2 vs 3 ±1 | 3 vs 2 ±1 | 4 vs 5 ±1 | 3 vs 2 ±1 | 4 vs 5 ±1 | 4 vs 3 ±1 | 3 vs 4 ±1 | 2 vs 2 ✓ | 4 vs 1 ✗ | 3 vs 5 ✗ | 3 vs 4 ±1 | 4 vs 4 ✓ | 4 vs 3 ±1 | 3 vs 1 ✗ | 4 vs 5 ±1 | 3 vs 2 ±1 | 2 vs 5 ✗ | 4 vs 4 ✓ | 2 vs 5 ✗ | 3 vs 2 ±1 | 2 vs 5 ✗ | 2 vs 2 ✓ | 2 vs 4 ✗ | 3 vs 2 ±1 | 5 vs 5 ✓ | 4 vs 4 ✓ | 3 vs 5 ✗ | 2 vs 3 ±1 | 4 vs 4 ✓ | 4 vs 5 ±1 | 3 vs 1 ✗ | 3 vs 5 ✗ | 3 vs 2 ±1 | 4 vs 2 ✗ | 5 vs 5 ✓ | 3 vs 1 ✗ | 4 vs 5 ±1 |
| p006 | 3 vs 4 ±1 | 4 vs 4 ✓ | 2 vs 4 ✗ | 2 vs 4 ✗ | 4 vs 4 ✓ | 2 vs 3 ±1 | 4 vs 5 ±1 | 3 vs 3 ✓ | 2 vs 5 ✗ | 3 vs 4 ±1 | 3 vs 4 ±1 | 4 vs 5 ±1 | 3 vs 4 ±1 | 3 vs 4 ±1 | 2 vs 3 ±1 | 3 vs 3 ✓ | 4 vs 3 ±1 | 2 vs 4 ✗ | 3 vs 3 ✓ | 4 vs 4 ✓ | 3 vs 2 ±1 | 4 vs 3 ±1 | 3 vs 4 ±1 | 2 vs 3 ±1 | 4 vs 3 ±1 | 4 vs 3 ±1 | 3 vs 4 ±1 | 3 vs 4 ±1 | 4 vs 4 ✓ | 3 vs 4 ±1 | 2 vs 4 ✗ | 4 vs 4 ✓ | 2 vs 3 ±1 | 3 vs 2 ±1 | 4 vs 5 ±1 | 3 vs 3 ✓ | 3 vs 2 ±1 | 4 vs 4 ✓ | 4 vs 2 ✗ | 2 vs 3 ±1 | 3 vs 5 ✗ | 2 vs 5 ✗ | 3 vs 5 ✗ | 3 vs 4 ±1 | 3 vs 4 ±1 | 3 vs 3 ✓ | 3 vs 4 ±1 | 4 vs 5 ±1 | 4 vs 5 ±1 | 2 vs 2 ✓ | 2 vs 3 ±1 | 3 vs 4 ±1 | 4 vs 4 ✓ | 3 vs 3 ✓ | 2 vs 3 ±1 | 3 vs 3 ✓ | 4 vs 3 ±1 | 4 vs 5 ±1 | 3 vs 3 ✓ | 4 vs 2 ✗ |
| p007 | 4 vs 5 ±1 | 4 vs 5 ±1 | 2 vs 4 ✗ | 2 vs 4 ✗ | 4 vs 4 ✓ | 3 vs 4 ±1 | 4 vs 3 ±1 | 2 vs 5 ✗ | 2 vs 4 ✗ | 3 vs 2 ±1 | 3 vs 3 ✓ | 4 vs 5 ±1 | 4 vs 5 ±1 | 4 vs 4 ✓ | 2 vs 5 ✗ | 3 vs 2 ±1 | 4 vs 2 ✗ | 2 vs 4 ✗ | 2 vs 3 ±1 | 4 vs 5 ±1 | 3 vs 2 ±1 | 3 vs 2 ±1 | 3 vs 2 ±1 | 2 vs 4 ✗ | 3 vs 4 ±1 | 4 vs 5 ±1 | 3 vs 1 ✗ | 3 vs 2 ±1 | 4 vs 5 ±1 | 2 vs 5 ✗ | 2 vs 3 ±1 | 4 vs 4 ✓ | 2 vs 3 ±1 | 3 vs 1 ✗ | 4 vs 4 ✓ | 4 vs 5 ±1 | 2 vs 3 ±1 | 4 vs 4 ✓ | 3 vs 4 ±1 | 2 vs 4 ✗ | 4 vs 5 ±1 | 2 vs 5 ✗ | 3 vs 3 ✓ | 3 vs 3 ✓ | 2 vs 4 ✗ | 2 vs 5 ✗ | 2 vs 4 ✗ | 4 vs 5 ±1 | 4 vs 2 ✗ | 2 vs 2 ✓ | 2 vs 5 ✗ | 4 vs 5 ±1 | 4 vs 5 ±1 | 3 vs 2 ±1 | 3 vs 4 ±1 | 4 vs 5 ±1 | 4 vs 4 ✓ | 4 vs 5 ±1 | 3 vs 2 ±1 | 4 vs 1 ✗ |
| p008 | 3 vs 2 ±1 | 4 vs 5 ±1 | 2 vs 4 ✗ | 3 vs 2 ±1 | 3 vs 3 ✓ | 3 vs 5 ✗ | 4 vs 4 ✓ | 3 vs 2 ±1 | 2 vs 2 ✓ | 2 vs 2 ✓ | 4 vs 4 ✓ | 4 vs 4 ✓ | 3 vs 2 ±1 | 2 vs 2 ✓ | 2 vs 4 ✗ | 4 vs 1 ✗ | 3 vs 4 ±1 | 2 vs 5 ✗ | 3 vs 3 ✓ | 4 vs 4 ✓ | 4 vs 2 ✗ | 3 vs 3 ✓ | 4 vs 3 ±1 | 2 vs 4 ✗ | 4 vs 1 ✗ | 4 vs 4 ✓ | 2 vs 2 ✓ | 4 vs 5 ±1 | 3 vs 4 ±1 | 4 vs 2 ✗ | 3 vs 2 ±1 | 3 vs 2 ±1 | 3 vs 5 ✗ | 3 vs 4 ±1 | 4 vs 4 ✓ | 3 vs 2 ±1 | 3 vs 1 ✗ | 3 vs 2 ±1 | 3 vs 4 ±1 | 2 vs 5 ✗ | 3 vs 3 ✓ | 2 vs 2 ✓ | 4 vs 2 ✗ | 2 vs 5 ✗ | 3 vs 3 ✓ | 3 vs 2 ±1 | 4 vs 1 ✗ | 4 vs 4 ✓ | 3 vs 2 ±1 | 3 vs 4 ±1 | 2 vs 4 ✗ | 3 vs 3 ✓ | 4 vs 3 ±1 | 4 vs 1 ✗ | 3 vs 4 ±1 | 3 vs 1 ✗ | 4 vs 4 ✓ | 4 vs 4 ✓ | 4 vs 2 ✗ | 3 vs 3 ✓ |
| p009 | 3 vs 2 ±1 | 4 vs 4 ✓ | 2 vs 4 ✗ | 3 vs 2 ±1 | 4 vs 3 ±1 | 3 vs 4 ±1 | 4 vs 3 ±1 | 3 vs 2 ±1 | 2 vs 3 ±1 | 2 vs 4 ✗ | 4 vs 4 ✓ | 4 vs 3 ±1 | 4 vs 4 ✓ | 2 vs 3 ±1 | 2 vs 4 ✗ | 4 vs 2 ✗ | 3 vs 4 ±1 | 2 vs 3 ±1 | 3 vs 2 ±1 | 4 vs 3 ±1 | 4 vs 3 ±1 | 3 vs 4 ±1 | 4 vs 2 ✗ | 2 vs 3 ±1 | 4 vs 2 ✗ | 4 vs 3 ±1 | 2 vs 2 ✓ | 4 vs 4 ✓ | 4 vs 4 ✓ | 3 vs 2 ±1 | 3 vs 2 ±1 | 3 vs 3 ✓ | 3 vs 4 ±1 | 3 vs 5 ✗ | 4 vs 4 ✓ | 3 vs 3 ✓ | 3 vs 2 ±1 | 4 vs 3 ±1 | 3 vs 3 ✓ | 2 vs 4 ✗ | 3 vs 3 ✓ | 2 vs 2 ✓ | 4 vs 4 ✓ | 2 vs 4 ✗ | 2 vs 4 ✗ | 2 vs 3 ±1 | 4 vs 2 ✗ | 4 vs 4 ✓ | 3 vs 3 ✓ | 3 vs 4 ±1 | 2 vs 3 ±1 | 3 vs 2 ±1 | 3 vs 2 ±1 | 4 vs 2 ✗ | 3 vs 3 ✓ | 3 vs 3 ✓ | 4 vs 3 ±1 | 4 vs 4 ✓ | 4 vs 2 ✗ | 3 vs 4 ±1 |

## 怎么读这张表
- **S_D1 配对精度**：逐「人×题」精确命中，按高于瞎猜的比例折算（O 类 chance=1/5）。
- **S_D2 跨人相关**：把每人所有题压成一个均分后，模型与真人排序的 Pearson；**人数 <4 时不可算**（显示 —）。
- **S_D3 分布保真**：逐题 1–5 份额分布与真人的重叠度（100=完全一致）。
- **S_D4 结构保真**：模型的人群差异宽度 ÷ 真人的人群差异宽度（1.0=完全保留）。
- **tier**：T2=个体级（S_D2/S_D4 达标且排序 CI>0；O 类的 D1 因无重测锚不进门控）、T1=分布级、T3=未达标。
- 逐题格里 `m vs g` 后标 ✓ 精确 / ±1 差一档 / ✗ 差两档以上。

原始 transcript：`outputs/atypica/`（gitignore，含可识别文本，不入库）。

## 60 题全量结果（10 人 × 60 BFI-2，$3.06）

| 臂 | S_D1 | S_D2 | S_D3 | S_D4 | D1 exact | D1 ±1 | r | SD比 | tvd | tier |
|---|---|---|---|---|---|---|---|---|---|---|
| narrative | 12.5 | 0.0 | 64.5 | 19.5 | 0.300 | 0.655 | **−0.447** | **0.195** | 0.355 | T3 |
| demo | 10.8 | 0.0 | 47.0 | 16.5 | 0.287 | 0.722 | **−0.492** | **0.165** | 0.530 | T3 |

## 同 10 人 × 同 60 题 × 同 gold 的接口对照（关键）

| 接口 | 臂 | r | SD比 |
|---|---|---|---|
| **Atypica 访谈（moderated interview + rate action）** | narrative | **−0.447** | **0.19** |
| qwen4-max 直接 Likert | narrative | **+0.784** | 1.18 |
| claude-opus-5-5 直接 Likert | narrative | +0.687 | 1.26 |
| gemini-3.5-flash-lite 直接 Likert | narrative | +0.753 | 1.21 |
| **Atypica 访谈** | demo | **−0.492** | **0.17** |
| qwen4-max 直接 Likert | demo | +0.677 | 0.70 |
| claude-opus-5-5 直接 Likert | demo | +0.484 | 0.55 |
| gemini-3.5-flash-lite 直接 Likert | demo | +0.434 | 0.36 |

**读法**：同一批人、同一批题、同一份 gold，只换"怎么问"——
- 直接 Likert 提示的跨人相关为 **+0.43 ~ +0.78**（CI 不含 0）；
- Atypica 的访谈接口为 **−0.45 ~ −0.49**，且人群差异被压到真人的 **1/5~1/6**（SD比 0.17–0.19）。
→ 在该 guide/action 设定下，**访谈式接口作为心理测量工具会反转排序并抹平个体差异**；它适合开放式质性会话，不适合直接产出可比的量表分数。
（诚实限定：n=10，Atypica 的 r 的 95% CI ≈ [−0.84, +0.25] 含 0，"反转"本身未达显著；但"远低于直接 Likert 臂"是确定的，因为后者 CI 不含 0。）

**方法学注记**：5 题时 Atypica narrative 的 SD比是 1.97（过冲），60 题时变成 0.195（压缩）——题数少时人均分被个别极端答案主导，题数多才暴露真实的"人间差异极小"。**SD比/D2 的解读必须固定题数口径。**

## 接口 A/B：Persona API（无主持人）vs Simulation API（有主持人），同 10 人 × 60 题

| 接口 | 臂 | r | SD比 | S_D1 | S_D2 | S_D3 | S_D4 | tier | 成本 |
|---|---|---|---|---|---|---|---|---|---|
| **Persona API（无主持人）** | narrative | **−0.422** | 0.26 | 12.3 | 0.0 | 62.0 | 26.1 | T3 | $0.48 |
| Simulation API（有主持人） | narrative | −0.447 | 0.19 | 12.5 | 0.0 | 64.5 | 19.5 | T3 | $1.62 |
| **Persona API（无主持人）** | demo | **+0.436** | 0.20 | 8.5 | 53.4 | 39.5 | 20.2 | T3 | $0.42 |
| Simulation API（有主持人） | demo | −0.492 | 0.17 | 10.8 | 0.0 | 47.0 | 16.5 | T3 | $1.44 |
| qwen4-max 直接 Likert（参照） | narrative | +0.784 | 1.18 | — | — | — | — | — | — |
| qwen4-max 直接 Likert（参照） | demo | +0.677 | 0.70 | — | — | — | — | — | — |

**结论修正（相对上一轮的假设）**：
1. **去掉主持人并没有救回 narrative**（−0.447 → −0.422，几乎不动）→ "主持人转述题干"**不是**排序反转的主因。
2. 主持人只影响 demo 臂（−0.492 → +0.436）→ 主持人的扰动与卡信息存在交互，但方向不稳定。
3. **两个 Atypica 接口共同的签名是极端压缩**：SD比 0.17–0.26（真人的 1/4–1/6），而直接 Likert 是 0.36–1.26。方差被压到这个程度时，r 的符号对采样噪声极敏感（demo 两接口一正一负就是证据）。
4. 因此**主因更可能是 atypica-persona-1 这个模型本身的"答中间"倾向**，而非接口形态；接口只贡献次要扰动。要确认需换 Atypica 的其他模型或更多题/人，当前证据止于此。
5. 成本：Persona API **$0.90** vs Simulation API **$3.06**（无主持人 token、每请求一个 rating、缓存命中更好）——若只用 Atypica 做质性会话，Persona API 也更便宜。

（n=10，CI 宽；以上为方向性结论。）
