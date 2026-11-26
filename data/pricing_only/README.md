# pricing_only

备用子集：只保留定价相关题，供下一轮 CR / skill 测试。不含 `twin2k_mega_study`（无结构化定价题）。

## 包含什么

| 文件 | 说明 |
|------|------|
| `twin2k_500_pricing_subjects.jsonl` | Twin-2K-500 主体，只留 `QID9_*` 定价题（买/不买） |
| `twin2k_pricing_question_catalog.json` | 定价题 catalog（来自 Twin-2K by_category/pricing） |
| `twin2k_pricing_family_manifest.json` | family=pricing 元数据 + QID 列表 |
| `bdm_lettuce_pricing_subjects.jsonl` | BDM 生菜主体，只留 6 项 WTP + 1 项抽中价购买 |
| `bdm_lettuce_pricing_fields.json` | WTP 列名 / 产品名 / prompt 模板 |
| `manifest.json` | 计数与来源摘要 |

## 计数（生成时）

- **twin2k_500**：subjects=2058；每人期望 40 题（`QID9_1`…`QID9_40`）；定价题出现次数=82320；非恰好 40 的主体数=0
- **bdm_lettuce**：subjects=610；每人期望 7 题（6 WTP + `conclusion_purchased_product`）；出现次数=4270；非恰好 7 的主体数=0

## 题型含义

- **twin2k_500**：给定货架价，Yes/No 是否购买（binary MC），不是连续 WTP。
- **bdm_lettuce**：BDM 连续 WTP（CAD 0–10）+ 抽中产品/价格后 TRUE/FALSE 是否购买。

## 筛选规则

```text
twin2k_500: question.id.startswith("QID9_")
bdm_lettuce: question.id in {
  local_field, local_greenhouse, local_vertical,
  nonlocal_field, nonlocal_greenhouse, nonlocal_vertical,
  conclusion_purchased_product
}
```

## 源路径

- `data/twin2k_500/subjects.jsonl`
- `data/twin2k/by_category/pricing/question_catalog.json`
- `data/twin2k/by_category/manifest.json`
- `data/bdm_lettuce/respondents.jsonl`
- `src/popbench/datasets/bdm_lettuce/fields.py`

## 未改动

未改 skill-compare / CR 跑法脚本。此目录仅数据备份；接入评测需自行指向这些 jsonl，或按上面规则在 loader 后 filter cases。

## 刻意排除

- `twin2k_mega_study`：loader 每条是整份 `survey_text`（`kind=text`），没有 `QID9_*` / BDM 那种离散定价 outcome。
