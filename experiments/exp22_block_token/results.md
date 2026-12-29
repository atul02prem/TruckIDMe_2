# exp22 — Stage 4 results

1415 windows of 89.6 s, option A, self-ensembling, exact PCA + LDA, inner folds only. Reference: block 1, `mean_token`.

| Block | Token | Features | Inner accuracy | vs reference | Folds higher | Meets rule |
|--:|---|--:|--:|--:|--:|:-:|
| 1 | `mean_token` | 50,176 | 41.9% | +0.0 | 0 of 12 | reference |
| 1 | `cls_token` | 50,176 | 37.6% | -4.3 | 0 of 12 | 🟡 |
| 1 | `combined` | 100,352 | 40.4% | -1.5 | 2 of 12 | 🟡 |
| 2 | `mean_token` | 50,176 | 38.0% | -3.9 | 0 of 12 | 🟡 |
| 2 | `cls_token` | 50,176 | 32.5% | -9.4 | 0 of 12 | 🟡 |
| 2 | `combined` | 100,352 | 35.8% | -6.1 | 0 of 12 | 🟡 |
| 3 | `mean_token` | 50,176 | 33.5% | -8.3 | 0 of 12 | 🟡 |
| 3 | `cls_token` | 50,176 | 25.3% | -16.6 | 0 of 12 | 🟡 |
| 3 | `combined` | 100,352 | 30.0% | -11.9 | 0 of 12 | 🟡 |
| 4 | `mean_token` | 50,176 | 31.1% | -10.8 | 0 of 12 | 🟡 |
| 4 | `cls_token` | 50,176 | 24.8% | -17.0 | 0 of 12 | 🟡 |
| 4 | `combined` | 100,352 | 29.0% | -12.8 | 0 of 12 | 🟡 |
| 5 | `mean_token` | 50,176 | 27.3% | -14.6 | 0 of 12 | 🟡 |
| 5 | `cls_token` | 50,176 | 24.8% | -17.1 | 0 of 12 | 🟡 |
| 5 | `combined` | 100,352 | 26.6% | -15.3 | 0 of 12 | 🟡 |
| 6 | `mean_token` | 50,176 | 25.8% | -16.0 | 0 of 12 | 🟡 |
| 6 | `cls_token` | 50,176 | 24.7% | -17.2 | 0 of 12 | 🟡 |
| 6 | `combined` | 100,352 | 25.4% | -16.5 | 0 of 12 | 🟡 |

**Rule:** block **1**, `mean_token` (unchanged).
