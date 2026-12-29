# exp20 — Stage 2: window length

**Design axis:** `design_space_v3.md`, **Stage 2 (window length) 🧪**, chosen on inner folds.
Carries forward Stage 1's choice: option A (native samples → 512 points per window).

## Options

51.2, 89.6 (current reference), 102.4 and 128 s. Each is a whole number of 100 ms bins and
a multiple of 3.2 s, so the same lengths would also fit the 10 Hz grid natively.

## Settings (only the window changes)

| Setting | Value |
|---|---|
| Drivers / channels | 46 / 49 (exp17 grid channels) |
| Windows | non-overlapping from the first `canloggerTime`; complete windows with ≥ 10 native samples in every channel (as exp19) |
| Mantis input | 512 steps |
| Encoder | frozen Mantis-8M, block 1, `mean_token` |
| Read-out | standardise, exact PCA (200), LDA, nearest driver mean; 46-way |
| Protocol | `src/models/time_folds.py`, inner folds only. Each window length has its own windows, so its folds are cut in time the same way but contain different windows |

## Rule, fixed before any result

Each candidate is compared with **89.6 s** by `time_folds.adopt` (≥ 2 points on average and
higher in ≥ 8 of 12 folds). If several pass, the one with the highest mean inner accuracy is
adopted. If none passes, 89.6 s stays.

Folds are matched by position (outer quarter and inner block), so the comparison per fold is
between the same parts of each drive.

## Data lineage (dimensions)

| Window | Windows per driver (about) | Tensor |
|---|--:|---|
| 51.2 s | 50–66 | ≈ 2,500 × 49 × 512 |
| 89.6 s | 29–38 | ≈ 1,415 × 49 × 512 (exp19 cache) |
| 102.4 s | 25–33 | ≈ 1,240 × 49 × 512 |
| 128 s | 20–26 | ≈ 990 × 49 × 512 |

## Command

```bash
python -u -m experiments.exp20_window_length.run
```

## Results (run 2026-12-25, `results.md`)

🟡 **89.6 s stays.** Inner accuracy: 51.2 s 36.2%, **89.6 s 39.6%**, 102.4 s 38.4%,
128 s 37.6%. No candidate beat 89.6 s in more than 3 of 12 folds.
