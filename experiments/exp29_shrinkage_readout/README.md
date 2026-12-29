# exp29 — two untested shrinkage read-outs

**Design axis:** `design_space_v3.md`, Stage 5 (read-out), follow-up. exp23 tested shrinkage LDA
in one form only: every PCA direction kept, shrinkage set by Ledoit–Wolf. It lost (29.3% against
41.9%). Two cheap variants were never tried:

1. **PCA 300, then Ledoit–Wolf shrinkage LDA.** Both fixes at once: drop the weak directions,
   *and* steady the spread estimate in the 300 that remain.
2. **Shrinkage strength chosen by inner-fold accuracy**, not by the Ledoit–Wolf formula. Every
   PCA direction is kept, as in exp23. Ledoit–Wolf picks the blend that best *estimates the
   covariance*. Here each fixed blend α is an option, judged by how well it *names drivers*.

🟡 **Asked after exp25 read the outer quarters.** The choice uses inner folds only. Any outer
number is reported as a follow-up, next to exp25's 53.4%, never in its place.

## Options (only the read-out changes)

Features: the final configuration (exp23 cache: option A · 89.6 s · self-ensembling · block 1
`mean_token`), 1,415 × 50,176. Every read-out standardises on the training windows, rotates with
exact PCA, and names the nearest driver mean in LDA space.

| Option | PCA directions kept | LDA covariance |
|---|---|---|
| **reference** | 300 | plain (SVD solver) — the final configuration |
| PCA 300 + Ledoit–Wolf | 300 | shrinkage chosen by Ledoit–Wolf (`shrinkage="auto"`) |
| all + α | all (about 900) | fixed shrinkage α ∈ {0.001, 0.01, 0.05, 0.1, 0.2, 0.4, 0.7} |
| exp23's arm, re-run here | all | Ledoit–Wolf: reproduces exp23's 29.3% as a check |

`shrinkage=α` blends each driver's covariance with a scaled identity:
(1 − α) · measured + α · (average variance) · I. α = 0 is plain LDA, and α = 1 ignores the
measured spread entirely.

**For information:** the α that Ledoit–Wolf itself picks, averaged over drivers and folds, in
both spaces. It shows how far the formula's choice is from the accuracy-best α.

## Rule (fixed before any result)

The design's rule, on the 12 inner folds pooled (as in the first pass and exp24): an option
replaces the reference if it is at least **+2 points** better on average **and** better in at
least **8 of 12** folds. If several pass, the highest mean wins. If one passes, the outer quarters
are read once for it (closed set, 46-way, pooled over quarters, driver-resampled interval), and
the result is reported as a follow-up.

## Checks

- The reference reproduces exp24's PCA-300 inner scores.
- The all-directions Ledoit–Wolf arm reproduces exp23's shrinkage scores.

## Data lineage (dimensions)

| Stage | Shape |
|---|---|
| final features (exp23 cache, unchanged) | 1,415 × 50,176 |
| one inner fold, training windows | about 900 × 50,176 |
| after exact PCA | about 900 × 300, or × about 900 (all non-empty directions) |
| after LDA (46 drivers) | about 900 × 45 |

No data is built or changed, so no null report is needed.

## Command

```bash
python -u -m experiments.exp29_shrinkage_readout.run
```

## Results (run 2026-12-29, `results.md`)

| Read-out | Inner accuracy | vs reference | Folds higher |
|---|--:|--:|--:|
| **PCA 300 + LDA (reference)** | **45.1%** | — | — |
| PCA 300 + Ledoit–Wolf | 30.6% | −14.6 | 0 of 12 |
| all + Ledoit–Wolf (exp23 check, reproduced) | 29.3% | −15.9 | 0 of 12 |
| all + α, best (α = 0.01) | 43.5% | −1.6 | 1 of 12 |
| all + α = 0.001 / 0.05 / 0.1 / 0.2 / 0.4 / 0.7 | 43.0 / 43.3 / 42.7 / 40.7 / 37.4 / 31.1% | −2.1 … −14.1 | 0–2 of 12 |

- **No option meets the rule. PCA 300 + LDA stays**, so there is no outer read. Both checks
  reproduced exactly.
- **Ledoit–Wolf shrinks far too hard for naming.** Its own choice is **α ≈ 0.86**, in both
  spaces. The accuracy-best α is **0.01**, and accuracy falls steadily as α rises. Each driver has
  only about 20 training windows in 300–900 dimensions, so the formula sees an unreliable
  covariance and blends almost all of it away, including the directions that separate drivers.
  exp23's 29.3% was a failure of the *formula's choice*, not of shrinkage itself.
- **Truncation beats any amount of shrinkage.** Even with α tuned on naming accuracy, keeping all
  directions stays 1.6 points below cutting to 300. Dropping the weak directions works better than
  turning them down.
