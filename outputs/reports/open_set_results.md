# RQ3 — open-set driver identification (120s windows)

5 partitions of 36 known / 10 unknown drivers, stratified by awareness group. Known drivers are enrolled from their early windows; all queries come from late windows with a discarded gap. Features are standardised and PCA-reduced to 50 components, **fitted on known-driver training windows only**. Values are mean ± std across partitions.

## Closed-set: naming the enrolled drivers

Nearest prototype, 36-way, random floor 2.8%.

| Representation | Top-1 | Top-2 | Top-5 |
|---|---:|---:|---:|
| frozen Mantis embeddings | **13.8%** ± 2.2% | 26.2% | 48.5% |
| expert aggregates | **13.3%** ± 1.9% | 22.0% | 41.4% |

## Open-set: rejecting the never-enrolled

AUROC by scoring rule. 0.5 is chance. Every rule is computed from known drivers only; the unknown set is used for evaluation and nothing else.

| Scoring rule | frozen Mantis embeddings (window) | expert aggregates (window) | frozen Mantis embeddings (driver) | expert aggregates (driver) |
|---|---:|---:|---:|---:|
| `euclidean`| 0.513 ± 0.025| 0.520 ± 0.035| 0.516| 0.515 |
| `cosine`| 0.540 ± 0.047| 0.505 ± 0.068| 0.572| 0.518 |
| `ratio`| 0.517 ± 0.054| 0.522 ± 0.019| 0.546| 0.537 |
| `mahalanobis`| 0.537 ± 0.014| 0.525 ± 0.032| 0.529| 0.531 |
| `msp`| 0.538 ± 0.043| 0.502 ± 0.064| 0.577| 0.498 |

**Best combination:** cosine score on frozen Mantis embeddings — AUROC 0.540.

Scoring rules: `euclidean` distance to the nearest prototype; `cosine` distance to the nearest prototype; `ratio` of nearest to second-nearest distance; `mahalanobis` distance using a shared within-driver covariance; `msp` = one minus the maximum class probability of a Random Forest trained on the known drivers.

## Behaviour at the calibrated threshold

Threshold = 95th percentile of known-driver *training* scores for the `mahalanobis` rule.

| Representation | Known accepted (want high) | Unknown accepted (want low) |
|---|---:|---:|
| frozen Mantis embeddings | 98.0% | 96.4% |
| expert aggregates | 88.8% | 88.5% |

## Caveat that bounds every number here

Each driver drove **once**, so an unknown driver is also an unknown *day*. A rejection may fire because the conditions are unfamiliar rather than because the person drives differently; these AUROCs are an upper bound on genuine behavioural rejection. See `DECISIONS.md` C1.

## Figures

- `outputs/figures/open_set_roc.png` — ROC per partition (mahalanobis score)
- `outputs/figures/open_set_score_distributions.png` — score distributions with the calibrated threshold
