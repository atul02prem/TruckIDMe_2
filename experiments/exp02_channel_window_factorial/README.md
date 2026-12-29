# exp02 — channel set × window length × model, factorial

## Objective

Two questions, measured together because they interact:

1. **What did the 49-SPN exclusion decision cost?** Arm A is the 62-channel audited
   set behind every published number in this project; arm B removes the 9 signals
   added by `outputs/reports/signal_exclusion_decisions.md`. A → B is the
   before/after the dimensionality-change SOP requires before `src/config.py` is
   touched.

2. **Which window length?** `RESIZE_STEPS = 512` is fixed, so **window length sets
   the grid rate**. A 120 s window resamples to 4.27 Hz, which discards 92% of the
   samples from the 50 Hz behavioural channels (pedal, torque). Shorter windows buy
   temporal detail and pay in context.

Arm C is the conservative floor: only signals a human physically actuates. Whatever
it scores cannot be attacked as a trip artifact.

## Hypotheses

- **A → B is small.** The 9 new exclusions are mostly low-η² signals cut on
  mechanism, not on separability, so the control should barely move. A large drop
  would mean the published 38.2% leaned on them.
- **B → C is large.** `window_config_sweep.md` already measured an 8-channel
  behavioural set at 11.3% against 62 audited at 38.2%. If that 27-point gap
  survives here, the open question is whether it is information or residual leakage.
- **Shorter windows help.** Untested. The grid rate rises from 4.27 Hz to 17.07 Hz
  across the sweep.

## Arms

| Arm | Channels | Features | Definition |
|---|--:|--:|---|
| `A_audited` | 62 | 558 | `AUDITED_CHANNEL_SPNS` — the control |
| `B_decision` | 53 | 477 | arm A minus `515, 2978, 3229, 3230, 3231, 3232, 3239, 4154, 5015` |
| `C_actuated` | 11 | 99 | `91, 117, 118, 512, 523, 524, 574, 1087, 1088, 2945, 7319` |

Nested `C ⊂ B ⊂ A`, asserted at runtime by `channel_sets()`.

**Arm C is driver actuation only** — accelerator pedal, brake pressures, service
brake circuits, gear, shift-in-process, shift console, cruise set speed. Note this
is *not* `BEHAVIOURAL_8_SPNS`, which mixes actuation (91, 512) with consequences of
driving (84 wheel speed, 190 engine speed, 92 load, 132 air flow, 183 fuel rate,
513 actual torque).

**Caveat on arm C:** four of its channels are brake pressures sampled at ~0.93–1.0 Hz.
At a 30 s window those give ~28 samples resampled to 512 points — an **18×
upsample**, so most of what the model reads on those channels is interpolation. If
arm C underperforms, this is a candidate reason distinct from "actuation carries no
information."

## Data lineage (dimensions at each stage)

| Stage | What | Shape |
|---|---|---|
| `data/raw_data/` | 49 driver CSVs, native-rate CAN + Time + GPS + VBOX + Empatica | 18 GB, ~250k × 306 |
| `data/processed_data/` | VBOX/Empatica/id dropped, `EXCLUDE_SPNS` (40) dropped | 49 files, 6.7 GB, 62 CAN channels |
| driver filter | `EXCLUDE_DRIVERS` removed | **46 usable drivers** |
| windowing | non-overlapping `window_seconds`, anchored at each driver's `canloggerTime` min, trailing partial dropped, window void if any channel has < `MIN_SAMPLES_PER_WINDOW` (10) | ~21 windows/driver at 120 s, more at shorter windows |
| resample | `np.interp` onto `RESIZE_STEPS = 512` per channel | `(n_windows, 62, 512)` |
| channel subset | columns selected per arm from the **same** tensor | `(n_windows, {62,53,11}, 512)` |
| aggregates | 9 per channel: `mean, median, std, min, max, p10, p90, dmean, dstd` | `(n_windows, {558,477,99})` |
| split | per-driver chronological 70% train / 5% discarded gap / 25% test | train ≈ 0.70n, test ≈ 0.25n |
| model | RandomForest (500 trees) and HistGradientBoosting | 46 classes, floor 2.17% |

**One tensor build per window length.** Arms B and C take column subsets of arm A's
tensor, so every arm at a given window is scored on *identical windows* and the only
variable is which channels the model sees.

The cost of that choice, and why it is still right: `build_driver_windows` voids a
window if **any** requested channel is under the sample minimum, so a smaller arm
built standalone survives more windows. Subsetting holds the window set fixed —
which is what isolates the channel variable — but means arm C is scored on arm A's
windows rather than the larger set it would have in deployment. `results.md`
reports both counts and their ratio, plus the single channel that voids the most
windows.

## Pinned for reproduction

- **`EXCLUDE_SPNS`**: the audited **40**-SPN list as committed (`src/config.py`).
  `processed_data` was built with it, so arm A is reproducible after `config.py` is
  later updated to 49 — the 9 new exclusions are named in `run.py` as
  `NEWLY_EXCLUDED` rather than imported, deliberately, so the control survives that
  change.
- **`EXCLUDE_DRIVERS`**: `G1S04` (low CAN rate), `G1S10/11/12` (canloggerTime stuck
  at the 2022-05-01 default) → 46 usable.
- **Source**: `data/processed_data/` only. This experiment builds its own tensors;
  it does not read `data/interim_data/` or any shared master timeline.
- **Split**: `src.models.splits.split_by_driver` — chronological within each driver,
  `TRAIN_END = 0.70`, `TEST_START = 0.75`, so the 5% between is discarded. Verified
  that the gap is genuinely dropped rather than merely declared.
- **Seed**: `SEED = 42` for both models.
- **Models**: `RandomForestClassifier(n_estimators=500, n_jobs=-1)`,
  `HistGradientBoostingClassifier()` at sklearn defaults.
- **Metrics**: top-1, top-5, and **pooled** — one decision per driver from all of
  their test windows, which is the deployment question.

## Null / completeness check

`null_report` is written to `qc/` for each arm's aggregate matrix at its first
window length (`qc/features_<arm>_<window>s.*`). Aggregates are computed over
resampled windows that are void unless every channel meets the sample minimum, so
NaNs should be absent; the check exists to make a silent regression visible.

## Commands

```bash
python -m experiments.exp02_channel_window_factorial.run
```

Writes `results.md` and `cells.csv` in this folder, and null reports into `qc/`.

## Results

Pending — see `results.md` once the run completes.
