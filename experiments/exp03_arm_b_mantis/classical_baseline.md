# Arm B classical baseline — two models on the identical tensors

**50 channels × 9 aggregates = 450 features**, 3876 windows at the longest setting, 4 window lengths, random floor 2.17%.

Same tensors `embed.py` fed to Mantis, same chronological split per driver (70% train / 5% discarded gap / 25% test), seeds pinned. The only thing differing from the frozen-encoder result is the representation: 450 aggregate features against 12,800 embedding features.

No PCA. Trees split on individual features rather than Euclidean distances, so the dimensionality that degrades nearest-centroid does not apply to them.

## Accuracy

`pooled` is one decision per driver from all of their test windows — the deployment question, since you identify someone from a trip rather than from a single window.

| Window | Grid | Model | Top-1 | Top-2 | Top-5 | Pooled |
|--:|--:|---|--:|--:|--:|--:|
| 30s | 17.07 Hz | random_forest | **24.8%** | 38.0% | 60.6% | 50.0% |
| 30s | 17.07 Hz | hist_gradient_boosting | **30.1%** | 44.2% | 62.9% | 52.2% |
| 51.2s | 10.00 Hz | random_forest | **27.2%** | 39.0% | 60.0% | 47.8% |
| 51.2s | 10.00 Hz | hist_gradient_boosting | **26.3%** | 39.8% | 61.9% | 43.5% |
| 90s | 5.69 Hz | random_forest | **33.3%** | 44.0% | 64.3% | 32.6% |
| 90s | 5.69 Hz | hist_gradient_boosting | **26.8%** | 42.3% | 64.0% | 39.1% |
| 120s | 4.27 Hz | random_forest | **26.6%** | 43.4% | 63.3% | 39.1% |
| 120s | 4.27 Hz | hist_gradient_boosting | **28.9%** | 41.4% | 60.5% | 41.3% |

## The same leakage check applied to this representation

η² per feature against three competing labels, on the training windows. `analyse_embeddings.py` applies the identical check to the embeddings, so the two representations are comparable on contamination as well as on accuracy. **Driver should exceed phase**; if phase wins, the features encode drive progression rather than identity.

| Window | η² driver (mean / max) | η² phase (mean / max) | η² group (mean / max) | features > 0.10: driver / phase |
|--:|--:|--:|--:|--:|
| 30s | 0.0650 / 0.309 | 0.0251 / 0.135 | 0.0057 / 0.094 | 74 / 16 |
| 51.2s | 0.0898 / 0.396 | 0.0319 / 0.178 | 0.0075 / 0.119 | 126 / 25 |
| 90s | 0.1280 / 0.495 | 0.0475 / 0.266 | 0.0098 / 0.144 | 210 / 47 |
| 120s | 0.1580 / 0.540 | 0.0564 / 0.268 | 0.0130 / 0.188 | 271 / 71 |

