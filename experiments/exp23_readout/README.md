# exp23 — Stage 5: the read-out

**Design axis:** `design_space_v3.md`, **Stage 5 (read-out) 🧪**, chosen on inner folds.
Carries forward Stages 1–4: option A, 89.6 s, self-ensembling, block 1, `mean_token`
(50,176 numbers per window).

## Options

All except the reference start the same way: standardise, then **PCA keeping every
component** (one per training window, about 900). Components with no variance (centring leaves
n − 1 real directions) are dropped: they break the eigen solver of shrinkage LDA, which a test
on made-up data showed before the real run. That is a lossless rotation of the
training data, needed because a 50,176 × 50,176 covariance would not fit in memory; it has no
size to choose.

| Option | After the full PCA | Settings fixed in advance |
|---|---|---|
| **PCA-200 + LDA** (reference) | PCA cut to 200, LDA, nearest driver mean | as Stages 1–4 |
| **Shrinkage LDA** | LDA with Ledoit–Wolf shrinkage of the shared covariance, nearest driver mean in LDA space | shrinkage chosen by the data (analytic Ledoit–Wolf) |
| **Logistic regression**, C = 0.01 / 0.1 / 1 | multinomial, L2 | three options; `max_iter` 2,000 |
| **Prototype head** (metric learning) | linear map to 64 numbers, trained so each window is closest to its own driver's mean (prototypical loss); nearest driver mean | Adam, lr 1e-3, weight decay 1e-2, 300 full-batch steps, seed 0; nothing tuned |

## Rule, fixed before any result

Each of the 5 candidates against the reference by `time_folds.adopt`; the highest passing mean
wins; otherwise PCA-200 + LDA stays. The open-set score keeps the pre-registered recipe on the
chosen representation (LDA family); a non-LDA winner would need its open-set scoring stated
before the final run.

## Settings

| Setting | Value |
|---|---|
| Data | 1,415 windows of 89.6 s, 46 drivers, 49 channels |
| Features | Stage 4 configuration, re-embedded from the cached windows |
| Protocol | `src/models/time_folds.py`, inner folds only |

## Command

```bash
python -u -m experiments.exp23_readout.run
```

## Results (run 2026-12-25, `results.md`)

🟡 **PCA-200 + LDA stays**, below every alternative in all 12 folds: shrinkage LDA 29.3%,
logistic regression 28.4–30.3%, prototype head 23.1%, against 41.9%.

**Reading.** Cutting to the 200 strongest directions is itself the main regulariser: it drops
about 700 weak, mostly noisy directions. Shrinkage only damps them. So the PCA size is a real
setting, not a stopgap: tested next, as Stage 5b (exp24).
