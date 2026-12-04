# 共享数据

数据公用，实验分开。下面先从 **Twin-2K 原始数据集**说起，再写由它派生的锁定样本与人物卡，最后才是其它共享归档。本目录既有**可随仓库分发**的锁文件，也有**仅供本机**的受控微数据。

## 哪些文件会进入 git，哪些不会

| 类别 | 路径 | 是否入库 |
| --- | --- | --- |
| 锁文件（pid 名单、哈希、字段定义、上游 source-lock） | `data/locks/` | **是**（不含人口学答案或人物卡原文） |
| 模型模拟回答 `responses.jsonl`（01–14，仅模型答案 + pid/题号 + 数值价格刺激；**不含**真人作答、卡原文或 prompt） | 本机 `experience/NN/output/responses/`；版本化 zip 见 [DATA_RELEASES.md](../DATA_RELEASES.md) | **否**（结果未定稿、按版本更新；git 只留汇总与指针） |
| 说明文档 | `data/**/*.md` | 是 |
| Twin-2K 原始问卷与真人作答 | `data/twin2k/question_catalog_and_human_response_csv/` | **否**（本地拷贝，`.gitignore` 排除；其中 `question_catalog_README.md` 可入库） |
| 全样本 `basic-info-v2` 卡片与 93 人 sample 名单原文 | `data/prepro/twin2k_500/cards.jsonl`、`sample.json` | **否** |
| 定价留出答案（全样本） | `data/prepro/outcomes/twin2k_500/outcomes.jsonl` | **否** |
| PSI 原始 JSON | `data/psi/PSI_dataset.json` | **否** |
| ATUS 50 张叙事卡及改写卡 | `data/atus_qid9/user_50_personas*.jsonl` | **否** |
| 18–20 的 pricing_only 科目（含大体量 jsonl） | `data/pricing_only/` 下的 json/jsonl | **否**（该目录的 `README.md` 可入库） |

这些受控文件若出现在本机 `data/` 下，只为了让本机目录齐全、便于复现。**它们不随仓库分发。** 外人需要按下面的获取方式自行取得，并用 `data/locks/hashes.json` 与 `python3 experience/01/scripts/verify_locks.py` 校验。不要把它们 `git add` 进提交，也不要把 `.env` 或密钥放进本仓库。

当前克隆若已在本机拷过数据，`verify_locks.py` 会校验哈希；若文件不存在，脚本只报告缺失，不视为校验失败（这是公开克隆的正常状态）。

## 1. Twin-2K 原始数据集

- 上游：Hugging Face [`LLM-Digital-Twin/Twin-2K-500`](https://huggingface.co/datasets/LLM-Digital-Twin/Twin-2K-500)，revision **`f883165a3026fde855dfd448e0cd16443ab257b6`**（见 `data/locks/hashes.json` 与 `data/locks/source-lock.json`）。
- 已发布总体：**2,058** 人。数据集说明为 **CC BY 4.0**。这是数据集声明，不等于本仓库改写了许可，也不等于可以把原始问卷、作答或人物卡提交进 git。
- 本机拷贝（不入库，本机已核存在）：`data/twin2k/question_catalog_and_human_response_csv/`

| 文件 | 本机已核 | 是否在 `hashes.json` |
| --- | --- | --- |
题型按测量尺度的完整分类（B/N/O/T/X/DB，含 O 类四个子形态与两处待修缺口）见 [twin2k_item_classes.md](twin2k_item_classes.md)。

| `question_catalog.json` | 256 条目录记录；**246** 个不重复 QuestionID（有 10 个 ID 在不同区块/题型各出现一次）。目录自带说明写的是「256 unique QuestionIDs」，按 ID 字符串计是 246。含 QID11–QID24 共 14 项人口学，以及 QID9_1–QID9_40 共 40 道定价题。目录所列 `csv_columns` 去重后为 760 列。 | 是（sha256 `e72e305f0c7c83bb990e97de4c0cf2c718ead18cc197239b7feeb354c9ac1bef`） |
| `question_catalog_README.md` | 上游目录说明：Wave 1–3 与 Wave 4 两套来源、约 500 道作答题等 | 文档可入库，无哈希 |
| `wave1_3_response.csv` | 2,058 行、761 列（首列为 `pid`），与 Wave 4 的 pid 完全重合 | **未**写入 `hashes.json` |
| `wave1_3_response_label.csv` | 同样 2,058 人、761 列（标签版） | 是（sha256 `4d735be9e5f00d072d17be25029cef524de9ec383911a4acc44f0b64a9c5818c`） |
| `wave4_response.csv` | 2,058 行、127 列（首列为 `pid`）；含 QID9_1–QID9_40 | **未**写入 `hashes.json` |
| `wave4_response_label.csv` | 同样 2,058 人、127 列（标签版） | 是（sha256 `02eb7eeff000406ff70c954565dada7a4a8d997c2f8152aec8d32a1e719e3681`） |

QID9_1–40 在 Wave 1–3 与 Wave 4 的 CSV 里都有列。`data/prepro/twin2k_500/wave_audit.json` 写明：主线留出的定价金标是 **Wave 4** 的 QID9_1–40；Wave 1–3 的 QID9 是更早一次施测。同一单元格在两波之间：相等 69,059、不同 13,261（合计 82,320 = 2,058 × 40）。

获取方式：从上述 Hugging Face 数据集取得对应 revision 的问卷与作答，或使用 `experience/01/scripts/build_prepro.py` 的下载逻辑（以 `data/locks/source-lock.json` 为准）。source-lock 还列出了 `wave_split` 的 parquet 分片和一份 BDM 源文件，那些文件**没有**拷进本仓库的 `data/`。

本机拷贝来源（只读，未改源文件）：`/Users/shaneson/AI Agent/data/twin2k/question_catalog_and_human_response_csv/` 一类路径。

## 2. 锁定样本、basic-info-v2 人物卡与留出答案（主线 01–14）

在全部 2,058 人上做锁定抽样，而不是另建一群人：

- 样本：**n=93**，种子 **42**（Cochran 规划后再做有限总体校正：z=1.96、p=0.5、e=0.1，n0=97，校正后 93）。这不是价格效应功效计算。规则见 `data/locks/basic_info_v2_fields.json`。
- 人物卡版本：`card_version = basic-info-v2`，14 项人口学 QID11–QID24（Region、Sex、Age、Educ、Race、Citizen、Marital、Religion、Attend、Party、Income、Ideology、HHSize、Employ）。不调用模型补写生活史；定价答案与实验分配不进人物卡。
- 可分发的 93 人 pid 名单与哈希：`data/locks/sample_pids.json`（只含标识与校验和，不含人口学答案或卡原文）。pid 哈希方法：`sha256_utf8_of_comma_joined_subject_ids_in_sample_order` = `1cc285675f150296f4a494f9d52df94b478eee0597ce72d174299e5c470c6fe4`（本机已复算一致）。
- 本机预处理文件（**不入库**；哈希已与 `data/locks/hashes.json` 复算一致）：

| 文件 | 本机已核 | sha256 |
| --- | --- | --- |
| `data/prepro/twin2k_500/sample.json` | 锁定 93 个 `subject_ids`，seed 42，总体 2,058；这 93 人在 Wave 1–3 与 Wave 4 中均存在 | `abc05542a2672196a1f1a3e1d563404d08a92c96e87a7ca568a8bbb12689dbfd` |
| `data/prepro/twin2k_500/cards.jsonl` | **2,058** 行（每人一张 `basic-info-v2` 卡），不是只有 93 行。主线实验再用 sample 抽出这 93 人 | `238a6c65fcb7af47d935fd8756072d466c2cdf18fe54ff010f6f36401f83fc71` |
| `data/prepro/outcomes/twin2k_500/outcomes.jsonl` | **2,058** 行，每人 40 道 QID9，共 82,320 条。主线 01–13 的官方评测用其中 93 人（3,720 条） | `c25aadbcde7c5b462d4316ad463f1e3dd3aef75219faf9b58a18f5358be03109` |

同目录还有 `distribution.json`、`exclusions.json`（2,058 人全部纳入：人口学标签文件与 Wave 4 的 40 道 QID9 均齐；空白人口学单元格不剔除）、`wave_audit.json`。构建脚本：`python3 experience/01/scripts/build_prepro.py`。**本仓库尚未在此环境从头跑通构建。**

本机拷贝来源（只读，未改源文件）：`/Users/shaneson/AI Agent/outputs/prepro/twin2k_500/` 与对应 `outcomes/`。

## 3. PSI 数据集（只归档，没有对应实验）

本机拷贝（JSON **不入库**）：`data/psi/PSI_dataset.json`（本机可解析，**357** 条记录）。可分发说明：`data/psi/SOURCE_MANIFEST.md`、`data/psi/upstream_README.md`。字段覆盖（见 `structure_stats.json`，未读原文）：人口学 6 项、开放题 Q1–Q32、BFI-2 的 Item1–Item60、OCB-10、CWB-10，均齐。

限制（摘自该目录的 `SOURCE_MANIFEST.md` 与论文表述，不是本仓库颁发的许可）：

- 来源仓库：https://github.com/isle-dev/PSI （另有 https://github.com/wpengda/PSI）
- 论文：https://arxiv.org/abs/2502.12109
- 论文写明：学术使用须事先批准，禁止商用。仓库未见独立的数据 LICENSE。
- 论文 PDF / 摘要页的 Creative Commons 许可**不能**自动视为数据许可。
- 公开可下载不等于已获准用于实验，也不等于允许商用。
- 原文开放题仍可能含姓名、城市等识别信息，须按可能可识别数据处理。
- **不要把 `PSI_dataset.json` 提交进 git，不要把它编成一个已完成的 experience。**

哈希（已复算）：sha256 `320240b6f55c926fc0c5c597e39e1a73a132468068e5af65915c46aab6f96df5`。

## 4. 补充实验 15–20 用到的本地数据（不入库）

这些数据**不是**主线那张 `basic-info-v2` 仅人口学卡。

| 内容 | 本机路径 | 本机已核 |
| --- | --- | --- |
| ATUS 50 张叙事原卡及收入 / Work path 改写 | `data/atus_qid9/user_50_personas.jsonl` 等三个 jsonl，各 50 行 | 用户提供或事后改写的叙事卡，含生活史，不入库。同目录有 40 题的 `qid9_question_catalog.json`，以及 `twin2k_human_share_qid9.json`（对照 **2,058** 名 Twin-2K 人在 QID9 上的总体人类份额，不是同一人金标） |
| 约 8,382 人的 ATUS subjects 包 | **未拷贝** | 原路径 `/Users/shaneson/AI Agent/data/atus_qid9/atus_qid9_subjects.jsonl`。15–17 不需要它 |
| Twin-2K pricing_only 科目表 | `data/pricing_only/twin2k_500_pricing_subjects.jsonl` | **2,058** 行，约 337 MiB（约 353 MB）。18–19 以符号链接使用，不复制多份。来源说明写的是 `data/twin2k_500/subjects.jsonl`，该缓存文件**不在**本仓库 `data/` 下 |
| BDM lettuce 科目表 | `data/pricing_only/bdm_lettuce_pricing_subjects.jsonl` | **610** 人，每人 7 道定价相关题，共 4,270 条。18 使用；source-lock 中的 BDM DOI 为 `10.5683/SP3/CDLUEZ`（V1） |
| popbench 数据集缓存 | `data/twin2k_500/subjects.jsonl`、`data/bdm_lettuce/respondents.jsonl` | **本机没有这些文件**。实验 20 若按历史加载器从 `data/` 读缓存，会缺这层输入 |

ATUS 50 张卡不是公共 ATUS 微数据的再分发许可声明所能覆盖的「已核可再分发」文件。需要原卡的人应使用自己持有的副本。不要把叙事卡正文提交进 git。

## 5. 密钥

模拟调用走 CR API（`https://api.creative-reasoning.com`）。复制各实验目录中的 `.env.example` 为 `.env` 并填入自备的 `CR_API_KEY`。本仓库不放 `.env`、不记录密钥内容。
