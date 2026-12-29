# exp26 — PCA size in the stranger recipe

**Design axis:** a follow-up to `design_space_v3.md`. Stage 5b (exp24) chose the PCA size for
**naming** only. The stranger score (`round3.open_scores`, pre-registered in exp08) runs LDA on
all 50,176 features with no PCA at all. This experiment asks whether a PCA cut helps the stranger
score as well.

🟡 **Decided after exp25 read the outer test quarters.** The choice below uses inner folds only,
so it cannot see the outer quarters. But we chose to *ask* this question after seeing exp25's
results. Any outer number this experiment produces is reported as a follow-up, next to exp25's
0.702, never in its place.

## Options (only the stranger recipe changes)

| Option | Stranger recipe |
|---|---|
| **reference** | standardise → LDA (35 dims) → L2 + whiten → driver mean → 1 − cosine (exp25 as run) |
| PCA *k* | standardise → **exact PCA, first *k* components** → the same LDA → L2 + whiten → driver mean → 1 − cosine |

*k* ∈ {50, 100, 200, 300, 400}, the sizes exp24 used. About 470 inner training windows are
available, so 400 still fits.

Everything else is the final configuration (exp25): 89.6 s windows, option A, self-ensembling,
block 1 `mean_token`. Naming in "admitted and named" stays PCA 300 + LDA.

## Protocol (inner folds only for the choice)

- 5 partitions: 36 enrolled and 10 strangers, group-stratified, seed 42 (the same as exp25).
- For each partition and each of the 12 inner folds (`src/models/time_folds.py`):
  - train on the enrolled drivers' inner training windows;
  - query the enrolled drivers' inner test block and the strangers' inner test block;
  - compute the driver AUROC from per-driver median scores.
- Fold score = mean over the 5 partitions, giving 12 numbers per option.

**Rule (fixed before any result):**
- An option replaces the reference if it is at least **+0.02 AUROC** better on average **and**
  better in at least **8 of 12** inner folds (`time_folds.adopt`).
- If several options pass, the one with the highest mean wins.
- The inner strict-gate rate is reported, but it does not decide anything.

**Then, once:** the outer quarters for the reference, as a reproduction check that must give
exp25's 0.702, and for the chosen option if it differs: AUROC, strict gate, admitted and named.

## Data lineage (dimensions)

| Stage | Shape |
|---|---|
| final features (exp23 cache, unchanged) | 1,415 × 50,176 |
| inner fold, one partition: enrolled training windows | about 470 × 50,176 |
| after PCA *k* | about 470 × *k* |
| after LDA (36 drivers) | about 470 × 35 |

No data is built or changed here. The cached features are read as they are, so no null report
is needed.

## Command

```bash
python -u -m experiments.exp26_stranger_pca.run
```

## Results (run 2026-12-28, `results.md`)

| Stranger recipe | Inner AUROC | vs reference | Folds higher |
|---|--:|--:|--:|
| no PCA (reference) | 0.605 | — | — |
| PCA 50 / 100 / 200 / 300 / 400 | 0.565 / 0.600 / 0.609 / 0.619 / 0.612 | −0.039 … +0.015 | 2–7 of 12 |

- **No PCA size meets the rule.** The reference recipe stays. The best, PCA 300, gains +0.015
  and wins only 6 of 12 folds, so the PCA cut that helps naming by 3 points does next to nothing
  for strangers.
- The outer reproduction check passed exactly (0.702 ± 0.074, strict gate 27.1%, admitted and
  named 25.4%), so the `stranger_score` refactor of exp25's `open_set` changed nothing.
- Inner AUROC (0.605) is well below outer (0.702). Inner models train on about 13 windows per
  driver, outer ones on about 21, as with naming (45.1% inner against 53.4% outer).
