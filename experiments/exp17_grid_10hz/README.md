# exp17 — the 10 Hz grid and its resampling gate

**Design axis:** `design_space_v3.md`, **Stage 1 (time grid), option B**, and **Stage 1b
(resampling gate 🚦)**. This experiment builds the grid and checks it. It trains no model
and looks at no accuracy.

## Objective

Put all 50 channels on one 10 Hz time grid, then show, channel by channel and driver by
driver, that the grid is a faithful copy of the native signals in the frequency band where
driver behaviour lives. Channels that fail are fixed or excluded **before** any model sees
them.

## Settings

| Setting | Value |
|---|---|
| Drivers | 46 (`EXCLUDE_DRIVERS`: G1S04, G1S10, G1S11, G1S12) |
| Channels | the 50 audited channels of `build_tensors.arm_b_channels()` (DECISIONS.md S3) |
| Source | `data/processed_data/`, each channel with its own native `TimeXXX` column |
| Time axis | `canloggerTime`, the project's alignment clock (DECISIONS.md QC1) |
| Grid | bins of 100 ms from the first to the last `canloggerTime`; each bin is labelled by its centre |
| Channels faster than 10 Hz (19), continuous | **mean** of the native samples in each bin |
| Channels at or below 10 Hz (25), continuous | **linear interpolation** at the bin centre |
| Step channels (6: 523, 524, 573, 574, 2945, 4816; DECISIONS.md S5) | **zero-order hold**: the last native value at or before the bin centre |
| Empty bins (fast channels) | linear interpolation between neighbouring bin means; counted as filled |
| Output | `data/interim_data/grid10hz/<driver>.npz`, one array (bins × 50) per driver |

Native rates are measured per driver as the modal sample spacing, not assumed.

## The checks and their limits, with the reasoning for each

Every check compares the 10 Hz version of a channel with its native samples over the whole
drive. Native samples are **weighted by the time each covers** (the gap to the next sample,
capped at 1 s) in checks 2 and 4, because some channels change rate with vehicle state
(see Run history). Limits are effect sizes, fixed before any data is measured. Significance tests are
not used: with hundreds of thousands of dependent samples, any tiny difference would be
"significant".

| # | Check | Applies to | Limit | Flag if broken | Why this limit |
|---|---|---|---|---|---|
| 1 | **Power below 1 Hz retained** (Welch spectra, grid ÷ native) | continuous | ≥ 0.98 | 🔴 | This is the band of driver behaviour (gas pedal < 0.94 Hz, Feng et al. 2016). The 100 ms mean is itself a filter whose power gain is sinc²(0.1 f): 0.967 at exactly 1 Hz and **0.989 averaged over 0–1 Hz for a flat spectrum, the worst case**. Driving spectra are concentrated far below 1 Hz, so real losses should be smaller. Below 0.98, more is lost than the filter alone can explain: something else is wrong (misalignment, gaps). Channels slower than 2 Hz use their own Nyquist limit instead of 1 Hz. |
| 2 | **Variance retained** (grid ÷ native) | continuous | ≥ 0.95 | 🟡 review, not exclusion | Averaging deliberately removes content above about 5 Hz, which by the bandwidth argument is not voluntary driver behaviour (Neilson 1972: closed-loop control ≤ 2 Hz, ballistic ≤ 4–6 Hz). Losing it is intended, so a breach is not a failure. But a channel with more than 5% of its variance above 5 Hz carries a lot of fast content, which deserves a look. The 5% is a convention. |
| 3 | **Aliased power** (estimated from the native spectrum: power above 5 Hz that survives the 100 ms mean and folds into 0–5 Hz, ÷ total power) | channels faster than 10 Hz | ≤ 0.02 | 🔴 | Aliasing is the one distortion that adds **false** slow content: fast vibration disguised as slow behaviour. 2% matches the size of loss allowed in check 1. The 100 ms mean helps: its response is zero at 10, 20, 30 Hz, the frequencies that would fold exactly onto 0 Hz. Fast step channels are point-sampled (zero-order hold), so for them nothing filters it. |
| 4 | **Value distribution** (largest gap between native and grid percentiles 1–99, ÷ native 1st–99th range) | continuous | ≤ 0.01 | 🟡 | Averaging flattens short peaks, which shifts the extreme percentiles. 1% of the range (for example 1 km/h on a 0–100 km/h speed) is a convention, roughly a few sensor resolution steps for most J1939 signals. |
| 5 | **Invented values** (share of grid values not present in the native data) | step | 0 | 🔴 | A gear of 3.5 does not exist. Zero-order hold copies only real values, so any invented value is a bug. This is the defect that `np.interp` caused before (≤ 0.65%, DECISIONS.md S5). |
| 6 | **Event timing** (native changes lasting ≥ 100 ms that land within 1 bin of the right place) | step | 100% | 🔴 | 100 ms is the grid's resolution, so no grid can do better than 1 bin; anything further is a timing error. Changes shorter than one bin cannot be represented on any 10 Hz grid; they are counted and reported separately, not failed. |
| 7 | **Time alignment** (lag that maximises correlation between the grid and the native signal read at the bin centres, searched ±10 bins; both first smoothed by the same centred 1.1 s moving average, because fast vibration aliases into the point-sampled reference and faked a 1-bin lag in a test on made-up data) | continuous | 0 bins | 🔴 | A lag of even one bin would shift that channel 100 ms against all the others, so "pedal released while speed falls" would be misplaced. Only 0 is acceptable. |
| 8 | **Filled stretches** (longest run of bins with no native sample) | all | ≤ max(1 s, 2 native periods) | 🟡 | A 1 Hz channel normally has 1 s between samples, so the limit scales with the native rate. Longer runs are dropouts that interpolation or hold has filled. Reported for review; earlier audits removed the channels with real blackouts (SPN 3030). |

### How a channel gets its flag

For each check, every driver gets a value. The **channel** is flagged on its **median** driver
against the limit. It also gets 🟡 if more than 10% of drivers break the limit, even when the
median passes. The worst driver is always listed.

### What happens after

- 🔴 on checks 1, 3, 5, 6 or 7: the channel's method is fixed, or the channel is excluded,
  before Stage 2. The decision goes into DECISIONS.md.
- 🟡: reported and discussed; no automatic action.
- All 🟢: the grid goes to Stage 2 unchanged.

## Data lineage (dimensions)

| Stage | What | Shape |
|---|---|---|
| processed_data | 46 drivers, 50 channels at native rates (1–100 Hz), own timestamps | per channel ~2,600 to ~290,000 samples per driver |
| 10 Hz grid | one row per 100 ms bin | per driver about 22,000 to 34,000 bins × 50 |
| nulls | checked after building: must be 0 (every bin is filled by mean, interpolation or hold) | — |

## Commands

```bash
python -u -m experiments.exp17_grid_10hz.build
python -u -m experiments.exp17_grid_10hz.gate
```

Conda env `truckidme`, CPU. The grid is a data artefact: commit `build.py`, `gate.py`, this
README and `results.md` on their own, separately from experiment code.

## Run history

| Run | Change | Why |
|---|---|---|
| 1 | first run, 50 channels | — |
| 2 | SPN 3226 excluded (DECISIONS.md S7); each channel's method chosen once for all drivers, from the median over drivers of the per-driver modal rate | 3226 failed check 1 (sensor silent for minutes at drive start); SPN 5052 had been averaged for 40 drivers and interpolated for 6 |
| 3 | checks 2 and 4 weight native samples by time; grid unchanged, limits unchanged | a measurement bug: SPN 5052 sends at 50 Hz in some states and 10 Hz in others, so counting samples over-weighted the fast states. Time-weighted, its quantile error fell from about 0.37 to 0.006 and its variance ratio to about 0.99 on the four drivers checked |

## Results (run 3, 2026-12-25, `results.md`)

**Gate passed: 0 🔴 on any check.** 46 drivers × 49 channels, one method per channel.

| Check | 🟢 | 🟡 | 🔴 |
|---|--:|--:|--:|
| 1 power below 1 Hz | 31 | 12 | 0 |
| 2 variance retained | 41 | 2 | 0 |
| 3 aliased power | 15 | 0 | 0 |
| 4 value distribution | 10 | 33 | 0 |
| 5 invented values | 6 | 0 | 0 |
| 6 event timing | 5 | 1 | 0 |
| 7 time alignment | 43 | 0 | 0 |
| 8 filled stretches | 39 | 10 | 0 |

The 🟡 flags need no action under the rules:
- **Check 4 (33):** medians 0.5–4.4% of the range against a 1% limit. Averaging flattens short peaks; 10 Hz channels (native 9.98 Hz) are read between their own samples, which smooths noise above about 3 Hz. The 1% limit was a convention and proved strict; it is kept, not loosened.
- **Check 2 (907, 908, relative wheel speeds):** 92–93% kept, the same smoothing of fast noise; their power below 1 Hz is 1.000.
- **Check 1 (12 slow channels, 1–2 Hz):** every median passes; some drivers fall below, and values above 1.0 (up to 1.008) show the estimate's noise for slow channels.
- **Check 8 (10):** some drivers have dropouts, e.g. 11 s in SPN 1087 / 1088 for G1S01, 205 s in SPN 3216 for G1S03.
- **Check 6 (SPN 573):** every driver at least 99.2% on time; 58 changes shorter than 100 ms cannot be represented on a 10 Hz grid.
