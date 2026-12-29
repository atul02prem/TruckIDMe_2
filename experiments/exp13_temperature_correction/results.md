# exp13 — subtracting what temperature predicts

Closeness: 0.5 means errors are unrelated to the condition; lower means they follow it. Control: the same correction with shuffled conditions, 50 times, median (5th to 95th percentile).

## Frozen Mantis, all channels (primary)

| | Before | After correction | Shuffled control |
|---|--:|--:|--:|
| Top-1 accuracy (%) | 43.5 | 42.0 | 46.4 (43.9 to 47.9) |
| Driver AUROC | 0.717 | 0.682 | 0.749 (0.715 to 0.779) |
| Closeness, temperature | 0.352 | 0.381 | 0.349 (0.329 to 0.383) |
| Closeness, date | 0.349 | 0.395 | 0.351 (0.334 to 0.370) |
| p, temperature link | 0.0001 | 0.0003 | |
| p, date link | 0.0001 | 0.0017 | |

AUROC sd over partitions: before 0.069, after 0.085.

**Rule 1, did the correction work?** 🔴 link still significant: partial answer only.

**Rule 2, accuracy:** 🟡 partly trip.

**Rule 2, AUROC:** 🟡 partly trip.

## Frozen Mantis, six exp12 channels only (descriptive)

| | Before | After correction | Shuffled control |
|---|--:|--:|--:|
| Top-1 accuracy (%) | 43.5 | 44.0 | 45.2 (43.2 to 48.2) |
| Driver AUROC | 0.717 | 0.737 | 0.734 (0.706 to 0.762) |
| Closeness, temperature | 0.352 | 0.323 | 0.345 (0.326 to 0.375) |
| Closeness, date | 0.349 | 0.361 | 0.352 (0.332 to 0.366) |
| p, temperature link | 0.0001 | 0.0001 | |
| p, date link | 0.0001 | 0.0001 | |

AUROC sd over partitions: before 0.069, after 0.087.

## Frozen Mantis, temperature and date (descriptive)

| | Before | After correction | Shuffled control |
|---|--:|--:|--:|
| Top-1 accuracy (%) | 43.5 | 40.8 | 49.0 (47.5 to 50.9) |
| Driver AUROC | 0.717 | 0.716 | 0.784 (0.743 to 0.832) |
| Closeness, temperature | 0.352 | 0.423 | 0.357 (0.326 to 0.389) |
| Closeness, date | 0.349 | 0.379 | 0.353 (0.332 to 0.372) |
| p, temperature link | 0.0001 | 0.0277 | |
| p, date link | 0.0001 | 0.0005 | |

AUROC sd over partitions: before 0.069, after 0.071.

## Channel statistics, all channels (descriptive)

| | Before | After correction | Shuffled control |
|---|--:|--:|--:|
| Top-1 accuracy (%) | 48.8 | 47.0 | 52.2 (50.3 to 55.4) |
| Driver AUROC | 0.656 | 0.649 | 0.665 (0.634 to 0.692) |
| Closeness, temperature | 0.239 | 0.356 | 0.249 (0.231 to 0.297) |
| Closeness, date | 0.337 | 0.359 | 0.351 (0.313 to 0.392) |
| p, temperature link | 0.0001 | 0.0003 | |
| p, date link | 0.0001 | 0.0001 | |

AUROC sd over partitions: before 0.058, after 0.090.

