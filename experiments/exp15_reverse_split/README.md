# exp15 — reverse the time split

## Objective

Every result so far trains on the start of each drive and tests on the end. Does the
headline hold when the direction is reversed?

| Split | Train | Gap | Test |
|---|---|---|---|
| Forward (as before) | first 70% | 5% | last 25% |
| **Reverse** | last 70% | 5% | first 25% |

The same window counts are used in both directions (mirror image), so only the direction
and the part of the drive differ.

## Rules, fixed before any result

- **Nothing is re-chosen:** frozen Mantis, block 1, `mean_token`, 90 s, exact PCA (200) +
  LDA + nearest mean; pre-registered open-set recipe; five 36 / 10 partitions; strict
  gate with no stranger admitted (best case).
- **Check:** the forward split must reproduce 43.5% / 0.717 / 30.0%, or the run stops.
- **Difference claimed** for accuracy only if the 95% interval, from resampling the 46
  drivers, excludes zero. Driver AUROC is compared per partition (paired).
- Also reported: the exp11 trip link and the channel-statistics arm.

## Reading the result

A change can come from the **direction** or from **which part of the drive** is tested:
the first quarter includes the cold engine and the start of the route. The attack is not
a reason: the source paper places it at a fixed location about halfway along the route
(Lanigan et al., `data/external_data/3002667.pdf`), inside the training part in both
directions.

## Data lineage (dimensions)

| Stage | What | Shape |
|---|---|---|
| frozen embeddings | block index 0, `mean_token`, 90 s | (1,290, 12,800) |
| channel statistics | mean and sd of 50 channels | (1,290, 100) |
| split | per driver, forward or reverse, mirror image | ~878 train, ~336 test |
| open set | five 36 / 10 partitions | driver AUROC, strict gate |

`EXCLUDE_DRIVERS`: G1S04, G1S10, G1S11, G1S12. Seed 42. No new data stages, so no new nulls.

## Command

```bash
python -u -m experiments.exp15_reverse_split.run
```

Conda env `truckidme`, CPU only.

## Results (run 2026-12-25, `results.md`)

The forward check passed (43.5% / 0.717 / 30.0%).

- 🟡 **Naming holds:** 43.5% → 42.9%; difference −0.6 points, 95% interval −10.5 to +9.6.
- 🔴 **Stranger detection is weaker in reverse:** driver AUROC 0.717 → 0.644, lower in all
  five partitions (−0.02 to −0.14). Strict gate: 30.0% → 8.9% of enrolled drivers admitted.
- The trip link stays in both directions (temperature 0.352 → 0.329).
- Channel statistics show the same pattern: naming 48.8% → 50.9%, AUROC 0.656 → 0.593.

**Reading.** Naming does not depend on which end of the drive is learned. Rejecting
strangers does: the 0.717 headline is partly a property of testing on the end of the
drive. Whether the cause is the direction or the cold-engine start cannot be told apart
from this run.
