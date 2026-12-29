# exp25 — final run of design_space_v3 (outer test quarters)

**Design axis:** `design_space_v3.md`, **Final run 📊**. The only experiment of the redesign that
reads the outer test quarters. Nothing here chooses anything.

## Configurations

| | Final (Stages 1–5b) | Starting point (for comparison) |
|---|---|---|
| Input | native samples → points per window (option A) | same |
| Window | 89.6 s | 89.6 s |
| Input view | self-ensembling, 256 / 512 / 768 / 1,024 points | 512 points |
| Encoder | frozen Mantis-8M, block 1, `mean_token` | same |
| Features | 50,176 | 12,544 |
| Closed set | standardise, exact PCA (**300**), LDA, nearest driver mean | PCA (200) |
| Open set | pre-registered recipe (`round3.open_scores`): standardise, LDA, L2 + whiten, driver mean, 1 − cosine; median per driver | same |

Plus a **random-weight control**: the final configuration with untrained Mantis weights, seeds
0–4.

## Protocol

`src/models/time_folds.py` outer folds: each of the 4 time quarters tested once, one-window gap,
so every window is tested exactly once.

| Result | How |
|---|---|
| Closed set, 46-way | accuracy pooled over the 4 test quarters; 95% interval from resampling drivers |
| Open set | 5 partitions (36 enrolled / 10 strangers, group-stratified, seed 42) × 4 quarters = 20 evaluations; driver AUROC |
| Strict gate | share of enrolled drivers admitted when no stranger is (threshold on the strangers' test scores: best case) |
| Admitted and named | admitted by the gate **and** named correctly by a majority vote of the closed-set read-out trained on the 36 enrolled drivers |
| Trip link | exp11 closeness of wrong names to temperature and date, errors pooled over quarters |

## Data lineage (dimensions)

| Stage | Shape |
|---|---|
| windows (exp22 cache) | 1,415 × 49 × {256, 512, 768, 1,024} |
| final features | 1,415 × 50,176 |
| starting-point features (exp19 cache, option A) | 1,415 × 12,544 |

## Command

```bash
python -u -m experiments.exp25_final.run
```

## Results (run 2026-12-25, `results.md`)

| | Final | Starting point | Random weights (5 seeds) |
|---|--:|--:|--:|
| Closed set, 46-way | **53.4%** (95%: 47.7–58.9) | 46.2% | 34.8% (34.1–36.7) |
| Driver AUROC | **0.702** ± 0.074 | 0.674 ± 0.075 | 0.593 |
| Strict gate, enrolled admitted (best case) | 27.1% | 20.0% | 15.2% |
| Admitted and named | 25.4% | 17.9% | 12.5% |

- The redesign adds **+7.2 points** of accuracy over the starting point on the same protocol:
  self-ensembling and PCA 300, both chosen on inner folds.
- Pre-training adds **+18.6 points** over random weights (34.8% → 53.4%) and 0.11 AUROC. Random
  weights are far above chance (16×): architecture and per-patch level statistics alone carry a
  lot.
- By quarter: closed set 45.2 / 62.2 / 52.1 / 54.2%, AUROC 0.637 / 0.748 / 0.697 / 0.725. The
  first quarter is hardest, as in exp16.
- 🔴 The trip link is unchanged (temperature 0.302, p = 0.0001): the gains did not come from
  reading the trip less.
