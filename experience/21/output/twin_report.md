# Twin-2K 四维 benchmark 孪生效果报告（gate v2）

口径：T2=个体级孪生（S_D1/S_D2/S_D4≥50 ∧ D2 CI>0 ∧ 无 over_ceiling；分数50哲学+wave4锚）；
T1=分布级可用（tvd/ks ≤ 人类噪声带 CI 上界）；T3=未达标仅描述。T1/T2 独立，T2 不蕴含 T1。

- 01:gemini-3.8-flash [B] **T3** (T1=False, T2=False)；四维分 (62.6, 45.7, 91.4, 62.5)
- 01:claude-opus-5-5 [B] **T3** (T1=False, T2=False)；四维分 (61.0, 46.4, 88.7, 59.8)
- 01:gemini-3.5-flash [B] **T2** (T1=False, T2=True)；四维分 (57.9, 51.3, 87.6, 67.3) **注意：个体级过但分布级未过（T2 不蕴含 T1）**（严格锚判据下会落 T3，引用须带口径限定）
- 01:gemini-3.5-flash-lite [B] **T3** (T1=False, T2=False)；四维分 (50.0, 33.0, 84.2, 82.5)
- 01:gpt-5.6-sol [B] **T3** (T1=False, T2=False)；四维分 (49.8, 47.2, 80.6, 61.6)
- 01:deepseek-v4-flash [B] **T3** (T1=False, T2=False)；四维分 (43.5, 37.8, 78.0, 84.8)
- 01:MiniMax-M3.1-Flash [B] **T3** (T1=False, T2=False)；四维分 (27.0, 29.2, 72.9, 82.3)
- 01:deepseek-flash [B] **T3** (T1=False, T2=False)；四维分 (34.3, 22.9, 73.6, 58.8)
- 10:gemini-3.8-flash__dual-path [B] **T3** (T1=False, T2=False)；四维分 (60.3, 41.4, 88.4, 56.8)
- 10:deepseek-flash__dual-path [B] **T3** (T1=False, T2=False)；四维分 (46.2, 12.2, 81.9, 47.7)
- 11:deepseek-flash__dual-path-T0 [B] **T3** (T1=False, T2=False)；四维分 (37.2, 27.4, 77.4, 62.9)
- 12:deepseek-flash__dual-path-P0 [B] **T1** (T1=True, T2=False)；四维分 (37.4, 24.4, 94.0, 63.3)
- 14:gemini-3.5-flash-lite [B] **T3** (T1=False, T2=False)；四维分 (50.4, 37.3, 75.6, 77.9)
- 14:gemini-3.5-flash-lite [N] **T3** (T1=False, T2=False)；四维分 (38.9, 0.0, 57.1, 26.4)
- 14:gemini-3.5-flash-lite [O] **T3** (T1=False, T2=False)；四维分 (25.8, 13.5, 65.3, 32.4)
- 14:gemini-3.5-flash [B] **T3** (T1=False, T2=False)；四维分 (69.4, 45.6, 84.7, 81.0)
- 14:gemini-3.5-flash [N] **T3** (T1=False, T2=False)；四维分 (42.5, 0.0, 61.8, 34.7)
- 14:gemini-3.5-flash [O] **T3** (T1=False, T2=False)；四维分 (28.1, 15.1, 69.4, 32.1)
