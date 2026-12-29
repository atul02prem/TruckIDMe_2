# exp32 — catch22 and catch24 baselines, on Mantis's own protocol

**Design axis:** baselines (deferred in `design_space_v3.md`, now due). The question a reviewer
asks first: does frozen Mantis beat a strong hand-crafted time-series feature set given the
**same windows, the same read-out and the same protocol**?

**catch22** (Lubba et al., 2019) is 22 features chosen from the 7,000+ of *hctsa* to cover
distribution shape, autocorrelation, periodicity, entropy and fluctuation scaling, with
minimal redundancy. It **standardises each series first**, so it is blind to a signal's level
and spread. **catch24** adds the mean and standard deviation back (`catch24=True` in
`pycatch22`). Level is where the trip confound lives: ambient and warm-up shift channel
levels, and the wrong names of Mantis follow temperature (exp11). So the pair also measures
how much a baseline leans on level, and whether its errors follow the trip more or less than
Mantis's do.

## Settings (like-for-like with exp25)

| Setting | Value |
|---|---|
| Windows | the same 1,415 option-A windows, 89.6 s, 49 channels (exp22 cache) |
| Input to catch22 | 1,024 points per channel (Mantis's best single length: exp27, exp30) |
| Features | catch22: 49 × 22 = 1,078 · catch24: 49 × 24 = 1,176 |
| Read-out 1 | standardise → exact PCA → LDA → nearest driver mean (Mantis's own) |
| Read-out 2 | random forest, 500 trees, seed 0 (catch22's usual partner) |
| Open set | exp25's stranger recipe, 5 partitions of 36 / 10, seed 42 |
| Library | `pycatch22` 1.0.2 |

**PCA size gets the same tuning Mantis got.** It is chosen on inner folds, with the reference
at 300 and candidates 50 / 100 / 200 / 400, under the usual rule (+2 points, 8 of 12 folds).
Then the outer quarters are read once per feature set.

**Missing values.** Checked before the run: for a constant series (for example a step channel
that never moves in a window), `pycatch22` 1.0.2 returns **fixed, implementation-defined values,
not NaN**. Examples are 1,023 and 1,024 for the two "first minimum / zero crossing" features, and
0 for most others. These are kept as they are, the same for every window. Any NaN that does occur
is counted per feature with `null_report` (in `qc/`), then **set to 0 when the features are
computed**. This is one
global rule for every driver and window, and it uses no information from any test fold.
(Filling after standardising would need per-fold imputation inside the shared read-out.) A
constant series keeps its true mean and a standard deviation of 0 in catch24.

## Compared with

exp25 frozen Mantis (pooled choice: 53.4%, AUROC 0.702) and its random-weight control (34.8%,
0.593). The like-for-like comparison is pooled against pooled. exp28's strictly nested 50.4% is
the honest estimate of Mantis's procedure.

## Reading (fixed before any result)

- **Mantis earns its place** only if it beats the best baseline by **≥ 2 points** of closed-set
  accuracy. Otherwise the report says frozen Mantis matches a hand-crafted baseline, not that it
  beats one.
- **catch24 − catch22** is the value of level and spread. If it is large *and* catch24's trip link
  (temperature closeness) is lower than catch22's, the gain comes through the trip.

## Data lineage (dimensions)

| Stage | Shape |
|---|---|
| windows (exp22 cache, 1,024 points) | 1,415 × 49 × 1,024 |
| catch24 per channel and window (cached) | 1,415 × 49 × 24 |
| catch22 / catch24 features | 1,415 × 1,078 / 1,176 |
| after PCA → LDA | 1,415 × 45 |

## Command

```bash
python -u -m experiments.exp32_catch22_baseline.run
```

## Results (run 2026-12-29, `results.md`; no missing values: `qc/` null report 0.00%)

| Features | PCA + LDA (95% interval) | Random forest | Driver AUROC | Strict gate | Temperature link |
|---|--:|--:|--:|--:|--:|
| catch22 (1,078) | 16.0% (13.1–19.0) | 18.9% | 0.527 | 7.4% | 0.417 |
| catch24 (1,176) | 25.4% (21.5–29.4) | 23.9% | 0.524 | 9.7% | 0.344 |
| **frozen Mantis (exp25)** | **53.4%** (47.7–58.9) | — | **0.702** | **27.1%** | 0.302 |
| random-weight Mantis (exp25) | 34.8% | — | 0.593 | 15.2% | — |

- 🟢 **Mantis earns its place: +28.0 points over the best baseline** (pre-set threshold +2), and
  +0.18 driver AUROC. catch22 / catch24 barely tell strangers apart (AUROC ≈ 0.52).
- **Even untrained Mantis (34.8%) beats catch24 by 9 points.** Part of Mantis's edge is its
  architecture: per-patch level and spread over 32 patches, against one number per window for
  catch24. The other part is pre-training (+18.6 points, exp25).
- **Level and spread are worth +9.5 points to catch22, and part of that is the trip.** The
  temperature link strengthens from 0.417 to 0.344. A baseline that adds level reads the day more.
- PCA 300 held on inner folds for both (no other size met the rule), so both baselines had the
  same read-out tuning as Mantis.
- 🟡 **Caveats:** catch22 is computed on the same 1,024 interpolated points Mantis sees, which is
  like-for-like but not catch22's best case for slow channels. And an earlier channel-statistics
  baseline (48.8% against Mantis's 44.9% on the old single split) has not been rerun on this
  protocol. exp31's mean/std-only forest gave 18.0% here.
