# Open tasks

Updated 2026-12-19. Research questions live in `open_questions.md`; this is the to-do list.
🔴 needed for the paper · 🟡 worth doing · ⚪ later / optional

## Experiments

| | Task | Why | Status |
|---|---|---|---|
| 🔴 | **T1. Frozen model comparison:** Mantis, Saturn-10M, MOMENT, same windows, splits, read-out and exp11 trip test | Does the way a model is pre-trained change how much it reads the person or the trip? | Models confirmed by user 2026-12-19. Code in `experiments/exp14_three_encoders/`, not run |
| 🔴 | **T2. Random-weight control:** the same encoders with untrained, frozen weights | Shows what pre-training adds (arXiv 2610.30950). exp04 trained from scratch, which is a different control | Part of T1 |
| 🔴 | **T3. Fine-tuned 43.1% with exact PCA** | exp11 found the PCA seed moves accuracy; only the frozen arm was checked | Not started |
| 🟡 | **T9. Self-ensembling** (several input lengths + step-to-step change, joined) | Mantis paper's optional test-time step; not tried. Check the official code first | Not started |
| 🟡 | **T4. Enrollment test:** enroll 10 new drivers with 1.5 / 3 / 4.5 / 9 min, test on everything after minute 10.5 | Can a driver be added without retraining? Same drive only, so state the limit | Designed |
| 🟡 | **T5. Open-set enrollment:** enroll 5 of the 10, reject the other 5, over many random choices | Not found in DriveDNA | Designed, second half of T4 |
| ✅ | **T7. Reverse time split (exp15)** | Does the headline depend on testing the end of the drive? | Run 2026-12-25: naming holds; AUROC 0.717 → 0.644 |
| ✅ | **T8. Four-quarter time split (exp16)** | How much does each part of the drive change the result? | Run 2026-12-25: AUROC 0.60 to 0.71 by quarter, mean 0.652; no clear cause |
| ⚪ | **T6. LoRA on Mantis** | Not provided by the authors; about 160k trainable values at rank 8 | Optional |

Also open: Q4.2 to Q4.5 in `open_questions.md`.

## Models to review (details and links: `literature_jepa_tsfm.md`)

| | Model | Note |
|---|---|---|
| 🟢 | Saturn 1M / 10M / 20M | JEPA, sensor data, attention across channels, fits (50, 512) windows. Non-commercial licence, December 2026 preprint |
| 🟢 | MOMENT | Used frozen in DriveDNA (0.636). Masked reconstruction, so a third kind of pre-training |
| 🟡 | TimeJEPA-EBM | JEPA, 1.1M, one-person project, no paper yet |
| 🟡 | RetCast-JEPA | Forecasting only, no documented embeddings |
| 🔴 | CHARM, LeNEPA | No released weights found |
| 🔴 | TS-JEPA, HEPA | Trained per dataset |

## Writing

| | Task | Status |
|---|---|---|
| 🔴 | Decide how the thesis reports 44.9% (seed 42) against 43.5% (exact PCA), and whether to add the trip findings (exp11 to exp13) | Awaiting user: can the thesis still change? |
| 🔴 | Literature check before any "first" claim | Not started |
| 🔴 | Choose venue, set up paper repo | Not started |
| 🟡 | Thesis wording: "no vehicle data" → "no driving or CAN data" | Not started |
| 🟡 | `references.bib`: Kwak, Mantis, Gnassounou, DriveDNA entries | Not started |
