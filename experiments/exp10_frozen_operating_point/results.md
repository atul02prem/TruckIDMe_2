# exp10 — gate metrics for the frozen headline configuration

Frozen Mantis-8M, block 1, `mean_token`, 90 s, pre-registered open-set scoring; five 36 / 10 partitions; driver level (median over a driver's test windows). Mean ± sd over partitions.

**Reproduction check:** 🟢 passed — driver AUROC 0.717 vs headline 0.717.

| Metric | Value | Chance |
|---|--:|--:|
| Driver AUROC | 0.717 ± 0.069 | 0.500 |
| Driver AUPR | 0.458 ± 0.065 | 0.217 |
| Equal error rate | 0.338 ± 0.036 | 0.500 |

| Threshold set to admit 95% of enrolled drivers | Enrolled admitted (test) | Strangers admitted (test) |
|---|--:|--:|
| Honest: fixed on inner validation | 93.3% ± 3.8 | 80.0% ± 8.9 |
| Test-calibrated (as exp08 round 3) | 94.4% ± 0.0 | 78.0% ± 7.5 |

For comparison, the fine-tuned arm (exp08 round 3, test-calibrated): 82% of strangers admitted, EER 0.34.

## Caveats

- 36 enrolled drivers per partition: the 95th percentile is roughly the second-highest driver, so thresholds are noisy.
- The honest threshold comes from a model fitted on inner-train windows; the test scores from one fitted on all training windows, so the scale can shift slightly between them. The enrolled admitted rate shows how far it moved.
- One drive per driver: a stranger can look unfamiliar because their day was different, so these are upper bounds.
