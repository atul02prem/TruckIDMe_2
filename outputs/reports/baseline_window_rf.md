# RQ2 — expert aggregates + Random Forest (120s windows)

Nine aggregates x 62 channels = 558 features, on the identical windows and the identical per-driver chronological split used for the frozen-embedding result, so only the representation differs.

## Headline

| Representation | Top-1 | Top-2 | Top-5 | Pooled | vs random |
|---|---:|---:|---:|---:|---:|
| Expert aggregates + RF | **35.9%** | 49.2% | 69.1% | **43.5%** | 16.5x |

- random floor: 2.2% (46 drivers)
- train windows: 654 · test windows: 256
- forest: 500 trees, seed 42

## Accuracy by awareness group

| Group | Top-1 |
|---|---:|
| G1 | 30.4% |
| G2 | 37.8% |
| G3 | 38.1% |

## Top-10 features by importance

| Feature | Importance |
|---|---:|
| `p10_SPN3357` | 0.0078 |
| `mean_SPN2978` | 0.0077 |
| `dmean_SPN51` | 0.0076 |
| `dstd_SPN641` | 0.0074 |
| `std_SPN51` | 0.0070 |
| `median_SPN3251` | 0.0068 |
| `mean_SPN51` | 0.0067 |
| `dmean_SPN641` | 0.0064 |
| `dstd_SPN5398` | 0.0064 |
| `dstd_SPN51` | 0.0063 |
