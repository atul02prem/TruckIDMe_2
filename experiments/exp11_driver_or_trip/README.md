# exp11 — driver or trip?

**Status: run 2026-12-19.**

## Objective

Each driver drove once, so driver and trip (weather, time of day, date) are
confounded. When the model names the wrong driver, is it someone whose trip was
similar? Few drivers share a day (`open_questions.md`, Q4), so all pairs are used.

## Rules, fixed before any result

- **Primary test:** frozen Mantis, outside temperature (SPN 171, drive median),
  one-sided, p < 0.05. Temperature because the signal audit found the
  thermal/ambient family leaks.
- **Descriptive only:** time of day, calendar date, and the channel-statistics
  arm. They decide nothing.
- **Link found:** the model partly reads the trip, or something that varies with it.
- **No link found:** report it with the planted-effect table. It is not proof of
  absence.
- No headline number changes either way.

### Change after the first attempt, before any trip result

The first run stopped at the reproduction check: 42.6% instead of 44.9%. The only
difference was the seed of the randomised PCA (0 in `round3.lda_predictions`, 42 in
the headline read-out). Fix: use seed 42. A descriptive arm with exact, seed-free
PCA was added. The primary test is unchanged. See `pca_seed_sensitivity.md`.

## Method

1. Reproduce the 46-way closed set (44.9% Mantis, 48.8% statistics); stop if not.
2. Keep the wrongly named test windows.
3. For each driver, rank the other 45 by trip similarity (0 closest, 1 furthest).
4. Average the rank of the wrongly named drivers, each driver counting equally.
5. Shuffle conditions across drivers 10,000 times for the p-value.
6. Plant effects of known size to see what the test could have detected.

## Data lineage (dimensions)

| Stage | What | Shape |
|---|---|---|
| raw_data | `canloggerTime`, `gpsTime`, SPN 171 via `QC.verify_drive_dates` | 46 drivers × 3 conditions |
| frozen embeddings | block index 0, `mean_token`, 90 s | (1,290, 12,800) |
| channel statistics | mean and sd of 50 channels, 90 s | (1,290, 100) |
| split | per-driver chronological 70 / 5 / 25 | train, test windows |
| read-out | standardise, PCA (200, or 100 for statistics), LDA, nearest mean | 46 classes |
| errors | wrongly named test windows | (46, 46) matrix |

`EXCLUDE_DRIVERS`: G1S04, G1S10, G1S11, G1S12. SPN 171 is **not** a model input;
it is used only to describe the trip. Seed 42. Nulls: `load_conditions` stops on
any missing value.

## Results (`results.md`)

🔴 **Link found.** Frozen Mantis, temperature: closeness 0.343 (0.5 = no link),
p = 0.0001. Its wrong names fall on drivers whose trips were similar in temperature.

- Date shows the same (0.340); time of day shows nothing (0.523).
- Channel statistics lean on temperature more (0.239 against 0.343).
- Exact PCA gives the same answer (0.352).
- This describes the errors. It does not say what share of correct names comes from
  the trip.

## Limits

- Temperature, date and group move together (G1 spring, G3 late summer), so a link
  cannot be assigned to temperature alone.
- Temperature can also change how people drive, so a link is not purely leakage.
- Traffic is not measured.

## Commands

```bash
python -m QC.verify_drive_dates
python -u -m experiments.exp11_driver_or_trip.run
```

Conda env `truckidme`, CPU only.
