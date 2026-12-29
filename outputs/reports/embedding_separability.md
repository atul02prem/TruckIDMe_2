# RQ1 — separability of frozen Mantis embeddings (120s windows)

Closed-set, 46-way, per-driver chronological split (train first 70%, 5% gap discarded, test last 25%). Random floor = 2.2%. No training beyond a scaler fitted on the training windows only.

## Headline

| Method | Top-1 | Top-2 | Top-5 | vs random |
|---|---:|---:|---:|---:|
| Nearest centroid | **14.8%** | 24.6% | 44.9% | 6.8x |
| 1-NN | 14.1% | — | — | 6.5x |
| 5-NN | 10.5% | — | — | 4.9x |

- train windows: 654 · test windows: 256
- embedding dimensions: 15872 (8 channels x 256)

## Leakage diagnostic — what do the embeddings actually encode?

eta-squared per embedding dimension, computed on training windows only. Driver is the label we want; trip phase is the confound we fear.

| Label | mean eta^2 | median | max | dims > 0.5 |
|---|---:|---:|---:|---:|
| Driver identity (46 classes) | 0.127 | 0.096 | 0.969 | 313 |
| Trip phase (5 bins) | 0.028 | 0.017 | 0.295 | 0 |
| Awareness group (G1/G2/G3) | 0.015 | 0.004 | 0.401 | 0 |

**Verdict:** behavioural signal dominates

Note that a high driver eta^2 is *not* proof of behavioural identification: with one drive per driver, driver identity and trip conditions are confounded by construction (see DECISIONS.md C1). This diagnostic can only show whether the embedding is dominated by *within-drive position*, which would be a second, independent problem.

## Figures

- `outputs/figures/embedding_tsne_by_driver.png` — coloured by driver
- `outputs/figures/embedding_tsne_by_trip_phase.png` — same points, coloured by position in the drive
