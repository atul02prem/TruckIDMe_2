# exp16 — test on each quarter of the drive

Train on the other three quarters (one window gap on each side of the test quarter). Configuration unchanged.

## Frozen Mantis (decides)

| Test quarter | Top-1 (95% over drivers) | Driver AUROC | AUROC per partition | Strict gate admitted | Trip link, temperature |
|---|--:|--:|---|--:|--:|
| Q1 | 43.3% (36.1% to 50.9%) | 0.636 ± 0.057 | 0.74, 0.56, 0.64, 0.61, 0.63 | 10.6% | 0.336 (p=0.0001) |
| Q2 | 52.6% (44.2% to 60.9%) | 0.667 ± 0.045 | 0.72, 0.68, 0.62, 0.61, 0.71 | 21.1% | 0.279 (p=0.0001) |
| Q3 | 47.4% (38.6% to 55.9%) | 0.599 ± 0.031 | 0.59, 0.62, 0.61, 0.62, 0.54 | 16.1% | 0.279 (p=0.0001) |
| Q4 | 44.6% (36.1% to 53.1%) | 0.706 ± 0.100 | 0.72, 0.56, 0.84, 0.64, 0.78 | 24.4% | 0.346 (p=0.0001) |

**Reading:** 🟡 Neither rule met: no conclusion.

## Channel statistics (descriptive)

| Test quarter | Top-1 (95% over drivers) | Driver AUROC | AUROC per partition | Strict gate admitted | Trip link, temperature |
|---|--:|--:|---|--:|--:|
| Q1 | 50.8% (41.4% to 60.3%) | 0.590 ± 0.091 | 0.67, 0.41, 0.63, 0.64, 0.60 | 17.8% | 0.256 (p=0.0001) |
| Q2 | 64.4% (55.4% to 73.0%) | 0.681 ± 0.075 | 0.75, 0.54, 0.74, 0.68, 0.69 | 27.2% | 0.216 (p=0.0001) |
| Q3 | 54.8% (46.1% to 63.6%) | 0.633 ± 0.054 | 0.72, 0.68, 0.61, 0.58, 0.58 | 14.4% | 0.252 (p=0.0001) |
| Q4 | 50.8% (41.6% to 60.1%) | 0.646 ± 0.073 | 0.67, 0.52, 0.62, 0.69, 0.73 | 20.0% | 0.242 (p=0.0001) |

Same rule, for comparison only: 🟡 Neither rule met: no conclusion.

