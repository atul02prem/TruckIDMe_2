# exp27 — second pass over design_space_v3

**Design axis:** `design_space_v3.md`, all stages again. The first pass (exp19–exp24) chose one
stage at a time, so each choice was made under the settings of the stages *before* it. This pass
re-tests each earlier choice under the **final** settings, to see whether any of them changes.
That is coordinate descent: repeat until a full pass changes nothing.

## Starting configuration (the first pass's result, exp25)

option A input · 89.6 s · self-ensembling 256/512/768/1,024 · block 1 `mean_token` · exact
PCA 300 + LDA · nearest driver mean.

## Stages in this pass (in order, each change carried forward at once)

| Stage | Candidates against the current setting | Notes |
|---|---|---|
| 1 · input | option B, the 10 Hz grid, self-ensembled | same windows as A |
| 2 · window length | 51.2 / 102.4 / 128 s, self-ensembled | each length has its own windows |
| 3 · input view | 512 only, 1,024 only | slices of the same embeddings |
| 4 · block × token | blocks 1–6 × `mean` / `cls` / `combined`, 17 candidates | |
| 5 · read-out | not re-run (see below) | |
| 5b · PCA size | 50 / 100 / 200 / 400, **only if stages 1–4 changed anything** | it was the last stage, so it is already conditional on the rest |

**Stage 5 is not re-run, for a logical reason.** In exp23 the alternatives scored
23–30% against 41.9% for PCA-200 + LDA. None of them use the PCA size, and the reference has since
risen to 45.1%. Re-running them cannot change the choice. If stages 1–4 change, Stage 5 is
re-run in the next pass.

## Rule (fixed before any result)

- **Naming** decides every stage, as in the first pass: inner accuracy at least **+2 points** on
  average **and** higher in at least **8 of 12** inner folds (`time_folds.adopt`). If several
  candidates pass, the one with the highest mean wins.
- **Strangers get their own read-out block and token (Stage 4 only).** The same rule, applied to
  inner driver AUROC with the exp25 recipe (+0.02 AUROC, 8 of 12 folds). 5 partitions of 36 / 10,
  seed 42, averaged per fold, as in exp26. The encoder input (stages 1–3) stays shared and is
  chosen by naming. Inner AUROC is still reported for every candidate, for information.
- **Stopping rule:**
  - If this pass adopts nothing, the configuration is stable. Stop, and exp25's 53.4% / 0.702
    stand: no new outer read.
  - If it adopts something, re-run 5b, then run a third pass with the same rule.
  - The third pass is the last whatever happens. Anything it changes is adopted but marked
    unstable.
  - A changed configuration gets one new outer read. It is reported as a **second look** at the
    outer quarters, next to exp25, never replacing it.

## Checks

- The reference rebuilt here must reproduce exp23's cached features: `mean_token`, all four sizes.
- The reference's inner scores must reproduce exp24's PCA-300 scores.

## Data lineage (dimensions)

| Stage | Shape |
|---|---|
| processed CSVs | 46 drivers, 49 channels at native rates |
| option A windows, 89.6 s, per size | 1,415 × 49 × {256, 512, 768, 1,024} |
| option B windows (10 Hz grid, exp17) | same windows and shapes |
| other lengths (51.2 / 102.4 / 128 s) | about 2,480 / 1,240 / 990 windows × 49 × each size |
| encoder output, one block, `combined`, per size | windows × 49 × 512 |
| features: `mean_token`, 4 sizes | windows × 50,176 (`combined`: × 100,352) |
| after PCA 300 → LDA | windows × 45 |

Windows are rebuilt from the processed CSVs, or read from exp17's grid for option B, with the
exp19 / exp20 builders. Every window is checked to be finite, as in exp22.

## Command

```bash
python -u -m experiments.exp27_second_pass.run
```

Embeddings are cached in `data/interim_data/exp27/`, and stage results in `cells/`, so a stopped
run can resume.

## Per-fold replay of the first pass (`per_fold_replay.py`, saved scores only)

In the first pass, each stage made **one** choice from all 12 inner folds, pooled across the 4
outer folds. That means each outer test quarter's windows sat in the inner folds of the other
three outer folds, and helped make the choice that quarter was later tested with. A strict nested
design chooses inside each outer fold, from its own 3 inner folds only. Replaying the rule that
way (+2 points, 2 of 3 folds) on the saved scores:

| Stage | Pooled choice | Per outer fold (test quarter Q1 / Q2 / Q3 / Q4) |
|---|---|---|
| 1 · input | A | A / **B** / A / A |
| 2 · window | 89.6 s | 89.6 / **128** / 89.6 / 89.6 s |
| 3 · view | self-ensembling | self-ens. / **1,024** / **512** / **1,024** |
| 4 · block × token | block 1 `mean` | block 1 `mean` in all four |
| 5 · read-out | PCA + LDA | PCA + LDA in all four |
| 5b · PCA | 300 | 300 / 300 / **400** / 300 |

- 🟡 Stages 1–3 and 5b are **not stable within single outer folds**. Three folds are a noisy
  basis for a choice, and the pooled choice hides that.
- The replay is only approximate: once a fold leaves the pooled path (e.g. Q2 picking B), its
  later stages were never scored.
- An exact strictly nested estimate needs its own run.

## Results (run 2026-12-28/29, `results.md`)

| Stage | Best alternative for naming | Naming vs current | Outcome |
|---|---|--:|---|
| 1 · input | 10 Hz grid (B) | +0.5, 5 of 12 | A stays |
| 2 · window | 102.4 s | −2.0, 0 of 12 | 89.6 s stays |
| 3 · view | 1,024 only | +0.0, 4 of 12 | self-ensembling stays |
| 4 · block × token | block 1 `combined` | −1.8, 1 of 12 | block 1 `mean_token` stays |

- 🟢 **Nothing changed: the configuration is stable.** Per the stopping rule there is no third
  pass and no new outer read, so exp25's 53.4% / 0.702 stand.
- **Strangers' read-out:** no block or token beats block 1 `mean_token` on inner AUROC; deeper
  blocks are worse for strangers too. Strangers keep the shared read-out.
- 🟡 **Window length splits the two tasks.** For strangers, 51.2 s (+0.037 AUROC, 10 of 12) and
  102.4 s (+0.030, 8 of 12) both meet the rule, while both are worse for naming (−4.5 and
  −2.0 points). By the pre-registered rule the window is shared and chosen by naming, so this
  is **not adopted**. It is recorded as an open question: the two tasks may want different
  windows.
