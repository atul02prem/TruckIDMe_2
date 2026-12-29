# exp28 — strictly nested results

Each outer fold ran the whole procedure on its own 3 inner folds (+2 points, 2 of 3), then tested its winner on its quarter.

## Headline

| | Strictly nested (this run) | Pooled choice (exp25 protocol) |
|---|--:|--:|
| Closed set, 46-way | **50.4%** (44.6%–55.9%) | 53.4% (47.7%–58.9%) |
| Driver AUROC | **0.690** ± 0.066 | 0.702 ± 0.074 |
| Strict gate, admitted | 22.2% | 27.1% |
| Admitted and named | 20.0% | 25.4% |

Pooled configuration: A · 89.6 s · 256/512/768/1024 · block 1 mean_token · PCA 300 + LDA.

## Each outer fold's own configuration

| Test quarter | Configuration chosen on its inner folds | Passes | Converged | Quarter accuracy (nested / pooled) |
|--:|---|--:|:-:|--:|
| Q1 | A · 89.6 s · 256/512/768/1024 · block 1 mean_token · PCA 300 + LDA | 2 | 🟢 | 45.2% / 45.2% |
| Q2 | B · 89.6 s · 512 · block 1 mean_token · PCA 300 + LDA | 2 | 🟢 | 58.0% / 62.2% |
| Q3 | A · 89.6 s · 512 · block 1 mean_token · PCA 200 + LDA | 1 | 🟢 | 45.0% / 52.1% |
| Q4 | A · 89.6 s · 1024 · block 1 mean_token · PCA 300 + LDA | 2 | 🟢 | 53.4% / 54.2% |

## Decisions, per outer fold

**Q1:** pass 1 stage 3 view → A · 89.6 s · 256/512/768/1024 · block 1 mean_token · PCA 200 + LDA; pass 1 stage 5b PCA size → A · 89.6 s · 256/512/768/1024 · block 1 mean_token · PCA 300 + LDA.

**Q2:** pass 1 stage 1 input → B · 89.6 s · 512 · block 1 mean_token · PCA 200 + LDA; pass 1 stage 5b PCA size → B · 89.6 s · 512 · block 1 mean_token · PCA 300 + LDA.

**Q3:** no stage passed the rule; the starting point was kept.

**Q4:** pass 1 stage 3 view → A · 89.6 s · 1024 · block 1 mean_token · PCA 200 + LDA; pass 1 stage 5b PCA size → A · 89.6 s · 1024 · block 1 mean_token · PCA 300 + LDA.

🟡 A second look at the outer quarters, for an honest estimate of the procedure; nothing is chosen on it.
