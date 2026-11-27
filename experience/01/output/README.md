# 01 输出指针

不要复制 `responses.jsonl`、`requests.jsonl` 或缓存进 git；raw 的版本化归档见 [DATA_RELEASES.md](../../../DATA_RELEASES.md)。

- 正式个体指标表：`/Users/shaneson/download/AiAgent/reports/default-evaluate/twin_pricing_person_8models.csv`（及 `.json`）
- 说明：请用个体准确率、跨人相关、Glass Δ、SD 比。若文件里还有未对齐的 TVD / 群体 Top-1 原始列，不要当作正式的选项对齐指标（见 experience/02）。
- 文稿：`/Users/shaneson/download/AiAgent/writeup/twin2k-pricing-results.md`

本机若需要快捷入口，可在本目录添加指向 `reports/default-evaluate` 的符号链接（已被 gitignore）。

- 本机 raw 副本（**不入库**，gitignore）：`responses/{model}/twin2k_500/responses.jsonl`，8 模型各 3,720 行，2026-11-27 自上述原路径拷贝且 sha256 与源逐一致。02/03 离线重评可将 `responses_dir` 指向本目录；对外分发走 `release/exp01_v1.zip`（见 DATA_RELEASES.md）。
