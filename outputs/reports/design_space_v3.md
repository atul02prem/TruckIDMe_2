# Design space v3 — Mantis, redesigned

**Status: COMPLETE (2026-12-25).** Stages run as exp17–exp25. Chosen configuration: current
input method, 89.6 s, self-ensembling (256/512/768/1024), block 1 `mean_token`, PCA 300 + LDA.
Final (outer quarters): 53.4% closed set, driver AUROC 0.702 ± 0.074 (`experiments/exp25_final/`).

**Follow-ups (2026-12-28/29).**
- exp26 (PCA in the stranger recipe), exp27 (second pass), exp29 (shrinkage read-outs) and exp30 (input length) changed nothing. The configuration is stable.
- 🟡 exp28 (strictly nested): one choice pooled across the outer folds was about 3 points optimistic. The honest estimate of the procedure is **50.4% (95%: 44.6–55.9), AUROC 0.690**.

| Stage | Experiment | Choice | Changed |
|---|---|---|---|
| 1b gate | exp17 | grid passes; SPN 3226 excluded | — |
| 0b gap | exp18 | 1 window | no |
| 1 grid | exp19 | current method | no |
| 2 window | exp20 | 89.6 s | no |
| 3 input view | exp21 | self-ensembling | yes |
| 4 block × token | exp22 | block 1 `mean_token` | no |
| 5 read-out | exp23 | PCA + LDA | no |
| 5b PCA size | exp24 | 300 | yes |
Scope: Mantis only. Channel ablation, other encoders (Saturn, MOMENT) and baselines are
deferred until this design is complete. Builds on `design_space_final.md`, whose results
stay valid for the old pipeline.

Legend: 🔒 fixed by protocol · 🧪 chosen on inner validation · 🚦 gate (pass/fail before
any accuracy is seen) · 📊 reported, chooses nothing

## Pipeline and where each experiment sits

```mermaid
flowchart TD
    RAW["Raw CSVs<br/>49 drivers, native-rate CAN"]
    PROC["Processed<br/>46 drivers · 50 audited channels · native rates (1–50 Hz)"]

    subgraph S1["Stage 1 · Time grid 🧪"]
        G_A["A · current<br/>each channel np.interp'd straight to 512 points per window"]
        G_B["B · 10 Hz grid<br/>100 ms mean (fast channels) · zero-order hold (step) · linear (slow continuous)"]
    end

    QC["Stage 1b · Resampling gate 🚦<br/>per channel: variance, power &lt;1 Hz, aliasing, quantiles,<br/>step values, event timing, alignment, gaps"]

    W["Stage 2 · Window length 🧪<br/>B: 51.2 / 89.6 / 102.4 / 128 s → 512 / 896 / 1,024 / 1,280 samples<br/>A: the same durations, resampled to 512"]

    SPLIT["Stage 0 · Evaluation protocol 🔒<br/>outer: 4 time quarters, test each once, 1-window gap each side<br/>inner: the 3 training quarters rotated the same way<br/>open set: 5 partitions × 36 enrolled / 10 strangers"]
    GAP["Stage 0b · Gap check 🚦<br/>gap 0 / 1 / 2 / 3 windows, inner only"]

    VIEW["Stage 3 · Input view 🧪<br/>512 · 1024 · self-ensembling (official sizes)"]

    subgraph MAN["Stage 4 · Mantis-8M, frozen 🧪"]
        TOK["token generator → 32 patches"]
        BLK["read-out block 1–6"]
        OUT["output token: mean / cls / combined"]
        TOK --> BLK --> OUT
    end

    CAT["50 channels × embedding, joined"]

    RO["Stage 5 · Read-out 🧪<br/>PCA-200 + LDA (reference) · shrinkage LDA, no PCA<br/>logistic regression (C tuned) · metric-learning head"]

    subgraph RES["Results on outer test quarters 📊"]
        CS["Closed set: which of 46"]
        OS["Open set: driver AUROC · strict gate · detect-and-name"]
        TR["Trip link (exp11 test) · random-weight control"]
    end


    RAW --> PROC --> S1
    G_B --> QC
    G_A --> W
    QC --> W
    W --> SPLIT --> GAP --> VIEW --> MAN --> CAT --> RO --> RES
```

## Stage 0 — Evaluation protocol 🔒 (fixed before anything else)

| Item | Rule |
|---|---|
| Outer split | Each driver's windows in time order, cut into 4 quarters. Each quarter is the test set once; train on the other three. One window dropped on each side of the test quarter. |
| Inner split | Inside the three training quarters, the same rotation (3 inner folds, same gaps). Every choice in Stages 1–5 is made here. |
| Reported number | Mean over the 4 outer test quarters; each window is tested once. Validation numbers are never reported as results. |
| Adopting a change | Beats the current option by ≥ 2 points of inner accuracy on average **and** in ≥ 8 of the 12 inner folds, pooled over all 4 outer folds (`time_folds.adopt`; an earlier draft of this line said "2 of 3", which is not what was run). Otherwise keep the simpler / earlier option. 🟡 Pooling means one choice is made for all four outer folds, so each outer test quarter's windows sat in the inner folds of the *other* outer folds and helped make the choice it was then tested with. A strict nested design chooses separately per outer fold; see the per-fold replay note in exp27's README. |
| Order | Stages 1 → 5, one at a time; the winner is carried forward. Not a full grid, which would make the winner partly luck. |
| PCA | Exact (seed-free) wherever PCA is used. |
| Every result also gets | Trip-link test (temperature, date), random-weight Mantis control, 95% intervals over drivers. |

**Stage 0b, gap check 🚦.** Inner accuracy with gaps of 0, 1, 2, 3 windows. If accuracy still
falls between 1 and 2 windows, the gap is raised before Stage 1.

## Stage 1 — Time grid 🧪, with resampling gate 🚦

| Option | What it does |
|---|---|
| A (current) | Each channel's native samples in the window, `np.interp` to 512 points. Fast channels are point-sampled, slow ones stretched. |
| B (10 Hz grid) | One 10 Hz grid for all channels: mean of each 100 ms for channels faster than 10 Hz; zero-order hold for step channels; linear interpolation for slower continuous channels. |

Justification for 10 Hz: driver control is far below 5 Hz (gas pedal < 0.94 Hz, Feng et al.
2016; closed-loop limb control ≈ 2 Hz, ballistic 4–6 Hz, Neilson 1972;
`literature_temporal_aggregation.md`).

**Gate 1b, before any accuracy (B only).** Native against 10 Hz, per channel and driver:

| Check | Limit (proposed) |
|---|---|
| Variance retained | ≥ 0.95 |
| Power below 1 Hz retained | ≥ 0.98 |
| Power aliased from above 5 Hz | ≤ 2% of total |
| Quantile error (1st to 99th) | ≤ 1% of the channel's range |
| Invented values, step channels | 0 |
| Event timing error | ≤ 1 bin (100 ms) |
| Cross-channel lag | 0 bins |
| Filled stretches | flagged if > 1 s |

Effect sizes against fixed limits, not significance tests: with hundreds of thousands of
dependent samples, every difference would be "significant". 🔴 channels are fixed or
excluded before any accuracy is seen. Builds on `resampling_distortion.md` and
`aggregation_validity_50ch.md`.

## Stage 2 — Window length 🧪

51.2 / 89.6 / 102.4 / 128 s. On the 10 Hz grid these are exactly 512 / 896 / 1,024 / 1,280
samples, all divisible by 32, so Mantis needs no second resampling. Longer windows mean
fewer training windows per driver (about 33 / 19 / 16 / 13).

## Stage 3 — Input view 🧪

| Option | Steps per patch |
|---|---|
| Resampled to 512 (reference) | 16 |
| Resampled to 1024 | 32 |
| Self-ensembling: 256, 512, 768, 1024 joined (official notebook) | several |

**Changed 2026-12-25, before any Stage 3 result:** "native length" needed the 10 Hz grid,
which Stage 1 (exp19) did not adopt. Replaced by "resampled to 1024", which keeps nearly all
real samples of a 90 s window (user's request).

## Stage 4 — Mantis read-out 🧪

Blocks 1–6 × output token (mean / cls / combined). Chosen jointly, 18 options.

## Stage 5 — Read-out 🧪

| Option | Why |
|---|---|
| PCA-200 + LDA (reference) | current |
| Shrinkage LDA (Ledoit–Wolf), no PCA | same model, no arbitrary PCA size; adapts to any embedding size |
| Logistic regression, `C` tuned on inner folds | never tuned before |
| Metric-learning head (SupCon or prototypes), strongly regularised | DriveDNA's best approach; exp04's attention heads (11%) warn it may overfit |

The open-set score follows the chosen projection (LDA family), as before.

## Stage 5b — PCA size 🧪 (added 2026-12-25, after Stage 5, before any 5b result)

Stage 5 showed that cutting to 200 principal components is what makes the read-out work
(alternatives without the cut lost 11–19 points). So the size is tested like any other choice:
50, 100, 300 and 400 against 200, same rule; the highest passing mean wins, otherwise 200 stays.

## Final run

Outer test quarters, read once, with the chosen configuration: closed set (46-way), open set
(five 36 / 10 partitions, pre-registered recipe), strict gate, trip-link test, random-weight
Mantis control.

## Deferred

Channel ablation, Saturn / MOMENT / fusion (exp14, written, not run), baselines
(channel statistics, MiniROCKET, catch22), enrollment of new drivers, LoRA.

**Fine-tuning: out of scope (user decision, 2026-12-25).** About 19 training windows per
driver are too few to train all 8.1M weights; earlier fine-tuning (exp04–exp08) did not
beat the frozen encoder. The redesign is frozen-encoder only.
