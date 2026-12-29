# exp16 — test on each quarter of the drive

## Objective

exp15 found that stranger detection drops when training on the end of a drive and
testing on the start (AUROC 0.717 → 0.644). Is that because of the **direction**, or
because the **start of the drive** is different?

## Split

Each driver's windows, in time order, are cut into four equal quarters. Each run tests
on one quarter and trains on the other three, minus one window on each side of the test
quarter (gap, as the original 5%).

| Run | Test | Train | Kind |
|---|---|---|---|
| Q1 | first quarter | Q2–Q4 | backward in time |
| Q2 | second quarter | Q1, Q3–Q4 | in between |
| Q3 | third quarter | Q1–Q2, Q4 | in between |
| Q4 | last quarter | Q1–Q3 | forward in time |

Q2 and Q3 lose two windows to gaps, Q1 and Q4 one, so their training sets differ by
about one window per driver. The attack (about halfway, source paper) falls in the test
quarter for Q2 or Q3.

## Rules, fixed before any result

Configuration unchanged from exp15: frozen Mantis, block 1, `mean_token`, 90 s, exact PCA
(200) + LDA + nearest mean; pre-registered open-set recipe; five 36 / 10 partitions;
strict gate (best case). Nothing is re-chosen.

Reading, on driver AUROC:
- **Start of the drive is special:** Q1 is the lowest quarter on average **and** below each
  of Q2, Q3, Q4 in at least 4 of 5 partitions.
- **Predicting beyond the training period is hard:** Q2 and Q3 are both above both Q1 and Q4
  on average.
- Neither: no conclusion; the quarters are reported as they are.

Accuracy is reported per quarter with a 95% interval over drivers. The channel-statistics
arm is reported, not used for the reading.

## Data lineage (dimensions)

| Stage | What | Shape |
|---|---|---|
| frozen embeddings | block index 0, `mean_token`, 90 s | (1,290, 12,800) |
| channel statistics | mean and sd of 50 channels | (1,290, 100) |
| split | per driver, four quarters | about 75% train, 25% test per run |
| open set | five 36 / 10 partitions | driver AUROC, strict gate |

`EXCLUDE_DRIVERS`: G1S04, G1S10, G1S11, G1S12. Seed 42. No new data stages.

## Command

```bash
python -u -m experiments.exp16_four_quarters.run
```

Conda env `truckidme`, CPU only. Reuses exp15's scoring code.

## Results (run 2026-12-25, `results.md`)

🟡 **Neither rule met.** Frozen Mantis, driver AUROC by test quarter: Q1 0.636, Q2 0.667,
Q3 0.599, Q4 0.706 (mean 0.652). Top-1: 43.3%, 52.6%, 47.4%, 44.6%.

- The start is not uniquely bad: Q3 is lower than Q1.
- Testing in the middle does not help stranger detection, but it does help naming
  (Q2 52.6%, the highest). Training windows on both sides of the test quarter are closer in
  time, which may also mean closer in trip conditions.
- The original split (test on the end) is the most favourable quarter for AUROC.
  Across quarters AUROC spans about 0.60 to 0.71.
- Channel statistics: same naming pattern (Q2 64.4%), AUROC 0.59 to 0.68.
- Q3 may hold the attack (about halfway); not tested here, so not a conclusion.
