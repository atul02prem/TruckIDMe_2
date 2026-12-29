# TruckIDMe — Research Plan & Methodology Log

Driver identification from J1939 CAN behaviour (ORNL dataset, 46 usable drivers,
2014 Kenworth T270). This document is the living methodology record — update it
as decisions are made.

## Core methodological principle

Two questions must be answered with **different tools** and never conflated:

| Question | Right tool | WRONG tool |
|---|---|---|
| **Integrity** — does a signal leak *trip* identity? | Physical reasoning + η² (between-driver / total variance) + per-driver separability | ❌ accuracy delta |
| **Contribution** — does a signal add *behavioural* power? | Ablation / feature importance (on already-cleared signals) | — |

**Why accuracy cannot gate leakage:** leaks are exactly the signals that inflate
accuracy (the leaky model hit 99.86%). Selecting features by "does accuracy go
up" systematically re-admits every leak. Integrity must be settled *before* any
accuracy-based selection.

Each driver drove **once**, so "genuine style" and "trip artifact" are entangled
for any single signal — that is why we lean on physical reasoning + η² for
integrity, not model performance.

## Stage 1 — Leakage elimination (do this FIRST, until satisfied)

Iterative audit loop; eliminate rather than add signals one at a time.

1. Exclude only the unambiguous leaks a priori: **η² ≥ 0.99** (cumulative
   counters, running averages, fuel/DEF levels). Also hold out, for reasons
   orthogonal to leakage: the 4 **bursty** signals (ffill-unreliable, ~92% null)
   and the 2 **protocol constants** (message counter/checksum, zero variance).
2. Regenerate the pipeline once with everything else re-introduced.
3. Train the baseline classifier; inspect the **top-20 feature importances**.
4. For each salient feature, check its signal's η² (already computed) and
   per-driver boxplot. **Any top feature with η² ≳ 0.9 is a trip artifact** →
   add its SPN to the exclusion list.
5. Retrain. Repeat 3–5 until every salient feature is (a) behaviourally
   interpretable and (b) low-η².
6. Record the converged exclusion list and the honest accuracy.

Narrative for the paper: *"We iteratively removed features the model relied upon
that per-driver separability analysis (η²) identified as trip artifacts, until
all salient features were behaviourally interpretable."*

## Stage 2 — Feature engineering (only AFTER Stage 1 converges)

- Richer per-sector aggregates (percentiles p10/p50/p90, first-difference
  "jerkiness") — add only if accuracy plateaus.
- Correlation / VIF pruning among the clean signal pool for parsimony.
- Model comparison (RF vs XGBoost), hyperparameter tuning.
- Cyberattack-window handling; ε sensitivity for sectorization.
- Per-group analysis (G1/G2/G3) — early finding: G3 hardest to separate.

## Pipeline order (scripts, run from project root with `python -m playground.<name>`)

1. `build_processed_data`     raw_data → processed_data (drops EXCLUDE_SPNS)
2. `assign_sectors`           processed GPS → interim_data (GPS + sector_id)
3. `build_master_timeline`    interim + processed CAN → 10 Hz master timeline
4. `build_feature_matrix`     master timelines → per-(driver,sector) features
5. `build_baseline_classifier` feature_matrix → 5-fold CV RF + report
   (audit loop touches only steps 1/3/4/5 — sector map is GPS-only, stable)

Sector map (`build_sector_map`, RDP ε=20 m → 32 waypoints) is GPS-only and
already fixed; it does not change when EXCLUDE_SPNS changes.

## Verification / diagnostic scripts (not in the main chain)

- `verify_canlogger_bridge`         canloggerTime ↔ CAN clock stability
- `verify_column_uniformity`        uniform 46-driver schema
- `inspect_window_alignment`        per-signal null fraction pre-ffill
- `inspect_discrete_signals`        discrete vs continuous classification
- `verification_of_excluded_spn`    η² per excluded SPN (leakage evidence)

## Status log

- Pipeline built end-to-end; leaky baseline (44 SPNs excluded) = 26.9% RF.
- η² verification of all 44 excluded SPNs complete
  (`excluded_spn_verification.md`): natural gap between η²=0.937 and 0.743.

### Fixed experiment parameters (all runs)

- **Stage-2 aggregates = 5**: mean, median, std, min, max (per CAN signal per
  sector). May reduce later; kept fixed at 5 for now so runs are comparable.
- Classifier: Random Forest, 300 trees, 5-fold CV stratified on driver, seed 42.
- Audit loop runs only `build_feature_matrix` + `build_baseline_classifier`
  (feature-stage EXCLUDE_SPNS filter; master timeline holds all 83 signals).

### Stage-1 audit log (5-aggregate series — restarted clean)

Earlier 4-aggregate runs (iter0 99.35%, iter1 70.59%) are superseded; restarting
with 5 aggregates for a consistent record.

- **Iter 0** — EXCLUDE_SPNS = 19 (η²≥0.99 leaks + 4 bursty + 2 protocol), all
  other signals in. 5 aggregates, 415 features. RF = **99.64% ± 0.39%** (leaky
  baseline). Top-17 = same trip artifacts (3721, 5466, 3031, 171, 1172). Adding
  `mean` vs the 4-agg run (99.35%) had negligible effect — leaks dominate.
- **Iter 1** — EXCLUDE_SPNS = 24 (cut the 5 η²≥0.9 leaks). 5 aggregates, 390
  features. RF = **74.18% ± 2.66%**. Top-19 = thermal/ambient/electrical STATE
  family (battery 168, barometric 108, ECU/oil/intake temps); first behavioural
  feature (2979 accel-rate-limit std) at rank 20. Per-group G1 0.847 > G2 0.713 >
  G3 0.678.
- **Iter 2** — EXCLUDE_SPNS = 40 (cut thermal/ambient/electrical-state family:
  12 temps + 108 barometric + 168 battery + 975/986 fans; pressures for
  brake/boost/fuel-rail retained). 5 aggregates, 310 features. RF = **29.27% ±
  1.44%** (13.5× the 2.17% random floor). **The thermal family was worth ~45 pp
  of leakage.** Top features now behavioural: throttle valve (51), accel-rate
  (2979), engine torque (3357/4154), air-flow (132), VGT (641). Remaining
  questionable signals (NOx 3216/3226, DPF ΔP 3251) all low-η² (0.05–0.24) — not
  leaks. Per-group G1 0.317, G2 0.329, G3 0.219 (G3 still lowest).
  **Stage 1 essentially converged** — dominant leaks gone, accuracy stable.
- **CONVERGENCE CHECK (feature_leakage_audit.md)** — η² computed per feature on
  the exact values the classifier consumes. **0 features ≥ 0.9; max η² = 0.468**
  (2978 parasitic losses). Top features all behavioural (throttle 51, pedal 91,
  torque 3357/512, air-flow 132, VGT 641, wheel speeds). **Stage 1 CONVERGED.**

## Stage-1 outcome (final)

- Final EXCLUDE_SPNS = 40 (cumulative counters, running averages, fuel/DEF
  levels, bursty, protocol, DPF-state, and the full thermal/ambient/electrical
  family). Honest leak-free RF baseline = **29.27% ± 1.44%** (13.5× random).
- Watch in Stage 2: 2978 parasitic losses (η²0.47, derived accessory/thermal —
  purity-cut candidate).

### Stage-2 log

- **9 aggregates** (added p10, p90, dmean, dstd) → 558 features. RF = **33.21% ±
  1.38%** (+3.9 pp over the 5-aggregate 29.27%). Leakage audit re-run: still
  CONVERGED (max η² 0.468, 0 ≥ 0.9) — new aggregates didn't leak. **Finding:
  jerkiness (dmean/dstd) dominates — ~13 of top-20 features. Driving smoothness
  (throttle/torque/load modulation rate) is the strongest fingerprint.**
  Per-group G1 0.345, G2 0.369, G3 0.261 (G3 still lowest). Modest overall lift
  → nearing the ceiling of per-sector + RF; next levers are model & evidence-
  pooling, not more aggregates.

- **Windowed feasibility sweep** (fixed-duration windows, not sectors) —
  accuracy vs window: 30s 42.0%, 60s 45.8%, 90s 47.1%, 120s 49.8% (all ~20× the
  2.2% random floor). **~50% top-1 from 2 min, 42% from 30 s, among 46 drivers.**
  Gentle slope → fingerprint appears within ~30 s. **Fixed windows beat
  route-sectors (49.8% vs 33.2%)** — uniform window size gives more stable
  features than variable-length sectors. Windowed approach is now the primary ID
  method; sectors retained for cyberattack/route analysis.
- **Top-k (confidence check)** — top-2 sits ~15pp above top-1 at every window
  (proves features work): 30s 42/57/77 (top1/2/5), 120s **50/65/83**. From 2 min:
  true driver in top-5 candidates 83% of the time; from 30s, 77%. Error is
  fine-grained confusion among a few similar drivers (top-5 ≫ top-1) → next
  levers are stronger model (XGBoost) + confusion-matrix analysis, not features.
- **Extended curve (30–300s)** — top-1 SATURATES by ~120s: 30→42, 60→46, 90→47,
  120→50, 180→51, 240→50, 300→51%. Flat past 2 min (240/300 within CV noise; std
  grows 2.4%→4.9% as windows/driver drop 23→9). **2 min = sweet spot: near-ceiling
  accuracy with stable estimates.** Ceiling (~50/65/83 top-1/2/5) is set by
  model+features, not data duration → raise it via model, not longer windows.
  Figure: outputs/figures/window_sweep_curve.png.

## Next Stage-2 levers

1. Final clean regen from raw with the 40-SPN list (hygiene — make processed/
   master physically match config, not just the feature-stage filter).
2. Correlation / VIF pruning (many correlated: NOx variants, torque variants).
3. Richer aggregates (percentiles, first-difference "jerkiness").
4. Model comparison (RF vs XGBoost) + hyperparameter tuning.
5. Cyberattack-window handling; per-group (G1/G2/G3) deep-dive.

## Experiments (experiments/ folder, per run-experiment skill)

- **exp01_slow_signals_only** — driver ID from 11 native ≤5 Hz signals only
  (brake/boost/fuel-rail/oil pressures + turbo), native windowing, no resampling,
  chronological split. Top-1 ~15–19% (7–9× random), ~43–47% top-5. Barely beats
  per-tick-all-62 (16.6%) → fast signals carry most of the fingerprint; a
  resampling-free set costs ~35 pp. See experiments/exp01_slow_signals_only/.
- **exp09_level_features** — per-window channel mean/std ("level", 100 features)
  appended to the best frozen setup (block 1, mean_token), inner validation.
  Rule not met (+0.4 to +1.1pp). But level alone beats the 12,800-dim embedding
  at every window (50.4% vs 43.4% at 90 s); strongest features are engine and
  aftertreatment state, so day-confound audit pending. See experiments/exp09_level_features/.
  Family breakdown: much of level_only's closed-set lead comes from engine-condition
  and aftertreatment channels (dropping them costs 4–10pp on test); without them
  level features fall to or below Mantis at 3 of 4 windows (exploratory).
- **exp10** (2026-11-21) frozen headline gate metrics: EER 0.338; at ~95% enrolled admitted, 80% of strangers admitted (honest threshold), 78% test-calibrated — no better than fine-tuned (82%). `experiments/exp10_frozen_operating_point/`
- **exp10 add-on** (2026-11-21) strict gate, best case: keeping all strangers out turns away 70% of enrolled drivers (58% at 1/10, 46% at 2/10 strangers admitted). `experiments/exp10_frozen_operating_point/strict_gate.md`
- **exp10 add-on** (2026-11-22) open-set identification end to end at the strictest gate (0 strangers in, best case): 30% admitted, 62% named by driver vote, 25% admitted **and** named. `experiments/exp10_frozen_operating_point/detect_and_name.md`
- **exp11_driver_or_trip** (2026-12-19) do wrong names fall on drivers with similar trips? Yes: frozen Mantis, outside temperature, closeness 0.343 (0.5 = no link), p = 0.0001; date the same, time of day no link; channel statistics lean on temperature more (0.239). Also found: closed-set accuracy moves with the PCA seed. `experiments/exp11_driver_or_trip/`
- **exp12_temperature_channels** (2026-12-19) six engine/exhaust channels (27, 103, 641, 3216, 3251, 3357) follow outside temperature. Removing them: frozen Mantis 43.5% → 32.7%, driver AUROC 0.717 → 0.581, far more than random removal; the trip link weakens only slightly (0.352 → 0.377, still p = 0.0008). `experiments/exp12_temperature_channels/`
- **exp13_temperature_correction** (2026-12-19) subtracting the linear effect of outside temperature from frozen Mantis: 42.0% / 0.682 against a shuffled-control median of 46.4% / 0.749. Verdict: partly trip. The temperature link remains (p = 0.0003), so the answer is partial. `experiments/exp13_temperature_correction/`
- **exp15_reverse_split** (2026-12-25) headline with the time split reversed (train last 70%, test first 25%): naming unchanged (43.5% → 42.9%, interval ±10), but driver AUROC 0.717 → 0.644, lower in all five partitions; strict gate 30.0% → 8.9%. `experiments/exp15_reverse_split/`
- **exp16_four_quarters** (2026-12-25) test on each quarter of the drive: frozen Mantis AUROC Q1 0.636, Q2 0.667, Q3 0.599, Q4 0.706 (mean 0.652); top-1 43.3 / 52.6 / 47.4 / 44.6%. Neither pre-registered reading met. The original split is the most favourable quarter for stranger detection. `experiments/exp16_four_quarters/`
- **exp17_grid_10hz** (2026-12-25) design_space_v3 Stage 1/1b: 10 Hz grid (100 ms mean for fast channels, linear for slow, zero-order hold for step) built for 46 drivers and checked with 8 fixed-limit checks. SPN 3226 excluded (sensor silent for minutes at drive start, DECISIONS.md S7); one method per channel; gate passes with 0 🔴 on 49 channels. `experiments/exp17_grid_10hz/`
- **exp18_gap_check** (2026-12-25) design_space_v3 Stage 0b: inner accuracy 37.4 / 35.9 / 35.4 / 34.4% at gaps of 0–3 windows (equal training size). Rule not met: gap stays 1 window. Accuracy falls slowly with time distance (gradual within-drive drift), not by adjacency. `experiments/exp18_gap_check/`
- **exp19_grid_choice** (2026-12-25) design_space_v3 Stage 1: current input (native → 512) 39.6% vs 10 Hz grid 40.2% on inner folds (+0.7 points, 7 of 12 folds). Rule not met: current method stays. `experiments/exp19_grid_choice/`
- **exp20_window_length** (2026-12-25) design_space_v3 Stage 2: inner accuracy 36.2 / 39.6 / 38.4 / 37.6% at 51.2 / 89.6 / 102.4 / 128 s. 89.6 s stays. `experiments/exp20_window_length/`
- **exp21_input_view** (2026-12-25) design_space_v3 Stage 3: inner accuracy 512 39.6%, 1024 41.7%, self-ensembling (256/512/768/1024) 41.9% (12 of 12 folds). Self-ensembling adopted; 1024 alone gives nearly all of the gain. `experiments/exp21_input_view/`
- **exp22_block_token** (2026-12-25) design_space_v3 Stage 4: block 1 `mean_token` 41.9% stays; accuracy falls with every block; `mean_token` > `combined` > `cls_token` at every block. `experiments/exp22_block_token/`
- **exp23_readout** (2026-12-25) design_space_v3 Stage 5: PCA-200 + LDA 41.9% beats shrinkage LDA (29.3%), logistic regression (28.4–30.3%) and a prototype head (23.1%) in all 12 folds. Truncation to 200 directions is the effective regulariser; PCA size tested next (Stage 5b). `experiments/exp23_readout/`
- **exp24_pca_size** (2026-12-25) design_space_v3 Stage 5b: 21.8 / 34.4 / 41.9 / 45.1 / 45.1% at 50–400 components; 300 adopted (12 of 12 folds over 200). `experiments/exp24_pca_size/`
- **exp25_final** (2026-12-25) design_space_v3 final run, outer quarters read once: frozen Mantis, 89.6 s, self-ensembling, block 1 `mean_token`, PCA 300 + LDA → **53.4%** closed set (95%: 47.7–58.9), driver AUROC **0.702 ± 0.074**, strict gate 27.1% admitted / 25.4% admitted and named. Starting point on the same protocol 46.2% / 0.674; random weights 34.8% / 0.593. Trip link unchanged (0.302). `experiments/exp25_final/`
- **exp26_stranger_pca** (2026-12-28) PCA size in the stranger recipe, inner folds; no size meets the rule (best PCA 300, +0.015 AUROC, 6 of 12 folds); reference recipe kept, outer 0.702 reproduced. `experiments/exp26_stranger_pca/`
- **exp27_second_pass** (2026-12-29) second pass of design_space_v3 under final settings, inner folds: nothing changes for naming (configuration stable, exp25 stands); strangers keep block 1 `mean_token`; 🟡 51.2 s / 102.4 s windows help strangers (+0.037 / +0.030 AUROC) but hurt naming, not adopted (shared window). Per-fold replay shows first-pass choices unstable within single outer folds. `experiments/exp27_second_pass/`
- **exp29_shrinkage_readout** (2026-12-29) Stage 5 follow-up, inner folds: PCA 300 + Ledoit–Wolf 30.6% and all-directions shrinkage with α tuned on accuracy (best α = 0.01, 43.5%) both lose to PCA 300 + LDA (45.1%); Ledoit–Wolf picks α ≈ 0.86, far too strong for naming. Reference kept, no outer read. `experiments/exp29_shrinkage_readout/`
- **exp28_strict_nested** (2026-12-29) whole procedure re-run inside each outer fold (3 inner folds, +2 points & 2 of 3), each fold's winner tested on its quarter: **50.4%** closed set (95%: 44.6–55.9), AUROC **0.690** ± 0.066, strict gate 22.2% / 20.0%, against pooled 53.4% / 0.702. Pooling was about 3 points optimistic. Folds agree on block 1 `mean_token` + PCA + LDA, disagree on input / view / PCA size. `experiments/exp28_strict_nested/`
- **exp30_input_length** (2026-12-29) Stage 3 follow-up, inner folds: 1,536 (+0.2) and 2,048 (+0.4) only tie self-ensembling; slow channels at native length (96 / 192) −3.5 in all 12 folds. Reference kept, no outer read. Length stops mattering past 1,024. `experiments/exp30_input_length/`
- **QC/verify_exclusions.py** (2026-12-29) all 57 exclusions re-measured from raw data: 50 🟢, 5 🟡, 1 🔴 (SPN 168), 1 ⚪ (G1S04, excluded upstream by ORNL). `outputs/reports/exclusions_audit.md`
- **exp31_thermal_attribution** (2026-12-29) the owed Experiment 2: + group 1c → frozen Mantis 53.4% → **92.6%** (trip link 0.302 → 0.205); + group 1d → +0.2 for Mantis, +17–22 for classical models. Exclusions unchanged; basis now measured (DECISIONS S8). `experiments/exp31_thermal_attribution/`
- **exp32_catch22_baseline** (2026-12-29) catch22 16.0% / catch24 25.4% (PCA + LDA; forest 18.9 / 23.9%), AUROC ≈ 0.52, on the exp25 protocol: frozen Mantis +28.0 points; even random-weight Mantis (34.8%) beats both. Level adds +9.5 to catch22, partly via the trip (link 0.417 → 0.344). `experiments/exp32_catch22_baseline/`
- **exp33_channel_statistics** (2026-12-29) channel mean + std per window (98), LDA, exp25 protocol: **50.5%** (43.6–57.4), AUROC 0.646, temperature link 0.270. Pre-set rule: Mantis +3.0 🟢; against Mantis's strictly nested 50.4% (channel statistics have nothing tuned) it is a tie. Mantis clearly better on strangers (0.702 vs 0.646); statistics lean more on the day. `experiments/exp33_channel_statistics/`
