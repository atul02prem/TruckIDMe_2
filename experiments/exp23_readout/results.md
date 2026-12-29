# exp23 — Stage 5 results

1415 windows, 50,176 features (Stage 4 configuration), inner folds only.

| Read-out | Inner accuracy, mean (range) | vs reference | Folds higher | Meets rule |
|---|--:|--:|--:|:-:|
| PCA-200 + LDA | 41.9% (28.4% to 55.6%) | +0.0 | 0 of 12 | reference |
| Shrinkage LDA | 29.3% (19.3% to 41.1%) | -12.6 | 0 of 12 | 🟡 |
| Logistic, C = 0.01 | 28.4% (18.4% to 40.5%) | -13.5 | 0 of 12 | 🟡 |
| Logistic, C = 0.1 | 30.0% (20.3% to 42.6%) | -11.9 | 0 of 12 | 🟡 |
| Logistic, C = 1 | 30.3% (19.4% to 42.3%) | -11.5 | 0 of 12 | 🟡 |
| Prototype head | 23.1% (15.0% to 34.1%) | -18.8 | 0 of 12 | 🟡 |

**Rule:** read-out = **PCA-200 + LDA** (unchanged).
