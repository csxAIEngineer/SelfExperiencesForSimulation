# 20 人物卡

方法：`atus_expanded` 与 `atus_expanded_skill`。人物卡在运行时由模板合成，没有预先生好的卡片文件。

本实验入口从仓库根 `data/` 按 popbench 数据集缓存布局加载受试者（`twin2k_500`、`bdm_lettuce`、`twin2k_mega_study`），再收入分层抽样 n=50。它**不读取** `data/pricing_only/twin2k_500_pricing_subjects.jsonl`（约 353MB），因此本目录没有链接该大文件。

模板代码在：

- `historical/popbench_snapshot/popbench/models/atus_expanded/`
- `historical/popbench_snapshot/popbench/models/atus_expanded_skill/`

本机 `data/` 下若还没有 `twin2k_500/subjects.jsonl` 等缓存，需要先按历史 popbench 的数据集加载流程准备（见 `data/DATA.md`），不要为了目录看起来整齐而复制受试者大文件。若生成了缓存，也不要提交。
