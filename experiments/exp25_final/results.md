# exp25 — final results, design_space_v3

Outer test quarters, each window tested once; 46 drivers, 49 channels, 1,415 windows of 89.6 s.

| | Final configuration | Starting point (512, PCA 200) | Random-weight Mantis, final configuration (5 seeds) |
|---|--:|--:|--:|
| Closed set, 46-way (chance 2.2%) | **53.4%** (95%: 47.7% to 58.9%) | 46.2% | 34.8% (34.1% to 36.7%) |
| Driver AUROC (chance 0.5) | **0.702** ± 0.074 | 0.674 ± 0.075 | 0.593 |
| Strict gate: enrolled admitted, no stranger (best case) | 27.1% | 20.0% | 15.2% |
| Admitted and named correctly | 25.4% | 17.9% | 12.5% |

## Final configuration, per test quarter

| Quarter | Q1 | Q2 | Q3 | Q4 |
|---|--:|--:|--:|--:|
| Closed set | 45.2% | 62.2% | 52.1% | 54.2% |
| Driver AUROC (mean of 5 partitions) | 0.637 | 0.748 | 0.697 | 0.725 |

## Trip link (exp11 test; 0.5 = none)

| | Temperature | Date |
|---|--:|--:|
| Final | 0.302 (p=0.0001) | 0.331 (p=0.0001) |
| Starting point | 0.298 (p=0.0001) | 0.334 (p=0.0001) |
