# exp09 — level features on the best frozen setup

## Objective

Does appending each window's per-channel mean and standard deviation ("level")
to the frozen embedding improve driver identification, now that the frozen
configuration is block 1, `mean_token`? exp04 found no effect (LDA
28.7 → 29.0%), but on a configuration since replaced (block index 2,
`cls_token`, 51.2 s).

## Why exp04's null may not transfer

1. **PCA before LDA can discard the level columns.** The closed-set read-out
   reduces 12,900 standardised columns to 200 principal components before LDA.
   The 100 level columns are under 1% of the total variance, so an unsupervised
   PCA may drop them. The open-set LDA has no PCA step.
2. **Mantis already sees level.** exp04 assumed the encoder sees shape only,
   because it z-scores each window. But the token generator also encodes every
   patch's **raw** mean and std (`TokenGeneratorUnit.forward`, the statistics are
   taken before `ts_scaler`). The toggle adds the per-window version of
   information the embedding already holds per patch, so a small effect is the
   expected outcome.

`level_only` is reported as a diagnostic. If the 100 numbers identify drivers
well on their own but `plus_level` adds nothing, reason 1 is the likely cause.

## Pre-registered rule (fixed before any result)

- **Decides:** 46-way closed set, LDA + centroid, **inner validation**.
- **Adopt `plus_level` only if** it beats `plain` by **≥ 2pp at ≥ 3 of 4
  windows**, the margin and rule exp08 used for the read-out block.
- **Open set** (inner driver AUROC, five partitions) is reported and does not
  decide.
- **Test** is scored only if the rule is met, at 90 s, against the headline
  (44.9% / 0.717). `--step test` refuses otherwise.
- **Leakage screen:** η² of each level feature is reported, flagged 🔴/🟡/🟢. A
  window mean carries trip-level offsets, so a gain resting on high-η²
  features would need the signal audit before it counts.

## Data lineage (dimensions at each stage)

| Stage | What | Shape (90 s) |
|---|---|---|
| window tensor | `src/features/build_tensors.py`, 50 channels, `np.interp` to 512 points | (1,290, 50, 512) |
| frozen embedding | `src/features/build_embeddings.py`, block index 0, `mean_token` | (1,290, 12,800) |
| level features | `exp04 run.level_features`: per-channel mean, then per-channel std, of the 512-point window | (1,290, 100) |
| `plain` | embedding | (1,290, 12,800) |
| `plus_level` | embedding ‖ level | (1,290, 12,900) |
| `level_only` | level | (1,290, 100) |
| closed set | `src/models/readouts.py`: standardise → PCA 200 → LDA → nearest mean | 46 classes |
| open set | `src/models/open_set.py`, pre-registered scoring (D12) | 36 known / 10 unknown × 5 |

Windows at the four lengths: n = 3,876 / 2,267 / 1,290 / 964 (30 / 51.2 / 90 /
120 s).

**Completeness checks** (in `load_inputs`, raise on failure): the embedding and
tensor rows match in driver and start time, and every level feature is finite.

## Pinned

| | |
|---|---|
| drivers | 46 (G1S04, G1S10/11/12 excluded) |
| channels | the audited 50 (`DECISIONS.md` S1, S3) |
| split | per-driver chronological 70 / 5 / 25; inner validation splits the 70% again |
| partitions | 36 known / 10 unknown, group-stratified, seeds 42–46 |
| encoder | frozen Mantis-8M, nothing re-embedded |

## Commands

```bash
python -u -m experiments.exp09_level_features.run --step inner
python -u -m experiments.exp09_level_features.run --step test   # only if the rule is met
```

## Results

Inner validation only (`results.md`); the test split was not read. `plain`
reproduces exp08's block-1 layer-profile cells exactly at all four windows.

| 46-way inner LDA | 30 s | 51.2 s | 90 s | 120 s |
|---|--:|--:|--:|--:|
| `plain` (12,800) | 30.1% | 38.5% | 43.4% | 38.8% |
| `plus_level` (12,900) | 30.5% | 39.0% | 43.8% | 39.9% |
| `level_only` (100) | **36.0%** | **42.7%** | **50.4%** | **56.2%** |

- **Rule not met** (0 of 4 windows at ≥ 2pp): `plain` stays.
- **`level_only` beats the embedding at every window**, by 6–17pp, and its
  inner open-set AUROC is higher at 90 s and 120 s (0.651 / 0.719 against
  0.611 / 0.664).
- **Appending level adds ≤ 1.1pp** although level alone is stronger: consistent
  with the PCA-200 step drowning 100 columns among 12,900 (reason 1). Not yet
  proven; a block-weighted or level-first read-out would test it.
- **Not yet trustworthy as identity.** No level feature has trip-like η² (all
  < 0.36), but the strongest come from engine and aftertreatment state: DPF
  pressures (3251, 3610), NOx (3216, 3226), turbo actuator (641), EGR (27). Under
  one drive per driver these can track the truck's state on that day as much as
  the driver (C1). A per-family ablation (actuated vs engine vs aftertreatment)
  is required before this is reported as a finding.

### Family breakdown (`family_breakdown_inner.md`, `family_breakdown_test.md`)

Seven mechanism-based families, cited in `family_definitions.md`; reading
pre-registered on inner validation, test exploratory.

- **B (state) supported.** `state` (engine condition + aftertreatment, 9
  channels) alone: 23.6% vs 10.7% for size-matched random channels at 90 s
  (inner); dropping it from `level_only` costs 5.9–8.7pp (inner) and 4.3–10.4pp
  (test). The 3 aftertreatment channels alone score 2–3× random.
- **A (driving) not supported.** The 4 driver-request channels' levels are no
  better than random.
- **Largest single carrier: `engine_response`** (17 channels): dropping it costs
  15–24pp. Mixed by mechanism (load and fuel, but also engine-out NOx, EGR and
  air path).
- **Without `state`, level features fall to or below Mantis on test at 3 of 4
  windows** (90 s: 38.4% vs 44.9%), exploratory.
- Attribution, not proof: DPF pressure and outlet NOx also rise with exhaust
  flow, i.e. with load, so `state` is not purely the day. Mantis also sees
  these channels; slicing them out of its embedding is the matched comparison
  not yet run.
