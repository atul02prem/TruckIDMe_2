# exp29 — shrinkage read-outs

Final features (1,415 × 50,176), inner folds pooled. Rule: ≥ +2 points and better in ≥ 8 of 12 folds.

| Read-out | Inner accuracy, mean (range) | vs reference | Folds higher | Meets rule |
|---|--:|--:|--:|:-:|
| PCA 300 + LDA (reference) | 45.1% (32.2% to 60.4%) | +0.0 | 0 of 12 | reference |
| PCA 300 + Ledoit-Wolf | 30.6% (19.4% to 42.9%) | -14.6 | 0 of 12 | 🟡 |
| all + Ledoit-Wolf (exp23 check) | 29.3% (19.3% to 41.1%) | -15.9 | 0 of 12 | check |
| all + α = 0.001 | 43.0% (30.8% to 55.9%) | -2.1 | 2 of 12 | 🟡 |
| all + α = 0.01 | 43.5% (32.3% to 55.9%) | -1.6 | 1 of 12 | 🟡 |
| all + α = 0.05 | 43.3% (31.6% to 56.8%) | -1.9 | 0 of 12 | 🟡 |
| all + α = 0.1 | 42.7% (30.6% to 55.9%) | -2.5 | 0 of 12 | 🟡 |
| all + α = 0.2 | 40.7% (27.2% to 54.7%) | -4.4 | 0 of 12 | 🟡 |
| all + α = 0.4 | 37.4% (25.9% to 51.7%) | -7.8 | 0 of 12 | 🟡 |
| all + α = 0.7 | 31.1% (21.7% to 43.8%) | -14.1 | 0 of 12 | 🟡 |

**Ledoit–Wolf's own shrinkage** (mean over drivers and folds): α = 0.855 after PCA 300, α = 0.862 with all directions.

**Rule:** reference kept (PCA 300 + LDA).
