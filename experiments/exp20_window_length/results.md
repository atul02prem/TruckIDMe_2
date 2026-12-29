# exp20 — Stage 2 results

Option A input, frozen Mantis block 1, exact PCA + LDA, inner folds only.

| Window | Windows | Inner accuracy, mean (range) | vs 89.6 s | Folds higher | Meets rule |
|---|--:|--:|--:|--:|:-:|
| 51.2 s | 2483 | 36.2% (28.1% to 47.0%) | -3.4 | 1 of 12 | 🟡 |
| 89.6 s | 1415 | 39.6% (25.6% to 50.8%) | +0.0 | 0 of 12 | reference |
| 102.4 s | 1230 | 38.4% (29.9% to 48.8%) | -1.2 | 2 of 12 | 🟡 |
| 128 s | 987 | 37.6% (25.7% to 48.7%) | -2.0 | 3 of 12 | 🟡 |

**Rule:** window = **89.6 s** (unchanged).
