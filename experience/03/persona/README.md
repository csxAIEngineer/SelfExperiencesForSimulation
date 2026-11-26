# 03 人物卡

本实验使用锁定 Twin-2K 93 人、`basic-info-v2` 仅人口学卡（QID11–QID24）。

本目录里是指向共享 `data/` 的**符号链接**，没有复制 `cards.jsonl`：

- `cards.jsonl` → `data/prepro/twin2k_500/cards.jsonl`
- `sample.json` → `data/prepro/twin2k_500/sample.json`
- `twin2k_500/cards.jsonl`、`twin2k_500/sample.json`：同一目标，供仿真配置的 `cards_dir`（`experience/03/persona` + 数据集子目录）使用

从本实验的 `simulation/` 看，路径是 `../persona/`。问卷金标、outcomes 仍从仓库根 `data/` 读取。

这些 json/jsonl（含符号链接）已列入 `.gitignore`，不入库。本机若没有共享数据，请按 `data/DATA.md` 自行获取后再跑脚本。不要在文档里粘贴卡片原文。
