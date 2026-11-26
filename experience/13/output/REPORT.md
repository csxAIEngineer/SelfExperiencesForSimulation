# 六套 Twin-2K 定价实验的 G1 门控评分卡（样本内 93 人）

> **范围警告：本报告全部结果都是样本内（locked Twin-2K-500，n=93，seed 42，40 道定价题）。93 人只作估表 / 样本内对照，不是样本外验证。表题与正文一律写「样本内」，不写「样本外」。**
>
> 没有总分，没有排名，没有加权和。`S_gate` 只是 G1 层门控分（`min(S_r, S_sd*)`），不是全套评测的合成分。`S_pos` 上报，但不进入 `S_gate`。
>
> 主真值波次是 **wave3**。wave4 并列写在同一份 CSV 里，下面各套主表只放 wave3，并在节末注明 wave4。

## 1. 做了什么、没改什么

- 授权工作树：`<local>/BenchMarkForSimulation-ref-price`（分支 `cursor/twin-ref-price-e37c`）。该树没有完整的 `benchmark/` 源码。
- 评分尺只读使用另一工作树里的门控 harness：`<local>/`（分支 `cursor/benchmark`）。**没有修改公式、阈值、题目、协议或 harness 源码**；没有新开模型运行；没有清空或覆盖 caches / `responses.jsonl` / 官方 sample / triplets / 既有输出；没有提交 git。
- 只在 ref-price 工作树新增了本目录的配置、锚点 datasheet、评分包装脚本和报告。
- 官方购买决策：有 `buy` 字段的臂（需求注入、M0 skill）直接用解析后的 `buy`（1=买，0=不买）。默认两选项和推理开关臂的 `responses.jsonl` 没有 `buy` 字段，改用仓库已有的官方选项对齐解析器 `popbench.evaluate.options.code_purchase`（对照句 `Yes, I would purchase the product` / `No, I would not purchase the product`）。未映射的格子不插补。

## 2. 锁定锚点（看模型分数之前写入）

评测集是官方锁定的 93 人（`outputs/prepro/twin2k_500/sample.json`，四份拷贝 sha256 相同：`abc05542…89dbfd`）。天花板来自该 93 人的真人 wave3↔wave4 重测，地板来自全不买常数。 **没有使用 oos100 锚点**（0.01425 / 0.44225 / 0.8540 / 1.0404）。

`validate` 契约为了「估表与评估 pid 零重叠」需要一份不与 93 人重叠的 `train_sample`。配置里填的是 oos100 样本，**只用于通过契约检查**（重叠为 0）。G1 锚点只由这 93 名评估对象的真人两波计算，不用 oos100 的人类重测，也不用任何模型输出反推。

因为 93 人本身就是估表样本，本报告把他们当作评估对象时，**没有官方的 G0 训练集划分**，所以不计算 G0 增量，第 4 条一律标「未提供」，`g1_pass` 整体不判通过。下面「第 1–3 条」只看 `S_r≥50` 且 r 的 95% CI 不含 0、`S_sd*≥50`、`S_gate≥50`。

### 样本内 93 人 / wave3（主口径，本表实际采用）

| 量 | 本脚本锁定值 | 先前另一工作树的近似值 | 评分规则备忘录 |
| --- | --- | --- | --- |
| `dmu_ceiling` | 0.0024193548387096975 | 0.002419 | 0.00235（略有差别；本报告用脚本实测值） |
| `dmu_floor` | 0.39543010752688174 | 0.395430 | — |
| `r_ceiling` | 0.8235742528597009 | 0.823574 | — |
| `r_floor` | 0.0 | 0 | 0 |
| `sdr_ceiling` | 1.0759613849917133 | 1.075961 | — |
| 定价题逐格一致率 | 0.8330645161290322 | 0.833065 | — |
| `pid_sha256` | `1cc285675f150296f4a494f9d52df94b478eee0597ce72d174299e5c470c6fe4` | — | — |

与备忘录中的 `dmu_ceiling=0.00235` 存在小数差；**采用本 datasheet 的实测值** `0.0024193548387096975`。

### 样本内 93 人 / wave4（并列，不替代主口径）

| 量 | 值 |
| --- | --- |
| `dmu_ceiling` | 0.0024193548387096975 |
| `dmu_floor` | 0.39301075268817204 |
| `r_ceiling` | 0.8235742528597009 |
| `sdr_ceiling` | 0.9294013836822793 |
| 定价题逐格一致率 | 0.8330645161290322 |

wave4 作真值时，重测天花板的离散度不同，所以 `sdr_ceiling` 与 wave3 不同；`r_ceiling` 因 Pearson 对称而相同。

因此，主口径上 `S_r≥50` 约对应 `r_person≥0.4118`（0.823574 的一半）；`S_sd*≥50` 约对应 `sdr*≥0.5380`。

## 3. 六套实验盘点

| 套件 | 含义 | 找到的产物 | 完整性 | G1 是否出分 |
| --- | --- | --- | --- | --- |
| 1. Demographics-only | 默认两选项 + `basic-info-v2` 仅人口学人物卡 | `<local>/responses.jsonl`；7 个正式模型（另附历史 gpt-5.6-sol，温度 1） | 7×3720 行都在。其中 4 个模型有未映射格子（见下），官方 93×40 不完整 | 完整的 3 个正式模型 + 1 个历史模型出正式分；其余为完整个案诊断 |
| 2. A 臂三选一 | 购买 / 不需要 / 太贵 | 7 个模型均有 3720 行 `__three-option` | 93×40 行齐全，但答案不是官方二值 | **未提供 / not applicable**（不发明二值投影） |
| 3. B 臂需求注入 | 一期 `__need-inject`；二期 N1–N4 | 一期 7 个模型均在 snapshot 中；二期 jsonl **本机缺失** | 一期除 MiniMax（120 格 / 3 人未解析）外均为 93×40 完整。二期只有 checks 汇总，没有 responses | 一期 6 个模型正式分；MiniMax 为诊断；N1–N4 全部未提供 |
| 4. 推理开关 | `__reasoning-none` / `__reasoning-medium`；默认省略参数作参照 | 4 个可开关模型在 snapshot 中。claude / deepseek-v4 / MiniMax 因显式 `none` 返回 HTTP 400 未做开关 | none 臂 4/4 完整；medium 中 gemini-3.5-flash 与 lite 不完整 | 完整臂出正式分；不完整臂为诊断；3 个模型标未提供 |
| 5. 预算约束 | `{model}__budget` | **本机没有 responses.jsonl**。B 臂二期报告写明 3 个模型 BUD 完整 | 只有汇总 CSV / checks，没有原始回答 | **未提供**（不把报告里的引用数字填进 G1） |
| 6. Skill 优化 | 双路 skill 臂 M0（`{model}__dual-path`，`skill_version=M0`） | `<local>/`。**未计入** 后来的 T0/T1/T2/P0 | 6 个模型 93×40 完整；MiniMax 缺 40 格 / 1 人 | 6 个正式分；MiniMax 为诊断 |

默认人物卡抽查：`card_version=basic-info-v2`，字段为 QID11–QID24 一类人口学，因此套件 1 是真实的 93 人模型提交，不是 G0 里的 D0 回归基线。

磁盘上未找到 N1–N4、BUD、以及独立的「demographics-only」另开跑目录；套件 1 用的是默认两选项目录。gpt-6-sol 在 snapshot 中有一份完整 3720 行，但不在正式 7/8 模型名单里，本表未打分。

## 4. 协议缺口与处理

1. **A 臂没有官方二值映射。** 题目仍是 QID9_1–QID9_40，但选项是三分类。正式 A 臂报告已去掉真人对照，并写明没有真人三选项数据。G1 要求 1=买 / 2=不买。本评测不发明「购买 vs 其余」投影，分数标未提供。
2. **N1–N4 与 BUD 的原始回答不在本机。** `need_dose_checks.txt` 写明 3 个模型各臂 93×40、解析率 1.000，但没有 `responses.jsonl`，不把汇总表或 checks 里的数字填进计分卡。
3. **G1 第 4 条未提供。** 打乱配对的 `S_r` 只作为诊断写在 CSV 备注里；缺少官方 G0 增量（样本内 93 人作评估时没有预注册的训练集）。因此不判总体通过。
4. **矩阵不完整时，不把子集分数当作官方 n=93 过关。** 未映射格子不插补。若 93×40 不完整，只对「40 题全部映射」的人做完整个案诊断，`n<93`，`第 1–3 条` 记为 `incomplete`，锚点仍用锁定的 93 人 datasheet，不按子集重算。
5. **所有进入本表的模型臂都是确定性输出**，`S_sd*=S_sd`。本六套不含概率抽样臂，没有去抽样视图。
6. lite 开推理（medium）臂已知有一批短回复无法映射（先前审计为题干碎片，不是长思维链被误判为不买），本表按官方解析器计为未映射。

## 5. 基线（样本内 93 人 / wave3；不是六套实验）

| 条件 | 模型 | n | dmu | r | r CI 下限 | r CI 上限 | r CI 不含 0 | sdr | S_pos | S_r | S_sd | S_sd* | S_gate | 第 1–3 条 | 第 4 条 | 完整性 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| human-retest | human | 93 | 0.00241935 | 0.82357425 | 0.74482433 | 0.87969678 | True | 1.07596138 | 100.0 | 100.0 | 100.0 | 100.0 | 100.0 | True | 未提供 | complete_93x40 |
| all-nobuy | constant | 93 | 0.39543011 | 0.0 | -0.20370827 | 0.20370827 | False | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | False | 未提供 | complete_93x40 |
| item-mean-LOO | item-mean | 93 | 0.0 | -1.0 | 未提供 | 未提供 | False | 0.01086957 | 100.0 | 0.0 | 1.0102 | 1.0102 | 0.0 | False | 未提供 | complete_93x40 |

读法：

- 人类重测：`S_pos=S_r=S_sd*=S_gate=100`，r 的 CI 不含 0，第 1–3 条成立。第 4 条仍未提供，所以不宣称「总体 G1 通过」。
- 全不买：三列诊断分和门控分都是 0，第 1–3 条不通过。
- item-mean LOO：`S_pos=100` 是正确行为（位置被零个体化机制打满）；人级均值与真值在代数上呈完全负相关（`r` 的浮点值为 `-1.0000000000000002`，略超 [-1,1]，Fisher CI 因此未写出）；`S_r=0`，门控失败。这正是 `S_pos` 不准进入 `S_gate` 的理由。

## 6. 套件 1：Demographics-only（样本内 93 人 / wave3）

默认两选项、仅人口学人物卡。温度 0（历史 gpt-5.6-sol 为 1）。

| 条件 | 模型 | n | dmu | r | r CI 下限 | r CI 上限 | r CI 不含 0 | sdr | S_pos | S_r | S_sd | S_sd* | S_gate | 第 1–3 条 | 第 4 条 | 完整性 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| default-two-option | gemini-3.8-flash | 91 | 0.08379121 | 0.35984694 | 0.16622047 | 0.52675472 | True | 0.62486195 | 79.2953 | 43.6933 | 58.0748 | 58.0748 | 43.6933 | incomplete | 未提供 | complete_case_diagnostic |
| default-two-option | claude-opus-5-5 | 93 | 0.11102151 | 0.30839822 | 0.1117078 | 0.48183598 | True | 0.59768901 | 72.3666 | 37.4463 | 55.5493 | 55.5493 | 37.4463 | False | 未提供 | complete_93x40 |
| default-two-option | gemini-3.5-flash | 89 | 0.11966292 | 0.38826271 | 0.19584138 | 0.5518942 | True | 0.66324406 | 70.1678 | 47.1436 | 61.642 | 61.642 | 47.1436 | incomplete | 未提供 | complete_case_diagnostic |
| default-two-option | gemini-3.5-flash-lite | 93 | 0.15564516 | 0.2226726 | 0.01986542 | 0.40787936 | True | 0.82536163 | 61.0123 | 27.0373 | 76.7092 | 76.7092 | 27.0373 | False | 未提供 | complete_93x40 |
| default-two-option | deepseek-v4-flash | 93 | 0.2172043 | 0.28077086 | 0.0817376 | 0.45826832 | True | 0.84750461 | 45.3488 | 34.0917 | 78.7672 | 78.7672 | 34.0917 | False | 未提供 | complete_93x40 |
| default-two-option | deepseek-flash | 92 | 0.2625 | 0.16854496 | -0.03756938 | 0.36090363 | False | 0.59505604 | 33.8235 | 20.4651 | 55.3046 | 55.3046 | 20.4651 | incomplete | 未提供 | complete_case_diagnostic |
| default-two-option | MiniMax-M3.1-Flash | 90 | 0.27111111 | 0.12117746 | -0.08812513 | 0.32023242 | False | 0.83337889 | 31.6325 | 14.7136 | 77.4543 | 77.4543 | 14.7136 | incomplete | 未提供 | complete_case_diagnostic |
| default-two-option-historical-temp1 | gpt-5.6-sol | 93 | 0.19193548 | 0.29825973 | 0.10066783 | 0.47321634 | True | 0.61583929 | 51.7784 | 36.2153 | 57.2362 | 57.2362 | 36.2153 | False | 未提供 | complete_93x40 |

正式完整（n=93）的三个模型以及历史 gpt-5.6-sol，第 1–3 条均不通过：`S_r` 都低于 50。不完整的四个模型只作诊断，不作官方过关。

wave4 真值的同行写在 CSV 中，口径相同，锚点改用上面的 wave4 datasheet。结论方向一致：完整模型第 1–3 条仍不通过。

## 7. 套件 2：A 臂三选一（样本内 93 人）

7 个模型的 `__three-option/twin2k_500/responses.jsonl` 均存在且为 3720 行（93×40），字段含 `semantic`（`buy` / `no_need` / `too_expensive`）。**G1 分数全部为未提供 / not applicable**，理由见第 4 节。不把 `P_buy` 或其他 A 臂汇总指标填进本计分卡。

## 8. 套件 3：B 臂需求注入（样本内 93 人 / wave3）

一期（high/low/filler 需求句注入）如下。二期 N1–N4 全部未提供。

| 条件 | 模型 | n | dmu | r | r CI 下限 | r CI 上限 | r CI 不含 0 | sdr | S_pos | S_r | S_sd | S_sd* | S_gate | 第 1–3 条 | 第 4 条 | 完整性 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| need-inject-phase1 | gemini-3.8-flash | 93 | 0.04435484 | 0.2341399 | 0.0319558 | 0.41791519 | True | 0.70961533 | 89.3297 | 28.4297 | 65.9517 | 65.9517 | 28.4297 | False | 未提供 | complete_93x40 |
| need-inject-phase1 | claude-opus-5-5 | 93 | 0.04139785 | 0.2556195 | 0.05476282 | 0.43659356 | True | 0.65038507 | 90.0821 | 31.0378 | 60.4469 | 60.4469 | 31.0378 | False | 未提供 | complete_93x40 |
| need-inject-phase1 | gemini-3.5-flash | 93 | 0.03978495 | 0.17735123 | -0.02734496 | 0.36777264 | False | 0.81549526 | 90.4925 | 21.5343 | 75.7922 | 75.7922 | 21.5343 | False | 未提供 | complete_93x40 |
| need-inject-phase1 | gemini-3.5-flash-lite | 93 | 0.13387097 | 0.07088786 | -0.13476651 | 0.27068728 | False | 1.10538417 | 66.5527 | 8.6073 | 100.0 | 100.0 | 8.6073 | False | 未提供 | complete_93x40 |
| need-inject-phase1 | deepseek-v4-flash | 93 | 0.07069892 | 0.23410984 | 0.03192403 | 0.41788894 | True | 0.81048021 | 82.6265 | 28.4261 | 75.3261 | 75.3261 | 28.4261 | False | 未提供 | complete_93x40 |
| need-inject-phase1 | deepseek-flash | 93 | 0.13655914 | 0.15761435 | -0.04762297 | 0.35008241 | False | 0.60661786 | 65.8687 | 19.1378 | 56.3791 | 56.3791 | 19.1378 | False | 未提供 | complete_93x40 |
| need-inject-phase1 | MiniMax-M3.1-Flash | 90 | 0.20777778 | 0.20723117 | 0.00014634 | 0.39727302 | True | 0.65215763 | 47.7474 | 25.1624 | 60.6116 | 60.6116 | 25.1624 | incomplete | 未提供 | complete_case_diagnostic |

完整的 6 个模型第 1–3 条均不通过。其中 gemini-3.5-flash、gemini-3.5-flash-lite、deepseek-flash 的 r 的 95% CI 已含 0。MiniMax 有 120 条未解析（被试 1018、1682、1750，与当时验收记录一致），只保留 n=90 的诊断行。

N1–N4：gemini-3.8-flash、deepseek-flash、deepseek-v4-flash 各 4 臂，CSV 中均为未提供。

## 9. 套件 4：推理开关（样本内 93 人 / wave3）

可开关的四个模型：显式 `none`、显式 `medium`，以及省略 `reasoning_effort` 的默认目录（与套件 1 为同一份文件，不是另一次运行）。claude-opus-5-5、deepseek-v4-flash、MiniMax-M3.1-Flash 未提供 on/off。

| 条件 | 模型 | n | dmu | r | r CI 下限 | r CI 上限 | r CI 不含 0 | sdr | S_pos | S_r | S_sd | S_sd* | S_gate | 第 1–3 条 | 第 4 条 | 完整性 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| reasoning-none | gemini-3.8-flash | 93 | 0.10188172 | 0.32023157 | 0.12465502 | 0.4918543 | True | 0.52031049 | 74.6922 | 38.8831 | 48.3577 | 48.3577 | 38.8831 | False | 未提供 | complete_93x40 |
| reasoning-medium | gemini-3.8-flash | 93 | 0.08924731 | 0.29103304 | 0.09282816 | 0.46705176 | True | 0.72334425 | 77.907 | 35.3378 | 67.2277 | 67.2277 | 35.3378 | False | 未提供 | complete_93x40 |
| default-omitted-reasoning_effort | gemini-3.8-flash | 91 | 0.08379121 | 0.35984694 | 0.16622047 | 0.52675472 | True | 0.62486195 | 79.2953 | 43.6933 | 58.0748 | 58.0748 | 43.6933 | incomplete | 未提供 | complete_case_diagnostic |
| reasoning-none | gemini-3.5-flash | 93 | 0.12607527 | 0.36904546 | 0.17877723 | 0.53270615 | True | 0.66870681 | 68.5363 | 44.8102 | 62.1497 | 62.1497 | 44.8102 | False | 未提供 | complete_93x40 |
| reasoning-medium | gemini-3.5-flash | 89 | 0.11938202 | 0.28964668 | 0.08661462 | 0.46957806 | True | 0.68477116 | 70.2393 | 35.1695 | 63.6427 | 63.6427 | 35.1695 | incomplete | 未提供 | complete_case_diagnostic |
| default-omitted-reasoning_effort | gemini-3.5-flash | 89 | 0.11966292 | 0.38826271 | 0.19584138 | 0.5518942 | True | 0.66324406 | 70.1678 | 47.1436 | 61.642 | 61.642 | 47.1436 | incomplete | 未提供 | complete_case_diagnostic |
| reasoning-none | gemini-3.5-flash-lite | 93 | 0.14462366 | 0.22793446 | 0.02540584 | 0.41248995 | True | 0.77694247 | 63.8167 | 27.6762 | 72.2091 | 72.2091 | 27.6762 | False | 未提供 | complete_93x40 |
| reasoning-medium | gemini-3.5-flash-lite | 87 | 0.25143678 | 0.10286951 | -0.11016596 | 0.30686815 | False | 0.69945878 | 36.6385 | 12.4906 | 65.0078 | 65.0078 | 12.4906 | incomplete | 未提供 | complete_case_diagnostic |
| default-omitted-reasoning_effort | gemini-3.5-flash-lite | 93 | 0.15564516 | 0.2226726 | 0.01986542 | 0.40787936 | True | 0.82536163 | 61.0123 | 27.0373 | 76.7092 | 76.7092 | 27.0373 | False | 未提供 | complete_93x40 |
| reasoning-none | deepseek-flash | 93 | 0.20403226 | 0.16272646 | -0.04238688 | 0.35467762 | False | 0.68767441 | 48.7004 | 19.7586 | 63.9126 | 63.9126 | 19.7586 | False | 未提供 | complete_93x40 |
| reasoning-medium | deepseek-flash | 93 | 0.25403226 | 0.12688374 | -0.07886292 | 0.32226241 | False | 0.58335098 | 35.9781 | 15.4065 | 54.2167 | 54.2167 | 15.4065 | False | 未提供 | complete_93x40 |
| default-omitted-reasoning_effort | deepseek-flash | 92 | 0.2625 | 0.16854496 | -0.03756938 | 0.36090363 | False | 0.59505604 | 33.8235 | 20.4651 | 55.3046 | 55.3046 | 20.4651 | incomplete | 未提供 | complete_case_diagnostic |
| reasoning-none | claude-opus-5-5 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 |
| reasoning-medium | claude-opus-5-5 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 |
| reasoning-none | deepseek-v4-flash | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 |
| reasoning-medium | deepseek-v4-flash | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 |
| reasoning-none | MiniMax-M3.1-Flash | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 |
| reasoning-medium | MiniMax-M3.1-Flash | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 | 未提供 |

在 93×40 完整的对照里，四个模型的显式 `none` 臂第 1–3 条均不通过。完整的 `medium` 臂（gemini-3.8-flash、deepseek-flash）同样不通过。不得把不完整的 medium / 默认臂诊断分当成官方 n=93 过关。

## 10. 套件 5：预算约束（样本内 93 人）

gemini-3.8-flash、deepseek-flash、deepseek-v4-flash 的 BUD 臂均标 **未提供**。本机没有 `{model}__budget/twin2k_500/responses.jsonl`。不把 `budget_contrast.csv` 里的群体曲线数字填进 G1。

## 11. 套件 6：Skill 优化（M0 双路 skill，样本内 93 人 / wave3）

| 条件 | 模型 | n | dmu | r | r CI 下限 | r CI 上限 | r CI 不含 0 | sdr | S_pos | S_r | S_sd | S_sd* | S_gate | 第 1–3 条 | 第 4 条 | 完整性 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M0-dual-path-skill | gemini-3.8-flash | 93 | 0.11344086 | 0.28500539 | 0.08630798 | 0.46189687 | True | 0.56841681 | 71.751 | 34.6059 | 52.8287 | 52.8287 | 34.6059 | False | 未提供 | complete_93x40 |
| M0-dual-path-skill | claude-opus-5-5 | 93 | 0.11129032 | 0.24237414 | 0.0406741 | 0.42509399 | True | 0.58288123 | 72.2982 | 29.4295 | 54.1731 | 54.1731 | 29.4295 | False | 未提供 | complete_93x40 |
| M0-dual-path-skill | gemini-3.5-flash | 93 | 0.20215054 | 0.27114895 | 0.07138357 | 0.45000127 | True | 0.58339913 | 49.1792 | 32.9234 | 54.2212 | 54.2212 | 32.9234 | False | 未提供 | complete_93x40 |
| M0-dual-path-skill | gemini-3.5-flash-lite | 93 | 0.22741935 | 0.08073444 | -0.12503011 | 0.27984038 | False | 0.58874405 | 42.7497 | 9.8029 | 54.718 | 54.718 | 9.8029 | False | 未提供 | complete_93x40 |
| M0-dual-path-skill | deepseek-v4-flash | 93 | 0.15537634 | 0.22005585 | 0.01711478 | 0.40558297 | True | 0.66422796 | 61.0807 | 26.7196 | 61.7334 | 61.7334 | 26.7196 | False | 未提供 | complete_93x40 |
| M0-dual-path-skill | deepseek-flash | 93 | 0.17903226 | 0.12219567 | -0.08359343 | 0.31798849 | False | 0.47744062 | 55.0616 | 14.8372 | 44.3734 | 44.3734 | 14.8372 | False | 未提供 | complete_93x40 |
| M0-dual-path-skill | MiniMax-M3.1-Flash | 92 | 0.25407609 | 0.24017115 | 0.03718281 | 0.4241253 | True | 0.72850248 | 35.967 | 29.1621 | 67.7071 | 67.7071 | 29.1621 | incomplete | 未提供 | complete_case_diagnostic |

完整的 6 个模型第 1–3 条均不通过。gemini-3.5-flash-lite 与 deepseek-flash 的 r 的 CI 含 0。MiniMax 缺 1 人（40 格），只保留 n=92 诊断行。T0/T1/T2/P0 未计入本套件。

## 12. 读这张表时不要做的事

- 不要把 `S_gate` 或 `S_pos` 加总、也不要另造一个合成分，更不要据此排名。
- 不要把样本内 93 人写成样本外验证。
- 不要把完整个案诊断（n<93）写成正式过关。
- 不要把 A 臂三分类、N1–N4、BUD 的旧汇总数字补进空缺的 G1 格子。
- 第 1–3 条即使成立，只要第 4 条是「未提供」，就不能声称 G1 整体通过。本报告中，**没有任何一套实验的官方 n=93 完整行在第 1–3 条上通过**。

## 13. 文件位置

Mac（ref-price 工作树）：

- 目录：`<local>/`
- 锚点：`anchors/insample93_wave3_anchors.json`
- 计分卡：`g1_scorecard_insample93.csv`（wave3 与 wave4 都在，一行是套件×条件×模型×波次）
- 本报告：`REPORT.md`
- 命令记录：`README.md`
- 盘点：`inventory.json`

盒内拷贝见 `/workspace/six-suites-g1/`。
