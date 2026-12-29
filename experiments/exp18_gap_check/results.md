# exp18 — gap check

1422 windows of 89.6 s, 46 drivers, frozen Mantis block 1, inner folds only (12 = 4 outer × 3 inner). Training size is equal for every gap.

| Gap (windows each side) | Gap (seconds) | Accuracy, mean (range over folds) |
|--:|--:|--:|
| 0 | 0.0 | 37.4% (21.4% to 51.0%) |
| 1 | 89.6 | 35.9% (21.7% to 48.1%) |
| 2 | 179.2 | 35.4% (22.0% to 45.8%) |
| 3 | 268.8 | 34.4% (23.5% to 44.0%) |

| Comparison | Mean difference | Folds where the smaller gap is higher |
|---|--:|--:|
| 0 vs 1 | +1.5 points | 7 of 12 |
| 1 vs 2 | +0.4 points | 6 of 12 |
| 2 vs 3 | +1.1 points | 8 of 12 |

**Rule:** 🟢 the protocol gap is **1 window(s)** (unchanged).
