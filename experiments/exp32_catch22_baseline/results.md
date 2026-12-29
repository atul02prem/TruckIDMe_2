# exp32 — catch22 / catch24 baselines

Outer quarters (exp25 protocol), the same 1,415 windows, 46 drivers. Trip link: closeness of wrong names to drive temperature (0.5 = none; lower = stronger).

| Features | PCA (inner) | PCA + LDA | 95% interval | Random forest | Driver AUROC | Strict gate | Temperature link |
|---|--:|--:|--:|--:|--:|--:|--:|
| catch22 | 300 | 16.0% | 13.1%–19.0% | 18.9% | 0.527 ± 0.089 | 7.4% | 0.417 |
| catch24 | 300 | 25.4% | 21.5%–29.4% | 23.9% | 0.524 ± 0.079 | 9.7% | 0.344 |
| **frozen Mantis (exp25)** | 300 | **53.4%** | 47.7%–58.9% | — | 0.702 | 27.1% | 0.302 |

## Reading (fixed in README before the run)

- Mantis − best baseline: **+28.0 points** → 🟢 Mantis earns its place (≥ 2 points).
- catch24 − catch22 (PCA + LDA): +9.5 points; temperature link -0.073.
