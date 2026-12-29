# exp33 — the channel-statistics baseline, rerun on the exp25 protocol

**Design axis:** baselines. On the old single forward split, the per-window channel mean and
standard deviation (exp09's `level_only` diagnostic, 100 features from 50 channels) scored
**48.8%** with LDA, against frozen Mantis's 44.9%. It was the one baseline ever to beat Mantis.
It was exploratory and never rerun on the current protocol. This reruns it like-for-like with
exp25.

## Settings

| Setting | Value |
|---|---|
| Windows | the same 1,415 option-A windows, 89.6 s, 49 channels (exp22 cache, 1,024 points) |
| Features | each channel's mean and standard deviation over the window: 98 (exp04 `level_features`, same as exp31's `window_stats`) |
| Read-out | exp25's: standardise → exact PCA → LDA → nearest driver mean. With 98 features PCA keeps every direction, so it is plain LDA, as in exp09 |
| Open set | exp25's stranger recipe, 5 partitions of 36 / 10, seed 42 |
| Trip link | exp11 closeness of wrong names to drive temperature and date |

**No choice is made on any fold.** The read-out has no free parameter at this size, so the outer
quarters are read once. The forest and boosting numbers for the same 98 features are already
measured in exp31 (18.0% and 20.7%) and are quoted, not rerun.

## Reading (fixed before any result)

- **Mantis earns its place** only if it beats channel statistics by **≥ 2 points** of closed-set
  accuracy (the exp32 threshold).
- Whatever the accuracy, if channel statistics' **trip link is stronger** (temperature closeness
  lower than Mantis's 0.302 by ≥ 0.02), their accuracy leans more on the day than Mantis's does.

## Data lineage (dimensions)

| Stage | Shape |
|---|---|
| windows (exp22 cache) | 1,415 × 49 × 1,024 |
| channel statistics | 1,415 × 98 |
| after LDA | 1,415 × 45 |

The windows are the checked exp22 cache. The features are means and standard deviations of
finite values, so no nulls can arise; this is asserted.

## Command

```bash
python -u -m experiments.exp33_channel_statistics.run
```

## Results (run 2026-12-29, `results.md`)

| | Channel statistics (98) | Frozen Mantis, pooled (exp25) | Frozen Mantis, strictly nested (exp28) |
|---|--:|--:|--:|
| Closed set | **50.5%** (43.6–57.4) | 53.4% (47.7–58.9) | 50.4% (44.6–55.9) |
| by quarter | 43.3 / **66.5** / 47.9 / 44.4% | 45.2 / 62.2 / 52.1 / 54.2% | 45.2 / 58.0 / 45.0 / 53.4% |
| Driver AUROC | 0.646 ± 0.083 | **0.702** ± 0.074 | 0.690 ± 0.066 |
| Strict gate, admitted | 23.1% | 27.1% | 22.2% |
| Temperature link | **0.270** | 0.302 | — |

Same 98 features with a random forest / boosting (exp31): 18.0% / 20.7%.

- **By the pre-set rule: 🟢 Mantis +3.0 points**, just over the 2-point threshold. But the two
  intervals overlap almost entirely, and channel statistics win quarter Q2 (66.5% against 62.2%).
- 🟡 **The fairer comparison is a tie.** Channel statistics involve **no choices at all**: no
  window, view, block, token or PCA size was tuned for them. So their 50.5% carries no selection
  optimism. Mantis's 53.4% does; exp28 measured it at about 3 points. Against Mantis's honest
  estimate of its whole procedure (50.4%), the gap is **0.1 points**. I set the rule against
  exp25 before seeing this result; that was the wrong comparator for a baseline with nothing to
  tune.
- 🟢 **Where Mantis is clearly better: strangers.** Driver AUROC 0.702 (0.690 nested) against
  0.646, and a higher strict gate pooled (27.1% against 23.1%).
- 🟡 **Channel statistics lean more on the day.** Their wrong names follow temperature more
  closely (0.270 against 0.302). Part of their accuracy is the trip, more so than for Mantis.
- **The read-out is most of the story for this baseline.** The same 98 numbers give 50.5% with
  LDA and 18–21% with tree ensembles. And catch24 (exp32), which *contains* these 98 numbers,
  scores only 25.4%: its 1,078 shape features dominate the 300 PCA directions and bury the means
  and standard deviations. More features hurt when there are about 20 windows per driver.
