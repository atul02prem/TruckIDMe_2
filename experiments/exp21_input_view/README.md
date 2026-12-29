# exp21 — Stage 3: input view (512, 1024, self-ensembling)

**Design axis:** `design_space_v3.md`, **Stage 3 (input view) 🧪**, chosen on inner folds.
Carries forward Stage 1 (option A: native samples per window) and Stage 2 (89.6 s).

## Options

| Option | Mantis input | Numbers per window |
|---|---|--:|
| 512 (reference) | native samples → 512 points | 12,544 |
| 1024 | native samples → 1,024 points (32 steps per patch, about the real resolution of a 10 Hz channel over 89.6 s) | 12,544 |
| Self-ensembling | native samples → 256, 512, 768 and 1,024 points; each embedded; joined (sizes as the official notebook, `vfeofanov/mantis` `getting_started/self_ensembling.ipynb`) | 50,176 |

Self-ensembling resizes from the native samples, as the notebook resizes from the original
series. The notebook has no first-difference version, so neither does this.

## Settings (only the input view changes)

| Setting | Value |
|---|---|
| Drivers / channels / windows | 46 / 49 / the 1,415 windows of 89.6 s from exp19 |
| Encoder | frozen Mantis-8M, block 1, `mean_token` |
| Read-out | standardise, exact PCA (200), LDA, nearest driver mean; 46-way |
| Protocol | `src/models/time_folds.py`, inner folds only |

## Rule, fixed before any result

Each candidate against **512** by `time_folds.adopt` (≥ 2 points on average, higher in ≥ 8 of
12 folds). If both pass, the higher mean wins. Otherwise 512 stays.

Self-ensembling has four times the features; the read-out is unchanged (PCA 200), so a null
result cannot separate "no extra information" from "the read-out cannot use it". Stage 5
tests the read-out.

## Data lineage (dimensions)

| Stage | Shape |
|---|---|
| windows at 256 / 512 / 768 / 1024 steps | 1,415 × 49 × steps |
| embeddings per size | 1,415 × 12,544 |
| self-ensembling | 1,415 × 50,176 |

## Command

```bash
python -u -m experiments.exp21_input_view.run
```

## Results (run 2026-12-25, `results.md`)

🟢 **Self-ensembling adopted.** Inner accuracy: 512 39.6%; 1024 41.7% (+2.1, 8 of 12 folds);
self-ensembling 41.9% (+2.3, **12 of 12** folds). Both passed; the rule takes the higher mean.
1024 alone gives nearly all of the gain with a quarter of the features: most of the benefit is
using more of the real samples.
