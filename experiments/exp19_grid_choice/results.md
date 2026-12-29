# exp19 — Stage 1 results

1415 windows of 89.6 s, the same for both options; 46 drivers, 49 channels; frozen Mantis block 1; inner folds only.

| Option | Inner accuracy, mean (range over 12 folds) |
|---|--:|
| A — current (native → 512) | 39.6% (25.6% to 50.8%) |
| B — 10 Hz grid → 512 | 40.2% (27.5% to 51.1%) |

B − A: **+0.7 points**, B higher in **7 of 12** folds.

Per fold (B − A, points): -0.3, -0.6, +3.2, +1.9, +2.1, +2.2, -0.3, -2.3, -1.3, +0.3, +0.3, +2.6

**Rule:** 🟡 A stays (needs ≥ 2 points and ≥ 8 of 12 folds).
