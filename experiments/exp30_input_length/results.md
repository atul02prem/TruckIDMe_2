# exp30 — input length

Final configuration otherwise (A, 89.6 s, block 1 `mean_token`, PCA 300 + LDA); inner folds pooled. Rule: ≥ +2 points and better in ≥ 8 of 12 folds.

Slow channels at native size: 11 channels, lengths 5 × 96, 6 × 192.

| Input length | Inner accuracy, mean (range) | vs reference | Folds higher | Meets rule |
|---|--:|--:|--:|:-:|
| self-ensembling (reference) | 45.1% (32.2% to 60.4%) | +0.0 | 0 of 12 | reference |
| 1,024 only | 45.2% (31.9% to 60.1%) | +0.0 | 4 of 12 | information |
| 1,536 only | 45.3% (34.1% to 59.8%) | +0.2 | 5 of 12 | 🟡 |
| 2,048 only | 45.6% (33.1% to 58.9%) | +0.4 | 6 of 12 | 🟡 |
| slow native + 1,024 | 41.7% (29.7% to 56.5%) | -3.5 | 0 of 12 | 🟡 |

**Rule:** reference kept (self-ensembling).
