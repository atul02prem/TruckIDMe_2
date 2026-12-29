# exp21 — Stage 3 results

1415 windows of 89.6 s, option A, frozen Mantis block 1, exact PCA + LDA, inner folds only.

| View | Features | Inner accuracy, mean (range) | vs 512 | Folds higher | Meets rule |
|---|--:|--:|--:|--:|:-:|
| 512 | 12,544 | 39.6% (25.6% to 50.8%) | +0.0 | 0 of 12 | reference |
| 1024 | 12,544 | 41.7% (29.4% to 56.5%) | +2.1 | 8 of 12 | 🟢 |
| self-ensembling | 50,176 | 41.9% (28.4% to 55.6%) | +2.3 | 12 of 12 | 🟢 |

**Rule:** input view = **self-ensembling**.
