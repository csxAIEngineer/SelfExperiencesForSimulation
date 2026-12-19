# ConceptTest-ZH 三研究四维分数汇总（bench4 cross-person）

口径：每(概念,题)为item、每人为subject；scale→O / choice→N / amount→A。
**无人类重测锚 → 不判 T1/T2 tier**；S_D2 用 ceiling=1.0 仅可读化。S_D4>100⚠=过冲(SD比>1)。
primary 题：biscuit=liking(1–9), toothpaste=score(1–5), phone=attraction(0–10)。

## primary 题四维分数

| 研究 | 模型 | S_D1 | S_D2 | S_D3 | S_D4 | D2_r | SD比 |
|---|---|---|---|---|---|---|---|
| biscuit-2022 | ds-flash | 31.2 | 61.8 | 56.2 | 80.9 | +0.618 | 0.809 |
| biscuit-2022 | ds-v4 | 20.8 | 23.8 | 62.5 | 100.0⚠ | +0.238 | 1.582 |
| biscuit-2022 | g3.8 | 14.6 | 25.7 | 56.2 | 87.4 | +0.257 | 0.874 |
| biscuit-2022 | g3.5 | 18.8 | 36.9 | 56.2 | 87.4 | +0.369 | 0.874 |
| biscuit-2022 | g3.5L | 22.9 | 48.8 | 45.8 | 100.0⚠ | +0.488 | 1.515 |
| biscuit-2022 | claude | 25.0 | 39.3 | 54.2 | 60.2 | +0.393 | 0.602 |
| biscuit-2022 | minimax | 14.6 | 58.5 | 43.8 | 45.5 | +0.585 | 0.455 |
| toothpaste-2025 | ds-flash | 33.8 | 49.1 | 57.5 | 61.5 | +0.491 | 0.615 |
| toothpaste-2025 | ds-v4 | 32.5 | 32.3 | 55.0 | 57.5 | +0.323 | 0.575 |
| toothpaste-2025 | g3.8 | 37.5 | 45.6 | 57.5 | 85.2 | +0.456 | 0.852 |
| toothpaste-2025 | g3.5 | 37.5 | 29.4 | 60.0 | 78.7 | +0.294 | 0.787 |
| toothpaste-2025 | g3.5L | 33.8 | 34.9 | 55.0 | 90.0 | +0.349 | 0.900 |
| toothpaste-2025 | claude | 33.8 | 18.8 | 63.7 | 61.6 | +0.188 | 0.616 |
| toothpaste-2025 | minimax | 31.2 | 31.5 | 46.2 | 36.4 | +0.315 | 0.364 |
| phone-2024 | ds-flash | 15.4 | 95.8 | 33.3 | 100.0⚠ | +0.958 | 1.601 |
| phone-2024 | ds-v4 | 19.2 | 94.0 | 40.0 | 100.0⚠ | +0.940 | 1.474 |
| phone-2024 | g3.8 | 7.7 | 99.9 | 35.0 | 100.0⚠ | +0.999 | 1.652 |
| phone-2024 | g3.5 | 23.1 | 93.7 | 46.7 | 84.6 | +0.937 | 0.846 |
| phone-2024 | g3.5L | 11.5 | 92.8 | 35.0 | 100.0⚠ | +0.928 | 1.438 |
| phone-2024 | claude | 11.5 | 100.0 | 33.3 | 100.0⚠ | +1.000 | 1.453 |
| phone-2024 | minimax | 19.2 | 64.6 | 41.7 | 89.1 | +0.646 | 0.891 |

## 全部题（含非primary）

| 研究 | 模型 | 题 | 类 | S_D1 | S_D2 | S_D3 | S_D4 |
|---|---|---|---|---|---|---|---|
| biscuit-2022 | ds-flash | liking | O | 31.2 | 61.8 | 56.2 | 80.9 |
| biscuit-2022 | ds-flash | novelty | O | 8.3 | 13.3 | 47.9 | 32.6 |
| biscuit-2022 | ds-flash | purchase_intent | O | 35.4 | 48.5 | 75.0 | 87.1 |
| biscuit-2022 | ds-flash | times_of_10 | O | 0.0 | None | 50.0 | None |
| biscuit-2022 | ds-v4 | liking | O | 20.8 | 23.8 | 62.5 | 100.0 |
| biscuit-2022 | ds-v4 | novelty | O | 14.6 | 16.9 | 58.3 | 92.3 |
| biscuit-2022 | ds-v4 | purchase_intent | O | 29.2 | 0 | 77.1 | 100.0 |
| biscuit-2022 | ds-v4 | times_of_10 | O | 0.0 | None | 50.0 | None |
| biscuit-2022 | g3.8 | liking | O | 14.6 | 25.7 | 56.2 | 87.4 |
| biscuit-2022 | g3.8 | novelty | O | 29.2 | 2.1 | 43.8 | 56.5 |
| biscuit-2022 | g3.8 | purchase_intent | O | 29.2 | 0 | 72.9 | 83.0 |
| biscuit-2022 | g3.8 | times_of_10 | O | 0.0 | None | 50.0 | None |
| biscuit-2022 | g3.5 | liking | O | 18.8 | 36.9 | 56.2 | 87.4 |
| biscuit-2022 | g3.5 | novelty | O | 20.8 | 23.9 | 58.3 | 72.8 |
| biscuit-2022 | g3.5 | purchase_intent | O | 29.2 | 18.9 | 62.5 | 100.0 |
| biscuit-2022 | g3.5 | times_of_10 | O | 0.0 | None | 50.0 | None |
| biscuit-2022 | g3.5L | liking | O | 22.9 | 48.8 | 45.8 | 100.0 |
| biscuit-2022 | g3.5L | novelty | O | 22.9 | 0 | 56.2 | 73.3 |
| biscuit-2022 | g3.5L | purchase_intent | O | 29.2 | 13.4 | 72.9 | 100.0 |
| biscuit-2022 | g3.5L | times_of_10 | O | 0.0 | None | 50.0 | None |
| biscuit-2022 | claude | liking | O | 25.0 | 39.3 | 54.2 | 60.2 |
| biscuit-2022 | claude | novelty | O | 18.8 | 23.5 | 35.4 | 33.6 |
| biscuit-2022 | claude | purchase_intent | O | 37.5 | 18.2 | 75.0 | 83.3 |
| biscuit-2022 | claude | times_of_10 | O | 0.0 | None | 50.0 | None |
| biscuit-2022 | minimax | liking | O | 14.6 | 58.5 | 43.8 | 45.5 |
| biscuit-2022 | minimax | novelty | O | 16.7 | 4.7 | 41.7 | 35.9 |
| biscuit-2022 | minimax | purchase_intent | O | 29.2 | 34.4 | 56.2 | 65.6 |
| biscuit-2022 | minimax | times_of_10 | O | 0.0 | None | 50.0 | None |
| toothpaste-2025 | ds-flash | score | O | 33.8 | 49.1 | 57.5 | 61.5 |
| toothpaste-2025 | ds-flash | would_try | N | 39.2 | 37.0 | 69.5 | 94.0 |
| toothpaste-2025 | ds-flash | price_120g | A | 80.2 | 86.9 | 33.7 | 43.2 |
| toothpaste-2025 | ds-v4 | score | O | 32.5 | 32.3 | 55.0 | 57.5 |
| toothpaste-2025 | ds-v4 | would_try | N | 12.8 | 21.1 | 59.8 | 73.3 |
| toothpaste-2025 | ds-v4 | price_120g | A | 81.7 | 44.2 | 42.5 | 50.3 |
| toothpaste-2025 | g3.8 | score | O | 37.5 | 45.6 | 57.5 | 85.2 |
| toothpaste-2025 | g3.8 | would_try | N | 49.3 | 46.9 | 77.7 | 68.4 |
| toothpaste-2025 | g3.8 | price_120g | A | 79.3 | 60.3 | 33.8 | 37.6 |
| toothpaste-2025 | g3.5 | score | O | 37.5 | 29.4 | 60.0 | 78.7 |
| toothpaste-2025 | g3.5 | would_try | N | 41.2 | 25.0 | 76.4 | 58.9 |
| toothpaste-2025 | g3.5 | price_120g | A | 81.2 | 21.7 | 45.0 | 39.5 |
| toothpaste-2025 | g3.5L | score | O | 33.8 | 34.9 | 55.0 | 90.0 |
| toothpaste-2025 | g3.5L | would_try | N | 41.2 | 32.6 | 70.6 | 83.5 |
| toothpaste-2025 | g3.5L | price_120g | A | 81.6 | 34.9 | 27.5 | 20.4 |
| toothpaste-2025 | claude | score | O | 33.8 | 18.8 | 63.7 | 61.6 |
| toothpaste-2025 | claude | would_try | N | 47.3 | 29.8 | 73.6 | 52.6 |
| toothpaste-2025 | claude | price_120g | A | 77.2 | 52.3 | 35.0 | 48.7 |
| toothpaste-2025 | minimax | score | O | 31.2 | 31.5 | 46.2 | 36.4 |
| toothpaste-2025 | minimax | would_try | N | 45.3 | 28.7 | 66.3 | 37.8 |
| toothpaste-2025 | minimax | price_120g | A | 70.7 | 37.0 | 27.5 | 47.9 |
| phone-2024 | ds-flash | attraction | O | 15.4 | 95.8 | 33.3 | 100.0 |
| phone-2024 | ds-flash | novelty | O | 23.1 | 43.5 | 33.3 | 94.3 |
| phone-2024 | ds-flash | usefulness | O | 3.8 | 99.6 | 21.7 | 67.1 |
| phone-2024 | ds-v4 | attraction | O | 19.2 | 94.0 | 40.0 | 100.0 |
| phone-2024 | ds-v4 | novelty | O | 19.2 | 0 | 28.3 | 91.2 |
| phone-2024 | ds-v4 | usefulness | O | 19.2 | 76.6 | 53.3 | 66.2 |
| phone-2024 | g3.8 | attraction | O | 7.7 | 99.9 | 35.0 | 100.0 |
| phone-2024 | g3.8 | novelty | O | 7.7 | 54.6 | 13.3 | 65.8 |
| phone-2024 | g3.8 | usefulness | O | 19.2 | 97.7 | 36.7 | 67.9 |
| phone-2024 | g3.5 | attraction | O | 23.1 | 93.7 | 46.7 | 84.6 |
| phone-2024 | g3.5 | novelty | O | 11.5 | 0 | 26.7 | 32.5 |
| phone-2024 | g3.5 | usefulness | O | 30.8 | 61.9 | 53.3 | 17.4 |
| phone-2024 | g3.5L | attraction | O | 11.5 | 92.8 | 35.0 | 100.0 |
| phone-2024 | g3.5L | novelty | O | 19.2 | 41.9 | 31.7 | 100.0 |
| phone-2024 | g3.5L | usefulness | O | 11.5 | 91.8 | 30.0 | 73.5 |
| phone-2024 | claude | attraction | O | 11.5 | 100.0 | 33.3 | 100.0 |
| phone-2024 | claude | novelty | O | 30.8 | 0 | 30.0 | 28.1 |
| phone-2024 | claude | usefulness | O | 11.5 | 97.2 | 23.3 | 57.5 |
| phone-2024 | minimax | attraction | O | 19.2 | 64.6 | 41.7 | 89.1 |
| phone-2024 | minimax | novelty | O | 15.4 | 0 | 36.7 | 100.0 |
| phone-2024 | minimax | usefulness | O | 11.5 | 79.6 | 33.3 | 66.5 |
