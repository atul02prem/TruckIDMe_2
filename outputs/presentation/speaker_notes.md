> **⚠️ SUPERSEDED (2026-11-19)** — notes for the earlier 36-slide deck (artifact R3uPgxXjSk2B62yYCCh4pk). The final talk uses `speaker_notes_final.md` (deck Paav8N29raq76CybVBQ2A8). Kept for the record.

# Speaker notes — TruckIDMe: Driver ID with Mantis

Thursday 19 November 2026 · 25 min talk + 10 min Q&A

Speaking time is estimated at 140 words per minute.

**Main slides (1–29): 4,359 words ≈ 31 min if read in full.** The notes are fuller than what you need to say; use them as prompts, not a script.

---

## The question: identify a driver from CAN data, and refuse a stranger.

### Slide 1 — Who’s driving?

*99 words · ≈ 42 s*

Opening line: every truck carries a CAN bus that records how it is being driven — pedal, gear, speed, engine response — many times a second. The question is whether that stream is a fingerprint. Two versions of the question: can we name which of the 46 drivers is driving, and, the harder and more useful one, can we tell when the driver is someone we have never enrolled? The model is Mantis-8M, a pre-trained time-series foundation model. The talk is built around one picture — the design space — and six experiments that each searched part of it.

### Slide 2 — Two tasks, one dataset

*162 words · ≈ 69 s*

Closed set is the textbook question: everyone is enrolled, which one is this? Chance is one in 46. Open set is the question a real system faces: a driver who was never enrolled turns up. A good system should say "I do not know you". We measure that with AUROC: how often a stranger scores as more unfamiliar than an enrolled driver, where 0.5 is a coin toss. Because only 46 people exist, we hold out 10 as strangers, enrol 36, and repeat with five different draws so one lucky draw cannot carry the result. Open set is the primary task; I will come back to it last. The data: 46 usable drivers after excluding four with broken logs, one drive each, 50 CAN channels that passed a leakage and quality audit. Every drive is split in time — the model learns from the first 70% and is tested on the last 25%, with a gap between so no window is shared.

### Slide 3 — Closed set looks solved — on small cohorts

*197 words · ≈ 84 s*

What exists already. On small cohorts, closed-set identification from CAN data is close to solved: Enev and colleagues reach 100% among 15 drivers, and 87% from the brake pedal alone with 15 minutes of training; Kwak reports over 99% among 10. Two cautions about those numbers. They come from 10 to 15 drivers, and several draw training and test data from the same drives — Enev uses 90/10 cross-validation over snippets, Lee uses overlapping windows — which makes the task easier than ours, where the test is a later, separate part of each drive. Lee's "65.7% on unknown drivers" sounds like stranger detection, but in the paper it is telling two new drivers apart — chance is 50%. Shin shows the drift problem: a model that includes older data falls to 28 to 49% on recent driving, against 66 to 78% when trained on recent data only. The closest modern work is DriveDNA, 465 drivers: a trained encoder reaches an AUROC of 0.935 verifying unseen drivers across drives, and the foundation model MOMENT, used frozen, reaches 0.636. KCID's critique — fixed routes, decoded data, low sampling rates — applies to our dataset too: one truck, one route.

### Slide 4 — From CAN signals to a decision

*143 words · ≈ 61 s*

Walk left to right. Each drive is cut into windows, and every channel is resampled to exactly 512 points, because Mantis only accepts 512. Mantis is univariate: it sees one channel at a time, cuts it into 32 patches of 16 points, runs them through six transformer blocks, and we read the output out after one of those blocks. That gives 256 numbers per channel; 50 channels give 12,800 numbers per window. Then two read-outs. Closed set: project with LDA, which finds the directions that best separate drivers, and assign the window to the nearest driver's average. Open set: the same projection, then normalise and whiten, and measure the cosine distance to the nearest enrolled driver; a driver's score is the median over their windows. Large distance means stranger. Two arms: frozen leaves Mantis untouched; fine-tuned retrains every weight on the enrolled drivers.

### Slide 5 — Inside Mantis, one channel at a time

*360 words · ≈ 154 s*

Mantis is a small transformer built for classifying time series, not forecasting them. We use the original checkpoint, Mantis-8M, at 8.1 million weights. It sees one channel at a time. Each window of one signal is resized to 512 points and cut into 32 patches of 16. The token generator looks at every patch three ways: its shape, after normalising the window to mean zero and unit spread; its change, the first difference between neighbouring points, also normalised; and its level, the raw mean and spread of the patch, encoded at nine scales from 0.0001 to 10,000 so that absolute values survive normalisation. These are joined and projected into 32 tokens of 256 numbers. A learned [CLS] summary token is added in front, with sinusoidal position encoding, and the 33 tokens pass through six transformer blocks of eight attention heads each. We stop early: the frozen arm reads out after block 1 and the fine-tuned arm after block 3, so later blocks are never computed. From the chosen block we take the mean of the 32 patch tokens, 256 numbers, which beat the [CLS] token and the 512-number combination. Every channel goes through the same weights independently, and the 50 results are concatenated into 12,800 features. Pre-training data: Mantis was trained without labels, by contrastive learning: two randomly cropped and re-stretched views of the same series, cropping up to 20 percent, should map close together and views of different series far apart. The original Mantis used a real-world corpus of about 1.8 to 1.89 million single-channel series, the one assembled for NuTime: the UCR archive, 128 datasets of sensor, motion and shape outlines; the UEA archive, 30 multivariate datasets split into single channels, which is most of the corpus; and eight more datasets: epileptic and sleep EEG, human activity, gestures, two bearing-fault sets, ECG and EMG. None of it is vehicle or CAN data, so on our truck the encoder works out of domain. A newer Mantis, released in 2026, is trained only on synthetic series; we did not use it. One caveat for the level view: it carries raw magnitudes, which is why the leakage audit mattered so much.

## Pre-processing: which drivers and signals the model may use, and why.

### Slide 6 — From raw logs to the model’s input

*108 words · ≈ 46 s*

Before any model, the data had to be cut down to what can honestly be used. Drivers first: of 50 participants, one logged CAN too sparsely, and three had a logger clock stuck at its factory default date — we confirmed that against GPS time, an independent clock the truck cannot influence. That leaves 46. Signals: the raw files have 306 columns; 102 of them are CAN signals. Over three rounds of audit, 52 were excluded, leaving 50. The next slides explain why — and the rule is that a signal is never dropped because dropping it helps accuracy; only because of leakage or data quality, with evidence.

### Slide 7 — If a signal tells you which trip this is, does it tell you who drove?

*126 words · ≈ 54 s*

Ask the room this question and let it sit for a second. Normally, knowing which trip a recording came from tells you little about the person. Here it tells you everything: each driver drove once, so trip and driver are the same variable. That makes leakage the central danger. An odometer reading identifies the trip perfectly — eta-squared, the share of a signal's variance explained by who is driving, is essentially 1 — yet it contains no driving behaviour at all. The same goes for anything set by when or where the drive happened: starting fuel, ambient and engine temperatures, barometric pressure. A model using them would look excellent and fail completely on the same person's next drive. So every signal had to earn its place.

### Slide 8 — Three kinds of signal need three different checks

*158 words · ≈ 68 s*

Why types matter. A continuous signal like speed has a value between any two readings, so averaging and interpolating it is meaningful, and eta-squared — how much of its variance is explained by the driver — is the right leakage check. A step signal like gear has only a few codes; an average gear of 4.3 does not exist, so the right check is an association measure between categories, Cramér's V. An event signal is mostly absent — a command message sent only while something is commanding — so you check how often it fires and where in the drive. Our first audit used eta-squared for everything, which meant 21 signals had never been checked by a test that applies to them. The re-audit tested each by type. Of the 50 signals the model uses, 44 are continuous, 6 are step, and none are events. The taxonomy is the standard one from automotive tooling, not our own invention.

### Slide 9 — Why each group was dropped

*160 words · ≈ 69 s*

The 52 exclusions, grouped by reason. Thirteen are counters and trip-state levels: their eta-squared is essentially one, because an odometer reading names the trip. Five are ambient and service history — tank temperature, outside air temperature — flagged loudly by the statistic. Sixteen are the thermal and electrical family; five are flagged by their own numbers, but nine score below 0.2 and are excluded on physical reasoning alone: their level follows the weather and how long the engine has run, which here is the day and therefore the driver. That is the softest group, and we say so. Six event signals are mostly absent, and five of them turned out to be fields of a single message, so the input was triple-counting it. The re-audit removed nine more: a constant, a sensor-warm-up group, a weather variable, a governed setpoint, and one decode error. Finally three on data quality. The rule throughout: no signal was dropped because removing it raised accuracy.

### Slide 10 — Values the dictionary forbids

*150 words · ≈ 64 s*

Two examples of how a problem was found and resolved, straight from the reports. Left: SPN 4154, the fractional part of engine torque. The data dictionary says it can only be 0 to 0.875%. In the data, 9.31% of samples are 13, 125 or 138 — up to 158 times the legal maximum. The values are sums of two components, the signature of a bit-packing error in the CSV export. Before, it was kept; after checking the dictionary, it was excluded. This also tells us the decoder may be wrong elsewhere, which is stated as a limitation. Right: SPN 2979, a two-state flag whose "not available" code is far above its real range. 28.57% of its samples hold that code, and interpolating across it produced impossible values like 3.7 in 40% of resampled points. It was excluded; after that, the worst remaining step signal has at most 0.65% invented values.

### Slide 11 — Can we trust the input?

*119 words · ≈ 51 s*

A short slide, but it is what makes the rest credible. First, the window tensors the model reads were recomputed from raw data for 180 sampled windows and matched exactly, to the last bit. Second, resampling: Mantis needs 512 points, so every channel is linearly interpolated. That is correct for continuous signals like speed, and slightly wrong for step signals like gear, where it can invent a value like gear 3.5 at a shift. We measured it: at most 0.65% of values, at every window length. The two signals where interpolation did real damage were excluded. Third, the frozen embeddings: 212 checks across 40 files. Channels were dropped for data quality and leakage, never because dropping them raised accuracy.

## The method: a design space, searched without selecting on test.

### Slide 12 — The design space: eight choices

*177 words · ≈ 76 s*

This is the picture that stays with us. Eight choices sit between the 50 signals and a decision: which signals, how long a window, how to resample it to Mantis's 512 points, whether to fine-tune, which output token Mantis gives us, which transformer block to read from, which classifier names the driver, and how to score a stranger. We moved through the map one choice at a time. Each choice was fixed on validation data before the next experiment started, so later experiments build on earlier ones instead of searching everything again. On channels, the model always sees all 50. In exp05 we tried narrower sets: the 11 signals the driver directly commands, 11 chosen at random, and 15 ranked by an attention model. All three did worse than all 50. The attention-picked set came closest, but it was ranked using the same training data, so that number is flattering. From here, every experiment slide shows this map: navy is what that experiment tested, orange is what it chose, an orange outline is a choice carried forward.

### Slide 13 — Choose on validation, report on test

*136 words · ≈ 58 s*

The most important methodological point in the project. Every choice was made on validation data — the training part of each drive, split again — and the test part was touched only once a choice was fixed. Before each comparison, the rule was written down: for example, switch the read-out block only if the new one wins by two points on at least three of four windows. Some of those rules said no, and we kept the old choice. The best cautionary example: we tried 1,300 ways of scoring strangers. The single best on validation scored 0.806. On test it collapsed to 0.549 — barely above a coin toss. That is what selecting the maximum of many noisy numbers does. Choosing by the median across the sweep gave a scorer that held up: 0.689 on test.

## The ladder: six experiments, each lighting up part of the map.

### Slide 14 — Does frozen Mantis see drivers at all?

*122 words · ≈ 52 s*

The first experiment asks the simplest question: before we train anything, does the pre-trained encoder put drivers apart? There is a trap here. Early windows of every drive look alike — engine cold, leaving the depot — so an encoder could cluster windows by time-in-drive and look as if it separates drivers. So we measured both: how much each embedding dimension varies between drivers, and how much it varies between phases of the drive. Driver wins by about four times at every window length. So identity is in there. But naming the driver with the simplest read-out — the nearest driver average — reaches only 10.6% among 46. That gap, between information present and information used, is what the next experiments chase.

### Slide 15 — Does pre-training matter? Does the read-out?

*127 words · ≈ 54 s*

Four arms of the same architecture: frozen, training only the classifier head, fine-tuning everything, and training from random weights. The from-scratch arm is the control: without it we could not say the pre-training helps rather than just the transformer. Result: pre-trained and fine-tuned beats scratch by 14 points, 36-way. Second, three read-outs on the same embeddings disagree by up to 8 points, and LDA — which finds the directions that best separate drivers — is best. Two attention read-outs that weight channels overfit badly, around 11%. And open set: every arm, every one of five standard scoring rules, sat near 0.5. At this point it looked as if strangers simply cannot be told apart. Hold that thought: two experiments later it turns out to be the scoring.

### Slide 16 — Which signals, and how much context?

*117 words · ≈ 50 s*

Mantis encodes each channel separately, so for the frozen encoder a channel subset is just a slice of the embedding — we verified slicing equals re-encoding. That made channel questions cheap. The obvious hypothesis was that identity lives in what the driver commands: accelerator, brake, gear. Those 11 actuated signals scored 13.8%, below every one of five random sets of 11 channels, at 18.2% on average. So the engine's response carries identity too, and we kept all 50. Windows: Mantis always takes 512 points, so a longer window means more context but coarser time resolution. For the frozen encoder, longer wins: 20.3% at 30 seconds, 27.7% at 120. Remember this — it flips for the fine-tuned arm.

### Slide 17 — Which summary of the signal to read?

*127 words · ≈ 54 s*

Mantis gives three ways to summarise a channel. The CLS token is an extra slot whose job is to summarise; the mean token averages the 32 patch outputs; combined puts both side by side, 512 numbers instead of 256. We had been using CLS, chosen early with the weak nearest-centroid read-out. Re-chosen properly on validation, with three read-outs, at all four windows: mean wins every time, by 7 to 12 points. Combined never beats mean — and it contains mean exactly, so a perfect read-out could just ignore the CLS half. It loses because twice the features from the same number of training windows is harder to fit. Later checks, reported but not used to choose: mean also leads for open set and for the fine-tuned arm.

### Slide 18 — Fine-tuning, and rescuing the open set

*137 words · ≈ 59 s*

The fine-tuned arm, end to end. First, its window, chosen on validation: 30 seconds — exactly the frozen encoder's worst. Fine-tuning learns from examples, and 30-second windows give four times as many training examples as 120-second ones. At 46-way it reaches 43.1%. Then the open set. We swept 1,300 ways of scoring a stranger: ten projections, five transforms, and fourteen scoring rules, four of which compare against a driver prototype built four ways. The next section takes that sweep apart. Choosing each step by its median across the sweep gave: project with LDA, normalise and whiten, average each driver into one point, and measure cosine distance. Written down before any test window was scored. On the same embeddings exp04's scoring gives 0.514; this gives 0.689. The near-chance open set was a scoring problem, not an encoder problem.

### Slide 19 — Read out earlier — but only when frozen

*153 words · ≈ 66 s*

The last experiment went back to two choices we had never tested: which transformer block to read from, and how to resample. Mantis has six blocks; we had been reading after the third, as the Mantis paper recommends. For the frozen encoder we measured all six, on validation: accuracy falls steadily with depth at every window. The first block beats the third at all four windows, so under the rule we wrote beforehand the frozen arm moves to block 1, and its best window becomes 90 seconds. Then the same question for the fine-tuned arm: block 1 wins at only two windows and loses 13 points at 30 seconds, so it stays at block 3. A plausible reading: frozen wants the earliest, least-processed view of the signal, while fine-tuning needs the extra blocks to adapt. Bin averaging, a textbook alternative to interpolation, was better on only two of five partitions, so interpolation stays.

### Slide 20 — What each step bought

*115 words · ≈ 49 s*

One picture of the whole climb, all on test. Closed set: the first look, 10.6%. The same embeddings with a better read-out, 23.2% — the read-out alone more than doubled it. Longer windows, 27.7%. The mean token, 36.7%. Then reading out at block 1 with 90-second windows: 44.9% for the frozen encoder, level with the fine-tuned arm's 43.1%. Open set: the bars start at chance, 0.5. The old scoring on fine-tuned embeddings barely leaves chance. The pre-registered scoring takes it to 0.689, and the frozen encoder at its own configuration reaches 0.717. Note that every big step came from how we read the encoder and how long a window it sees, not from training it.

## The results: closed set, then open set, the primary task.

### Slide 21 — Naming the driver: both arms land together

*115 words · ≈ 49 s*

The closed-set answer. Frozen Mantis, read out after the first block on 90-second windows, names the right driver among 46 in 44.9% of windows. The fine-tuned arm reaches 43.1%. Chance is 2.2%, so both are about twenty times chance, and on the 36-driver partitions they are within each other's error bars. Why does frozen have no error bar? Nothing in it is random: no training, and LDA is deterministic, so it gives the same number every time. Earlier we had reported that fine-tuning adds 16 points. That comparison ran the frozen encoder at the fine-tuned arm's settings, including 30-second windows, which are the frozen encoder's worst. Most of that gap was the window, not fine-tuning.

### Slide 22 — 1,300 recipes for scoring a stranger

*162 words · ≈ 69 s*

The open-set number depends as much on how you score a stranger as on the encoder, so here is the scoring in full. A recipe has four steps. First, shrink the 12,800 features: principal components at nine sizes, or LDA, which uses the enrolled drivers' labels to keep only the directions that separate them. Second, an optional transform: L2-normalising keeps only a window's direction, and whitening gives every direction equal spread. Third, score each window. Sixteen options measure the distance to the nearest enrolled driver's prototype: four distances times four ways of building a prototype. Ten more are standard outlier detectors that need no prototype: nearest neighbours, local outlier factor, a Gaussian mixture, isolation forest, a one-class SVM, and the confidence and entropy of a classifier. Fourth, a driver's score is the median over their windows, and AUROC compares strangers with enrolled drivers. Ten times five times twenty-six is 1,300. All of it ran on validation; the test period was not touched.

### Slide 23 — Each step chosen by its median, not by the best cell

*223 words · ≈ 96 s*

How we chose among 1,300 recipes without fooling ourselves. For each option at each step, take the median score over every recipe that uses it. That is far steadier than the single best recipe, which is mostly luck. The medians chose LDA, L2-normalise then whiten, one mean per driver, and cosine distance, and this was written down before any test window was scored. Look at the left card. Every outlier detector that ignores driver identity, such as nearest neighbours, isolation forest or a one-class SVM, scored below a coin toss on the median. Every rule that uses the labels did better. My reading is that strangers are not unusual windows in general; they are unusual relative to the enrolled drivers, so you need a space built from the drivers to see them. On test: the earlier scoring gives 0.514 on these same embeddings, the median-chosen one 0.689. The best single recipe, 0.806 on validation, fell to 0.549. Caveats: the sweep ran on one partition, on fine-tuned embeddings; the frozen arm uses the same recipe untuned. Two LDA variants not chosen in advance reached about 0.72 on test; we report them only as exploratory. The chosen recipe also resembles the classic speaker-verification back end, LDA followed by cosine scoring (Dehak et al., 2011), although we found it by the sweep, not by borrowing it.

### Slide 24 — Refusing a stranger: real, but weak

*134 words · ≈ 57 s*

The primary task. Pool each driver's test windows into one score and ask: is a stranger scored as more unfamiliar than an enrolled driver? Frozen does this 72% of the time, fine-tuned 69%, against 50% for a coin toss. Comparable. But two honest caveats. First, frozen's number moved from 0.611 on validation to 0.717 on test: with only 46 drivers per partition, driver-level AUROC swings, and fine-tuned's 0.689 is the more trustworthy figure. Second, translate it into a threshold you could deploy: if you insist on accepting 95% of enrolled drivers, 82% of strangers are accepted too. The signal is real and well above chance — but this is not yet a security system. And every number is bounded by one fact: each driver drove once, so a stranger is also a new day.

### Slide 25 — Our open-set number, in context

*169 words · ≈ 72 s*

How should 0.7 be read against the literature? Carefully, because no study we reviewed asks exactly our question. DriveDNA is the closest and the strongest: with an encoder trained on 212 other drivers, it verifies unseen drivers at an AUROC of 0.935, and queries come from different drives, which removes the "new day" confound we cannot remove. But it is verification — is this the person they claim to be — not detection of someone never enrolled, and its encoder learned from hundreds of drivers, where ours learned from 36 or none. Its frozen foundation model, MOMENT, scored 0.636 — the closest analogue to our frozen arm. Lee's 65.7% is a two-way naming task with 50% chance. Shin flags one intruder among four drivers. Kwak sets an alert threshold but reports no rejection metric. So our 0.7 is the first stranger-detection AUROC we know of on this kind of data, and it is modest; the honest comparison is that trained, multi-drive encoders do much better at a related task.

### Slide 26 — Two paths through the map

*84 words · ≈ 36 s*

The picture we started with, now resolved. Most of the map is shared: all 50 channels, interpolation, the mean token, LDA, and the pre-registered open-set scoring. The two arms part on exactly two choices, and they part in opposite directions: the frozen encoder wants long windows and the earliest block, the fine-tuned encoder wants short windows, for more training examples, and a deeper block to adapt. Each path was chosen on validation under rules fixed in advance, and each lands in the same place.

### Slide 27 — What the literature led us to expect

*153 words · ≈ 66 s*

Three predictions from the literature, and how they held up. The Mantis paper says intermediate layers beat the final layer, and that pre-training gains live mainly there. We agree and go further: for our frozen encoder the very first block is best, and accuracy falls with every block after it. The EEG paper, by the same group, found that freezing Mantis on EEG causes a huge drop and fine-tuning is necessary. On CAN data we found the opposite, once the read-out was chosen properly: frozen at block 1 matched full fine-tuning. DriveDNA found a frozen time-series foundation model, MOMENT, no better than simple descriptors, and concluded that generic pre-training does not encode driver identity without adaptation. We partly agree: the identity was in our frozen embeddings from the start, but the default read-out used little of it. Caveat on all three: different models, different data, different tasks; these are directions, not head-to-head numbers.

### Slide 28 — Read the encoder well before you retrain it

*158 words · ≈ 68 s*

Three things to take away. First: how you read a foundation model matters more than whether you retrain it. The read-out, the output token, the block and the window took the frozen encoder from 10.6% to 44.9%, level with full fine-tuning. Second: full fine-tuning updates all 8.6 million weights, and that helps when there is plenty of data — plus 18 points with about 1,500 training windows — and hurts when there is not, minus 3.6 points with 341. That is exactly the regime parameter-efficient methods like LoRA are built for, which is the obvious next experiment. Third: refusing strangers works, at about 0.7 AUROC, but it is weak, and with one drive per driver we cannot separate a new person from a new day. More drives per driver would answer that. And the method lesson: selecting the best of many configurations on noisy data will fool you; choose by the median, and write the rule down first.

### Slide 29 — What we would do next, and why

*168 words · ≈ 72 s*

Seven directions, each tied to something we measured. The first is the most important. Full fine-tuning updates all 8.6 million weights; it helps when there are many training windows and hurts when there are few. Parameter-efficient methods such as LoRA or BitFit train a small fraction of the weights and are designed for exactly that regime. Second, Mantis encodes every channel separately, so cross-channel structure, how the engine responds to the pedal, is only combined after the encoder. The Mantis paper's own appendix shows a channel adapter in front of the encoder helping on ten multivariate benchmarks. Third, and the one that bounds every open-set number: one drive per driver. More drives would let a stranger be a new person on the same kind of day. The rest are smaller: overlapping windows for more training data, three drivers whose clock fault is recoverable, holding step signals like gear instead of interpolating them, and a fuller open-set evaluation, including the energy score and identity verification as DriveDNA frames it.

## Backup slides for questions.

### Slide 30 — Splits, partitions and what “5” means

*106 words · ≈ 45 s · backup*

If asked how the open set is evaluated. Each of five partitions draws ten strangers at random, stratified by the awareness group of the original study, so each partition holds out three, three and four from the three groups. These are not folds: five times ten is more than 46, so a driver can be a stranger in more than one draw. Within each partition, enrolled drivers are learned from their first 70%, and both enrolled drivers and strangers are scored only on their last 25%, so the comparison is fair in time. The error bars on open-set numbers are the spread over these five draws.

### Slide 31 — What each step does, and why

*145 words · ≈ 62 s · backup*

If asked what the read-outs and scoring actually do. A linear probe is a logistic regression over all 12,800 numbers. LDA, linear discriminant analysis, finds the few directions along which drivers differ most relative to how much each driver varies; with 46 drivers there are at most 45 such directions, 35 for 36 enrolled. Each driver becomes one average point in that space, and a window goes to the nearest. The forest uses no distances at all. For strangers: project with the same LDA, normalise each window to unit length so only its direction counts, whiten so no direction dominates, and measure the cosine distance to the nearest enrolled driver. A large distance means unfamiliar. A driver's score is the median over their windows, which ignores a few odd windows. AUROC is the probability that a random stranger scores higher than a random enrolled driver.

### Slide 32 — Frozen vs fine-tuned, same block and window

*92 words · ≈ 39 s · backup*

If asked whether full fine-tuning destroys the pre-trained features. Not in general: at 30 seconds, block 3, it adds 18 points. But read down the columns: as training windows drop from about 1,500 to about 340, the gain shrinks and turns into a loss. That is the classic overfitting regime of updating every weight on little data, and it is what parameter-efficient fine-tuning — LoRA, or training only the last few blocks — is designed for. These are validation numbers on one partition, so each cell is good to roughly three points.

### Slide 33 — Who is hard to name, and how much data enrolment needs

*122 words · ≈ 52 s · backup*

The original study split drivers into three groups by what they were told about a cyberattack during the drive. Naming accuracy is level across groups, so the attack conditions did not make anyone harder to identify. Rejecting strangers varies more, but each group's open-set number pools only 15 to 20 strangers, so treat the spread as noise. On the right: if each driver is enrolled with less of their drive, accuracy falls steadily and is still rising at the full 70%, so a longer enrolment drive would help. These were measured at the matched configuration, block 3 at 30 seconds, before the frozen arm moved to block 1. The attack itself targeted the instrument cluster's bus, not the J1939 signals we use.

### Slide 34 — What bounds these numbers

*134 words · ≈ 57 s · backup*

The limits, in order of importance. The one that bounds everything: each driver drove once, on one day. When we hold a driver out as a stranger, they differ from enrolled drivers both as a person and as a day — weather, traffic, the truck's state. So part of any open-set separation may be the day, not the person; our numbers are an upper bound on recognising people. Second, with 46 drivers, driver-level AUROC moves by around 0.1 between splits, so 0.689 and 0.717 are not distinguishable. Third, the open-set scorer was tuned on the fine-tuned arm. Then smaller points: some fine-tuned decisions rest on one partition because each costs GPU hours; gear and similar signals are interpolated, measured to be under 0.65% invented values; and learning rate and batch size were never tuned.

### Slide 35 — Sources

*42 words · ≈ 18 s · backup*

Full references. The ORNL dataset is described by Lanigan and colleagues, whose study was about driver response to a cyberattack; driver identification is our use of their data. DriveDNA's author list is not reproduced here; take it from arXiv 2607.23822 before printing.

### Slide 36 — Sources for the scoring rules and future work

*94 words · ≈ 40 s · backup*

Where the scoring rules and the future-work methods come from. The outlier detectors in the sweep are standard: local outlier factor, one-class SVM, isolation forest, nearest-neighbour distance, Mahalanobis distance, and classifier confidence. The chosen recipe, LDA followed by cosine scoring, resembles the classic speaker-verification back end of Dehak and colleagues; we reached it through the sweep, not by borrowing it. LoRA and BitFit are the two parameter-efficient fine-tuning methods named on the future-work slide, and the energy score is the open-set score we could not compute because the fine-tuned classifier weights were not saved.
