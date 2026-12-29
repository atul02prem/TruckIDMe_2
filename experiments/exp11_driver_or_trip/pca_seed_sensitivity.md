# exp11 add-on — sensitivity to the PCA seed

Frozen Mantis-8M, block 1, `mean_token`. Only the PCA seed changes. Closed set over 30 seeds, naming over 10. Reported seeds: 42 (closed set), 0 (exp10 naming).

| Result | Reported seed | Exact PCA | Mean ± sd over seeds | Range |
|---|--:|--:|--:|--:|
| Closed set, 30 s | 32.1% | 31.9% | 31.8% ± 0.4 | 31.2% to 32.9% |
| Closed set, 51.2 s | 32.6% | 33.3% | 33.4% ± 0.9 | 31.6% to 35.0% |
| Closed set, 90 s | 44.9% | 43.5% | 42.8% ± 0.9 | 40.8% to 44.9% |
| Closed set, 120 s | 39.5% | 41.0% | 41.7% ± 1.1 | 39.5% to 43.8% |
| Named by driver vote, 90 s | 62.2% | 63.3% | 61.1% ± 1.2 | 58.9% to 62.8% |
| Admitted and named, 90 s | 25.0% | 25.0% | 24.8% ± 0.5 | 23.9% to 25.6% |

The open-set AUROC, equal error rate and strict gate never shrink the embedding with a randomised PCA (only a full-rank whitening after LDA), so they are unaffected. The channel statistics have 100 features, fewer than the 200 components, so they lose nothing to PCA.
