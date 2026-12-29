# exp11 — driver or trip?

Do wrong names fall on drivers with similar trips? Closeness is 0 for the most similar trip and 1 for the least; **about 0.5 means no link**, lower means the model confuses similar trips.

Wrong / test windows: Frozen Mantis 185 / 336; Channel statistics 172 / 336; Frozen Mantis, exact PCA 190 / 336.

🔴 errors follow the trip (p < 0.05) · 🟡 not detected, which is **not** proof of absence

| | Test | Features | Condition | Closeness | p |
|---|---|---|---|--:|--:|
| 🔴 | **primary** | Frozen Mantis | temperature | 0.343 | 0.0001 |
| 🟡 | descriptive | Frozen Mantis | time of day | 0.523 | 0.7400 |
| 🔴 | descriptive | Frozen Mantis | date | 0.340 | 0.0001 |
| 🔴 | descriptive | Channel statistics | temperature | 0.239 | 0.0001 |
| 🟡 | descriptive | Channel statistics | time of day | 0.467 | 0.2046 |
| 🔴 | descriptive | Channel statistics | date | 0.337 | 0.0001 |
| 🔴 | descriptive | Frozen Mantis, exact PCA | temperature | 0.352 | 0.0001 |
| 🟡 | descriptive | Frozen Mantis, exact PCA | time of day | 0.506 | 0.5692 |
| 🔴 | descriptive | Frozen Mantis, exact PCA | date | 0.349 | 0.0001 |

Only the primary row decides. The other p-values are not corrected for multiple testing.

## Could the primary test have noticed an effect?

Planted effect: a share of errors redirected to one of the 5 most similar trips. The 0% row is the false-alarm rate.

| Errors redirected | Detected |
|--:|--:|
| 0% | 4% |
| 10% | 38% |
| 20% | 86% |
| 30% | 100% |
