# exp12 — which channels carry the trip's temperature?

## Objective

exp11 found that frozen Mantis confuses drivers whose trips had similar outside
temperature, although outside temperature is not an input. Which of the 50 channels
carry it, and what happens when they are removed?

## Rules, fixed before any result

- **Removal rule:** a channel is removed if its per-driver mean **or** standard
  deviation (training windows only) has a Spearman correlation with outside
  temperature significant at a 5% false discovery rate (Benjamini-Hochberg over the
  100 tests). Accuracy is never used to choose channels.
- **Control:** 50 random removals of the same number of channels.
- **Primary question:** does removal weaken the exp11 link? Yes if closeness after
  removal is above the 95th percentile of the random removals.
- **Also reported:** whether the link is still significant (p < 0.05), accuracy and
  driver AUROC against the same random removals, and the channel-statistics arm.
- Nothing is adopted automatically. Dropping channels from the headline is a
  separate decision.

All closed-set numbers use exact PCA, because exp11 found the randomised one moves
accuracy by up to 4 points.

## Data lineage (dimensions)

| Stage | What | Shape |
|---|---|---|
| frozen embeddings | block index 0, `mean_token`, 90 s, 50 channels × 256 | (1,290, 12,800) |
| channel statistics | mean and sd per channel | (1,290, 100) |
| trip temperature | SPN 171 drive median, `QC.verify_drive_dates` | 46 |
| correlation | per-driver statistic against temperature | 100 tests |
| removal | drop k channels | (1,290, (50 − k) × 256) |
| split | per-driver chronological 70 / 5 / 25 | 878 train, 336 test |
| open set | five 36 / 10 partitions, pre-registered recipe | driver AUROC |

`EXCLUDE_DRIVERS`: G1S04, G1S10, G1S11, G1S12. Seed 42. No new nulls: channels are
only dropped, and `load_inputs` / `load_conditions` stop on missing values.

## Limits

- A correlated channel is not necessarily leakage: people may drive differently in
  heat. The rule finds an association, not a cause.
- Temperature moves with date and group, so the channels may track those instead.
- 46 drivers: weak links (roughly below 0.4 after correction) can be missed.

## Command

```bash
python -u -m experiments.exp12_temperature_channels.run
```

Conda env `truckidme`, CPU only.

## Results (run 2026-12-19, `results.md`)

Removed by the rule, 6 of 50: SPN 27 (EGR valve position), 103 (turbocharger speed),
641 (variable-geometry turbo actuator), 3216 (exhaust NOx), 3251 (particulate filter
differential pressure), 3357 (maximum available engine torque). None is a direct
driver input.

- 🟡 **Primary rule met, narrowly:** closeness 0.352 → 0.377, against a limit of 0.374.
  The link is still significant (p = 0.0008), so most of it remains.
- 🔴 **Cost far above random removal:** accuracy 43.5% → 32.7% (random median 42.3%,
  lowest of 50 draws 36.3%); driver AUROC 0.717 → 0.581 (random median 0.670,
  lowest 0.611).
- Channel statistics fall from 48.8% to 23.5%, below Mantis.

**Reading.** The results lean heavily on six engine and exhaust channels that also
follow outside temperature. This does not show the six are pure leakage: they respond
to how the truck is driven as well. The random control matches the number of channels,
not how informative they are.
