# Atypica Simulation API smoke test on PSI (2026-12-06)

接口：`POST /v1/simulation/responses`（moderated interview，非普通 chat completion）。每参与者一个 session；statements 走 `guide`；答案经 `rate` action 回传 1–5 编码。
arm=`narrative`，persons=2，items=['Item1', 'Item3', 'Item2', 'Item4', 'Item5']。

| pid | Item1 | Item3 | Item2 | Item4 | Item5 | turns | cost$ |
|---|---|---|---|---|---|---|---|
| p000 | 4/4✓ | 2/3± | 5/4± | 3/3✓ | 4/4✓ | 6 | 0.0141 |
| p001 | 2/3± | 2/3± | 4/4✓ | 4/1✗ | 4/5± | 6 | 0.0168 |

格内为 `Atypica评分/真人gold`；✓ 精确、± 差一格、✗ 差两格以上、空=未回传 rating。

格内为 `Atypica评分/真人gold`；✓ 精确、± 差一格、✗ 差两格以上、空=未回传 rating。

原始 transcript：`outputs/atypica/`（gitignore）。
