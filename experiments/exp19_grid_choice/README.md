# exp19 — Stage 1: current input method or the 10 Hz grid?

**Design axis:** `design_space_v3.md`, **Stage 1 (time grid) 🧪**, chosen on inner folds.

## Options

| | A — current | B — 10 Hz grid (exp17, gate passed) |
|---|---|---|
| How a window is made | each channel's native samples in the window, `np.interp` straight to 512 points (as `build_windows.resample_window`) | 100 ms mean / linear / zero-order hold onto the grid, then the 896 bins `np.interp` to 512 points |
| Fast channels | point-sampled, no averaging | averaged per 100 ms |
| Step channels | interpolated (invents in-between values) | zero-order hold |

## Settings (identical for A and B)

| Setting | Value |
|---|---|
| Drivers / channels | 46 / 49 (exp17 grid channels: the 50 audited minus SPN 3226, DECISIONS.md S7) |
| Windows | 89.6 s, non-overlapping from the first `canloggerTime`; **the same windows for A and B** (windows A cannot build, fewer than 10 native samples in a channel, are dropped from both) |
| Mantis input | 512 steps |
| Encoder | frozen Mantis-8M, block 1, `mean_token` → 12,544 numbers |
| Read-out | standardise, exact PCA (200), LDA, nearest driver mean; 46-way |
| Protocol | `src/models/time_folds.py`: 4 outer quarters × 3 inner blocks, 1-window gaps; **inner folds only** |

## Rule, fixed before any result

B replaces A if its inner accuracy is at least **2 points** higher on average **and** higher in
at least **8 of 12** folds (`time_folds.adopt`). Otherwise A, the current method, stays.

## Data lineage (dimensions)

| Stage | What | Shape |
|---|---|---|
| A windows | processed CSVs → native samples per window → 512 | about 1,420 × 49 × 512 |
| B windows | exp17 grid → 896 bins → 512 | same windows |
| embeddings | frozen Mantis, block 1 | about 1,420 × 12,544 each |

## Command

```bash
python -u -m experiments.exp19_grid_choice.run
```

Conda env `truckidme`, one GPU. Embeddings cached in `data/interim_data/exp19/`.

## Results (run 2026-12-25, `results.md`)

🟡 **A, the current method, stays.** Inner accuracy A 39.6%, B 40.2%: B − A +0.7 points,
higher in 7 of 12 folds; the rule needs 2 points and 8 folds. 1,415 windows, the same for
both.

Consequence for the design: Stage 3's "native length" option needed the 10 Hz grid, so it
is dropped; Stage 3 compares 512 against self-ensembling. The grid stays available
(exp17) and passed its gate, so it can be named in the paper as checked and equivalent.
