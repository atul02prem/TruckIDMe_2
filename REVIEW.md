# Review guide

Written for you coming back to this cold. Nothing here has been committed or
pushed — the `mvp` branch on GitHub still holds only the ten infrastructure
commits from earlier.

## Start here, in this order

1. **[RESULTS.md](RESULTS.md)** — what was found, with the caveats attached.
2. **[DECISIONS.md](DECISIONS.md)** — every judgement call I made alone, the
   bugs found, and the confound at the top (C1).
3. **[README.md](README.md)** — the auto-generated pipeline chart and stage
   status, which is what your professor asked to see.

Then, if you want the detail: [PROVENANCE.md](PROVENANCE.md) for how traceability
works, and the per-stage reports in [outputs/reports/](outputs/reports/).

## The five findings

| # | Finding | Where |
|---|---|---|
| 1 | **35.9% top-1 / 69.1% top-5** of 46 drivers, honest chronological split (16.5x random) | `baseline_window_rf.md` |
| 2 | **Channel breadth was the binding constraint** — 8 channels 16.8%, 62 channels 35.9% | `window_config_sweep.md`, `channel_ablation.md` |
| 3 | **Pre-training is worth +6 to +8 points** over the same architecture from scratch | `finetune_results.md` |
| 4 | **Open-set rejection is at chance** (AUROC 0.50–0.54) across five scoring rules, both representations, verified with synthetic controls | `open_set_results.md` |
| 5 | **No channel is a leak** (max η² 0.694) and removing all five watch-listed channels costs 2.7 points | `channel_eta2_audit.md`, `channel_ablation.md` |

## Six bugs found — four of them mine

| # | Bug | Whose |
|---|---|---|
| B1 | `get_sampling_rate_hz` commented out while still being called — `build_processed_data` could not run at all | inherited |
| B2 | Staleness reported "fresh" for a stage whose declared inputs had changed | mine |
| B3 | `MantisTrainer` ignores the channel adapter when predicting | library |
| B4 | A registry parameter was retyped as a literal, so config changes were invisible to staleness | mine |
| B5 | Fine-tuning was unseeded, so its numbers were not reproducible | mine |
| B6 | A sweep's two arms both read `MVP_CHANNEL_SPNS`, so redefining that symbol made the comparison compare nothing | mine |

B2 and B4 are the ones worth your attention: both made the provenance system
claim a stage was current when it was not, which is the one failure mode that
makes such a system worse than none. B6 is the one worth remembering: a re-run
destroyed the evidence behind a conclusion, and only an oddly symmetrical table
gave it away.

**Reproducibility check:** after fixing B6 the sweep reproduced its original
numbers exactly (8 channels 7.5 / 11.3 / 12.5%, 62 channels 32.7 / 38.2 / 33.9%),
and the seeded fine-tuning moved by about a point against the unseeded run.

## What I did not do

- **Did not commit or push** anything, as instructed.
- **Did not touch `PIPELINE.md`'s commented-out sections** (§3–11). That is your
  editorial call; it still hides the methodology from any reader.
- **Did not re-run the legacy sector path** (7 of 24 stages are 🟡; the other 17
  are 🟢). `build_sector_map`,
  `assign_sectors`, `build_master_timeline`, `build_feature_matrix`,
  `build_windowed_feature_matrix`, `build_pertick_baseline` and
  `run_window_sweep_chrono` show 🟡 stale. Three reasons, all documented in
  PROVENANCE.md defects 4–6: the MVP writes into the same directory they depend
  on; `build_sector_map` had failed before `folium` was installed; and two of
  them never had artifacts. The MVP path does not use any of them.
- **Did not rescue G1S10–12** (the deferred clock-corruption salvage that would
  take you from 46 to 49 drivers).
- **Did not render the decks to images** — no LibreOffice on this machine, so
  slide layout is unverified. Please open both decks once.

## Commit plan (not executed)

```bash
# 1 — the MVP pipeline itself
git add src/config.py src/features/build_windows.py src/models/ src/qc/verify_channel_eta2.py
git commit -m "feat(mvp): window tensor, Mantis embeddings, open-set evaluation and ablations"

# 2 — framework fixes found while running it
git add src/pipeline/
git commit -m "fix(pipeline): detect changed declarations, derive params from config"

# 3 — the inherited bug
git add src/data/build_processed_data.py
git commit -m "fix(data): restore get_sampling_rate_hz, which was commented out while still called"

# 4 — results and reasoning
git add RESULTS.md DECISIONS.md REVIEW.md PROVENANCE.md README.md outputs/reports/ outputs/figures/
git commit -m "docs(results): findings, decisions log and review guide"

# 5 — provenance manifests and decks
git add provenance/ scripts/ outputs/results_deck.pptx
git commit -m "chore(provenance): manifests for every stage run; results deck"

git push origin mvp
```

## If you want to re-run anything

```bash
conda activate truckidme
python -m src.pipeline status                     # what is fresh, stale, planned
python -m src.pipeline run <stage> --dry-run      # the plan, without executing
python scripts/check_results_consistency.py       # RESULTS.md vs the stage reports
```

The expensive stages are `build_windows` (95 s), `finetune_mantis` (~14 min) and
`window_config_sweep` (~15 min). Everything else is seconds.
