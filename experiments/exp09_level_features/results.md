# exp09 — level features on the best frozen setup

Frozen Mantis-8M, block index 0 (block 1 of 6), `mean_token`. `plus_level` appends each window's per-channel mean and std (100 numbers) to the 12,800-number embedding; `level_only` is the 100 alone.

## Decision

Rule: adopt `plus_level` only if it beats `plain` by ≥ 2pp in 46-way inner LDA at ≥ 3 of 4 windows.

🔴 **not met** — `plain` stays: won by the margin at 0 of 4 windows.

## Leakage screen — η² of the 100 level features at 90 s (violations first)

🔴 η² ≥ 0.9: 0 · 🟡 0.5–0.9: 0 · 🟢 below: 100. Bands are descriptive; the signal audit excluded trip-state signals at η² 0.937–1.000.

| Flag | Feature | η² |
|:--:|---|--:|
| 🟢 | SPN 3251 mean | 0.355 |
| 🟢 | SPN 3216 mean | 0.323 |
| 🟢 | SPN 3357 mean | 0.293 |
| 🟢 | SPN 3226 mean | 0.271 |
| 🟢 | SPN 641 mean | 0.243 |
| 🟢 | SPN 3216 std | 0.225 |
| 🟢 | SPN 907 mean | 0.224 |
| 🟢 | SPN 3251 std | 0.216 |
| 🟢 | SPN 641 std | 0.195 |
| 🟢 | SPN 5398 std | 0.193 |
| 🟢 | SPN 3610 std | 0.188 |
| 🟢 | SPN 908 mean | 0.184 |
| 🟢 | SPN 27 std | 0.182 |
| 🟢 | SPN 512 std | 0.175 |
| 🟢 | SPN 5398 mean | 0.153 |

## Inner validation, 46-way closed set, LDA + centroid (decides)

| Representation | features | 30 s | 51.2 s | 90 s | 120 s |
|---|--:|--:|--:|--:|--:|
| `plain` | 12,800 | 30.1% | 38.5% | 43.4% | 38.8% |
| `plus_level` | 12,900 | 30.5% | 39.0% | 43.8% | 39.9% |
| `level_only` | 100 | 36.0% | 42.7% | 50.4% | 56.2% |
| **plus_level − plain** | | +0.4pp | +0.5pp | +0.4pp | +1.1pp |

## Inner validation, open set, driver AUROC, mean ± sd over 5 partitions (reported only)

| Representation | 30 s | 51.2 s | 90 s | 120 s |
|---|--:|--:|--:|--:|
| `plain` | 0.686 ± 0.030 | 0.686 ± 0.073 | 0.611 ± 0.049 | 0.664 ± 0.052 |
| `plus_level` | 0.680 ± 0.041 | 0.672 ± 0.077 | 0.600 ± 0.054 | 0.658 ± 0.058 |
| `level_only` | 0.665 ± 0.059 | 0.659 ± 0.022 | 0.651 ± 0.052 | 0.719 ± 0.024 |

## Test, 90 s

Not scored: the inner rule was not met, so no test window was read.

## Limitations

- One drive per driver: a window's mean is set partly by that day's traffic and load, so η² cannot separate driving style from trip (`DECISIONS.md` C1).
- Level is computed on the 512-point `np.interp` tensor, the same values Mantis received, not on raw samples.
- The closed-set PCA-200 step weights all 12,900 columns equally; a per-block weighting of the level columns is not tested.
