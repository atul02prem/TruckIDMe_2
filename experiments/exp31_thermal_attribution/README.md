# exp31 — thermal attribution (the owed "Experiment 2")

**Design axis:** the channel set (exclusions). This is the test that
`outputs/reports/signal_exclusion_decisions.md` Part 5 names as owed: the 16-signal thermal family
(group **1d**) was excluded on mechanism plus a "74% → 29%" collapse. That collapse may belong
to group **1c** (5 high-η² thermal/ambient signals, removed one iteration earlier). It was never
decomposed.

`QC/verify_exclusions.py` re-measured the mechanism and found it mixed: 10 of 16 🟢, 5 🟡, and
🔴 for SPN 168 (battery potential, no link to temperature or warm-up). This experiment measures
what the family is actually worth to the current model, and whether that worth is the trip.

**Nothing is chosen here.** The exclusions stay in every case. The result decides only how their
basis is *stated*: empirically supported, or physics alone. So the outer quarters are read (the
exp25 protocol), and the result is reported, not adopted.

## Arms (the record's T-arms, added back onto today's 49 channels)

| Arm | Channels | Record's name |
|---|--:|---|
| **current** | 49 | T2: 1c and 1d removed |
| + 1d | 65 | T1: only 1c removed |
| + 1c | 54 | not in the record: 1c's own share, the other order |
| + 1d + 1c | 70 | T0: counters and events removed only |

1d = 105, 110, 177, 412, 1136, 3241, 3242, 3246, 4360, 4363, 4765, 5862, 108, 168, 975, 986.
1c = 3721, 5466, 3031, 171, 1172. Both come from `data/raw_data/` (the processed files dropped
them). They use the same 1,415 windows, aligned to the model windows and checked.

## Models (identical splits)

- **Frozen Mantis, final configuration:** self-ensembling 256 / 512 / 768 / 1,024, block 1
  `mean_token`, PCA 300 + LDA. Each channel is embedded on its own, so the added channels' tokens
  are appended to the cached 50,176 features.
- **Two classical controls** (the dimensionality-change SOP): random forest (500 trees, seed 0)
  and histogram gradient boosting (seed 0). Both use the mean and standard deviation of each
  channel in each window (1,024-point windows).

**Protocol:** the exp25 outer quarters, each window tested once. Results: closed-set accuracy
(46-way), and for Mantis the exp11 trip link (closeness of wrong names to drive temperature and
date; 0.5 means no link, lower means stronger).

## Reading, fixed before any result

For **+ 1d against current** (and the same for + 1c), with Mantis:

| Accuracy change | Trip link (temperature) | Reading |
|---|---|---|
| ≥ +2 points | closeness down by ≥ 0.02 | 🟢 **empirical support**: the family adds identification, and it comes through the trip |
| ≥ +2 points | not down by 0.02 | 🟡 it adds identification, but not visibly via temperature; the exclusion rests on physics |
| < +2 points | — | 🟢 **costs nothing**: excluding it loses no accuracy, whatever the mechanism |

The classical models give the same accuracy reading as a check that the result isn't specific
to Mantis.

## Data lineage (dimensions)

| Stage | Shape |
|---|---|
| raw windows of the added channels, 89.6 s, per size | 1,415 × {16, 5} × {256, 512, 768, 1,024} |
| Mantis features: current / + 1d / + 1c / + 1d + 1c | 1,415 × 50,176 / 66,560 / 55,296 / 71,680 |
| classical features (mean, std per channel) | 1,415 × 98 / 130 / 108 / 140 |

## Command

```bash
python -u -m experiments.exp31_thermal_attribution.run
```

## Results (run 2026-12-29, `results.md`; the current arm reproduced exp25 exactly)

| Arm | Frozen Mantis | Temperature link | Date link | Forest (mean/std) | Boosting (mean/std) |
|---|--:|--:|--:|--:|--:|
| current (49) | 53.4% | 0.302 | 0.331 | 18.0% | 20.7% |
| + 1d (65) | 53.6% | 0.290 | 0.359 | 40.0% | 37.5% |
| + 1c (54) | **92.6%** | **0.205** | 0.444 | 82.2% | 75.7% |
| + 1d + 1c (70) | 90.1% | 0.241 | 0.397 | 87.1% | 77.3% |

- 🔴→🟢 **Group 1c is the big leak, and its exclusion is now measured.** Five signals (ambient
  air, DEF tank and turbo intake temperatures, two DPF regeneration-history counters) lift frozen
  Mantis from **53.4% to 92.6%**, and the temperature link strengthens from 0.302 to 0.205.
  Wrong names follow the day even more. The record's suspicion was right: most of the old
  "74% → 29%" collapse belonged to 1c, not 1d.
- 🟢 **Group 1d costs Mantis nothing** (+0.2 points, link −0.012), the pre-set reading. **But it
  is not empty:** it lifts both classical models by **+17 to +22 points** on its own. On top of
  1c it adds only +2 to +5, because both groups carry the same thing: the day's thermal state.
  So the exclusion matters for any level-reading model, the baselines in particular, and is
  free for Mantis.
- Why Mantis ignores 1d but not 1c is not established here. A plausible reading, not tested: 1d's
  between-drive differences are small level offsets within strong within-drive warm-up curves,
  while 1c's are large and almost constant within a drive (η² 0.94–0.99).
- **What this means for the thesis:** the exclusions are not cosmetic. Without them, the same
  frozen encoder would report about 90%, almost all of it from the trip. That is the strongest
  single piece of evidence for C1 (one drive per driver) in the project.
