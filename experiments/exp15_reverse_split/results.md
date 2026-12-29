# exp15 — forward against reverse time split

Forward: train on the first 70% of each drive, test on the last 25%. Reverse: train on the last 70%, test on the first 25%. Configuration unchanged.

## Frozen Mantis

| | Forward | Reverse | Reverse − forward |
|---|--:|--:|--:|
| Top-1 accuracy | 43.5% | 42.9% | 🟡 -0.6 points (95%: -10.5 to +9.6) |
| Driver AUROC | 0.717 ± 0.069 | 0.644 ± 0.059 | -0.073 (per partition: -0.02, -0.03, -0.11, -0.06, -0.14) |
| Enrolled admitted, strict gate (best case) | 30.0% | 8.9% | |
| Trip link, temperature (0.5 = none) | 0.352 (p=0.0001) | 0.329 (p=0.0001) | |
| Trip link, date (0.5 = none) | 0.349 (p=0.0001) | 0.386 (p=0.0008) | |

## Channel statistics

| | Forward | Reverse | Reverse − forward |
|---|--:|--:|--:|
| Top-1 accuracy | 48.8% | 50.9% | 🟡 +2.1 points (95%: -8.0 to +12.0) |
| Driver AUROC | 0.656 ± 0.058 | 0.593 ± 0.080 | -0.062 (per partition: +0.04, -0.11, -0.09, -0.04, -0.12) |
| Enrolled admitted, strict gate (best case) | 23.9% | 17.2% | |
| Trip link, temperature (0.5 = none) | 0.239 (p=0.0001) | 0.264 (p=0.0001) | |
| Trip link, date (0.5 = none) | 0.337 (p=0.0001) | 0.390 (p=0.0030) | |

🟢 reverse better · 🔴 reverse worse · 🟡 no clear difference (accuracy, interval over drivers).
