# exp28 — strictly nested estimate of the whole design procedure

**Design axis:** the evaluation protocol of `design_space_v3.md` (Stage 0).

**What it answers.** The first pass (exp19–exp24) and the second pass (exp27) made each choice
**once**, from all 12 inner folds pooled across the 4 outer folds. So each outer test quarter's
windows sat in the inner folds of the other three outer folds, and helped make the choice the
quarter was then tested with. exp27's `per_fold_replay.py` showed that the choices are not stable
within single outer folds.

This experiment runs the **whole choosing procedure separately inside each outer fold**, using
only that fold's 3 inner folds. It then tests each fold's own winner on that fold's quarter. The
result estimates how well *the procedure* works on unseen data, without the pooling leak. The four
folds may end with different configurations; that is expected and is reported.

## The procedure (run once per outer fold)

Start: option A · 89.6 s · 512 points · block 1 `mean_token` · PCA 200 + LDA (the first pass's
starting point).

| Stage | Candidates against the current setting |
|---|---|
| 1 · input | A ↔ B (10 Hz grid) |
| 2 · window | 51.2 / 89.6 / 102.4 / 128 s |
| 3 · view | 512 / 1,024 / self-ensembling (256 / 512 / 768 / 1,024) |
| 4 · block × token | blocks 1–6 × `mean` / `cls` / `combined` |
| 5 · read-out | PCA + LDA, shrinkage LDA, logistic (C = 0.01 / 0.1 / 1), prototype head (exp23's) |
| 5b · PCA size | 50 / 100 / 200 / 300 / 400, only when the read-out is PCA + LDA |

- **Order and passes:** stages 1 → 5b, each change carried forward at once. Passes repeat until
  a full pass changes nothing, **at most 3 passes** (exp27's stopping rule). Pass 1 is the first
  pass; passes 2–3 are the second-pass logic.
- **Rule within one outer fold:** at least **+2 points** of inner accuracy on its 3 inner folds
  on average **and** better in at least **2 of 3**. If several pass, the highest mean wins. This
  is the same threshold as pooled, scaled to 3 folds. design_space_v3 first wrote it this way.
- **Stranger recipe:** fixed (exp25's). It is evaluated on each fold's chosen encoder features,
  and is not chosen separately.

## Checks (before any outer number)

1. The rebuilt starting point and option B reproduce exp19's inner scores exactly.
2. **Pooled replay:** the same procedure, run on all 12 folds with the pooled rule (8 of 12), must
   reach exp25's configuration (or exp27's, if exp27 changed it). This shows the code implements
   the procedure the earlier experiments followed.

## Outer test

For each outer fold, its own configuration:
- **Closed set:** train on the fold's outer training windows, all 46 drivers, and test on its
  quarter. Accuracy is pooled over the 4 quarters, with a 95% interval from resampling drivers
  (10,000 draws, seed 42).
- **Open set:** 5 partitions (36 / 10, seed 42) on that fold, giving driver AUROC, strict gate
  (best case) and admitted-and-named. That's 20 values in all, as in exp25.

Compared with exp25's pooled-choice result: 53.4% and 0.702.

🟡 This is a second look at the outer quarters, for an honest estimate of the procedure. It does
not choose anything, and nothing is tuned on it.

## Data lineage (dimensions)

As exp27: windows rebuilt from the processed CSVs (option A) or read from exp17's grid
(option B):
- 1,415 windows × 49 channels at 89.6 s;
- about 2,480 / 1,240 / 990 windows at 51.2 / 102.4 / 128 s;
- features of 12,544 to 100,352 numbers per window, depending on view and token.

Embeddings and pooled-rule naming scores are shared with exp27's caches
(`data/interim_data/exp27/`, `experiments/exp27_second_pass/cells/`). Scores of the other
read-outs are cached in `cells/` here.

## Command

```bash
python -u -m experiments.exp28_strict_nested.run
```

## Results (run 2026-12-29, `results.md`; checks 1–3 all passed)

| | **Strictly nested** | Pooled choice (exp25) |
|---|--:|--:|
| Closed set, 46-way | **50.4%** (95%: 44.6–55.9) | 53.4% (47.7–58.9) |
| Driver AUROC | **0.690** ± 0.066 | 0.702 ± 0.074 |
| Strict gate, admitted | 22.2% | 27.1% |
| Admitted and named | 20.0% | 25.4% |

| Test quarter | Its own choice | Nested / pooled accuracy |
|--:|---|--:|
| Q1 | A · self-ensembling · PCA 300 (= pooled) | 45.2 / 45.2% |
| Q2 | **10 Hz grid** · 512 · PCA 300 | 58.0 / 62.2% |
| Q3 | A · 512 · PCA 200 (nothing passed: starting point kept) | 45.0 / 52.1% |
| Q4 | A · **1,024** · PCA 300 | 53.4 / 54.2% |

- **Pooling made the headline about 3 points optimistic** (53.4% → 50.4%; AUROC 0.702 → 0.690).
  The two intervals overlap widely.
- Every fold kept block 1 `mean_token` and PCA + LDA, and every fold converged. The folds
  disagree only on input method, input view and PCA size: the axes whose effects were within
  noise (≤ 2.6 points).
- **How to read the two numbers.** 50.4% is the honest estimate of *the procedure* (choosing
  with 3 inner folds, then testing). It is slightly pessimistic for the final configuration
  itself, because a fold choosing from 3 folds makes worse choices than one choosing from 12; Q3
  never adopted PCA 300. 53.4% is optimistic for that configuration. Its true accuracy on new
  windows from these drives most likely lies between the two.
- The trip confound (C1) is untouched by this: both numbers are within-drive.
