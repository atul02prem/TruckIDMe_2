# exp10 — gate metrics for the frozen headline configuration

## Objective

The headline open-set result (frozen Mantis, block 1, `mean_token`, 90 s) is a
driver AUROC of 0.717: a *ranking* measure. A deployed system needs a
*threshold* that admits or turns away a driver. This experiment measures what
the frozen headline does at such a threshold. Until now operating points
existed only for the fine-tuned arm (exp08 round 3).

## What is measured

- Driver AUROC (reproduction check against 0.717), AUPR, equal error rate.
- At a threshold meant to admit 95% of enrolled drivers: the share of enrolled
  drivers and of strangers actually admitted on test, with the threshold set two
  ways:
  - **honest** — fixed on inner validation, without seeing test data;
  - **test-calibrated** — the 95th percentile of enrolled drivers' test scores,
    exactly as exp08 round 3 did for the fine-tuned arm, for comparison.

Nothing decides a choice here: this is a descriptive measurement of the
already-fixed headline configuration, so no pre-registered rule is needed.

## Data lineage (dimensions)

| Stage | What | Shape |
|---|---|---|
| frozen embeddings | `src/features/build_embeddings.py`, block index 0, `mean_token`, 90 s (loaded via `exp09 run.load_inputs`, which checks row alignment) | (1,290, 12,800) |
| partitions | `known_unknown_partitions`, seed 42, 5 × (36 enrolled / 10 strangers), stratified | — |
| split | per-driver chronological 70 / 5 / 25; inner split of the 70% for the honest threshold | — |
| scoring | pre-registered recipe (`exp08 round3.open_scores`): standardise → LDA → L2 + whiten → driver mean → 1 − cosine | one score per window |
| driver level | median of a driver's window scores | 36 + 10 per partition |

## Command

```bash
python -u -m experiments.exp10_frozen_operating_point.run
```

Writes `results.md` and `results.json` in this folder. CPU only.

## Results

Reproduction check passed (driver AUROC 0.717 ± 0.069). Full table in `results.md`.

| | Frozen (this run) | Fine-tuned (exp08 round 3) |
|---|--:|--:|
| Equal error rate | 0.338 ± 0.036 | 0.34 |
| Strangers admitted at ~95% enrolled, honest threshold | 80.0% ± 8.9 | — |
| Strangers admitted at ~95% enrolled, test-calibrated | 78.0% ± 7.5 | 82% |

- The frozen arm is **no better as a gate** than the fine-tuned one: at a threshold
  admitting ~95% of enrolled drivers, about 4 in 5 strangers are also admitted.
- Setting the threshold honestly, on inner validation, barely changes it
  (80% vs 78%; 93% of enrolled admitted instead of 95%), so the test-calibrated
  number was not materially optimistic.
- AUPR 0.458 against a chance level of 0.217: about twice chance.
- Reading: the representation ranks strangers above chance but does not
  separate them cleanly enough for individual accept/reject decisions.

### Add-on: the cost of a strict gate (`strict_gate.py`, `strict_gate.md`)

The reverse question: set the threshold so that 0, 1 or 2 of the 10 strangers
get in, and count how many enrolled drivers are turned away. The threshold is
placed just below the next stranger's score using the test strangers' own
scores, the best case for a strict gate.

| Strangers admitted | Enrolled admitted | Enrolled turned away |
|--:|--:|--:|
| 0 of 10 | 30.0% ± 11.2 | 70.0% |
| 1 of 10 | 41.7% ± 20.7 | 58.3% |
| 2 of 10 | 53.9% ± 13.2 | 46.1% |

- Keeping every stranger out turns away about 70% of enrolled drivers, even in
  the best case (58–86% across partitions).
- Admitting 2 of 10 strangers still turns away almost half of enrolled drivers.
- A first version placed the threshold at, not just below, the next stranger,
  which understated enrolled admission for 1 and 2 strangers; fixed before
  reporting.

### Add-on: open-set identification end to end (`detect_and_name.py`, `detect_and_name.md`)

Open-set identification is detection (is this an enrolled driver?) followed by
naming (which one?). This measures both at once at the strictest gate: 0 of 10
strangers admitted, threshold placed on the test strangers' scores (best case).
Names come from the closed-set read-out (PCA-200, LDA, nearest driver mean)
trained on the 36 enrolled drivers, by majority vote over each driver's test
windows (~11 min), because the gate also decides once per driver.

| Stage | Enrolled drivers |
|---|--:|
| Admitted (detection only) | 30.0% ± 11.2 |
| Named correctly (naming only, driver vote) | 62.2% ± 4.5 |
| Admitted **and** named correctly | 25.0% ± 9.9 |

- With no stranger admitted, only 1 enrolled driver in 4 is both let in and
  named correctly, even in the best case (11–39% across partitions).
- Higher than the 18.7% expected if detection and naming were independent:
  of the drivers admitted, about 83% are named correctly. The drivers that look
  most familiar to the gate are also the easiest to name.
- The 62.2% naming rate is per driver (majority vote over ~11 min), not the
  per-window 44.9%; the two must not be mixed.
- Command: `python -u -m experiments.exp10_frozen_operating_point.detect_and_name`
  (conda env `truckidme`, CPU). Log: `outputs/logs/exp10_detect_and_name.log`.
