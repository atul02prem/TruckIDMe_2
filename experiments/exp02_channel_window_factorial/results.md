# Channel set x window length x model — factorial

46-way driver identification, random floor **2.2%**. Built from `data/processed_data/` by this experiment, not from pipeline state.

512 resample points are fixed, so **window length sets the grid rate**. Every arm at a given window is scored on *identical windows* — only the channels the model sees differ.

| Arm | Channels | What it is |
|---|--:|---|
| A_audited | 62 | the set behind every published number here — the control |
| B_decision | 53 | arm A minus the 9 exclusions this project added |
| C_actuated | 11 | only signals a human physically actuates — the defensible floor |

## All cells

| Flag | Window | Grid | Arm | Model | Features | Top-1 | Top-5 | Pooled |
|---|--:|--:|---|---|--:|--:|--:|--:|
| 🟢 | 30s | 17.07 Hz | A_audited | hist_gradient_boosting | 558 | **34.6%** | 67.0% | 56.5% |
| 🟢 | 30s | 17.07 Hz | B_decision | hist_gradient_boosting | 477 | **32.6%** | 65.3% | 52.2% |
| 🔴 | 30s | 17.07 Hz | C_actuated | hist_gradient_boosting | 99 | **7.8%** | 27.4% | 15.2% |
| 🟢 | 30s | 17.07 Hz | A_audited | random_forest | 558 | **29.2%** | 62.5% | 47.8% |
| 🟢 | 30s | 17.07 Hz | B_decision | random_forest | 477 | **26.7%** | 61.4% | 47.8% |
| 🔴 | 30s | 17.07 Hz | C_actuated | random_forest | 99 | **7.3%** | 23.6% | 13.0% |
| 🟢 | 40s | 12.80 Hz | A_audited | hist_gradient_boosting | 558 | **32.4%** | 67.7% | 50.0% |
| 🟢 | 40s | 12.80 Hz | B_decision | hist_gradient_boosting | 477 | **30.3%** | 64.2% | 50.0% |
| 🔴 | 40s | 12.80 Hz | C_actuated | hist_gradient_boosting | 99 | **8.5%** | 27.1% | 21.7% |
| 🟢 | 40s | 12.80 Hz | A_audited | random_forest | 558 | **29.6%** | 62.7% | 50.0% |
| 🟡 | 40s | 12.80 Hz | B_decision | random_forest | 477 | **26.4%** | 62.7% | 43.5% |
| 🔴 | 40s | 12.80 Hz | C_actuated | random_forest | 99 | **8.6%** | 23.4% | 10.9% |
| 🟢 | 51.2s | 10.00 Hz | A_audited | hist_gradient_boosting | 558 | **34.5%** | 69.6% | 56.5% |
| 🟡 | 51.2s | 10.00 Hz | B_decision | hist_gradient_boosting | 477 | **30.3%** | 64.1% | 50.0% |
| 🔴 | 51.2s | 10.00 Hz | C_actuated | hist_gradient_boosting | 99 | **8.2%** | 28.4% | 21.7% |
| 🟢 | 51.2s | 10.00 Hz | A_audited | random_forest | 558 | **32.8%** | 66.2% | 56.5% |
| 🟡 | 51.2s | 10.00 Hz | B_decision | random_forest | 477 | **28.2%** | 61.2% | 50.0% |
| 🔴 | 51.2s | 10.00 Hz | C_actuated | random_forest | 99 | **9.1%** | 26.0% | 17.4% |
| 🟢 | 120s | 4.27 Hz | A_audited | hist_gradient_boosting | 558 | **34.0%** | 68.4% | 45.7% |
| 🟡 | 120s | 4.27 Hz | B_decision | hist_gradient_boosting | 477 | **28.5%** | 62.9% | 37.0% |
| 🔴 | 120s | 4.27 Hz | C_actuated | hist_gradient_boosting | 99 | **10.2%** | 32.4% | 21.7% |
| 🟢 | 120s | 4.27 Hz | A_audited | random_forest | 558 | **35.9%** | 69.1% | 43.5% |
| 🟡 | 120s | 4.27 Hz | B_decision | random_forest | 477 | **28.5%** | 67.2% | 39.1% |
| 🔴 | 120s | 4.27 Hz | C_actuated | random_forest | 99 | **9.8%** | 33.2% | 15.2% |

## Window-count diagnostic

A window is dropped if any requested channel has fewer than 10 samples in it, so a smaller arm would survive more windows built on its own. Scored here on arm A's windows to hold that constant; the standalone count is what the arm would have in deployment.

| Window | Arm | Scored on | Standalone | Ratio |
|--:|---|--:|--:|--:|
| 30s | A_audited | 3876 | 3876 | 1.00x |
| 30s | B_decision | 3876 | 3876 | 1.00x |
| 30s | C_actuated | 3876 | 4286 | 1.11x |
| 40s | A_audited | 2902 | 2902 | 1.00x |
| 40s | B_decision | 2902 | 2902 | 1.00x |
| 40s | C_actuated | 2902 | 3208 | 1.11x |
| 51.2s | A_audited | 2267 | 2267 | 1.00x |
| 51.2s | B_decision | 2267 | 2267 | 1.00x |
| 51.2s | C_actuated | 2267 | 2503 | 1.10x |
| 120s | A_audited | 964 | 964 | 1.00x |
| 120s | B_decision | 964 | 964 | 1.00x |
| 120s | C_actuated | 964 | 1056 | 1.10x |
