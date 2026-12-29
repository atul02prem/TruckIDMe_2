# Channel ablation — how much does the headline depend on which channels? (120s windows)

Expert aggregates + Random Forest, identical per-driver chronological split throughout. 46-way, random floor 2.2%.

| Channel set | Channels | Features | Top-1 | Top-2 | Top-5 | vs full set |
|---|---:|---:|---:|---:|---:|---:|
| all 62 audited channels | 62 | 558 | **35.9%** | 49.2% | 69.1% | +0.0% |
| minus 5 watch-listed channels | 57 | 513 | **33.2%** | 45.3% | 63.7% | -2.7% |
| only the 8 most direct actions | 8 | 72 | **16.8%** | 24.2% | 45.3% | -19.1% |

## Reading this

- Removing the five watch-listed channels (SPN 2978, SPN 515, SPN 3251, SPN 92, SPN 2432) changes top-1 by **-2.7%**. The headline therefore does not rest on the channels whose eta-squared was high enough to raise suspicion.
- Restricting to the eight most direct driver actions costs **-19.1%**, which is the cost of the interpretability that a small, purely behavioural channel set would buy.
