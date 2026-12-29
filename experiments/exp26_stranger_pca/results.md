# exp26 — PCA size in the stranger recipe

Inner folds, 5 partitions (36 enrolled / 10 strangers) averaged per fold. Rule: ≥ +0.02 AUROC and better in ≥ 8 of 12 folds.

## Inner folds (the choice)

| Stranger recipe | Inner AUROC, mean (range) | vs reference | Folds higher | Inner strict gate, admitted | Meets rule |
|---|--:|--:|--:|--:|:-:|
| no PCA (reference) | 0.605 (0.514 to 0.708) | +0.000 | 0 of 12 | 15.5% | reference |
| PCA 50 | 0.565 (0.496 to 0.656) | -0.039 | 2 of 12 | 15.4% | 🟡 |
| PCA 100 | 0.600 (0.563 to 0.653) | -0.004 | 7 of 12 | 16.3% | 🟡 |
| PCA 200 | 0.609 (0.544 to 0.694) | +0.004 | 5 of 12 | 18.2% | 🟡 |
| PCA 300 | 0.619 (0.562 to 0.704) | +0.015 | 6 of 12 | 17.3% | 🟡 |
| PCA 400 | 0.612 (0.559 to 0.688) | +0.007 | 7 of 12 | 15.0% | 🟡 |

**Rule:** reference kept (no PCA).

## Outer quarters (read once, after the choice)

| Stranger recipe | Driver AUROC | Strict gate, admitted | Admitted and named |
|---|--:|--:|--:|
| no PCA (reference, reproduces exp25) | 0.702 ± 0.074 | 27.1% | 25.4% |

🟡 Asked after exp25 read the outer quarters: report next to exp25's 0.702, as a follow-up.
