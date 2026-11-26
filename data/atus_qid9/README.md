# atus_qid9

用 **ATUS 2023 成人日记样本**当主体，回答 Twin-2K 定价题 `QID9_1`～`QID9_40`（买/不买）。

## 设计

| 项 | 内容 |
|---|---|
| 人 | `data/atus/by_population/adults.csv`，n=8382 |
| 题 | Twin-2K QID9 题干+选项（从 pricing_only 拷贝） |
| 个人金标 | **无**（ATUS 人没答过这些题） |
| 对照 | `twin2k_human_share_qid9.json`：Twin-2K ~2058 人在 QID9 上的人类份额 |
| 人物卡 | `demographics` 已映射成 `atus_expanded` 认的键；`routine` = 日记日各活动分钟 |

## 评价口径（重要）

这不是「同一人复现」：不能算个体准确率对 ATUS。  
应比较 **模型在 ATUS 人上的选择分布** vs **Twin-2K 人类份额**（TVD、Top-1 等分布指标）。

## 文件

- `atus_qid9_subjects.jsonl` — 可喂 runner 的 subjects（~189MB）
- `qid9_question_catalog.json`
- `twin2k_human_share_qid9.json`
- `manifest.json`

## 样例卡（atus_expanded）

```
## Basics
Age: 23
Sex: Male
State: Unknown
Education: High school
Marital status: Never married
Race: Black
Personal income: $50,000 or less
Usual weekly work hours: unknown

## Life history
Childhood: Raised in a dense suburb; after-school time was split between homework and siblings.
Schooling: Graduated high school, briefly considered trade school, then took a steady job.
Work path: Has had uneven employment; some months are thin on hours. Weekly hours vary.
Family: Lives independently; close friends fill some of the roles a partner might.
Moves: Came for school or a first job, then the place became home.
Turning point: Money stress led to an extra shift and less evening social time. Time-use note: personal_care averages about 575 minutes on a diary day.

## Typical day (ATUS minutes)
- personal_care: 575 minutes
- leisure: 450 minutes
- household: 140 minutes
- sports: 120 minutes
- traveling: 120 minutes
- eating: 35 minutes
- care_household: 0 minutes
- education: 0 minutes
- religious: 0 minutes
- volunteer: 0 minutes
- work: 0 minutes
```
