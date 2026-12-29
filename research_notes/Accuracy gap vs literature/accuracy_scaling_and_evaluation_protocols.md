# Accuracy scaling and evaluation protocols in driver identification

Literature research note. Compiled 2026-11-12.

**Our number under examination:** RandomForest / HistGradientBoosting on 9 statistical
aggregates per channel, 30–120 s windows, 50 CAN channels, 46 drivers, one drive each,
one fixed 20-mile route, one 2014 Kenworth T270. Chronological within-drive split
(train first 70%, 5% discard gap, test last 25%).
**33.3% top-1 window-level; 52.2% when a driver's test windows vote once ("pooled").
Chance = 2.17%.**

Every claim below is tagged **VERIFIED** (primary source retrieved and read in this
session) or **SECONDARY** (reported via another paper's citation or a search snippet;
primary text not retrieved). Where a paper's own prose disagrees with its own tables,
that is flagged.

---

## BOTTOM LINE

**33% top-1 / 52% pooled at 46 drivers is defensible, and on the closest-matching
published protocols it is competitive with or better than the state of the art.** The
single closest comparison is Dong et al. 2016 (VERIFIED): on 50-driver identification
they report **18.3% segment / 29.1% trip-level for classical gradient boosting**, and
**34.8% segment / 52.3% trip-level for their best deep recurrent model** — our 33.3%
window / 52.2% pooled at 46 drivers sits on top of their *deep* numbers and roughly 15
percentage points above their *classical* ones. The second closest is Remeli et al. 2019
(VERIFIED), which is methodologically almost identical to ours (33 drivers, exactly one
trip per driver, raw CAN, chronological 80/20 split within each trip) and reports **40%
in the all-vs-all 33-way setting** — a 13.2× lift over chance, against our 15.3× lift.
Driver2vec (VERIFIED) reports **15% top-1 at 51 drivers** using a deep TCN on 100 Hz
simulator data with 31 channels including lane position and headway. Meanwhile the
95–100% figures in the literature come almost exclusively from **10–19 drivers, one
vehicle, a fixed route, 1 Hz decoded OBD-II, and random k-fold cross-validation over
sliding windows that overlap by up to 59 of 60 seconds** — and in the most-cited case
(Kwak et al. 2016) the top-ranked features are long-term fuel trim, transmission oil
temperature, intake air pressure, engine coolant temperature and fuel consumption, i.e.
engine/thermal session state rather than driving style. **The gap is a protocol gap and a
scale gap, not a modelling failure.** The one thing our number genuinely cannot support
is a claim of cross-session generalisation; no one-drive-per-driver dataset can.

---

## 1. How does accuracy scale with the number of drivers?

**There is no single published scaling curve for driver ID, but there are four
independent within-paper driver-count sweeps, and they all collapse steeply.** I found no
survey or benchmark paper that tabulates accuracy against driver count across studies
(searched; see "Not found" below).

### 1a. Within-paper sweeps (the real evidence)

**Driver2vec — Yang, Hallac, Sodnik, Leskovec; MileTS '20 @ KDD; arXiv 2102.05234.
VERIFIED.** 51 drivers, Nervtech high-end simulator, 100 Hz, 31 channels, ~15 min per
driver across four disjoint road areas (highway / suburban / urban / tutorial). 10-second
inputs with a 2-second interval gap (so consecutive samples share 2 s). Split: "we
divided data from each road area using a 8:1:1 ratio for training, evaluation and
testing" — i.e. a within-session split, same family as ours. TCN + Haar wavelet + triplet
loss + LightGBM.

| n-way | Driver2vec | Their reimplemented Hallac-style baseline |
|---|---|---|
| 2 | 83.1% | 69.8% |
| 3 | 73.8% | 55.1% |
| 4 | 67.3% | 47.0% |
| 5 | 62.5% | 42.7% |
| **51** | **15%** | — |

Verbatim: *"This corresponds to 15% identification accuracy among a full set of 51
candidate drivers."* And: *"Accuracy decreased to 62.5% for 5-way identification. This
decrease is in line with eventual n = 51 way accuracy of 15%. This observation reflects
the fact that as group size increases, probability of including another driver with
similar driving behavior increases, which negatively affects prediction accuracy."*
Chance at 51 = 1.96%, so 15% is a 7.7× lift — **half our lift.** Note also their feature
ablation: restricting to "speed, acceleration only" costs 15.5 points of pairwise
accuracy, and removing "lane information" and "distance information" also hurts — both
are signals a CAN-only truck dataset does not have.

**Remeli, Lestyán, Ács, Biczók; arXiv 1911.09508 (2019). VERIFIED. This is the closest
published analogue to our setup.** 33 drivers, all in the same Opel Astra 2018, **exactly
one trace per driver** (mean 29.81 min, SD 13.48, min 17.71, max 85 min), free routes in
and around Budapest, raw CAN bytes (72 time series extracted from 53 message IDs — no
DBC). Split: each trace is cut chronologically, *"the size of the first part is always
set to 80% of the whole trace"* → train, remainder → test, and they state this
*"guarantee[s] that (1) the training and testing sets do not overlap"*. CNN+LSTM mixture
model, 60 s samples.

| group size | accuracy (60 s samples) |
|---|---|
| 2-vs-all | ~91% (20 s samples) |
| 4-vs-all | — (plotted, Fig. 2) |
| 10-vs-all | — (plotted, Fig. 2) |
| **all-vs-all (33-way)** | **40%** |

Verbatim: *"the mean value of accuracy is higher when the group size is smaller, ranging
from the highest mean of 40% (all-vs-all, trace length 60 s) up to 91% (2-vs-all, trace
length 20 s)"* and *"even in the hardest, all-vs-all case, our approach provides a
13-fold accuracy improvement compared to the 1/33 = 3.03% baseline."* **Our 33.3% at 46
drivers is a 15.3× improvement over chance, i.e. a larger lift than this deep CAN model
achieved on a dataset of the same structure.** Caveat on lift ratios: lift over chance is
not a principled scale-free comparison across different n, so treat it as a rhetorical
anchor, not a statistic.

**Hallac et al., ITSC 2016 (arXiv 1708.04636). VERIFIED.** 64 drivers, 10 cars, 1,889
sessions, 2,098 hours, 110,023 km (Audi AG / Audi Electronics Venture). Features: mean,
std, skew, kurtosis, min, max, autocorrelation per sensor plus Haar-DWT+PCA; random
forest. Split: *"We perform stratified k-fold cross validation with reshuffling, where k
equals the number of sessions per driver for that turn"* — no whole-trip or whole-car
holdout is described.

| n-way (single turn) | accuracy |
|---|---|
| 2 | 76.9% (range 55–93.5%) |
| 3 | 59.4% |
| 4 | 55.2% |
| 5 | 50.1% (range 33.2–70%) |

Flag: the paper's prose and its Table I disagree at the extremes (text says max 93.5% for
n=2 while Table I shows 96.0% on Turn 12; text says max 70% for n=5 while Table I shows
70.6% on Turn 11). Also VERIFIED from this paper: rural turns are markedly easier
(n=2 average 90.7% rural vs 72.3% urban/highway), and *"the three best-performing turns,
by a large margin, are the three which take place in rural locations"*, explained as
*"there are fewer potential obstacles such as pedestrians or other cars"*. Some drivers
were classified **worse than chance**.

**Dri-Fi — Chen et al., arXiv 1710.04578 (2017/18). VERIFIED.** 12 drivers, 10 cars of 7
models, 116+ hours, 1,688 miles, zero-permission smartphone IMU (gyro/accel/magnetometer),
**not CAN**. Single-turn random forest: **90.8% (5 drivers) → 83.5% (8) → 74.1% (12)**;
SVM 90.5 / 83.1 / 72.8. Verbatim: *"the accuracy of Dri-Fi's maneuver-based fingerprinting
approach drops as the number of driver increases."* Their trip-based aggregation (see §3)
flattens this to 96.6 / 95.4 / 95.3%.

**Lu, arXiv 2401.06986 (2024). VERIFIED.** GPS speed+bearing at 1 Hz, sedan vs truck:
sedan 5-driver 62.13%, 10-driver 51.70% (ResLSTMARNet); truck 5-driver 50.00%, 10-driver
49.28%. See §5.

### 1b. The large-n anchors

**Dong et al., "Characterizing Driving Styles with Deep Learning", arXiv 1607.03611
(2016). VERIFIED.** Kaggle 2015 Driver Telematics Analysis, 547,200 trips, 2,736 drivers;
per driver 80% of trips train, 20% test (trip-level split, but all trips are from the
same driver population and conditions). Segment = 256 s.

| | 50 drivers: segment / trip / trip top-5 | 1,000 drivers: segment / trip / trip top-5 |
|---|---|---|
| CNN | 21.6 / 34.9 / 63.7 | 23.4 / 26.7 / 46.7 |
| StackedIRNN | 34.8 / 52.3 / 77.4 | 27.5 / 40.5 / 60.4 |
| GBDT (classical) | 18.3 / 29.1 / 55.9 | — |
| TripGBDT (classical) | — / 51.2 / 74.3 | — / 9.2 / 15.8 |

Verbatim on scaling: the deep nets *"exhibit significantly better scalability"* and *"the
performance does not decrease much considering the problem becomes a harder 1000-class
problem"*, while *"TripGBDT's performance becomes dramatically worse."* **This is the
single most useful comparison point we have: at 50 drivers, classical gradient boosting
gets 18.3% segment / 29.1% trip, and the best deep model gets 34.8% / 52.3%. Our 33.3% /
52.2% at 46 drivers matches their deep model and beats their classical model by ~15 points
at the segment level.**

**ARNet — Dong, Yuan, Yang, Li, Zhang (IBM Research China), arXiv 1701.01272 (2017).
VERIFIED.** Same 50-class identification task, private insurance GPS dataset (>500,000
trips, >2,500 drivers, ~200 trips/driver, 1 Hz), 256 s segments, 80/20 trip split.
**ARNet: 40.4% segment, 58.2% trip top-1, 78.3% trip top-5.** The user's existing anchor
"ARNet 50 drivers 40.4%" is confirmed and is a **segment-level** number; its pooled
equivalent is 58.2%. Full table: NoPoolCNN 16.9/28.3/56.7; CNN 21.6/34.9/63.7;
PretrainIRNN 28.2/44.6/70.4; IRNN 34.7/49.7/76.9; StackedIRNN 34.8/52.3/77.4; GBDT
18.3/29.1/55.9; TripGBDT –/51.2/74.3; CONet 37.5/56.1/74.9; ARNet 40.4/58.2/78.3.
The paper makes no measured driver-count scaling claim for identification; it only says
for the separate driver-number-estimation task that *"as the number of driver grows, the
problem becomes harder."*

**DriveDNA — Wang, Li, Zhou; arXiv 2607.23822 (Jul 2026), submitted to KDD '27.
VERIFIED.** 465 drivers, 115 vehicle models, 4,121 drives, 975 hours, 10 Hz CAN + forward
video. Task is open-set verification with 5-minute enrollment on **unseen** drivers (80
unseen drivers), so top-1 is not directly comparable to our closed-set 46-way, but the
classical-vs-learned contrast is instructive:

| representation | AUROC | EER | Top-1 |
|---|---|---|---|
| Classical descriptors (anchor) | .707 | .349 | **.09** |
| MOMENT-1 time-series FM (zero-shot) | .636 | .408 | .08 |
| Qwen3-4B text encoder (zero-shot) | .596 | .431 | .05 |
| Masked-TS SSL + probe | .907 | .166 | .29 |
| ArcFace | .902 | .174 | .39 |
| PatchTST + SupCon | **.935** | .127 | **.44** |

Verbatim: the supervised contrastive Transformer reaches *".935 ± .005, with top-1
identification at about 33× chance"*, and frozen foundation models *"land at or below the
descriptor level"* — *"generic pretraining, whether over time series or language, does not
encode driver identity without adaptation."* That last point is directly relevant to the
project's TSFM hypothesis.

**CIAIR — 76.8% among 274 subjects (Miyajima et al. / Nishiwaki et al. 2007).
SECONDARY** (read in Enev et al. §7, not the primary). Enev also records from the same
pair of papers 86% among 11 subjects on a driving simulator, and notes the CIAIR data was
collected with *"expensive/uncommon sensors (i.e., laser range finders, video) in a highly
instrumented van"* while subjects responded to prompted dialogue — so it is not a CAN-only
result.

### 1c. Is there a systematic statement that accuracy collapses past ~20 drivers?

**No published statement of that specific form was found.** The closest things to it are
(i) Driver2vec's explicit mechanism — *"as group size increases, probability of including
another driver with similar driving behavior increases"* (VERIFIED); (ii) Dri-Fi's
*"accuracy ... drops as the number of driver increases"* (VERIFIED); (iii) Enev et al.'s
own admission that they never tested it (VERIFIED, see §2). Anything stronger would be
fabrication.

**SECONDARY cross-study anchors, use with care** (different data, features, vehicles,
and protocols, so these are suggestive only; all read via Enev et al. §7 unless noted):
Wakita et al. — 73% among 30 drivers following a guide vehicle; Zhang et al. — 85% among
20 male subjects in a simulator across multiple-day sessions on the same route; Choi et
al. — **31.45% among 9 drivers with an HMM on real CAN data**; Van Ly et al. — ~60% for 2
drivers from phone inertial sensors. Khan et al. (IJEECS 2023 / arXiv 2207.10807) report
higher accuracy on 2 drivers than on 10 and state that *"the accuracy is good with less
number of drivers compared to the higher number of drivers"* — **SECONDARY, snippet only,
primary not read.**

---

## 2. Evaluation-protocol critiques and leakage

### 2a. Kidmose, Kidmose & Zou 2025, "A Critical Roadmap to Driver Authentication via CAN Bus" (arXiv 2510.25856, cs.CR, 29 Oct 2025). VERIFIED (HTML retrieved; §§1–4.3 and 6 read)

What it actually claims is wrong with prior work is **dataset-level**, not split-level.
Their explicit charges, verbatim where quoted:

1. **Decoded data instead of raw CAN.** *"all publicly available driver fingerprinting
   datasets rely on decoded OBD-II data rather than raw CAN messages"*, which introduces
   *"significant latency and information loss"*. Bluetooth ELM327 collection in particular
   suffers *"significant latency and packet loss"*.
2. **Sampling rate.** *"Sampling rates as low as 0.14 Hz fundamentally fail to capture the
   fine-grained driving behaviors"*, while CAN buses *"operate at frequencies orders of
   magnitude higher."*
3. **Fixed routes.** Route-dependent features are *"unreliable for real-world deployment"*
   (see §4 for the full argument).
4. **Single-vehicle datasets.** *"Most datasets focus on single vehicles, inhibiting the
   development of authentication systems."*
5. **Data volume.** On the UK 19-driver set (~10 h total): *"This volume may prove
   insufficient for some data-intensive applications."*
6. **Missing demographics.** Only the UK 19-driver set provides them.
7. **Dataset-specific:** Barreto dailyRoutes *"cannot be used to distinguish different
   drivers operating the same vehicle"*; AEGIS *"Documentation is extremely limited."*

Their Table 1 (dataset review), VERIFIED:

| Dataset | Year | Vehicle(s) | Drivers | Data | Route | Frequency |
|---|---|---|---|---|---|---|
| HCRL | 2016 | KIA Soul | 10 | Decoded OBD-II | Fixed | 1 Hz |
| Barreto dailyRoutes | 2018 | 14 vehicles | 14 | Decoded OBD-II | Daily | 0.14 Hz |
| Barreto 19drivers | 2018 | 2015 Chevrolet S10 | 19 | Decoded OBD-II | Fixed | 0.14 Hz |
| AEGIS | 2019 | Unknown | 3 | Decoded OBD-II + GPS | Unspecified | 20 Hz |
| This Car is Mine! | 2019 | Hyundai YF Sonata | 4 | Decoded OBD-II | Fixed | 1 Hz |
| UK 19 Drivers | 2021 | 2009 Mercedes CLS | 19 | Decoded OBD-II | Fixed | 1 Hz |
| KCID | 2025 | 4 vehicles | 16 | Raw CAN | Daily and fixed | 1,000–2,500 Hz |

Accuracies they tabulate from prior work (**SECONDARY as reported by KCID**): Enev et al.
100% / 15 drivers; Kwak et al. 99.3–99.8% (random forest); Park and Kim 88.4%;
Ahmadi-Assalemi et al. 99.7% from 10 seconds of data; Lestyán et al. 77% average
precision. **Important correction to that last row — see §2c.**

KCID itself: 16 drivers (14 usable in single-driver traces), 4 vehicles (2011 Chevrolet
Traverse ×8 drivers, 2017 Ford Focus ×4, 2017 Subaru Forester ×6, 2022 Honda CR-V ×1),
1,003,176,115 CAN messages, 1,000–2,500 Hz, .mf4/.log/.csv, DTU Data
doi:10.11583/DTU.30483005. Their fixed route is *"approximately 12.6 miles (20
kilometers)"*, 15–25 min, six drivers on two vehicles.

**VERIFIED NEGATIVE, and important:** KCID reports **no driver-identification accuracy at
all.** The proof of concept is an anti-theft prototype on a Raspberry Pi 4 + Sense HAT in
which *"Joystick inputs simulate authentication decisions"* and which *"can be upgraded to
a full working prototype with the addition of driver authentication algorithms."* Live
testing covered only the acceleration-disable CAN injection, effective up to 35 mph, *"the
maximum safely testable on our route."* Authentication algorithms are described
conceptually in their roadmap (§6.2) as future work. **Do not cite KCID for an accuracy
number.** It also does **not** discuss train/test splitting, overlapping windows, or
leakage — so it is not a source for the split-level critique.

### 2b. The split-level critique: the primary sources incriminate themselves

I found no paper whose main contribution is a leakage critique of driver ID. What I found
instead is stronger: **the canonical high-accuracy papers describe their own protocols in
enough detail to show the problem.**

**Enev, Takakuwa, Koscher, Kohno, "Automobile Driver Fingerprinting", PoPETs 2016(1):34–50.
VERIFIED (full PDF text read).** 15 drivers (7F/8M), one 2009 sedan, one session each:
3 laps of a closed-course parking lot (lap 1 practice) plus two open-road sections (~15
min and ~1.5 h). Features: 48 statistical features per sensor per sliding window. Results:
**100% at 15 drivers** with all sensors on both open-road sections; 91.33% on the parking
lot; **87.33% from the brake pedal alone**; best window 3 s with 25% overlap.

Three verbatim protocol facts that explain the 100%:

- **Random k-fold CV inside one continuous drive.** *"Given a database of driving data
  (e.g., parking lot sensor recordings) we train each classifier using the majority of
  available data (90%) and test (perform queries with unseen data) using the remaining
  subset (10%). We used ten way cross-validation to ensure that each subset of the
  database was used for both testing and training."* Test windows are therefore temporally
  interleaved with training windows from the same drive, under the same traffic, weather,
  thermal and route conditions.
- **Overlapping windows, mitigated but not removed.** *"We also ensure that no overlapping
  sliding windows span between the training and test set by removing samples that are on
  the border of the 90%/10% split."* They do remove boundary windows (better than most),
  and *"No overlap was allowed between test and training windows"* — but adjacency, not
  overlap, is the residual problem: a window 4 seconds after a training window is still
  nearly the same driving event.
- **Explicit preprocessing leakage.** *"In each cross-validation slice we used the test
  data to compute a scaling value that we applied to all data (both train and test)."*
  Test-set statistics are used to normalise the training data. This is textbook
  preprocessing leakage, stated by the authors themselves.

**Kwak, Woo, Kim, "Know Your Master: Driver Profiling-based Anti-theft Method", PST 2016
(arXiv 1704.05223). VERIFIED (ar5iv retrieved).** This is the paper behind the HCRL
"driving dataset" that a large fraction of subsequent work reuses. 10 drivers (A–J), one
KIA, 4 paths in Seoul (city road / motorway / parking), 23 km, **two round trips per
driver**, 1 Hz, 94,401 records, 51 features collected and 15 selected by information gain.
Reported 0.993–0.998 for random forest.

Two things make this the single best example of protocol-driven inflation:

- **The top-ranked features are session/thermal engine state, not driving style.** The
  InfoGain ranking (their Table II) is: (1) **long-term fuel trim bank 1**, (2)
  **transmission oil temperature**, (3) friction torque, (4) **intake air pressure**,
  (5) maximum indicated engine torque, (6) engine torque, (7) calculated load value,
  (8) activation of air compressor, (9) accelerator pedal value, (10) **engine coolant
  temperature**, (11) **fuel consumption**, (12–14) wheel velocities, (15) torque
  converter speed. This is exactly the family our own η² leakage audit found to be worth
  ~45 pp of spurious accuracy. Their own ablation shows *"Prior-work features"* (the
  conventional driving-style signals) score only 0.528 with random forest versus 0.961
  for their enriched set — i.e. the claimed advance *is* the addition of engine/thermal
  state.
- **59/60 window overlap plus 10-fold CV.** *"If the sliding window size is set 60,
  statistical features are firstly calculated from 1 to 60 seconds"*, and the next window
  starts at second 2 — a 1-second stride on a 60-second window. Then: *"We adopt 10-fold
  cross-validation to have not only high accurate, but also high generalization ability."*
  No trip holdout is described, and the two round trips per driver are not separated.
  Consecutive windows share 98.3% of their samples; random folds therefore place
  near-duplicates of every test window in training.
- Flag: their prose says *"All algorithms have accuracy over 99%"* but their Table III
  contains 0.948 (MLP, city) and 0.925 (KNN, parking lot). The 99% headline is the best
  cell, not the result.

**Lestyán, Ács, Biczók, Szalay, ICISSP 2019 (arXiv 1902.08956). VERIFIED.** 33 drivers,
Opel Astra 2018, free routes, raw CAN, 2.5 s windows with 25% overlap, 90/10 split with
10-fold CV — again a window-level split with overlapping windows and no trip holdout.
See §2c for the correction to how this paper is cited.

### 2c. A citation error worth owning: the "33 drivers, 77%" figure is a 5-driver pairwise number

**VERIFIED, from the primary text of Lestyán et al. 2019 §6.4.2:** *"All drivers used the
same car, which was Opel Astra '18, to produce CAN logs. The samples were divided into a
training and testing set, where the training and testing data made 90% and 10% of all
samples, respectively. We used 10-fold cross-validation to evaluate our approach. **We
selected 5 drivers uniformly at random, and built a binary classifier for each pair of
drivers. Our classifier achieved 77% precision on average** (each model was evaluated 10
times). The worst result was just under 70% and the best result was 87%."*

So the widely repeated "33 drivers → 77%" (including in KCID's Table 2 as *"Lestyán et al.
at 77% average precision"*) is **not** a 33-way identification result. It is **pairwise
binary classification among 5 randomly chosen drivers, where chance is 50%.** A 77%
pairwise score is in the same band as Driver2vec's 83.1% and Hallac's 76.9% pairwise
numbers. This correction matters for our write-up: it removes one of the apparent
"high accuracy at many drivers" data points from the literature entirely.

Similarly, the companion paper's headline is a binary number: **Remeli et al. 2019** report
*"an accuracy of 75-85%"* in the abstract, but their Table III shows this is the
**1-vs-all** scenario (one driver against all others, a balanced binary task where chance
is 50%): 0.758 at 20 s, 0.829 at 60 s, 0.847 at 120 s, mean over 33 single-driver models.
The genuine 33-way number from the same paper and model is **40%**.

### 2d. DriveDNA 2026: leakage measured, not asserted. VERIFIED

This is the most direct published support for the claim that strong recognition can come
from context rather than behaviour.

- Abstract, verbatim: *"Video-only models achieve comparable re-identification accuracy
  but exhibit **severe route leakage**, revealing that strong recognition performance may
  arise from **contextual shortcuts rather than driving behavior**."* The paper's own
  figure captions read *"High re-ID can reflect leakage"* and *"High re-ID may come from
  route leakage."*
- They define **leakage scores**: *"(v) Leakage scores, which measure how well vehicle
  model, drive identity, and driving condition can be predicted from a learned
  representation, a direct measurement of shortcut learning."*
- Measured: *"the video representation predicts the route at **347× chance (CAN: 197×)**
  and the vehicle at **64× (CAN: 56×)**."* **CAN signals themselves are 197× better than
  chance at predicting which route is being driven** — route is a live shortcut in any
  free-route CAN dataset.
- Under condition matching (14,868 matched-context pairs holding scenario, speed regime
  and road context fixed): the video probe falls from AUROC .937 to .675, *"the largest
  drop of any representation"*; **classical descriptors fall from .707 to .550 — "chance
  level"**; the learned CAN embedding holds at .811 ± .006. Verbatim: *"Descriptor
  verification drops to AUROC .550—chance level—while the learned embedding holds at
  .811 ± .006."*
- Vehicle leakage, measured: on within-nameplate splits (same vehicle model, different
  drivers) *"CAN drops to .887—it loses the vehicle-dynamics cue—while video rises to
  .962, because each driver still drives in their own places."*
- Their conclusion on video: *"These results are consistent with place recognition rather
  than driving behavior, which is why DriveDNA treats video as context."*
- A pipeline-level leakage anecdote worth imitating: in an early pilot they decoded
  whichever log tier was available per drive; *"A linear probe then predicted the log tier
  from a window embedding at AUROC 0.607, and vehicle-model leakage rose with it. After
  re-decoding every drive from the compact tier at a uniform 10 Hz, the same probe
  returned AUROC 0.500."* A *sampling-rate artefact* was a decodable identity shortcut —
  precisely the class of thing our G1S04 exclusion and sampling-rate QC guard against.

### 2e. Human Activity Recognition: the mature version of this critique. SECONDARY

The sliding-window / random-k-fold critique is well established in HAR, which is
methodologically the same problem. "Too Good To Be True: performance overestimation in
(re)current practices for Human Activity Recognition" (arXiv 2310.11950) reports that
sliding-window segmentation followed by standard random k-fold CV produces biased,
*"highly overestimated"* accuracy across datasets and models, and credits Hammerla and
Plötz with first showing that standard k-fold CV is biased by statistical dependence
between samples. **SECONDARY — retrieved via search snippet, primary not read in this
session.** If we want a citation for "random k-fold over overlapping windows inflates
accuracy", HAR is where the clean citation lives, not driver ID.

### 2f. Forensic driver identification: explicitly rejects random splits. SECONDARY — could not verify

Dološ, Meyer, Attenberger & Steinberger, "Driver identification using in-vehicle digital
data in the forensic context of a hit and run accident", *Forensic Science International:
Digital Investigation* 35 (2020); follow-up "Forensic driver identification considering an
unknown suspect", *Int. J. Applied Mathematics and Computer Science* 31(4) (2021),
DOI 10.34768/amcs-2021-0040. Reported to argue that a **simple random split is
inappropriate** for this task and that random-split or no-holdout validation **inflated
model quality** relative to **random block-wise validation**, which accounts for temporal
autocorrelation; 10 drivers in one vehicle from a public CAN dataset; random forest;
~93% accuracy with 7% false detection rate; the 2021 paper concludes multi-class beats
one-class classification.

**Flagged honestly: I could not retrieve either full text** (ScienceDirect 403,
yadda.icm.edu.pl 403, reference-global served abstract only — the abstract contains none
of the methodological claims). The attribution above is **SECONDARY, from search snippets
and a conference slide deck**, and **the exact wording and the 93%/7% figures are
unverified**. This is the one paper in the literature that appears to make our exact
argument, and **it is worth the user obtaining the PDF through institutional access before
citing it.**

### 2g. Not found (honest negatives)

- No survey, benchmark or critical review found whose **central** contribution is the
  claim that published driver-ID accuracies are inflated by splitting choices. DriveDNA
  (2026) is the closest, and it measures shortcut leakage rather than split leakage.
- No paper found that critiques multi-session datasets split randomly **across** sessions,
  specifically for driver ID.
- Sohail, Teh, Khan, Khan & Koubaa, "A Comprehensive Review: Analysis of Machine Learning,
  Deep Learning, and Large Language Model Techniques for Revolutionizing Driver
  Identification", *Tsinghua Science and Technology*, DOI 10.26599/TST.2025.9010097
  (accepted May 2025, page shows published 29 Sep 2026) — located, but **only the
  metadata page was accessible; no table, no driver counts, no protocol critique could be
  read.** Its abstract states only that *"a comprehensive analysis of existing methods is
  lacking"* and that DL *"requires larger datasets and computational resources but
  achieves higher accuracy."* Candidate for institutional retrieval.

---

## 3. Single-session vs multi-session

**Finding: no paper was found that reports both a within-trip and an across-trip split on
the same data with the same model, so there is no published number for the size of that
drop.** This is a genuine gap in the literature and is worth saying so in the capstone.
What does exist:

**Our protocol is not unprecedented — the closest published work uses it too.** Remeli et
al. 2019 (VERIFIED) have **exactly one trace per driver**, cut chronologically into first
80% train / last 20% test, and get 40% on 33-way. We have exactly one drive per driver,
cut 70% / 5% gap / 25%, and get 33.3% on 46-way. We are, if anything, stricter: they
describe no discard gap, so their last training window and first test window are adjacent
in time. Driver2vec (VERIFIED) is also effectively single-session (~15 min per driver) and
splits 8:1:1 within each road area.

**Enev et al.'s cross-day extension — the one real cross-session data point, and it is
n=1. VERIFIED.** *"As an extension we also explored whether a single driver could be
consistently identified across multiple days of data recording and differences in the
course. To this end we selected one driver and collected 5 round trips from the University
to a nearby town (22 mile trip). Using this dataset as a query (and our original dataset as
training) we applied our analytic methods to find that our test driver's unique
fingerprint was consistent across multiple days and roads (**91% accuracy**, same driver
different roads and days of data collection)."* They also ran the open-set check: removing
that driver from the training set (N=14) and querying produced *"very low confidence
results (average of 6.53% gap in pairwise comparisons between top candidate and runner up)
randomly distributed among the set of candidate drivers (8.2% +/- 4% probability of
attribution to any of the 14 drivers in the database)."* **Caveat: one driver only, so this
is an existence proof of fingerprint stability, not a measured cross-session accuracy
drop.**

**Enev et al. also report a cross-segment generalisation result** (within the same day):
*"the results hold when the training dataset is from the closed-course section and testing
data is from the open-road section (and vice-versa)."* VERIFIED as a statement; no
separate number is given for it.

**Dri-Fi is the one genuine cross-trip protocol I verified.** Their trip-based evaluation
*"randomly selects one trip as the test set"* and *"Vehicle turns made in all other trips
were considered as our training set"*, repeated 500 times, each driver having at least 2
trips. After 8 turns it reaches 95.3% (12 drivers) / 95.4% (8) / 96.6% (5). But: their
single-turn numbers use 10-fold CV over turns and **the paper does not state whether those
folds were trip-separated**, so the 74.1% single-turn vs 95.3% multi-turn difference
conflates *aggregation* with *trip separation* and **cannot be used to quantify the
cross-session drop.** VERIFIED including that caveat.

**The strongest published statement about cross-condition degradation.** Zeng, Alrifai,
Chelaru, Nolting & Nejdl, "On the Importance of Contextual Information for Building
Reliable Automated Driver Identification Systems", ITSC 2020, DOI
10.1109/ITSC45102.2020.9294439. Evaluated deep networks on **over 395,000 km** spanning
varied route, vehicle, traffic and weather, and concluded, verbatim from the abstract:
*"Our findings suggest that relying solely on the vehicle sensor data without taking the
contextual information about driving conditions into account is not a practical
solution."* A search snippet additionally reports that accuracy drops and per-signal
importance shifts when testing on different driving conditions *"although all best
practices like stratification and cross validation have been applied."*
**Status: abstract VERIFIED via aggregator and Crossref metadata; the specific experiments
and numbers are SECONDARY and the full text was not retrieved (IEEE paywall). Obtain
before citing any figure from it.**

**Our own exposure, stated plainly.** Because we have one drive per driver, our
chronological split cannot rule out *slow-drift* confounds that live entirely inside that
one drive — engine/cabin thermal state rising monotonically, ambient temperature, fuel
level falling, time-of-day traffic, the warm-up transient. The 5% discard gap suppresses
short-range autocorrelation but not a monotone trend; a monotone trend that is unique per
drive is a per-driver identifier. That is precisely why the η² leakage audit mattered and
why the thermal/ambient family was worth ~45 pp. Kwak et al. (VERIFIED, §2b) is the
published demonstration of what happens when those signals are left in: 99.6% at 10
drivers, with long-term fuel trim and transmission oil temperature as the top two features.

---

## 4. Fixed route: harder or easier?

The literature contains both arguments explicitly, and they are not actually in conflict —
they answer different questions.

**"Fixed route makes it easier" (as a research task).** Remeli et al. 2019, VERIFIED,
verbatim: *"it is well-known that drivers can be re-identified in constrained environments
if they follow the same route with the same car and sensor readings are available from the
captured network logs [Enev et al.]. However, when following different routes, unique
driving patterns are more difficult to extract due to the variable traffic conditions.
Also, it is much more plausible that an adversary is able to collect CAN logs from
arbitrary routes, hence we stick with this scenario throughout this paper."* So: fixed
route removes nuisance variance and is the easier setting; they deliberately chose the
harder free-route setting for realism, and got 40% on 33-way.

**"Fixed route makes it unrealistic" (as a deployment claim).** Kidmose et al. 2025,
VERIFIED, the precise argument: *"attackers would rarely follow exactly the same path as
the legitimate owner"*, therefore *"route-dependent authentication features are unreliable
for real-world deployment."* Crucially, they do **not** say fixed-route data is useless —
verbatim: fixed routes *"could prove valuable for feature engineering and the early stages
of model training"*, but *"different routes are needed"* for late-stage training and
testing. **That is an unusually usable position for us: it legitimises a fixed-route study
as feature-engineering and early-stage modelling work, while naming exactly the claim we
must not make (deployment-grade authentication).**

**"Fixed route removes a shortcut" (the leakage argument, and the strongest one for us).**
DriveDNA 2026, VERIFIED: CAN representations predict **route at 197× chance**, and their
video probe — which predicts route at 347× chance — collapses from AUROC .937 to .675 once
road context is matched, which they read as *"place recognition rather than driving
behavior."* In a free-route dataset, every driver drives their own places, and "each driver
still drives in their own places" is enough to re-identify them. **Our design deletes that
shortcut by construction: one route, every driver, so route cannot carry identity.** It
also deletes the vehicle shortcut, which DriveDNA measures at 56× chance for CAN and shows
costs .935 → .887 AUROC when controlled for. Hallac et al.'s rural-vs-urban finding
(VERIFIED: n=2 average 90.7% rural vs 72.3% urban/highway) is the same effect from the
other direction — *less* shared context, *more* idiosyncratic driver signal.

**Net reading for the capstone.** A single fixed route on a single vehicle makes the task
*harder in measured accuracy* (no route or vehicle shortcut, and the route is identical so
there is no between-driver variance to exploit except behaviour) while making the result
*more trustworthy as behaviour*. It simultaneously makes it unsuitable for a deployment
claim, per Kidmose et al. Both halves of that sentence are citable.

---

## 5. Trucks, heavy vehicles, J1939

**Honest headline: I found no published driver-identification study using J1939 or
heavy-truck CAN data with reported accuracy.** Repeated searches returned ECU
fingerprinting (hardware, not people), biometric-sensor patents, driving-*behaviour*-class
classification, and passenger-car work. Our study appears to be close to unexplored
territory, which is a contribution claim rather than a handicap — but it also means there
is no truck baseline to compare 33.3% against.

What exists:

**Lu, "Learning driving style embedding from GPS-derived moving patterns for driver
identification", arXiv 2401.06986 (2024), China Three Gorges University. VERIFIED.** The
only head-to-head truck-vs-car driver-identification comparison found. GPS speed and
bearing only, 1 Hz — **not CAN**. Sedan data: public UFMG (Brazil, 2018) dataset, vehicle
1, ten drivers. Truck data: private logistics fleet, Shandong Province, 45 trucks, trips
under 15 min discarded.

| setting | top-1 | top-3 |
|---|---|---|
| Sedan, 5 drivers (ResLSTMARNet) | 62.13 ± 2.36 | 87.89 ± 5.44 |
| Sedan, 10 drivers (ResLSTMARNet) | 51.70 ± 2.22 | 76.26 ± 2.70 |
| Truck, 5 drivers (ResGRUARNet) | 50.00 ± 4.16 | 79.75 ± 2.80 |
| Truck, 5 drivers (Attention-GRU, best) | 52.50 ± 5.92 | — |
| Truck, 10 drivers (ResLSTMARNet) | 49.28 ± 2.03 | 68.64 ± 2.29 |

**Trucks are harder than sedans at 5 drivers (50.0 vs 62.1 top-1) and roughly level at 10
(49.3 vs 51.7).** The paper's stated reason — this is a premise in their introduction, not
a measurement they make: *truck state changes in response to driver inputs may be less
sensitive than sedan changes, because of differences in load and power capability*, and
truck function produces distinct driving patterns that make generalised representation
learning harder. It says essentially nothing about automation (automated transmission,
cruise control, engine governors).

**On the automation / driver-expressiveness hypothesis: NOT FOUND.** No source was located
that argues or measures that automated transmissions, cruise control or engine governors
reduce the driver-identifiable signal in heavy trucks. The closest is Lu's load/power
premise above. **This should be presented in the capstone as our own hypothesis, not as a
cited claim.** It is also directly testable on our data (e.g. η² of identity on cruise-
control-active vs manual-throttle windows), which would be a genuinely novel contribution.

**KCID is passenger cars only** (Chevrolet Traverse, Ford Focus, Subaru Forester, Honda
CR-V) — VERIFIED from their Table 1 — so the newest and most methodologically careful CAN
dataset does not cover heavy vehicles either.

**Adjacent heavy-vehicle work, none of it driver identification.** Mumcuoglu et al.
(Sabancı University MSc thesis 2019 + AEIT 2019 + IECON 2020) classify **driving-behaviour
classes** (six classes from longitudinal/lateral acceleration limits) for heavy-duty
vehicles with LSTMs, reported 99.22% train / 76.96% test; the conference paper indicates
the driver models come from **IPG TruckMaker simulation**, so it is likely simulated rather
than real logs. **SECONDARY, snippet-level; also not a driver-ID task, so not a usable
baseline.** Work on physical ECU fingerprinting notes that J1939 *"offer[s] concrete sender
addresses in every CAN frame"*, which helps identify **hardware**, not drivers
(SECONDARY). A 2024 Bendix Commercial Vehicle Systems patent covers identifying an unknown
driver from driving-style data in commercial vehicles (SECONDARY, patent not read in full).

**On the ORNL dataset itself. VERIFIED from ORNL/OSTI records:** the dataset (DOI
10.13139/ORNLNCCS/2513388, released 5 Mar 2025, ORNL + Colorado State University) is
described as collected to analyse driving behaviour from 50 drivers, with CAN, GPS, IMU and
heart-rate data, one 2014 Kenworth T270 around Fort Collins, with a cyberattack executed
during each drive that zeroed the tachometer and speedometer and lit dashboard warnings,
stopped after one minute or when the driver pulled over. The companion publication located
is *"Impact of Cyber Threat Awareness on Driver Response to an Unexpected Vehicle
Cyberattack"*, Journal of Transportation Security (Aug 2025) — a **human-factors** paper.
**No driver-identification baseline has been published on this dataset.** There is
therefore nothing to be "behind."

---

## 6. Paper table

Accuracy column states the task, because "accuracy" means different things across these
papers (closed-set n-way top-1, pairwise binary, 1-vs-all binary, verification AUROC).
Comparing a pairwise number to a 46-way number is the single commonest error in this
literature.

| Paper | Year | #Drivers | Vehicles | Sessions/driver | Route | Split protocol | Model | Accuracy | Status |
|---|---|---|---|---|---|---|---|---|---|
| **Ours (TruckIDMe)** | 2026 | **46** | 1 (Kenworth T270, Class 6) | **1** | **1 fixed, 20 mi** | chronological within-drive, 70% / 5% gap / 25% | RF, HistGB on 9 aggregates × 50 ch | **33.3% 46-way top-1; 52.2% pooled** (chance 2.17%) | — |
| Enev et al., PoPETs | 2016 | 15 | 1 (2009 sedan) | 1 (3 lots laps + 2 road legs) | fixed | random 10-fold CV **within one drive**; boundary windows dropped; **test stats used to scale train** | RF (best of 4), 3 s windows 25% overlap | 100% 15-way (road legs); 91.3% parking lot; 87.3% brake pedal alone; 91% cross-day for **1** driver | VERIFIED |
| Kwak, Woo, Kim, PST | 2016 | 10 | 1 (KIA) | 2 round trips | fixed, 4 paths, 23 km | 10-fold CV, **1 s stride on 60 s windows**, no trip holdout | RF / DT / KNN / MLP | 0.993–0.998 10-way (RF); prose "over 99%" vs table 0.925–0.998 | VERIFIED |
| Hallac et al., ITSC | 2016 | 64 | 10 | 1,889 sessions total (4–34 per driver per turn) | free (Audi fleet) | stratified k-fold CV with reshuffling, k = sessions/driver; no trip or car holdout | RF on stats + Haar-DWT/PCA | 76.9% 2-way; 59.4% 3-way; 55.2% 4-way; 50.1% 5-way (single turn) | VERIFIED |
| Dong et al., "Characterizing Driving Styles" | 2016 | 50 and 1,000 (of 2,736) | n/a (GPS telematics) | ~200 trips | free | 80/20 **trip** split per driver | CNN / IRNN / StackedIRNN vs GBDT | 50-drv: GBDT 18.3 seg / 29.1 trip; StackedIRNN 34.8 / 52.3. 1000-drv: StackedIRNN 27.5 / 40.5; TripGBDT – / 9.2 | VERIFIED |
| Dong et al., ARNet | 2017 | 50 (of >2,500) | n/a (insurance GPS) | ~200 trips | free | 80/20 trip split | autoencoder-regularised RNN, 256 s segments | 40.4% segment; 58.2% trip top-1; 78.3% trip top-5 | VERIFIED |
| Chen et al., Dri-Fi | 2017/18 | 12 | 10 cars / 7 models | ≥2 trips | free + campus route | single-turn: 10-fold CV over turns (trip separation unstated). trip-based: **held-out trip**, ×500 | RF / SVM / Naive Bayes, phone IMU (not CAN) | single turn 90.8% (5) / 83.5% (8) / 74.1% (12); 8 turns 96.6 / 95.4 / 95.3 | VERIFIED |
| Lestyán et al., ICISSP | 2019 | 33 collected | 1 (Opel Astra '18) for re-ID; 8 for signal extraction | ~2 h total | free (Budapest) | 90/10 + 10-fold CV, window-level, 2.5 s / 25% overlap | RF, one-vs-rest | **77% mean precision, PAIRWISE among 5 randomly chosen drivers** (chance 50%); worst 70%, best 87% | VERIFIED |
| Remeli et al. (arXiv 1911.09508) | 2019 | 33 | 1 (Opel Astra '18) | **1** (mean 29.8 min) | free (Budapest) | **chronological 80/20 within each single trace**, non-overlapping, balanced | CNN+LSTM mixture over 72 raw CAN byte series | **40% 33-way all-vs-all** (13× chance); 1-vs-all binary 0.829 @60 s (0.847 @120 s) | VERIFIED |
| Zeng et al., ITSC | 2020 | not retrieved | multiple | multiple | varied route/traffic/weather, 395,000+ km | stratification + CV applied; tested across differing conditions | deep networks | accuracy drops across conditions; *"relying solely on the vehicle sensor data ... is not a practical solution"* | SECONDARY (abstract only; full text paywalled) |
| Dološ et al., FSI:DI 35 / IJAMCS 31(4) | 2020 / 2021 | 10 | 1 | public CAN dataset | n/a | **random block** validation, argued random split inflates quality | random forest | ~93% accuracy, 7% FDR | SECONDARY (403 on both full texts; wording and figures unverified) |
| Driver2vec (Yang, Hallac, Sodnik, Leskovec), MileTS'20 | 2020 | 51 | simulator (Nervtech) | 1 (~15 min, 4 road areas) | 4 fixed simulator areas | 8:1:1 within each road area; 10 s inputs, 2 s gap | TCN + Haar + triplet + LightGBM, 100 Hz, 31 ch | **15% 51-way**; 83.1 / 73.8 / 67.3 / 62.5% for 2/3/4/5-way; baseline 69.8 / 55.1 / 47.0 / 42.7 | VERIFIED |
| Lu (arXiv 2401.06986) | 2024 | 10 sedan; 45 trucks (5- and 10-driver tasks) | 1 sedan; truck fleet | multiple trips | free | not stated in retrieved text | ResLSTM/ResGRU-ARNet on GPS speed+bearing, 1 Hz | sedan 62.1 (5-way) / 51.7 (10-way); **truck 50.0 (5-way) / 49.3 (10-way)** | VERIFIED |
| Kidmose, Kidmose & Zou, KCID (arXiv 2510.25856) | 2025 | 16 (14 usable) | 4 (Traverse, Focus, Forester, CR-V) | daily + fixed-route | both | n/a | n/a | **no accuracy reported**; proof of concept simulates authentication decisions via joystick | VERIFIED |
| DriveDNA (Wang, Li, Zhou; arXiv 2607.23822) | 2026 | **465** (80 unseen for eval) | 115 models | 4,121 drives, 975 h | free, naturalistic | **driver-disjoint** splits, 5-min enrollment, condition-matched pairs, leakage probes | PatchTST+SupCon, ArcFace, SSL, video, zero-shot FMs | descriptors Top-1 .09 / AUROC .707; best learned Top-1 **.44** / AUROC .935; matched: descriptors → .550 (chance), learned → .811; video .937 → .675 | VERIFIED |
| Miyajima / Nishiwaki (CIAIR) | 2007 | 274 | instrumented van | n/a | n/a | n/a | cepstral frequency analysis | 76.8% among 274 subjects; 86% among 11 in simulator | SECONDARY (via Enev §7) |
| Wakita et al. | — | 30 | real car, guide-vehicle following | n/a | following a guide vehicle | n/a | GMM-type | 73% | SECONDARY (via Enev §7) |
| Zhang et al. | — | 20 (male) | simulator | multiple-day sessions | same route | n/a | HMM | 85% | SECONDARY (via Enev §7) |
| Choi et al. | — | 9 | real, CAN | n/a | n/a | n/a | HMM | **31.45%** | SECONDARY (via Enev §7) |
| Van Ly et al. | — | 2 | 1 sedan | multi-hour course | residential + highway | n/a | k-means / SVM on phone inertial | ~60% | SECONDARY (via Enev §7) |
| Park & Kim | — | not retrieved | — | — | — | — | — | 88.4% | SECONDARY (via KCID Table 2) |
| Ahmadi-Assalemi et al. | — | not retrieved | — | — | — | — | — | 99.7% from 10 s of data | SECONDARY (via KCID Table 2) |

---

## 7. Citable sentences for the capstone

Each is written to be adapted, and each is backed by a source I read in this session unless
marked otherwise. Verify page/table numbers against the PDFs before submission.

1. **On the comparison that matters.** "On the closest-matching published protocol — 33
   drivers, exactly one trip per driver, raw CAN bus data, and a chronological 80/20 split
   within each single trace — a CNN–LSTM mixture model achieves 40% accuracy on the
   33-way identification task, a 13-fold improvement over the 3.03% chance baseline
   (Remeli, Lestyán, Ács & Biczók, arXiv:1911.09508, 2019). Our 33.3% top-1 across 46
   drivers under a stricter split (a 5% temporal discard gap between train and test)
   corresponds to a 15.3-fold improvement over chance."

2. **On classical vs deep models at comparable scale.** "At 50-driver identification, Dong
   et al. report 18.3% segment-level and 29.1% trip-level accuracy for classical gradient
   boosting, against 34.8% and 52.3% for their best deep recurrent model (Dong et al.,
   'Characterizing Driving Styles with Deep Learning', arXiv:1607.03611, 2016), and 40.4%
   / 58.2% for their autoencoder-regularised network at the same scale (Dong et al.,
   arXiv:1701.01272, 2017). Our 33.3% window-level and 52.2% pooled accuracy at 46 drivers
   therefore matches published *deep* performance at comparable driver count while using
   only statistical aggregates."

3. **On how fast the task collapses with driver count.** "Driver identification accuracy
   degrades steeply with the size of the candidate pool: Driver2vec, a temporal
   convolutional network trained on 100 Hz driving-simulator data with 31 channels
   including lane position and headway, falls from 83.1% pairwise to 62.5% five-way and to
   15% across the full set of 51 drivers, because 'as group size increases, probability of
   including another driver with similar driving behavior increases' (Yang, Hallac, Sodnik
   & Leskovec, MileTS '20, arXiv:2102.05234). The same monotone collapse appears
   independently in Hallac et al. (76.9% → 50.1% from two to five drivers, ITSC 2016) and
   in Dri-Fi (90.8% → 74.1% from five to twelve drivers, arXiv:1710.04578)."

4. **On why the 95–100% figures are not a fair benchmark.** "The canonical high-accuracy
   results are obtained at 10–19 drivers, on one vehicle, over a fixed route, from 1 Hz
   decoded OBD-II, and with random k-fold cross-validation over heavily overlapping
   sliding windows drawn from the same drive: Kwak et al. report 99.3–99.8% across ten
   drivers using 60-second windows advanced one second at a time with 10-fold
   cross-validation and no trip holdout, and their top-ranked features are long-term fuel
   trim, transmission oil temperature, intake air pressure, engine coolant temperature and
   fuel consumption (Kwak, Woo & Kim, PST 2016, arXiv:1704.05223) — engine and thermal
   session state rather than driving behaviour. Enev et al. likewise cross-validate 90/10
   within a single drive and state that, in each fold, 'we used the test data to compute a
   scaling value that we applied to all data (both train and test)' (PoPETs 2016(1):34–50)."

5. **On route as a confound, and why a fixed route is a methodological asset.** "Learned
   representations of CAN bus data predict which route is being driven at 197 times chance,
   and a video-only driver re-identification probe that scores AUROC .937 collapses to .675
   once road context is matched — a result the authors read as 'place recognition rather
   than driving behavior' and as evidence that 'strong recognition performance may arise
   from contextual shortcuts rather than driving behavior' (Wang, Li & Zhou, DriveDNA,
   arXiv:2607.23822, 2026). Because every driver in the ORNL dataset covers the same fixed
   20-mile route in the same vehicle, neither route nor vehicle can carry identity in our
   setting, which removes the two largest measured shortcuts in this literature at the cost
   of a lower absolute accuracy."

6. **On the limits of what a single drive per driver can support.** "Fixed-route data
   'could prove valuable for feature engineering and the early stages of model training',
   but 'different routes are needed' for late-stage training and testing, because
   'attackers would rarely follow exactly the same path as the legitimate owner' and
   therefore 'route-dependent authentication features are unreliable for real-world
   deployment' (Kidmose, Kidmose & Zou, arXiv:2510.25856, 2025). With one drive per driver
   we can characterise behavioural separability within a controlled route, but we cannot
   demonstrate cross-session generalisation; notably, no published study was found that
   reports both a within-trip and an across-trip split for the same data and model, so the
   magnitude of that gap remains unquantified in the literature."

7. **Optional, on the heavy-vehicle gap.** "Driver identification research is almost
   entirely confined to passenger cars on OBD-II; no study using SAE J1939 or heavy-truck
   CAN data with reported identification accuracy was located, and the newest and most
   methodologically careful raw-CAN dataset covers four passenger cars only (Kidmose et
   al., arXiv:2510.25856, 2025). The one head-to-head comparison available finds trucks
   harder than sedans at the same driver count — 50.0% versus 62.1% top-1 at five drivers —
   attributed to truck state responding less sensitively to driver inputs because of load
   and power (Lu, arXiv:2401.06986, 2024), though that study uses 1 Hz GPS rather than CAN."

---

## 8. Follow-ups worth the user's institutional access

1. **Dološ et al. 2020 (FSI:DI 35) and 2021 (IJAMCS 31(4), DOI 10.34768/amcs-2021-0040)** —
   the only work that appears to make our exact split-validity argument for driver ID. Both
   full texts returned 403. Highest value per page of anything on this list.
2. **Zeng et al., ITSC 2020, DOI 10.1109/ITSC45102.2020.9294439** — the 395,000 km
   cross-condition study. IEEE paywall; abstract alone already supports the argument, and
   the experiments would quantify it.
3. **Sohail et al., Tsinghua Science and Technology, DOI 10.26599/TST.2025.9010097** —
   recent review; only the metadata page was reachable. If it contains a comparison table
   with driver counts, it would be the single best citation for §1.
4. **Jafarnejad PhD thesis, University of Luxembourg (orbilu.uni.lu, 10993/42721)** — a
   whole thesis on ML methods for driver identification; the host's TLS certificate chain
   could not be verified from this environment, so it was not retrieved. Likely contains an
   explicit protocol discussion.
5. **KCID dataset itself (DTU Data, doi:10.11583/DTU.30483005)** — 16 drivers, 4 vehicles,
   raw CAN at 1,000–2,500 Hz, both fixed and daily routes, with demographics. It is the
   only public dataset that would let us run the cross-route and cross-vehicle evaluations
   our own data cannot support, and no identification baseline has been published on it.
