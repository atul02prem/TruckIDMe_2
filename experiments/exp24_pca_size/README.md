# exp24 — Stage 5b: PCA size before LDA

**Design axis:** `design_space_v3.md`, **Stage 5b (PCA size) 🧪**, added after Stage 5 showed
the cut to 200 components is the read-out's main regulariser. Chosen on inner folds.

## Options

50, 100, **200 (reference)**, 300, 400 principal components, then LDA and nearest driver mean.
Training sets have about 900 windows, so 400 is still well below the number of real directions.

## Settings

Stages 1–5 as chosen: option A, 89.6 s, self-ensembling, block 1, `mean_token` (50,176
numbers); standardise, exact PCA, LDA; 46-way; `src/models/time_folds.py`, inner folds only.
Features from the exp23 cache.

## Rule, fixed before any result

Each candidate against 200 by `time_folds.adopt`; the highest passing mean wins; otherwise 200
stays.

## Command

```bash
python -u -m experiments.exp24_pca_size.run
```

## Results (run 2026-12-25, `results.md`)

🟢 **300 components adopted.** Inner accuracy 21.8 / 34.4 / 41.9 / **45.1** / 45.1% at
50 / 100 / 200 / 300 / 400; 300 higher than 200 in 12 of 12 folds. The curve levels off between
300 and 400, and exp23's all-component shrinkage LDA (29.3%) shows it falls again beyond.
