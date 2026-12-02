# 实验总表

本仓库分为两段。**编号不按时间重排**：主线保持 01–14；更早的合成人物卡实验作为补充，从 15 编到 20。

- **主线 01–14**：锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。01–13 主要做 40 道定价题；14 用同一套卡施测全部非人口学题目。
- **补充 15–20**：时间更早。15–17 是 ATUS 叙事卡及其收入 / 职业路径改写（方法 `user_persona_card`）；18–20 是 `atus_expanded` 模板卡（及 skill 对照）。不是 01–14 的那张仅人口学卡。

汇总表与配置已放入各 `experience/NN/output/` 与 `simulation/`。受控微数据只在本机 `data/`，见 `data/DATA.md`。

状态以 2026-11-26 在本机只读清点为准；时间均为 Asia/Shanghai。关键结果只收录本仓库文档中已写明来源、并已核过的数字，不在此处重新计算。未写入仓库正文的指标，请回原报告路径查看。「原路径」是权威落盘位置，不是本仓库内的副本。

编号规则与拆合依据见[README.md](../README.md)。

## 主线 01–14

锁定样本与 `basic-info-v2` 人物卡见 [data/DATA.md](../data/DATA.md) 与 [experience/01/persona/README.md](01/persona/README.md)。

| 编号 | 一句话目的 | 样本 / 人物卡 | 模型 | 完成状态 | 关键结果（仅录仓库已核数字） | 原路径 |
| --- | --- | --- | --- | --- | --- | --- |
| [01](01/README.md) | 仅人口学人物卡、默认两选项、40 道定价题的官方 8 模型基线 | Twin-2K-500，n=93，seed 42，40 题（3,720 条）；`basic-info-v2` | 8 个正式模型；表中曾含 gpt-5.6-sol（当时温度 1）；GLM 未纳入 | 已完成 | 仓库正文未摘录各模型指标数值；正式表见原评测路径 | `/Users/shaneson/download/AiAgent/raw/tree/outputs/simulate/{model}/twin2k_500/` ；评测 `/Users/shaneson/download/AiAgent/reports/default-evaluate/` |
| [02](02/README.md) | 对 01 的回答做选项对齐后的四项个体指标离线重评 | 同 01；不改人物卡 | 同 01 | 已完成（无新的模型调用） | 官方四项为个体准确率、跨人相关、Glass Δ、SD 比；数值见原表，仓库正文未摘录 | `/Users/shaneson/download/AiAgent/reports/default-evaluate/` ；口径在 `popbench/evaluate/person.py` |
| [03](03/README.md) | 默认两选项需求曲线上的免费档（$0→10%）复现 | 同 01；免费档 341 条、价格均为 $0.00 | 同 01 | 已完成（无新的模型调用） | 样本内确认上升的只有 gemini-3.5-flash-lite（+0.184）；真人对应跃升为负，未确认上升。来源：03 的 README（归档结论） | `/Users/shaneson/download/AiAgent/reports/free-price/` |
| [04](04/README.md) | 显式打开 / 关闭 `reasoning_effort`，并以省略该字段的默认目录为参照 | 同 01；不改人物卡 | 可开关的 4 个：gemini-3.8-flash、gemini-3.5-flash、gemini-3.5-flash-lite、deepseek-flash | 4 模型对照已完成。claude-opus-5-5、deepseek-v4-flash、MiniMax-M3.1-Flash 显式 `none` 返回 HTTP 400，未做开关对照 | 仓库正文未摘录开/关数值差；详见原评测表。lite 的 medium 臂另有未映射抽查 | `/Users/shaneson/download/AiAgent/reports/reasoning-on-off/` ；回答在 `__reasoning-medium` / `__reasoning-none` |
| [05](05/README.md) | 一题一请求 vs 批量 40 题 | 同 01 | 仅 gemini-3.8-flash，显式 `none` | 该模型已完成。后两个模型按要求未跑。gemini-3.5-flash 残留 136 个单题缓存，未评测 | 该模型上批量优于单题（个体准确率 70.91% 对 68.58% 等）。来源：05 的 README（归档结论） | `/Users/shaneson/download/AiAgent/reports/single-q/` |
| [06](06/README.md) | A 臂：三选一拒绝分解（购买 / 不需要 / 太贵） | 同 01；只改选项，不改人物卡 | 7 个模型（无 gpt-5.6-sol） | 已完成 | 仓库正文未摘录三分类份额等数值；正式表以 `arm_A_metrics.csv` 为准 | `/Users/shaneson/download/AiAgent/reports/arm-a/` ；回答 `{model}__three-option` |
| [07](07/README.md) | B 臂一期：需求状态注入（high / low / filler） | 同 01；需求句在题干，不进人物卡 | 7 个模型 | 已完成 | 仓库正文未摘录一期效应数值；见原评测表 | `/Users/shaneson/download/AiAgent/reports/arm-b/` ；回答 `{model}__need-inject` |
| [08](08/README.md) | B 臂二期：需求剂量 N1–N4 与预算臂 BUD | 同 01；剂量 / 预算句在题干 | 3 个：gemini-3.8-flash、deepseek-flash、deepseek-v4-flash | 汇总报告已完成。本机在预期 worktree 路径未见 `responses.jsonl` | 不把本机缺失的 raw 回答写成已落盘。数值见 Downloads 汇总表与 WorkBuddy `22_`，仓库正文未摘录 | 报告：`/Users/shaneson/Downloads/Twin-data-temp/B臂2实验/` ；设计/结论：WorkBuddy `21_`、`22_` |
| [09](09/README.md) | R 臂：参考价干预 | 同 01；参考价在题干，不改人物卡 | 7 个模型 | 已完成 | 仓库正文未摘录 Δβ / P50 等数值；见工作树 `reports/` 与 WorkBuddy `23_` | `/Users/shaneson/Github/BenchMarkForSimulation-ref-price/outputs/simulate/{model}__ref-price/` ；报告同仓 `reports/` |
| [10](10/README.md) | 需求–价格双路思考 skill（M0，自由合并） | 同 01；改 skill，不改人物卡 | 7 个模型 | 已完成（均有 `responses.jsonl`；MiniMax 缓存 92 个，以 jsonl 为准） | 仓库正文未摘录 M0 曲线或个体指标数值 | `/Users/shaneson/Github/BenchMarkForSimulation-dual-path/outputs/simulate/{model}__dual-path/` |
| [11](11/README.md) | 查表臂 T0；T1 取消；T2 未跑 | 同 01 | T0 / T1 均为 deepseek-flash | T0 已完成（jsonl 为 93 人、3,720 行；缓存曾为 92 个，以 jsonl 为准）。T1 于 2026-11-20 08:37 按用户要求停止，缓存 22 个文件。T2 未跑 | 仓库正文未摘录 T0 的 p(0)/β 等估计；正式统计见 `dual_path_t0_summary.md` | T0：`.../outputs/simulate/deepseek-flash__dual-path-T0/` ；报告 `tmp-request-example/dual-path-T0-reports/` ；T1 仅 cache 与 `dual-path-T1-logs/` |
| [12](12/README.md) | 概率臂 P0：样本内、oos100、oos1865（以及 Gemini 的 oos1965） | 人物卡规则仍是 `basic-info-v2`。样本内 93 人；oos100；oos1865 或 oos1965（2058−93=1965） | 样本内：deepseek-flash、gemini-3.5-flash、gemini-3.8-flash。oos100 / oos1865：deepseek-flash。oos1965：两个 Gemini。deepseek-v4-flash 的 P0 仅 21 个缓存，不完整 | 主结果已完成 | 仓库正文未摘录 P0 的校准或曲线数值；见 `dual-path-P0*-reports/`。不要把 oos1865 与 oos1965 写成同一次施测 | `/Users/shaneson/Github/BenchMarkForSimulation-dual-path/outputs/simulate/` 下 `__dual-path-P0*` ；报告 `tmp-request-example/dual-path-P0*-reports/` |
| [13](13/README.md) | G1 门控基准，对六套件做样本内 93 人评分 | 同锁定 93 人，**样本内对照，不是样本外验证**；主真值 wave3 | 随套件而异 | 评分已完成。A 臂 G1 不适用；B 臂二期 N1–N4 与 BUD 因本机缺 raw jsonl 记为「未提供」 | 没有总分或排名。分数见 `g1_scorecard_insample93.csv` 与 `REPORT.md`，仓库正文未摘录各套件 `S_gate` | `/Users/shaneson/Github/BenchMarkForSimulation-ref-price/benchmark/output/six-suites-insample93/` |
| [14](14/README.md) | 同一套仅人口学人物卡，对 93 人施测全部非人口学题目 | 同锁定 93 人、`basic-info-v2`；每人约 651 或 655 个单元，16 批，每模型计划 1488 批 | 计划 8 模型；用户要求跳过 deepseek-flash；gpt-5.6-sol 仍在配置里但后来的定价系列已不再调用 | **已暂停**（2026-11-25 20:03，`403 / Windowed budget exceeded`）。当前没有模型在跑 | lite 1488/1488（167 批有解析错误）；3.5-flash 1488/1488（95 批有解析错误）；3.8-flash 1262/1488（9 批有解析错误）；deepseek-flash 停在 172 批；其余 4 个模型无批次。来源：14 的 README（2026-11-26 清点） | `/Users/shaneson/Github/BenchmarkForSimulation2/outputs/demographics-only-93/` ；代码 `simulation/demo_sim/` |

## 补充 15–20

时间早于主线，编号接在 01–14 之后，不重排主线。人物卡是合成或事后改写的生活史 / 典型日 / 职业路径，或 `atus_expanded` 模板卡。当前 `/Users/shaneson/AI Agent/scripts/` 中已找不到这批运行脚本，同名文件在 `/Users/shaneson/AI-Agent-untracked-backup-20261106/scripts/`。

| 编号 | 一句话目的 | 样本 / 人物卡 | 模型 | 完成状态 | 关键结果（仅录仓库已核数字） | 原路径 |
| --- | --- | --- | --- | --- | --- | --- |
| [15](15/README.md) | 用 50 张 ATUS 叙事原卡模拟 QID9 买/不买，对照 Twin-2K 人类份额 | ATUS 成人 50×40；方法 `user_persona_card`；不是同一人金标。原卡「Personal income」行均为 `$50,000 or less` | deepseek-v4-pro | 已完成（`progress=complete`；`responses.jsonl` 2000 行 / 50 人） | `mean_tvd=0.4263`。来源：`runs/atus-qid9-user50-deepseek/progress.json` | `/Users/shaneson/AI Agent/runs/atus-qid9-user50-deepseek/` ；卡 `data/atus_qid9/user_50_personas.jsonl` |
| [16](16/README.md) | 同一批叙事卡的收入改写（income_fixed） | 同 15 的 50 个 id。改写卡：19 张 `$50,000 or less`、31 张 `over $50,000`（卡文件与 meta 已核） | deepseek-v4-pro；MiniMax-M3.1-Flash | deepseek 已完成（2000/50）。MiniMax 用户叫停，25/50、1000 题，无 `responses.jsonl`，**不当完整 n=50** | deepseek `mean_tvd=0.398461`（该次 `progress.json`）。MiniMax 仅已完成部分 `mean_tvd=0.396942675`（`progress.partial_stop.json`） | 卡 `user_50_personas_income_fixed.jsonl` ；runs `atus-qid9-user50-income-fixed-deepseek/` 与 `...-minimax/` |
| [17](17/README.md) | 在 income_fixed 上再改 31 张 Work path | 同 15/16 的 50 个 id；19 张未改 Work path | deepseek-v4-pro | 用户叫停，22/50、880 题，无完整 `responses.jsonl`，**不可与完整 n=50 直接比** | 仅已完成部分 `mean_tvd=0.409306`。来源：`progress.json` / `progress.partial_stop.json` | 卡 `user_50_personas_income_fixed_workpath_fixed.jsonl` ；`runs/atus-qid9-user50-workpath-fixed-deepseek/` |
| [18](18/README.md) | `atus_expanded` 定价 CR 多模型 n=50（映射修复前） | Twin-2K 50×40 与 BDM 50×7，seed 42；模板合成 Basics / Life history | deepseek-v4-pro、gpt-5.5、glm-5.3 | 总任务 `incomplete`：deepseek 两套完成；gpt-5.5 两套 CR 400 失败；glm Twin-2K 未全完（progress 记 1985/2000，磁盘无 jsonl），BDM 完成 | deepseek Twin-2K：`mean_tvd=0.086`，Top-1 0.675，indiv_acc 0.702 等（`run_summary_metrics.json`，标了 `partial_experiment`）。deepseek BDM：`mean_tvd≈0.851` 等（对应 metrics 文件）。glm BDM 无 metrics 文件，未录 TVD。gpt 错误为 `unsupported_capability`（temperature=0 与 reasoning 不兼容） | `/Users/shaneson/AI Agent/runs/cr-pricing-models-n50/` ；输入 `data/pricing_only/` |
| [19](19/README.md) | 映射修复后的 `atus_expanded`，deepseek n=50 | Twin-2K 50 人、2000 题，seed 42；`card_fix=twin2k_qid_mapped_atus_expanded` | deepseek-v4-pro | 已完成（`progress=all_done`；`responses.jsonl` 2000 行 / 50 人） | `mean_tvd=0.103`，Top-1 0.6，indiv_acc 0.694，fisher_z_corr 约 0.404，Glass Δ 约 0.202，SD 比约 1.006。来源：`run_summary_metrics.json` 与 `compare_models.json` | `/Users/shaneson/AI Agent/runs/twin2k-pricing-fixedcards-deepseek-n50/` |
| [20](20/README.md) | `atus_expanded` vs `atus_expanded_skill` | 主实验 n=50，seed 42；twin2k_500 为 **4350** 题（不是纯 QID9 的 2000 题），另有 BDM 350 题与 mega 208 题 | deepseek-v4-flash | 主目录 `progress=finished`（mega 评分为空）。field-tendency 与 fisher-first-mega-only **未完成**；income6-field-tendency **不完全**；income6-fisher-first 的 progress 为 finished | 主目录 manifest / `compare_vs_human.json`：twin2k_500 accuracy 0.52796 vs 0.44729（delta −0.0807）；BDM 0.17429 vs 0.18155。后写六指标口径不同，见 `compare_vs_human_metrics.json`（如 twin2k_500 的 mean_tvd 0.32124 vs 0.22090），不要与 manifest accuracy 混用。变体数字见 20 的 README | `/Users/shaneson/AI Agent/runs/cr-skill-compare-income50/` 及 `cr-skill-compare-*` 变体 |

## 未编号（不要当成已完成实验）

- **PSI**：只有共享归档，尚未做实验，见 `data/DATA.md`。
- **GLM 在主线 01–14**：一直暂停（如 `glm-5.3-flash`）；归档约有 40 人缓存。不要与 18 里曾经跑过的 `glm-5.3`（BDM 完成、Twin-2K 未全完）混为一谈。
- **gpt-6-sol / gpt-5.6-sol**：归档里 gpt-6-sol 有完整 93 人默认臂回答，但不是官方 8 模型表成员。gpt-5.6-sol 的历史回答留在 01 的表里，但已被要求不再调用。
- **`runs/cr-deepseek-v4-flash-income100/`**：仅有样本和空的 `runs: []`，manifest 为 n_people=30，没有 atus_expanded 仿真输出，故不收录。即使以后出现，`full_persona` / `persona_summary` / `demographics_only` / `bdm_survey_persona` 也不作为合成卡实验入库。
- **`runs/atus-qid9-deepseek-n50/`**：atus_expanded 试跑，paused 6/50，不是 15 的 50 张叙事卡，不编号。
- **Twin-2K `persona_text` / `persona_summary` 原文方法**，以及 `data/atus_qid9/atus_qid9_subjects.jsonl`（约 8382 人数据包）：不是合成卡实验，不编号。

## 评测基础设施 21

| 编号 | 一句话目的 | 样本 / 人物卡 | 模型 | 完成状态 | 关键结果（仅录仓库已核数字） | 原路径 |
| --- | --- | --- | --- | --- | --- | --- |
| [21](21/README.md) | 四维 benchmark（D1 配对 / D2 跨人 / D3 分布 / D4 结构），按题型换估计量，关键维门控 | 锁定 93 人；被评存储来自 01/10/11/12 | 不施测新模型 | B 类 12 存储完成（2026-12-01）；N/O 锚点就绪、model 侧待 14 | gate 全 False；B 锚 D1 acc 0.833 [0.812,0.854]、D2 r 0.824 [0.717,0.899]；自检 12/12 ≤1e-16 | `experience/21/outputs/benchmark4/`；设计 `benchmark_design.md` |

## 22 PSI 换卡对照

| 编号 | 一句话目的 | 样本 / 人物卡 | 模型 | 完成状态 | 关键结果 | 原路径 |
| --- | --- | --- | --- | --- | --- | --- |
| [22](22/README.md) | 叙事卡 vs 仅人口学对 80 序数题个体保真的因果对照 | PSI 357 人；narrative=6 人口学+Q1–32 / demo=6 人口学 | 计划 qwen4-max（未获许可不调） | prep 完成；simulate fail-closed | 人类侧锚点 D2 [0.555,0.816]、tvd [0.065,0.086]；stimuli 待源 | `data/psi/PSI_dataset.json`（不入库） |
