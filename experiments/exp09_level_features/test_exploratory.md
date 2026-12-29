# exp09 — EXPLORATORY test scores, level features

> **⚠️ EXPLORATORY — not pre-registered.** The inner rule was not met (`results.md`), so `plain` stays and nothing here changes a decision. `level_only` was a diagnostic, never a candidate. Every cell is reported; none is selected. Its strongest features are engine and aftertreatment state, not yet audited for the one-drive-per-driver confound (`DECISIONS.md` C1).

**Reproduction check:** 🟢 passed — `plain` at 90 s: 44.9% / 0.717, headline 44.9% / 0.717.

## `level_only` − `plain`, 46-way closed set (violations first)

🔴 level ahead by ≥ 2pp (would need the leakage audit) · 🟡 within 2pp · 🟢 embedding ahead by ≥ 2pp

| Flag | Window | `plain` | `level_only` | gap |
|:--:|--:|--:|--:|--:|
| 🔴 | 120 s | 39.5% | 48.0% | +8.6pp |
| 🔴 | 51.2 s | 32.6% | 41.0% | +8.4pp |
| 🔴 | 30 s | 32.1% | 38.1% | +6.0pp |
| 🔴 | 90 s | 44.9% | 48.8% | +3.9pp |

## Closed set, 46-way, test, LDA + centroid

| Representation | features | 30 s | 51.2 s | 90 s | 120 s |
|---|--:|--:|--:|--:|--:|
| `plain` | 12,800 | 32.1% | 32.6% | 44.9% | 39.5% |
| `plus_level` | 12,900 | 33.0% | 34.0% | 45.2% | 39.8% |
| `level_only` | 100 | 38.1% | 41.0% | 48.8% | 48.0% |

## Open set, test, driver AUROC, mean ± sd over 5 partitions

| Representation | 30 s | 51.2 s | 90 s | 120 s |
|---|--:|--:|--:|--:|
| `plain` | 0.693 ± 0.060 | 0.566 ± 0.061 | 0.717 ± 0.069 | 0.615 ± 0.042 |
| `plus_level` | 0.663 ± 0.058 | 0.571 ± 0.075 | 0.720 ± 0.069 | 0.611 ± 0.042 |
| `level_only` | 0.654 ± 0.047 | 0.611 ± 0.031 | 0.656 ± 0.058 | 0.624 ± 0.051 |

## Closed set, 46-way, test, all three read-outs

| Representation | Window | probe | LDA | forest |
|---|--:|--:|--:|--:|
| `plain` | 30 s | 31.6% | 32.1% | 17.2% |
| `plain` | 51.2 s | 28.5% | 32.6% | 21.5% |
| `plain` | 90 s | 26.8% | 44.9% | 20.5% |
| `plain` | 120 s | 31.6% | 39.5% | 28.9% |
| `plus_level` | 30 s | 31.0% | 33.0% | 18.6% |
| `plus_level` | 51.2 s | 29.2% | 34.0% | 20.5% |
| `plus_level` | 90 s | 29.8% | 45.2% | 19.3% |
| `plus_level` | 120 s | 28.9% | 39.8% | 28.9% |
| `level_only` | 30 s | 34.1% | 38.1% | 15.3% |
| `level_only` | 51.2 s | 34.7% | 41.0% | 12.8% |
| `level_only` | 90 s | 32.4% | 48.8% | 15.5% |
| `level_only` | 120 s | 28.9% | 48.0% | 19.5% |

## Limitations

- Exploratory: these numbers are descriptive and may not be used to choose a representation.
- One drive per driver: level features can track the day's traffic, load and aftertreatment state (C1). The family breakdown has not run.
- Driver AUROC rests on 46 drivers per partition; sd across partitions is shown.
