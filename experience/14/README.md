# 14 Demographics-only 93 人全题（非人口学）模拟


## 如何复现

```bash
cd experience/14
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python3 scripts/verify_locks.py
python3 -m pytest tests -q
python3 ../../fetch_outputs.py --exp 14   # 取回编译 responses/errors/manifest/progress（3 模型）
cd simulation
python3 run.py dry-run
python3 run.py build-plan
python3 run.py simulate --model gemini-3.5-flash-lite --limit-subjects 1
python3 run.py report
```
输出只写本实验的 `outputs/demographics-only-93/`，不要写到暂停中的 BenchmarkForSimulation2。需要 `CR_API_KEY`。实验已因窗口预算暂停。

**raw 通道**：git 不含批次与 `responses.jsonl`；本机镜像在 `output/responses/`（2026-11-27：lite/3.5-flash 各 60,723 行、deepseek-flash 651 行的编译 responses + errors/manifest/progress），对外为 Release zip（见 [DATA_RELEASES.md](../../DATA_RELEASES.md)）。**batches 不在归档内**（仅在源运行目录）；gemini-3.8-flash 暂停前未 compile，源目录也无编译 responses，故归档不含它。

> **主线 01–14。** 锁定 Twin-2K-500，n=93，seed 42，人物卡为 `basic-info-v2` 仅人口学。完整目录见根目录 [EXPERIMENTS.md](../EXPERIMENTS.md)。

## 目的

仍用同一套 basic-info-v2 仅人口学人物卡和锁定的 93 人，但施测范围改为 Twin-2K 目录里**全部非人口学题目**（含人格、认知、经济偏好、启发式与偏差、定价块等），不再只跑 40 道定价题。每位受访者按问卷模块分批，每批最多 45 个作答单元，每人 16 批；因实验条件分配不同，每人约 651 或 655 个单元。每个模型计划 93×16=**1488 批**。

这与 01 的差别是施测范围，不是另一张人物卡。

## 样本

同一锁定样本：n=93，seed 42。`sample.json` / `cards.jsonl` 哈希见 `data/DATA.md`。配置里还锁定了 outcomes、question catalog、wave label 与 pid 的哈希，见 `reports/demographics-only-93/STATUS.json`（该 STATUS 文件的进度时间戳偏旧，以批次目录与日志为准）。

## 人物卡

同 01，`CARD_VERSION = "basic-info-v2"`。系统提示要求按卡片作答、不补写生活史、只回 JSON 答案列表。

## 模型

配置中的计划 8 模型与历史官方名单一致，其中 gpt-5.6-sol 温度为 1.0，其余为 0.0，请求省略 `reasoning_effort`。GLM 保持暂停。gpt-6 未授权。

实际执行：用户要求**跳过 deepseek-flash**（保留已有 172 批，不继续）。之后按 gemini-3.5-flash-lite → gemini-3.5-flash → gemini-3.8-flash 推进，再试图跑其余模型。

## 状态（2026-11-26 清点，Asia/Shanghai）

**已暂停，没有模型在跑。** 主进程 pid 文件仍在，但该 pid 已不存在。不要删除或改写 `outputs/demographics-only-93/locks/`、日志或批次文件。

截至 2026-11-25 21:11 前后的进度，与本次清点一致：

| 模型 | 批次 | 备注 |
| --- | --- | --- |
| gemini-3.5-flash-lite | 1488/1488 | 其中 167 批有解析错误 |
| gemini-3.5-flash | 1488/1488 | 其中 95 批有解析错误；14:26 跑完 |
| gemini-3.8-flash | 1262/1488（84.8%） | 其中 9 批有解析错误 |
| deepseek-flash | 172 批 | 按用户要求跳过 |
| claude-opus-5-5、deepseek-v4-flash、MiniMax-M3.1-Flash、gpt-5.6-sol | 无 batches 目录 | 2026-11-25 20:03 因同一窗口预算限制退出 |

停止原因：CR API 返回 `403 / Windowed budget exceeded`。这是窗口预算超限，不能据此判断账户余额不足。恢复后才能断点续跑。

「含解析错误的批次」指该批中至少有一个作答单元无效，不代表整批作废。错误既有选择题非官方选项，也有 JSON 格式问题，不限于开放题。

## 复现

- **数据**：与主线同一套卡，外加 `data/twin2k/question_catalog_and_human_response_csv/`（本地、不入库）。
- **配置**：`experience/14/simulation/config.example.json`（无密钥路径）。代码在 `src/demo_sim/`。不要把 `output_dir` 指到正在暂停的 BenchmarkForSimulation2 运行目录。
- **已放入的进度快照**：`experience/14/output/progress_snapshot.json`（2026-11-26 清点，不是新跑结果）。
- **缺口**：已暂停（2026-11-25 20:03，`403 / Windowed budget exceeded`）。lite 与 3.5-flash 1488/1488（分别 167 / 95 批解析错误）；3.8-flash 1262/1488（9 批解析错误）；deepseek-flash 按要求停在 172；其余 4 个模型无批次。批次文件不入库、也不在 Release 归档内。
- **raw 通道**：`python3 ../../fetch_outputs.py --exp 14`（编译 responses 等）；逐文件 sha256 见 `release_manifest.json`。

## 原路径（本机权威落盘，不是 git 副本）


- 代码：`/Users/shaneson/Github/BenchmarkForSimulation2/simulation/`（`demo_sim/`、`scripts/run_all_official.sh`、`README.md`、`config.json`）
- 输出：`/Users/shaneson/Github/BenchmarkForSimulation2/outputs/demographics-only-93/`（按模型分 `batches/`，以及 `cache/`、`locks/`、`logs/`、`plan/`）
- 报告：`/Users/shaneson/Github/BenchmarkForSimulation2/reports/demographics-only-93/`
- 问卷与真人作答：`/Users/shaneson/AI Agent/data/twin2k/question_catalog_and_human_response_csv/`
- 人物卡：`/Users/shaneson/AI Agent/outputs/prepro/twin2k_500/cards.jsonl`

本仓库只做指针，不把该运行目录链进来，以免误触锁文件或正在保留的断点。

## gpt-6.1-terra 补跑（2026-12-05，完整 1488/1488 批）

用 14 本地放行名单（`simulation/config.json` 的 `cr_extra_models`，共享 `cr_api` 不动）跑满 93 人全量题：**1,488 批 / 60,723 行 / 0 解析错 / 93 人全部完整**（14 系列数据质量最佳；5.80M tokens，12.0 批/分钟，约 118 分钟）。

四维评分（`experience/21` benchmark，B/N/O 分类）：

| 类 | S_D1 | S_D2 | S_D3 | S_D4 | tier |
| --- | --- | --- | --- | --- | --- |
| B 二值（75 item） | 66.7 | 44.4 | 82.0 | 56.0 | T3 |
| N 名义（65） | 41.1 | **0.0**（r=−0.083） | 58.9 | 27.0 | T3 |
| O 序数（460） | 28.7 | **23.5**（r=0.197） | 62.4 | **23.4** | T3 |

对照同数据集的 14 其余模型：terra 的 **O 类排序最好**（r 0.197 vs gemini 0.113/0.126），但 **O 类离散压缩最重**（SD比 0.234 vs 0.32）；N 类三模型一致为 0/负。

**最有价值的一条跨数据集证据（同一模型、同为序数题、只换卡）**：

| 条件 | 卡内容 | O 类跨人 r |
| --- | --- | --- |
| Twin-2K 全题（本实验） | 6 项人口学 | **0.197** |
| PSI demo（实验 22） | 6 项人口学 | 0.343 |
| PSI narrative（实验 22） | 6 项人口学 + **32 段人生访谈** | **0.568**（进入人类半分信度带） |

→ 同一模型在序数量表上的排序保真随卡信息量单调上升 0.197 → 0.343 → 0.568（2.9 倍），**卡信息瓶颈假说在同一模型内部得到验证**，不再是跨模型的混淆比较。

