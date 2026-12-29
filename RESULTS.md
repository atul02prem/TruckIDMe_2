# Results

What this project found, with every number traceable to a stage in
[`src/pipeline/registry.py`](src/pipeline/registry.py) and a manifest in
[`provenance/`](provenance/). Judgement calls are logged in
[`DECISIONS.md`](DECISIONS.md).

**Run-to-run noise.** One test window is 0.4 points of per-window accuracy and
one driver is 2.2 points of pooled accuracy; re-running the fine-tuning arms with
a fixed seed moved individual numbers by about a point. Differences below ~2
points are not findings.

**Setup.** 46 usable drivers of the ORNL Driver Identification Dataset (2014
Kenworth T270), 62 audited J1939 channels, 120-second non-overlapping windows
resampled to 512 steps, per-driver chronological split (train on the first 70%,
discard a 5% gap, test on the last 25%). Random floor for 46-way identification
is 2.2%.

---

## 1. Headline

| Question | Answer |
|---|---|
| Can a driver be identified from CAN behaviour? | **Yes — 35.9% top-1, 69.1% top-5 of 46 drivers** (16.5x random) with expert aggregates + Random Forest |
| Does the foundation model beat expert features? | **Per window, no** (30.9% fine-tuned vs 35.9%). **Pooled per driver it leads** (52.2% vs 43.5%), but that is ~4 drivers out of 46 |
| Is the pre-trained prior worth anything? | **Yes, +6 to +8 points** over the identical architecture trained from scratch (30.9% vs 23.0%) |
| Can the system reject a driver it never enrolled? | **No — AUROC 0.50–0.54** across five scoring rules and both representations, i.e. chance |
| What mattered most? | **Channel breadth** (8 → 62 channels: 16.8% → 35.9%), then **the classifier**, then the representation |

---

## 2. Closed-set identification (RQ1, RQ2)

Same windows, same split, only the representation differs
(`baseline_window_rf`, `embedding_separability`).

| Representation | Classifier / regime | Top-1 | Top-2 | Top-5 | Pooled per driver |
|---|---|---:|---:|---:|---:|
| **Expert aggregates (9 per channel)** | Random Forest, 500 trees | **35.9%** | 49.2% | 69.1% | 43.5% |
| Mantis, pre-trained | fine-tuned end to end | 30.9% | 43.0% | 59.4% | **52.2%** |
| Mantis, frozen | trained head (0.1 min) | 25.0% | 38.3% | 59.4% | 43.5% |
| Mantis, random init | trained from scratch | 23.0% | 33.6% | 52.7% | 45.7% |
| Mantis, frozen | nearest centroid | 14.8% | 24.6% | 44.9% | — |
| Mantis, frozen | 1-NN | 14.1% | — | — | — |

Per-group accuracy for the Random Forest: G1 30.4%, G2 37.8%, G3 38.1% — so **G3
is no longer the hardest group**, reversing the earlier sector-based finding.

**Four readings, in order of importance.**

1. **The classifier mattered more than the representation.** The same frozen
   embeddings give 14.8% under nearest-centroid and **25.0% under a trained
   head** — a 10-point swing with no change to the features. Our first reading
   ("frozen features are weak") was partly an artefact of pairing them with the
   weakest available classifier.
2. **Pre-training is worth +7.8 points** (30.9% fine-tuned vs 23.0% from
   scratch; identical architecture, schedule, split and seed). That is the clean
   answer to RQ2. An earlier unseeded run of the same three arms gave +5.9
   points, so read the effect as **+6 to +8 points** — larger than the +0.3 to +5
   the EEG study measured, and the clearest positive result for the hypothesis
   in this project.
3. **Expert features win per window** (35.9% vs 30.9%) and lose on the pooled
   metric (43.5% vs 52.2%). With 46 drivers each one is worth 2.2 points of
   pooled accuracy, so the pooled gap is about four drivers — suggestive, not
   decisive.
4. **Pooling is the metric that matters for deployment.** A fleet identifies a
   driver over minutes of driving, not from one 2-minute window, and every method
   gains 14–25 points under pooling.

**Answer to RQ2.** The strong version of the hypothesis — a foundation model
clearly beating hand-engineered features under data scarcity — is **not
supported**. The weak version — that a generic temporal prior helps — is, and
robustly: +6 to +8 points over the same network trained from scratch. This matches the surveyed
evidence: frozen features underperformed on EEG and gas-sensor data, fine-tuning
was necessary in both, and hand-crafted Catch22 features beat two of four
foundation models in the Mantis authors' own benchmark.

**Training cost, for the record:** frozen-plus-head took **0.1 minutes** against
4.5 for the two trained-encoder arms.

### A caution about the encoder read-out

The read-out configuration was selected on inner validation
(`select_encoder_config`), which preferred layer 2 with `cls` tokens (21.3%
validation top-1) over the Mantis paper's recommended `combined` tokens (16.9%).
On the **test** windows the ordering reversed: `combined` gave 33.6% fine-tuned
top-1 against 30.9% for `cls`. Both numbers are reported here rather than
quietly keeping the better one, because selecting on test would invalidate the
whole protocol. The practical conclusion is that read-out differences of this
size are **inside the noise** on 256 test windows and should not be presented as
findings either way.

## 3. Open-set rejection (RQ3)

36 known / 10 unknown drivers, 5 partitions stratified by awareness group.
Prototypes are built from each known driver's early windows; all queries are late
windows. Features standardised and PCA-reduced to 50 components, fitted on
known-driver training windows only (`enroll_and_score`).

| Scoring rule | Embeddings (window) | Aggregates (window) | Embeddings (driver) |
|---|---:|---:|---:|
| Euclidean to nearest prototype | 0.513 | 0.520 | 0.516 |
| **Cosine to nearest prototype** | **0.540** | 0.505 | 0.572 |
| Nearest / second-nearest ratio | 0.517 | 0.522 | 0.546 |
| Mahalanobis (shared covariance) | 0.537 | 0.525 | 0.529 |
| 1 − max class probability | 0.538 | 0.502 | 0.577 |

Chance is 0.500. **Every rule, on both representations, is within 0.04 of
chance.** Closed-set identification among the 36 enrolled drivers still works
(13.8% embeddings, 13.3% aggregates by nearest prototype), so the
representations are not empty — they carry no usable "is this person enrolled at
all?" signal.

At the calibrated threshold the failure is stark: the embedding score accepts
**98.0% of known drivers and 96.4% of unknown ones**. It is accepting almost
everybody.

**This result is verified, not assumed.** The evaluation code was checked against
synthetic controls: with planted per-driver fingerprints it returns 100% top-1
and AUROC 1.000; with structureless noise it returns 1.9% and AUROC ~0.50. The
machinery detects separation when separation exists.

## 4. What actually drives performance

### Channel breadth dominates (`window_config_sweep`, inner validation)

| Channels | Window | Val top-1 | Val pooled per driver |
|---|---:|---:|---:|
| 8 behavioural | 51 s | 7.5% | 21.7% |
| 8 behavioural | 120 s | 11.3% | 21.7% |
| 8 behavioural | 180 s | 12.5% | 17.4% |
| 62 audited | 51 s | 32.7% | 56.5% |
| **62 audited** | **120 s** | **38.2%** | **56.5%** |
| 62 audited | 180 s | 33.9% | 43.5% |

Two readings matter. First, **the model was never the constraint** — a frozen
encoder and hand-made aggregates scored within 0.5 points of each other on the
narrow channel set, which is what pointed at the data configuration. Second,
**pooling a driver's windows into one decision reaches 56.5%**, which is the
question a fleet would actually ask.

### The headline does not rest on suspicious channels (`ablate_channels`)

| Channel set | Channels | Top-1 | Change |
|---|---:|---:|---:|
| All audited | 62 | 35.9% | — |
| Minus 5 watch-listed (η² 0.5–0.9) | 57 | 33.2% | −2.7% |
| Only the 8 most direct actions | 8 | 16.8% | −19.1% |

### No channel is a leak (`verify_channel_eta2`)

η² per channel against driver identity, on training windows only: **no channel
reaches 0.90**. The highest is SPN 2978 (estimated engine parasitic losses) at
0.694, followed by 515 (0.577), 3251 (0.540), 92 (0.517) and 2432 (0.501) — all
on the watch list, and removing all five costs only 2.7 points.

η² on the embedding dimensions tells the same story: driver identity 0.127 mean,
**position in the drive only 0.028**, awareness group 0.016. The representation
is not dominated by where in the trip a window sits.

### Encoder configuration barely matters (`select_encoder_config`)

Eight configurations across four published checkpoints (Mantis-8M, MantisPlus,
UTICA, MantisV2) spanned **16.9%–21.3%** validation top-1 at the final data
configuration. Layer 2 with `cls` tokens won; the paper's published
recommendation came **6th of 8**. Read-out choices evidently do not transfer
across data configurations — but see the caution above: the test ordering
disagreed with validation, so treat the whole spread as noise.

---

## 5. The limitation that bounds all of it

Every driver drove **once**. Driver identity and trip conditions are therefore
confounded by construction: no split or metric separates "this is how Driver 7
drives" from "this is what that Tuesday looked like". Consequences:

- The closed-set numbers are **same-session** and should be read as an upper
  bound on cross-session performance. Shin et al. (2025) measured that gap
  directly on CAN data: 67–78% within a session, 33–49% across a 20-month one.
- The open-set task is affected worse: an unknown driver is also an unknown day,
  so a rejection may fire on unfamiliar conditions rather than unfamiliar
  behaviour. The chance-level AUROC means we did not even reach that ambiguity.
- Mitigations applied: audited channels only (the thermal/ambient/cumulative
  family is excluded), chronological splits, a per-channel η² gate, and a
  per-channel ablation. Mitigation is not removal.

**What would settle it:** a dataset with multiple sessions per driver. KCID
(Kidmose et al., 2025) has exactly that — 16 drivers, 4 vehicles, repeat
sessions.

---

## 6. Reproducing this

```bash
conda activate truckidme
python -m src.pipeline status          # what is fresh, stale or planned
python -m src.pipeline run enroll_and_score   # rebuilds whatever it needs
```

Decks: [`outputs/results_deck.pptx`](outputs/results_deck.pptx) (findings) and
[`outputs/lit_survey_deck.pptx`](outputs/lit_survey_deck.pptx) (proposal).

Stage-by-stage reports live in [`outputs/reports/`](outputs/reports/):
`window_config_sweep.md`, `encoder_config_selection.md`, `windows_build.md`,
`embeddings_build.md`, `embedding_separability.md`, `baseline_window_rf.md`,
`channel_eta2_audit.md`, `channel_ablation.md`, `open_set_results.md`,
`finetune_results.md`.
