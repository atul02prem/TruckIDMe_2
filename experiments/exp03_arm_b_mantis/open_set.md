# Arm B open set — can either representation reject an unenrolled driver?

**5 partitions of 36 known / 10 unknown drivers**, stratified by awareness group. Known drivers are enrolled from early windows; all queries come from late windows with a discarded gap. Thresholds are calibrated on **known-driver training distances only** — the unknown set is used for evaluation and nothing else. Values are mean ± sd across partitions.

**This is the question a tree model cannot answer.** A classifier with fixed output classes must be retrained to admit a new driver; a prototype method stores one centroid, so enrolment is a write. That capability, not accuracy, is the argument for a frozen encoder.

## Closed set — naming the 36 enrolled drivers

Nearest prototype, 36-way, random floor 2.8%.

| Window | Representation | Top-1 | Top-2 | Top-5 |
|--:|---|--:|--:|--:|
| 30s | frozen Mantis embeddings | **7.8%** ± 0.6% | 14.5% | 31.3% |
| 30s | expert aggregates | **8.1%** ± 0.7% | 14.6% | 30.4% |
| 51.2s | frozen Mantis embeddings | **9.6%** ± 1.0% | 16.7% | 32.9% |
| 51.2s | expert aggregates | **9.0%** ± 0.8% | 17.1% | 32.5% |
| 90s | frozen Mantis embeddings | **9.0%** ± 1.2% | 16.0% | 32.5% |
| 90s | expert aggregates | **11.9%** ± 0.6% | 20.1% | 38.4% |
| 120s | frozen Mantis embeddings | **9.0%** ± 1.4% | 15.2% | 30.9% |
| 120s | expert aggregates | **12.7%** ± 2.0% | 21.3% | 37.8% |

## Open set — rejecting the never-enrolled

AUROC by scoring rule; **0.5 is chance**. Every rule is computed from known drivers only. `msp` is max softmax probability, the confidence rule a classifier would threshold — so the tree-versus-prototype comparison is a column here rather than a separate study.

| Window | Representation | `euclidean` | `cosine` | `ratio` | `mahalanobis` | `msp` |
|--:|---|--:|--:|--:|--:|--:|
| 30s | frozen Mantis embeddings | 0.504 ± 0.033 | 0.512 ± 0.023 | 0.505 ± 0.039 | 0.504 ± 0.033 | 0.494 ± 0.023 |
| 30s | expert aggregates | 0.514 ± 0.032 | 0.507 ± 0.036 | 0.513 ± 0.027 | 0.529 ± 0.016 | 0.507 ± 0.015 |
| 51.2s | frozen Mantis embeddings | 0.509 ± 0.030 | 0.506 ± 0.013 | 0.521 ± 0.026 | 0.514 ± 0.039 | 0.489 ± 0.023 |
| 51.2s | expert aggregates | 0.513 ± 0.023 | 0.511 ± 0.048 | 0.513 ± 0.027 | 0.520 ± 0.008 | 0.506 ± 0.027 |
| 90s | frozen Mantis embeddings | 0.508 ± 0.037 | 0.481 ± 0.041 | 0.499 ± 0.041 | 0.509 ± 0.033 | 0.473 ± 0.019 |
| 90s | expert aggregates | 0.520 ± 0.047 | 0.500 ± 0.075 | 0.505 ± 0.015 | 0.541 ± 0.025 | 0.491 ± 0.022 |
| 120s | frozen Mantis embeddings | 0.522 ± 0.027 | 0.509 ± 0.054 | 0.543 ± 0.035 | 0.524 ± 0.030 | 0.493 ± 0.038 |
| 120s | expert aggregates | 0.518 ± 0.038 | 0.501 ± 0.063 | 0.510 ± 0.014 | 0.534 ± 0.020 | 0.501 ± 0.034 |

## Reading this

Best AUROC anywhere: **0.543** (frozen Mantis embeddings, `ratio`, 120s window).

An AUROC near 0.5 means the distance to the nearest enrolled prototype carries **no information** about whether the driver was enrolled at all — unknown drivers sit as close to someone else's centroid as known drivers sit to their own. That is a null result, and it is the honest answer to whether a frozen general-purpose encoder can flag an unenrolled driver on this data.

**A confound that cannot be removed.** Each unknown driver also drove on a different day, so a positive result would conflate 'new driver' with 'new day' — inseparable with one drive per driver. A null makes it moot: nothing is detected, so there is nothing to attribute.

