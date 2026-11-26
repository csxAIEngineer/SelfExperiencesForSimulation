# 18 人物卡

方法：`atus_expanded`。人物卡在运行时由人口学 + 固定模板合成（`## Basics` / `## Life history`），不是预先写好的 `cards.jsonl`。

本目录只放脚本真正读取的**输入**科目表（符号链接，没有复制 353MB 文件）：

- `twin2k_500_pricing_subjects.jsonl` → `data/pricing_only/twin2k_500_pricing_subjects.jsonl`
- `bdm_lettuce_pricing_subjects.jsonl` → `data/pricing_only/bdm_lettuce_pricing_subjects.jsonl`

模板代码在 `historical/popbench_snapshot/popbench/models/atus_expanded/`（尤其是 `expand.py`）。这些 jsonl 不入库。
