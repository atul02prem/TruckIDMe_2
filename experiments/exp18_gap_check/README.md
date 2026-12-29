# exp18 — is a one-window gap enough?

**Design axis:** `design_space_v3.md`, **Stage 0b (gap check 🚦)**. Uses training quarters
only: no outer test window is read.

## Objective

Every split drops windows between training and test so that neighbouring windows, which
share road, traffic and engine state, cannot leak. The protocol uses one window. If
accuracy keeps falling as the gap grows beyond one window, neighbours further away still
leak, and the gap must be raised before Stage 1.

## Settings (reference configuration, fixed; only the gap varies)

| Setting | Value |
|---|---|
| Data | exp17 10 Hz grid, 46 drivers × 49 channels |
| Window | 89.6 s = 896 bins, non-overlapping from the start of each drive, complete windows only |
| Mantis input | each window resampled to 512 steps (as today; Stage 3 decides the input view later) |
| Encoder | frozen Mantis-8M (`paris-noah/Mantis-8M`), block 1, `mean_token` → 49 × 256 = 12,544 numbers |
| Read-out | standardise, exact PCA (200), LDA, nearest driver mean; 46-way closed set |
| Outer folds | 4 time quarters per driver; the test quarter and one window either side are set aside and **never read** |
| Inner folds | the remaining windows, in time order, cut into 3 equal blocks; each block is the inner test once |
| Gap g | 0, 1, 2, 3 windows removed from training on each side of the inner test block, by position in the drive |
| Equal training size | for every g, 3 windows per side are removed in total: the g nearest the test block, plus 3 − g at the far end of the training data. So a larger gap costs no training data |

## Rule, fixed before any result

Accuracy is averaged over the 12 folds (4 outer × 3 inner).

- **Raise the gap from 1 to 2** if accuracy at g = 1 is at least **2 points** above g = 2
  **and** higher in at least **8 of 12** folds (two thirds, as the design's adoption rule).
- If raised, apply the same rule between 2 and 3.
- g = 0 against g = 1 is reported, not used: it shows how much the nearest neighbour leaks.

## Data lineage (dimensions)

| Stage | What | Shape |
|---|---|---|
| grid | exp17 | per driver ~26,000 to 34,000 bins × 49 |
| windows | 896 bins each, resampled to 512 | about 1,300 × 49 × 512 |
| embeddings | frozen Mantis, block 1, `mean_token` | about 1,300 × 12,544 |
| inner fit | per fold, about 10 to 12 training windows per driver | ≈ 500 × 12,544 |

Windows with a non-finite value stop the run. Seed 42 for nothing random; the procedure
is deterministic.

## Command

```bash
python -u -m experiments.exp18_gap_check.run
```

Conda env `truckidme`, one GPU for the embeddings (cached in `data/interim_data/exp18/`).

## Results (run 2026-12-25, `results.md`)

🟢 **Gap stays at 1 window.** Inner accuracy: 37.4% (gap 0), 35.9% (1), 35.4% (2),
34.4% (3). From 1 to 2 the drop is 0.4 points, in 6 of 12 folds: below the rule.

**Reading.** There is no step at the nearest neighbour that a gap could fix. Instead
accuracy declines slowly and steadily, about half a point to 1.5 points per 90 s of
distance. That fits gradual drift in trip conditions within a drive (exp16: training data
on both sides of the test block helped naming), not leakage between adjacent windows.
A larger gap would not remove it; it is a property of single-drive data.

1,422 windows here against 1,290 in the old 90 s tensor: the grid uses the full
`canloggerTime` range and windows are 89.6 s.
