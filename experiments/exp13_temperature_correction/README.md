# exp13 — subtract what temperature predicts, keep the rest

## Objective

exp12 removed six temperature-linked channels and lost 10.8 points of accuracy and
0.136 of driver AUROC, but those channels also respond to driving. Here only the part
of each feature that outside temperature predicts is subtracted. What survives?

## Method

1. Average each feature over each driver's **training** windows.
2. Fit feature = a + b × temperature across drivers, **leaving out the driver being
   corrected**. In the open set only enrolled drivers are used, so strangers and
   enrolled drivers are both corrected by a line they did not help fit.
3. Subtract b × (driver's temperature − mean temperature) from all their windows.
4. Score as before (exact PCA closed set; pre-registered open-set recipe).

**Control:** the same correction with temperatures shuffled across drivers, 50 times.
It is needed because any correction shifts each driver by their own amount, which can
itself help or hurt identification.

## Rules, fixed before any result

Primary: frozen Mantis, all 50 channels, temperature only.

1. **Did the correction work?** Yes if the exp11 link to temperature is no longer
   significant (p ≥ 0.05). If no, the rest is only a partial answer.
2. **Did the driver part survive?** For accuracy and driver AUROC separately:
   - 🟢 *holds*: at or above the 5th percentile of the shuffled control;
   - 🔴 *collapses*: at or below exp12's channel removal (32.7% / 0.581);
   - 🟡 *partly trip*: in between.

Descriptive only: correcting just the six exp12 channels; correcting for temperature
and date together; the channel-statistics arm. Nothing is adopted automatically.

## Data lineage (dimensions)

| Stage | What | Shape |
|---|---|---|
| frozen embeddings | block index 0, `mean_token`, 90 s | (1,290, 12,800) |
| channel statistics | mean and sd of 50 channels | (1,290, 100) |
| trip conditions | SPN 171 drive median; date | 46 × 2 |
| driver means | training windows only | (46, features), or (36, features) per partition |
| corrected features | same shape as the input | unchanged |
| split | per-driver chronological 70 / 5 / 25 | 878 train, 336 test |
| open set | five 36 / 10 partitions | driver AUROC |

`EXCLUDE_DRIVERS`: G1S04, G1S10, G1S11, G1S12. Seed 42. No nulls are introduced.

## Limits

- Only **straight-line** temperature effects are removed.
- If style and temperature happen to line up across 46 drivers, some style is
  removed too.
- Weather other than temperature, and traffic, are untouched.

## Command

```bash
python -u -m experiments.exp13_temperature_correction.run
```

Conda env `truckidme`, CPU only.

## Method check on made-up data (before the real run)

| Features contain | Top-1 before | After correction |
|---|--:|--:|
| trip only | 26% | 3% (about chance) |
| driver style only | 66% | 71% |

## Results (run 2026-12-19, `results.md`)

- 🔴 **Rule 1:** the link to temperature is still significant after correction
  (0.381, p = 0.0003), so this is a partial answer.
- 🟡 **Rule 2, partly trip:** accuracy 43.5% → 42.0% against a shuffled-control median
  of 46.4%; driver AUROC 0.717 → 0.682 against 0.749. Both fall below the control's 5th
  percentile and well above exp12's removal (32.7% / 0.581).
- The fair comparison is with the control, not with "before": any correction shifts
  each driver by their own amount and raises the scores slightly.
- Correcting only the six exp12 channels stays within the control range, so the
  straight-line temperature part is not what made them useful.
