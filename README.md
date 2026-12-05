# SimulationExperience：全部实验总览

本仓库把已经做过的数字孪生 / 定价仿真实验整理在一起：**数据公用，实验分开**。共享数据在 [`data/`](data/)，各实验在 [`experience/`](experience/)。每个 `experience/NN/` 都是一份完整、可单独复现的实验（代码、配置、依赖和运行说明都在该文件夹内），不必依赖其它实验目录。

**配套总结交付物**：[数字孪生实验总结-Twin2K.pptx](数字孪生实验总结-Twin2K.pptx)（15 页幻灯片）与 [数字孪生实验总结-Twin2K.html](数字孪生实验总结-Twin2K.html)（单文件网页版）。本页把 PPT 的叙事与结论拆分收录如下；逐实验细节在各目录 README。

## 从 Twin-2K 数据集说起

主线实验都挂在同一份已发布数据上：Hugging Face [`LLM-Digital-Twin/Twin-2K-500`](https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500)，revision `f883165a3026fde855dfd448e0cd16443ab257b6`，已发布 **2,058** 人。数据集声明为 CC BY 4.0；这不等于可以把问卷、作答或人物卡提交进 git。本机原始拷贝在 [`data/twin2k/question_catalog_and_human_response_csv/`](data/DATA.md)（问卷目录 + Wave 1–3 / Wave 4 真人作答，微数据不入库）。

由此再派生出主线用的锁定层：

1. 从 2,058 人中锁定 **n=93、seed 42** 的样本（Cochran 后再做有限总体校正）。可入库的 pid 名单与哈希在 [`data/locks/`](data/locks/)。
2. 人物卡版本是 `basic-info-v2`：只抄 QID11–QID24 共 14 项人口学，不写生活史。`data/prepro/twin2k_500/cards.jsonl` 里是**全部 2,058 张卡**；各主线实验再用 sample 抽出这 93 人。
3. 定价金标是 **Wave 4** 的 QID9_1–QID9_40（Wave 1–3 里也有 QID9，那是更早一次施测，不是主线留出题）。`outcomes.jsonl` 同样覆盖 2,058 人；01–13 的官方评测用其中 93 × 40 = 3,720 条。

本机可用 `python3 experience/01/scripts/verify_locks.py` 校验锁文件与本地哈希（文件缺失时只报告，不视为失败）。获取方式、许可限制和已核计数见 [`data/DATA.md`](data/DATA.md)。

补充实验 15–20 **不用**这张仅人口学卡（见下）。

- **主线 01–14**：锁定 Twin-2K-500，**n=93，seed 42**，人物卡为 `basic-info-v2` 仅人口学。01–13 主要做 QID9 的 40 道定价题（3,720 条）；[14](experience/14/README.md) 用同一套卡施测全部非人口学题目。
- **补充 15–20**：时间更早，编号接在主线之后、**不重排 01–14**。15–17 是 ATUS 叙事卡及其收入 / 职业路径改写；18–20 是 `atus_expanded` 模板卡（及 skill 对照）。这些都不是主线那张仅人口学卡。

人物卡在各实验的 `persona/`（符号链接到共享 `data/`，不入库）。受控微数据的获取与许可见 [data/DATA.md](data/DATA.md)。更细的字段表和原机落盘路径见 [EXPERIMENTS.md](experience/EXPERIMENTS.md)。代码来源见 [NOTICE.md](experience/NOTICE.md)。

模型回答的打包归档（A 层、版本化、**结果未定稿**）与更新流程见 [DATA_RELEASES.md](DATA_RELEASES.md)；校验用 [release_manifest.json](release_manifest.json)。**读者一键取回各实验 outputs**：仓库根运行 `python3 fetch_outputs.py`；06–09 的 report 脚本另需 `python3 tools/stage_outputs.py --exp NN` 把镜像链接进运行时 `outputs/simulate/`（仅标准库、无需登录；从 GitHub Releases 下载 zip、校验 sha256 后解包到 `experience/NN/output/`，已一致的文件自动跳过）。

## 研究问题与评测口径

**研究问题**：给大模型一张人物卡，让它回答同一个人答过的定价题——"AI 能变成真人吗？" 答案分三层，不可互代：

| 层 | 指标 | 含义 |
| --- | --- | --- |
| 位置 | \|Δμ\|（聚合 TVD）→ S_pos | 平均购买水平像不像 |
| 个体区分 | 跨人 Pearson r → S_r | 谁买得多/少的排序像不像 |
| 离散 | SD 比 → S_sd | 人间差异有没有被压缩（<1 = 千人一面） |

benchmark（[13](experience/13/README.md) 的 G1）门控 **S_gate = min(S_r, S_sd\*)**，阈值 50；S_pos 只报告不进门槛（零个体信息机制也能把位置打满）。**结论：八模型无一官方过门**——aggregate 像 ≠ 个体像。

口径纪律：15–17 的 TVD 对照**人群份额**、主线对照**同一人答案**，不可混比；20 的 manifest accuracy 与后写六指标是两套口径；oos1865 与 oos1965 不是同一次施测；部分样本（16-MiniMax 25/50、17 22/50）不与完整 n=50 比。

## 时间线与因果

编号是**归档顺序**，不是时间顺序。真实时间：早期合成卡探索（15–20）在前 → 三条教训 → 主线严格对照（01–14）在后。

1. **编故事做卡**（15–17）：叙事卡 → 改收入 → 改职业；TVD 0.426 → 0.398（改收入有效）。
2. **踩坑与修坑**（18–19）：模板卡映射 bug 让 TVD 假性好看（0.086）→ 修复后 0.103 才是真水平。**教训：分数好得反常先查数据管道。**
3. **技巧失灵**（20）：加 skill 准确率反降 8.1 pp。**教训：prompt 技巧必须对照检验。**
4. 三条教训换来主线三原则：**真人卡、锁定样本+留出金标、单变量对照**。

## 主线 01–14

| 实验 | 测了什么 | 状态 | 已核要点 |
| --- | --- | --- | --- |
| [01 官方定价基线](experience/01/README.md) | 仅人口学卡、默认两选项、40 道定价题；官方 8 模型（表中曾含 gpt-5.6-sol，当时温度 1；GLM 未纳入） | 已完成 | 正式指标表见该实验 `output/` 与原评测路径；本页不另摘各模型数值 |
| [02 四项个体指标重评](experience/02/README.md) | 对 01 的已有回答做选项对齐后的离线重评：个体准确率、跨人相关、Glass Δ、SD 比 | 已完成（无新的模型调用） | 数值见原表与该实验 `output/` |
| [03 免费档复现](experience/03/README.md) | 默认需求曲线上的免费档（$0→10%；341 条，价格均为 $0.00） | 已完成（无新的模型调用） | 样本内确认上升的只有 gemini-3.5-flash-lite（+0.184）；真人对应跃升为负，未确认上升 |
| [04 reasoning 开/关](experience/04/README.md) | 显式打开 / 关闭 `reasoning_effort`，对照省略该字段的默认目录 | 4 个可开关模型已完成；claude-opus-5-5、deepseek-v4-flash、MiniMax-M3.1-Flash 显式 `none` 返回 400，未做开关对照 | 开/关数值差见原评测表，本页不另摘 |
| [05 单题 vs 批量](experience/05/README.md) | 一题一请求 vs 批量 40 题 | 仅 gemini-3.8-flash（显式 `none`）已完成；其余按要求未跑 | 该模型上批量更好：个体准确率 70.91% 对 68.58% |
| [06 A 臂三选一](experience/06/README.md) | 拒绝分解为「购买 / 不需要 / 太贵」；只改选项，不改人物卡；7 模型 | 已完成 | 正式表以该实验 `output/` 的 `arm_A_metrics.csv` 为准 |
| [07 B 臂一期](experience/07/README.md) | 题干注入需求状态（high / low / filler）；7 模型 | 已完成 | 一期效应数值见原评测表与该实验 `output/` |
| [08 B 臂二期](experience/08/README.md) | 需求剂量 N1–N4 与预算臂 BUD；3 模型 | 汇总报告已完成；**本机未见原始 `responses.jsonl`** | 不要把缺失的 raw 回答写成已落盘；数值见该实验说明中的原汇总路径 |
| [09 R 臂参考价](experience/09/README.md) | 题干给出参考价；7 模型 | 已完成 | Δβ / P50 等见该实验 `output/` 与原报告 |
| [10 双路思考 M0](experience/10/README.md) | 需求–价格双路思考 skill（自由合并）；7 模型 | 仿真已完成 | **本机未找到官方 M0 汇总表**，本页不摘曲线或个体指标 |
| [11 查表 T0](experience/11/README.md) | 查表臂：T0 已跑；T1 已取消；T2 未跑 | T0 已完成（93 人、3,720 行）。T1 于 2026-11-20 按要求停止。T2 未跑 | T0 的正式统计见该实验目录中的 summary；本页不另摘 p(0)/β |
| [12 概率臂 P0](experience/12/README.md) | 样本内、oos100、oos1865，以及 Gemini 的 oos1965（2058−93=1965） | 主结果已完成；deepseek-v4-flash 的 P0 不完整 | 不要把 oos1865 与 oos1965 写成同一次施测；校准与曲线见该实验 `output/` |
| [13 G1 六套件评分](experience/13/README.md) | 对六套已有仿真做 G1 门控、样本内 93 人评分（主真值 wave3；不是样本外验证） | 评分已完成。A 臂 G1 不适用；B 臂二期因缺 raw 回答记为「未提供」 | 没有总分或排名。分数见该实验 `output/g1_scorecard_insample93.csv` |
| [14 全题模拟](experience/14/README.md) | 同一套仅人口学卡，对 93 人施测全部非人口学题目（每人约 651 或 655 单元、16 批；每模型计划 1488 批） | 原批次 2026-11-25 因 `403 / Windowed budget exceeded` 暂停；**2026-12-05 补跑 gpt-6.1-terra 满 1488 批** | lite 与 3.5-flash 为 1488/1488 批（分别有 167、95 批解析错误）；3.8-flash 为 1262/1488（9 批解析错误）；deepseek-flash 按要求跳过、停在 172 批；**gpt-6.1-terra 1488/1488、0 解析错、93 人全完整（数据质量最佳）** |

## 补充 15–20

这些实验用的是合成或改写人物卡，金标口径也与主线不同（15–17 对照 Twin-2K 人类份额，不是同一人答案）。不要和 01–14 的个体指标直接混比。

| 实验 | 测了什么 | 状态 | 已核要点 |
| --- | --- | --- | --- |
| [15 ATUS 叙事原卡](experience/15/README.md) | 50 张 ATUS 叙事原卡，模拟 QID9 买/不买；方法 `user_persona_card`；deepseek-v4-pro | 已完成（50 人、2000 题） | mean TVD **0.4263** |
| [16 收入改写](experience/16/README.md) | 同一批卡只改收入分布（19 张 ≤50k、31 张 over $50,000） | deepseek-v4-pro **已完成**（50 人、2000 题）。MiniMax-M3.1-Flash 在 25/50、1000 题处被叫停，**不能当作完整 n=50** | deepseek mean TVD **0.398461**。MiniMax 仅已完成部分约为 0.3969，不可与完整 50 人直接比 |
| [17 Work path 改写](experience/17/README.md) | 在 16 的卡上，再改 >$50k 的 31 张 Work path；deepseek-v4-pro | 在 22/50、880 题处被叫停，**不能和完整 n=50 直接比较** | 仅已完成部分 mean TVD **0.409306** |
| [18 映射修复前的 atus_expanded](experience/18/README.md) | 模板合成 Basics / Life history；Twin-2K 50×40 与 BDM 50×7；多模型 | 总任务未完成：deepseek 两套完成；gpt-5.5 两套因 CR 400 失败；glm Twin-2K 未全完，BDM 完成 | deepseek 的 Twin-2K mean TVD **0.086** 等对应**映射修复前的坏卡**，不要当成修复后的结果。详见 [18](experience/18/README.md) |
| [19 映射修复后](experience/19/README.md) | 修好 QID 人口学映射后再跑同一方法；deepseek-v4-pro，Twin-2K 50 人、2000 题 | 已完成 | mean TVD **0.103**，Top-1 0.600，个体准确率 0.694，Fisher z 相关约 0.404，Glass Δ 约 0.202，SD 比约 1.006 |
| [20 skill 对照](experience/20/README.md) | `atus_expanded` vs `atus_expanded_skill`；deepseek-v4-flash。主实验 twin2k_500 为 **4350** 题（不是纯 QID9 的 2000 题），另有 BDM 与 mega | 主目录已结束（mega 评分为空）。部分变体未完成，不能当主结果的完整替代 | 两套口径不要混用。manifest 的 accuracy：twin2k_500 为 0.52796 vs 0.44729（skill 减基线为 −0.0807）。后写六指标中，twin2k_500 的 mean TVD 为 0.32124 vs 0.22090。本机可能还没有 `data/twin2k_500/subjects.jsonl` 等缓存 |

## 评测基础设施 21

| 实验 | 测了什么 | 状态 | 已核要点 |
| --- | --- | --- | --- |
| [21 四维 benchmark](experience/21/README.md) | 配对精度 / 跨人相关 / 分布保真 / 结构保真；按题型换估计量；关键维门控 | B 类 12 存储已完成（2026-12-01）；N/O 锚点已就绪、model 侧待 14 raw | gate 全 False（D1 0.59–0.71 < 人类重测 0.833）；自检 12/12 ≤1e-16；设计见 [benchmark_design.md](benchmark_design.md) |

## 分组结论摘要（PPT 内容拆分）

**01–03 基线与免费档**：八模型个体准确率 0.59–0.71、跨人 r 0.19–0.42、SD 比 0.55–0.79（全 <1 = 个体差异被压缩）；S_pos 30–78 但 S_gate 全 <50。免费档模型普遍过买（0.90–0.97 vs 真人 0.81），仅 lite 确认 $0→首正价上行（+0.184），真人对应跃升为负。

**04–05 旋钮**：开思考（medium）一致伤害个体区分（S_r 税 −3.9~−15.7），显式 none 次之、**默认省略最优**（省略 ≠ 关思考）；批量 40 题优于逐题（70.91 vs 68.58，单模型验证）。推理设置不是基线失败的替罪羊。

**06–09 干预**：拒绝可分解（06：免费档 P_price≡0 除 MiniMax/lite 各 0.59% 违例）；需求句强敏感（07：d_buy 0.53–0.93、e7 7/7，但填充句不中性、fill−基线 −0.21~+0.09）；剂量二值化（08：N1→N2 断崖、N2–N4 饱和；预算感知分裂：3.8 −0.29 / deepseek-flash +0.08 / v4 ≈0）；参考价锚定存在（09：Δβ 全负、Δp0 全正、Δp200 全负 = 曲线拧陡；美元表述强于百分比；lite R0 p0=0.9426 未过 PR-1）。**机制都在、理性与保真都未证。**

**10–12 skill 链**：M0 自由合并 6/7 模型 gate 下降（最差合并方式）→ T0 确定性表修形状（β≈真人、免费档修复，依从 99.97%，但中价过买是表自身偏差）→ P0 真人概率表修水平（S_pos 86.9–99.8、中价 p100 0.402≈真人 0.381），但 S_r 24–28、oos 个体 r 0.08–0.16 → **三者都修不了个体区分**；oos 的好 tvd/top1=1.0 是构造性聚合匹配，不是泛化成功。

**13 裁判**：六套件 = 01/06/07一期/04/08BUD/10M0；样本内 93、主真值 wave3；无总分排名；**无模型官方过门**（唯一过的是人类重测基线）。

**14 扩展**：全题 ~651/655 单元/人；因窗口预算 403 暂停；批次已落盘可续跑。

**15–20 换卡**：叙事卡改收入有效（0.426→0.398）；映射 bug 教训（0.086 假性 → 0.103 真）；skill 对照反降 8.1 pp。卡质量决定上限，技巧不是万能药。

## 总结与边界

**孪生效果报数（gate v2）**：按题型报 tier 标签——T2 个体级孪生 / T1 分布级可用 / T3 仅描述；当前 T2 仅 01 gemini-3.5-flash(B)；T1 为 12 P0(B)、07 gemini-3.5/3.8 need-inject(B)、09 claude R1(B)；其余 T3（含 14 全题与 21 的 qwen3.6-flash / qwen4-max 全题）。模板与纪律见 [21 README](experience/21/README.md) 与 `experience/21/output/twin_report.md`。

四条结论：**卡质量决定上限**（真人卡 > 编故事；坏卡伪装好成绩）；**技巧不是万能药**（skill −8.1 pp；批量 > 逐题）；**干预有效 ≠ 像真人**（06–12 机制存在但 G1 无人过）；**个体级孪生尚未达标**（下一步：续跑 14、补 10 汇总、更多样本外）。

已知缺口（诚实清单）：10 无官方 M0 汇总表；08 缺 raw 且缺 /tmp 溯源快照；12 的 /tmp 合并视图已失（front+tail 在归档）；14 暂停；20 mega 评分为空；所有 `output/` 为汇总级，raw 走 Release 归档（[DATA_RELEASES.md](DATA_RELEASES.md)）。

## 22 PSI 换卡对照（prep 完成，未获许可不调模型）

| 实验 | 测了什么 | 状态 | 已核要点 |
| --- | --- | --- | --- |
| [22 PSI 叙事卡 vs 仅人口学](experience/22/README.md) | 357 人 × 80 序数单选（BFI-2/OCB/CWB）；narrative（6 人口学+Q1–32 问答）vs demo 两卡臂；四维+gate v2 | prep 完成；simulate 双闸 fail-closed（许可+stimuli）；计划 qwen4-max 两臂 pilot30→357 | 噪声底锚 D2 [0.555,0.816]、tvd [0.065,0.086]；量表题干不在数据集、gold 已 reverse-coded → stimuli 待源 |

## 未编号（不要当成已完成实验）

- **PSI**：只有共享数据归档，尚未做成实验，见 [data/DATA.md](data/DATA.md)。
- **主线里的 GLM**：01–14 中一直暂停，不要与 18 里曾跑过的 `glm-5.3` 混为一谈。
- **计划中的 income100 等目录**：没有可用的完整仿真输出，故未编号。说明见 [EXPERIMENTS.md](experience/EXPERIMENTS.md)。

## 代码与工具索引

| 脚本 | 作用 | 解释器/依赖 |
| --- | --- | --- |
| [fetch_outputs.py](fetch_outputs.py) | 一键下载 Release zip、sha256 校验、解包到各 `output/` | 标准库 |
| [tools/stage_outputs.py](tools/stage_outputs.py) | 把镜像符号链接进运行时 `outputs/simulate/`，传递 triplets（06→07/08/09） | 标准库 |
| [tools/build_release.py](tools/build_release.py) | 生成版本化 A 层 zip + manifest + DATA_RELEASES 表 | 标准库 |
| `experience/NN/scripts/evaluate.py` | 离线评测。**分歧图**：01–06/08/09 通用版（保真+G1+曲线）；07 分需求档位版；10/11/12 benchmark 分数主输出+跨臂差 | venv（pyarrow/numpy） |
| [experience/21](experience/21/README.md)（`src/bench4`） | 四维 benchmark（配对/跨人/分布/结构）+ 锚点 + 关键维门控 | venv（numpy） |
| [experience/07/scripts/mine_e7.py](experience/07/scripts/mine_e7.py) | 挖掘 e7：效应形状/填充句感知/免费档理性/与 01 偏差相关 | venv |
| [experience/07/scripts/plot_need_curves.py](experience/07/scripts/plot_need_curves.py) | 需求状态×价格曲线（产品等权、常规价轴） | Pillow |
| [experience/08/scripts/plot_dose.py](experience/08/scripts/plot_dose.py) | 剂量-反应图（归档汇总级） | Pillow |
| [ppt_build/gen_images.py](ppt_build/gen_images.py) / [build_pptx.py](ppt_build/build_pptx.py) / [build_html.py](ppt_build/build_html.py) | 重生 PPT 插画 / PPTX / 单文件 HTML | Pillow / python-pptx |

约定：`output/` = 已入库汇总；`outputs/` = 运行时产物（gitignore）；`output/responses/` = raw 本机镜像（gitignore，走 Release 分发）。evaluate 分歧文件（07/10/11/12）**勿用通用版同步覆盖**。Pillow 类脚本可用 bundled runtime 或装有 Pillow 的 venv；evaluate/报告类需 venv（pyarrow+numpy）。

## 在一个实验里怎么跑

详细步骤写在各实验 README 的「如何复现」一节。以 [01](experience/01/README.md) 为例：

```bash
cd experience/01
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py          # 无 API；校验锁定 93 人与本机数据哈希
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 01  # 取回 raw 镜像（无需密钥）
cd simulation
python3 simulate.py --limit-subjects 1   # 在线仿真需要该实验目录下的 .env 中的 CR_API_KEY
python3 evaluate.py                      # 离线评测，读 output/responses 镜像
```

共享问卷与 outcomes 从仓库根的 `data/` 读取。在线仿真尚未在本仓库环境中从头重跑，需要自备密钥，且不要提交 `.env`。

状态与数字以 2026-11-26 本机已核记录为准（Asia/Shanghai），评测口径更新见各实验 README 的 2026-11-28~30 注记。**只收录已核过的结论，不在此处重新计算。** 正文未摘录的指标，请进入对应实验目录或原报告查看。