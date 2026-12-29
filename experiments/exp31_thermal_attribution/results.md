# exp31 — thermal attribution

Outer quarters (exp25 protocol), 46 drivers, 1,415 windows of 89.6 s. Trip link: closeness of wrong names to drive temperature and date (0.5 = none; lower = stronger).

| Arm | Mantis | 95% interval | Temperature link | Date link | Random forest | Gradient boosting |
|---|--:|--:|--:|--:|--:|--:|
| current | 53.4% | 47.7%–58.9% | 0.302 | 0.331 | 18.0% | 20.7% |
| + 1d | 53.6% | 47.2%–59.8% | 0.290 | 0.359 | 40.0% | 37.5% |
| + 1c | 92.6% | 88.6%–95.9% | 0.205 | 0.444 | 82.2% | 75.7% |
| + 1d + 1c | 90.1% | 86.4%–93.3% | 0.241 | 0.397 | 87.1% | 77.3% |

## Reading (fixed in README before the run)

- **+ 1d** against current: Mantis +0.2 points, temperature link -0.012, forest +22.0, boosting +16.7 → 🟢 costs nothing: no accuracy lost by excluding it.
- **+ 1c** against current: Mantis +39.2 points, temperature link -0.097, forest +64.2, boosting +55.0 → 🟢 empirical support: it adds identification through the trip.
