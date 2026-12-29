# Window length x channel count sweep (Random Forest probe)

Scored on an **inner validation split of the training windows**, so the reported test windows stay unseen. Nine aggregates per channel, 46-way, random floor 2.2%. `pooled` = one decision per driver from all of their validation windows (the deployment question).

| Channels | Window | Windows | Features | Val top-1 | Val top-5 | Val pooled |
|---|---:|---:|---:|---:|---:|---:|
| 8 behavioural | 51s | 2515 | 72 | **7.5%** | 32.5% | 21.7% |
| 8 behavioural | 120s | 1056 | 72 | **11.3%** | 39.7% | 21.7% |
| 8 behavioural | 180s | 698 | 72 | **12.5%** | 37.5% | 17.4% |
| 62 audited | 51s | 2276 | 558 | **32.7%** | 66.3% | 56.5% |
| 62 audited ✅ | 120s | 964 | 558 | **38.2%** | 70.2% | 56.5% |
| 62 audited | 180s | 642 | 558 | **33.9%** | 71.7% | 43.5% |

## Reading this

- best single-window configuration: **62 audited, 120s** at 38.2% top-1 (17.6x random)
- pooling a driver's windows lifts accuracy to **56.5%** in that configuration — the same model, asked the realistic question
- windows per driver shrink as the window grows, so long windows trade sample count against information per sample
