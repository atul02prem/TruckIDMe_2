# exp27 — second pass results

Inner folds only. Naming: inner accuracy, PCA + LDA. Strangers: inner driver AUROC, exp25 recipe, 5 partitions. Rule: ≥ +2 points (≥ +0.02 AUROC) and better in ≥ 8 of 12 folds.

## Stage 1 · input

| Option | Naming | vs current | Folds | Meets rule | Strangers (AUROC) | vs current | Folds | Meets rule |
|---|--:|--:|--:|:-:|--:|--:|--:|:-:|
| first-pass final | 45.1% | +0.0 | 0 of 12 | current | 0.605 | +0.000 | 0 of 12 | current |
| input B (10 Hz grid) | 45.7% | +0.5 | 5 of 12 | 🟡 | 0.613 | +0.008 | 9 of 12 | 🟡 |

**Naming:** first-pass final (unchanged).

## Stage 2 · window length

| Option | Naming | vs current | Folds | Meets rule | Strangers (AUROC) | vs current | Folds | Meets rule |
|---|--:|--:|--:|:-:|--:|--:|--:|:-:|
| first-pass final | 45.1% | +0.0 | 0 of 12 | current | 0.605 | +0.000 | 0 of 12 | current |
| window 51.2 s | 40.6% | -4.5 | 1 of 12 | 🟡 | 0.642 | +0.037 | 10 of 12 | 🟢 |
| window 102.4 s | 43.1% | -2.0 | 0 of 12 | 🟡 | 0.635 | +0.030 | 8 of 12 | 🟢 |
| window 128 s | 36.0% | -9.1 | 0 of 12 | 🟡 | 0.607 | +0.002 | 7 of 12 | 🟡 |

**Naming:** first-pass final (unchanged).

## Stage 3 · input view

| Option | Naming | vs current | Folds | Meets rule | Strangers (AUROC) | vs current | Folds | Meets rule |
|---|--:|--:|--:|:-:|--:|--:|--:|:-:|
| first-pass final | 45.1% | +0.0 | 0 of 12 | current | 0.605 | +0.000 | 0 of 12 | current |
| view 512 | 42.6% | -2.5 | 0 of 12 | 🟡 | 0.603 | -0.002 | 7 of 12 | 🟡 |
| view 1024 | 45.2% | +0.0 | 4 of 12 | 🟡 | 0.596 | -0.009 | 6 of 12 | 🟡 |

**Naming:** first-pass final (unchanged).

## Stage 4 · block × token

| Option | Naming | vs current | Folds | Meets rule | Strangers (AUROC) | vs current | Folds | Meets rule |
|---|--:|--:|--:|:-:|--:|--:|--:|:-:|
| first-pass final | 45.1% | +0.0 | 0 of 12 | current | 0.605 | +0.000 | 0 of 12 | current |
| block 1 cls_token | 39.9% | -5.2 | 0 of 12 | 🟡 | 0.594 | -0.011 | 5 of 12 | 🟡 |
| block 1 combined | 43.3% | -1.8 | 1 of 12 | 🟡 | 0.597 | -0.008 | 5 of 12 | 🟡 |
| block 2 mean_token | 41.1% | -4.0 | 0 of 12 | 🟡 | 0.596 | -0.008 | 5 of 12 | 🟡 |
| block 2 cls_token | 33.6% | -11.5 | 0 of 12 | 🟡 | 0.598 | -0.007 | 3 of 12 | 🟡 |
| block 2 combined | 38.6% | -6.5 | 0 of 12 | 🟡 | 0.597 | -0.007 | 6 of 12 | 🟡 |
| block 3 mean_token | 37.5% | -7.6 | 0 of 12 | 🟡 | 0.584 | -0.021 | 4 of 12 | 🟡 |
| block 3 cls_token | 27.1% | -18.0 | 0 of 12 | 🟡 | 0.563 | -0.042 | 2 of 12 | 🟡 |
| block 3 combined | 32.8% | -12.4 | 0 of 12 | 🟡 | 0.567 | -0.037 | 2 of 12 | 🟡 |
| block 4 mean_token | 33.4% | -11.7 | 0 of 12 | 🟡 | 0.576 | -0.028 | 2 of 12 | 🟡 |
| block 4 cls_token | 27.0% | -18.1 | 0 of 12 | 🟡 | 0.564 | -0.040 | 1 of 12 | 🟡 |
| block 4 combined | 30.9% | -14.3 | 0 of 12 | 🟡 | 0.562 | -0.043 | 3 of 12 | 🟡 |
| block 5 mean_token | 29.2% | -15.9 | 0 of 12 | 🟡 | 0.576 | -0.028 | 3 of 12 | 🟡 |
| block 5 cls_token | 26.8% | -18.4 | 0 of 12 | 🟡 | 0.564 | -0.041 | 2 of 12 | 🟡 |
| block 5 combined | 28.7% | -16.4 | 0 of 12 | 🟡 | 0.564 | -0.041 | 2 of 12 | 🟡 |
| block 6 mean_token | 26.9% | -18.2 | 0 of 12 | 🟡 | 0.565 | -0.039 | 2 of 12 | 🟡 |
| block 6 cls_token | 26.2% | -18.9 | 0 of 12 | 🟡 | 0.565 | -0.039 | 2 of 12 | 🟡 |
| block 6 combined | 27.0% | -18.1 | 0 of 12 | 🟡 | 0.565 | -0.039 | 3 of 12 | 🟡 |

**Naming:** first-pass final (unchanged).
**Strangers' read-out:** first-pass final.

## Outcome

Configuration after this pass: **first-pass final**.

🟢 Nothing changed: the configuration is stable, and exp25's results stand. Stop.
