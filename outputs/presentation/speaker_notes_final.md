> **SUPERSEDED (2026-12-01)** by `speaker_notes_capstone.md`, which follows the final 23-slide deck `Capstone_presentation.pptx`. Kept for reference.

# Speaker notes — final capstone presentation

Final talk deck: https://claude.ai/artifact/Paav8N29raq76CybVBQ2A8 · 19 November 2026 · 25 min talk + 10 min Q&A

Timing is estimated at 140 words per minute. Notes marked “if asked” are Q&A material, not part of the timed talk.

## Timing at a glance

| # | Slide | Words | Time |
|--:|---|--:|--:|
| 1 | Who is driving this truck? | 74 | 0:32 |
| 2 | Who is actually driving this truck? | 252 | 1:48 |
| 3 | Many signals, many rates, one bus | 198 | 1:25 |
| 4 | What others found, and what we take from it | 434 | 3:06 |
| 5 | A probe, not a contest | 305 | 2:11 |
| 6 | Mantis: the generalist we probe | 281 | 2:00 |
| 7 | Three kinds of signal, each tested its own way | 304 | 2:10 |
| 8 | From 102 signals to 50 | 455 | 3:15 |
| 9 | From a drive to a decision | 278 | 1:59 |
| 10 | Eight choices between the signals and a decision | 557 | 3:59 |
| 11 | Four safeguards before any number counts | 306 | 2:11 |
| 12 | A first look, and what pre-training is worth | 246 | 1:45 |
| 13 | What the frozen encoder needed | 199 | 1:25 |
| 14 | Fine-tuning, strangers, and two old defaults | 274 | 1:57 |
| 15 | Answering the three probes | 324 | 2:19 |
| 16 | Limitations, next steps, and what we learned | 265 | 1:54 |
| 17 | References | 26 | 0:11 |
| 18 | Questions? | 55 | 0:24 |
| | **Total if every note is read** | | **34:31** |

---

## Section: The problem: who is driving, and whether a pre-trained model's patterns transfer to it

### Slide 1 — Who is driving this truck?

*74 words · about 0:32*

Good morning. My project asks a simple question: can a truck tell who is driving it, using only the data it already broadcasts on its internal network? And the harder part: can it say "I don't know you" to a driver it has never seen? My work probes one specific idea: whether a time-series foundation model, pre-trained on data that has nothing to do with trucks, has learned patterns that transfer to this niche.

### Slide 2 — Who is actually driving this truck?

*252 words · about 1:48*

Start broad and narrow down. Biometrics recognises people from a measured trait. Behavioural biometrics uses how people act rather than what they look like: typing rhythm, gait, voice, and driving.

Why rely on behaviour at all? Because it is continuous: it can check the whole drive, not only the moment someone starts the engine, which is all a key, fob or PIN does. There is nothing to carry, so nothing to lend, share or steal. And for a truck it needs no added hardware and no camera: the truck already broadcasts how it is being driven. Fleets need exactly this, to catch unauthorised use, a driver swap mid-shift, or theft.

Within behavioural biometrics, driver identification uses how someone drives; Enev and colleagues showed in 2016 that a vehicle's own sensor data can fingerprint drivers. Our niche is a heavy truck, using only its J1939 CAN bus, including drivers the system has never seen.

There are two versions of the task. Closed set: every driver is enrolled, and the model picks one; chance among our 46 drivers is 2.2%. Open set: some drivers were never enrolled, and the model must say "I don't know you"; we score that with AUROC, where 0.5 is a coin toss. Open set is the harder and more realistic one.

And our angle on all this: we are not building a bespoke model. We are probing whether patterns a time-series foundation model learned in pre-training, on data that has nothing to do with trucks, transfer to this niche.

---

## Section: The data in detail and what prior work has tested

### Slide 3 — Many signals, many rates, one bus

*198 words · about 1:25*

This is what the data actually looks like. Thirty seconds from one driver, about half an hour into the drive. The driver lets off the pedal, the brakes draw down the air pressure, the gearbox steps down from fifth to first, and then the driver pulls away and the gears climb back up to fourth. You can see the engine speed saw-tooth with every shift.

The important property is on the labels: every signal arrives at its own rate. In these same 30 seconds the pedal has nearly 1,500 samples and the brake air pressure has 30. Across our 50 channels, rates run from 1 Hz to 100 Hz, with the largest group at 10 Hz. Each signal keeps its own timestamp, so there is no common clock to line them up on; and 44 are continuous while 6 are step signals such as gear.

The release has more than CAN: a VBOX GPS with a motion sensor, a second GPS, and a wristband recording heart rate and skin conductance. We use only the CAN bus, because that is the part every truck already has; the second GPS served only to check that the loggers' clocks were right.

### Slide 4 — What others found, and what we take from it

*434 words · about 3:06*

Eight lines of prior work, each with what they did and what we take from it.

Enev 2016 and Kwak 2017 are the classical foundation. Ten to fifteen drivers, standard machine learning, SVMs, random forests, k-nearest neighbours, on statistics computed over windows of CAN data. Closed-set identification is near-perfect at that scale, and Enev found the brake pedal alone identified drivers 87% of the time. Our takeaway: driver inputs carry identity. The caution: Enev's cross-validation mixes snippets of the same drives into train and test, which makes the task easier than ours, and neither study tests strangers.

Gahr 2019 used steering data from 72 drivers with a recurrent network, a bidirectional GRU, and voting across windows. Accuracy fell from 76% with 15 drivers to 36% with 72. Takeaway: results on ten drivers do not carry over to a larger pool, so our 46 drivers are a harder setting than most of the literature.

Shin 2025 used a compact ResNet CNN on three registered drivers plus an intruder, retrained over time on a machine-learning-operations platform. Trained on older data, accuracy fell to 28 to 49%, against 66 to 78% on recent data. Takeaway: driving drifts across sessions. We only have one session per driver, so our numbers are an upper bound.

Lee 2025 combined an attention encoder with a prototypical network: each driver is represented by the average of their window embeddings. That prototype idea is what we use to score strangers. Their "65.7% on unknown drivers" is a two-way test where chance is 50%, so we do not compare with it directly.

Kidmose 2025 reviewed open driver-fingerprinting datasets and released KCID, sixteen drivers in four cars over repeat sessions. Their critique, fixed routes, decoded data, low rates and single sessions, applies to the ORNL data too, and KCID is the dataset that could test our results across days.

The shaded rows are foundation models. DriveDNA is the closest modern work: 465 drivers. An encoder trained on their own data verifies unseen drivers at an AUROC of 0.935; MOMENT, a general foundation model used as-is, reaches 0.636. That is the only foundation-model result on driver identification we found, and the natural comparison for our open-set number.

Mantis is our backbone: a small transformer, about 8 million weights, built for classifying time series rather than forecasting, and pre-trained without labels. Small enough to fine-tune on one GPU.

Gnassounou 2025 is the evidence that this kind of transfer can work: a fine-tuned Mantis beat models built specifically for EEG. They also found that keeping it frozen cost accuracy, which is why we test both frozen and fine-tuned.

---

## Section: Our approach: a top-down probe of a pre-trained model

### Slide 5 — A probe, not a contest

*305 words · about 2:11*

Before showing any results, here is the mindset I started with, because it shapes how to read everything after.

The constraint first. Each driver drove once. Cut into 90-second windows, that leaves about 20 windows per driver to learn from. That is far too little to train a deep model from scratch. So realistically there are two routes.

Bottom-up: design features for each signal by hand, catch22 or simple window statistics, and train a classifier on them. It works, but it takes domain effort, and it learns nothing from anywhere else.

Top-down, which is what I chose: borrow a model that has already learned what time series look like, from 1.89 million public series, and fit only a light read-out on top. Like using a general-purpose chatbot for a niche task instead of training your own.

There is a second reason this fits our problem: the open set. A classifier only knows the drivers it was trained on; ask it about a stranger and it will still pick one of its known names. A pre-trained embedding is different: it can describe any driver, enrolled or not. So a stranger can be placed in the same space and scored by how far they are from each enrolled driver's average, which is the prototype idea from Lee and colleagues. And a new driver can be enrolled by storing their average, with no retraining.

So I frame this capstone as a probe, not a contest. Three questions. One, transfer: do patterns learned in pre-training identify truck drivers at all? Two, features: can a pre-trained model stand in for hand-crafted features? Three, strangers: can its embedding turn away drivers it has never seen? The goal is to find out whether a foundation model can handle this use case, not to beat classical methods by a fraction of a point.

### Slide 6 — Mantis: the generalist we probe

*281 words · about 2:00*

This is the generalist we are probing: Mantis-8M. Its size: 8.1 million weights, about 32 megabytes, six transformer blocks 256 numbers wide. For comparison, that is small by foundation-model standards, which is exactly why it can be fine-tuned on a single GPU with our small dataset.

What it learned from: 1.89 million public time series, the corpus assembled for the NuTime model. Most of it, about three quarters, is the UEA archive of multi-channel benchmark series. A small slice is the UCR archive of short single-channel benchmarks. The rest, about a quarter, comes from eight datasets: sleep and epilepsy EEG, ECG, EMG, human activity recognition, gestures and machine faults. None of it comes from vehicles. And it learned without labels: two random crops of the same series, stretched back to full length, should look alike to the model; crops of different series should not. That is contrastive learning.

How it reads a window: one channel at a time. The window is resized to 512 points, cut into 32 patches, and each patch is described three ways: its shape, its point-to-point changes, and its raw level, so absolute values are not lost. A six-block transformer turns those into 256 numbers per channel.

Why Mantis: it was built for classification rather than forecasting, which is our task; it is small enough to fine-tune on one GPU; and it has been shown to transfer, beating EEG-specific models once fine-tuned.

One property to keep in mind for later: it processes each channel separately. Our 50 channels, pedal, torque, speed, never meet inside the model; they only meet in the read-out on top. So how the engine responds to the driver's pedal is never modelled directly.

---

## Section: Pre-processing: signal types, their tests, and the audit from 102 signals to 50

### Slide 7 — Three kinds of signal, each tested its own way

*304 words · about 2:10*

Before any model, every signal had to earn its place. The 102 CAN signals come in three kinds, and each kind needs its own test.

Continuous signals, 81 of them, like the pedal and engine speed. The question is: does this signal's average differ from driver to driver? The statistic is eta-squared, the share of the variation explained by who is driving. We measured it on raw samples and on per-window averages.

Step signals, 15, like gear or torque-converter lock-up. An average gear of 4.3 means nothing, so we ask the same question for categories, with Cramér's V.

Event signals, 6, which are silent most of the drive and fire in bursts. For those we measured how often they fire, how much that rate varies between drivers, and where in the drive it happens.

And every one of the 102 was screened for values that never change, and for the "not available" codes J1939 uses, checked against the dataset's own data dictionary.

Why go to this trouble? This chart. Each bar is one drive: the stretch of the truck's odometer it covered, about 23 kilometres. The drives are in date order from top to bottom, and the bars march diagonally because the truck kept accumulating distance. No two bars overlap, across all 46 drives. The gap at the bottom left is about 4,360 kilometres the truck drove between two blocks of the study, which is not in the data.

So the odometer reading alone identifies every driver perfectly, and it contains nothing about how anyone drives. Notice the colours as well: the three groups are interleaved, so the order is the calendar, not the experiment.

With one drive per driver, anything that tracks the day, odometer, weather, engine warm-up, looks like a perfect driver fingerprint. That is the leak this stage exists to remove.

### Slide 8 — From 102 signals to 50

*455 words · about 3:15*

Here is the decision trail, from 102 CAN signals to the 50 the model sees, in three rounds.

Round one, the first audit, removed 40. Thirteen counters and running averages, like the odometer you just saw: their eta-squared is essentially 1.0, and physics says they are trip labels anyway. Six event signals: absent 83 to 92 percent of the drive, and two of them are a message counter and a checksum, protocol bookkeeping rather than driving. Five that record ambient conditions and service history, such as outside air temperature and particulate-filter regeneration history, with eta-squared between 0.94 and 0.99. And a family of sixteen temperatures.

About that temperature family, if asked: nine of its sixteen signals score low on eta-squared, below 0.2, and were excluded on mechanism alone. Their level is set by the weather and by how long the engine has run, which with one drive per driver is the day, and so the driver. The rule is that a statistic never removes a signal on its own, and never keeps one on its own either: a low score means that test found nothing, not that the signal is clean. The evidence recorded for the family is a random-forest drop from 74 to 29 percent when it was removed. Be honest that this number is not cleanly attributable: the leakiest temperatures had been removed one step earlier, so how much of the drop belongs to this family is not known.

Round two re-audited by signal type, and removed nine: a signal that held one value for 13 million samples; four sensor warm-up flags; a dew point, which is weather; accessory load, which the data dictionary defines as cooling fan, compressor and air conditioning; a torque field whose decoded values are up to 158 times its legal maximum; and an engine set point.

Round three removed three on data quality: a throttle signal flat 98 percent of the time, a ratio with multi-second blackouts in every drive, and a flag whose "not available" code would be interpolated into impossible values.

The rule throughout: statistics screen, physics decides, data verifies. No signal was dropped because dropping it raised accuracy.

And one example of the rule at work, on the right. Both of these are sometimes "not available". The warm-up flags are missing anywhere from 0 to 26 percent of a drive depending on the driver, clustered at the start: that is how long the sensor took to warm up, which depends on the weather, so it is the day, so it leaks. Signal 2979 is missing 28.5 percent of the time for every single driver: a fixed protocol cycle that cannot identify anyone. A high missing rate is not the warning sign; a varying one is.

---

## Section: Method: the pipeline and the design space it opens

### Slide 9 — From a drive to a decision

*278 words · about 1:59*

Here is the whole system, left to right.

One: each driver's drive, as the 50 audited channels. Each drive is split in time: the first 70 percent to learn from, a 5 percent gap thrown away, the last 25 percent to test on.

Two: the drive is cut into fixed-length windows, and every channel in a window is resized to exactly 512 points, because that is the input length Mantis was built for. A 50 Hz pedal channel is thinned down to 512 points; a 1 Hz brake-pressure channel is filled in between its real samples. At 90-second windows that gives 1,290 windows across the 46 drivers, each 50 channels by 512 points. At 30 seconds it is 3,876 windows; at 120 seconds, 964.

Three: Mantis reads each channel separately and returns 256 numbers per channel.

Four: we place the 50 channels' numbers side by side: 12,800 numbers describing one window of driving.

Five: a light read-out on top answers two questions. Closed set: which enrolled driver is this window nearest to? That gives a name. Open set: how far is it from every enrolled driver? If it is far from all of them, it is a stranger. For the open set we judge a driver, not a window: the score is the median over that driver's windows.

And there are two arms through the same pipeline. Frozen: Mantis's weights are never touched; only the read-out learns from our data. Fine-tuned: every weight in Mantis is retrained on the enrolled drivers, together with a classification layer on top. Note that fine-tuning here means changing all the weights, not a light adapter; I come back to that under limitations.

### Slide 10 — Eight choices between the signals and a decision

*557 words · about 3:59*

Between the 50 signals and a decision sit eight choices, grouped here by where they happen in the pipeline you just saw.

At the window stage: which channels the model sees; how long a window is, from 30 seconds to two minutes; and how each channel is resized to Mantis's 512 points, either by interpolating between samples or by averaging the samples that fall in each bin.

Inside Mantis: whether we train it. Frozen, untouched; or fine-tuned, every weight retrained on the enrolled drivers. Which of its six transformer blocks we read the output from. And which output we take: its summary token, called CLS, the average of its patch tokens, or both.

At the read-out: for the closed set, five ways to name a driver, from simply the nearest driver average, through a linear probe and LDA, to a random forest and an attention model. For the open set, how to score strangers: five distance rules first, then a sweep of 1,300 scoring recipes, ending in the recipe written down in advance.

The line at the bottom lists what we also tried and did not carry forward. Two training variants: a head only, where Mantis stays frozen and just a classification layer learns; and from scratch, the same architecture with no pre-training, which tells us what pre-training is worth. And narrower channel sets: we tried 11 pedal, brake-air and transmission channels, 11 random channels, and 15 picked by an attention model. All lost to all 50. Earlier material called the first set "11 the driver commands"; checked against the data dictionary, only three of those eleven are direct operator inputs, so that label was wrong.

We could not search every combination; there are thousands. So we moved through the map one choice at a time. Each choice was made on validation data, under a rule written before the run, and carried into the next experiment. The protocol is the next slide; the path the evidence picked comes with the results.

If asked how the read-outs work. Closed set: LDA, linear discriminant analysis, finds the directions in which drivers' windows are furthest apart relative to how spread out each driver is; a new window is named after the nearest driver average in that space. We standardise and reduce to 200 components first, fitted on training data only.

Open set took three attempts. First, five standard distance rules: Euclidean and cosine distance to the nearest driver average, nearest-to-second-nearest ratio, Mahalanobis distance, and one minus a random forest's top probability. All five sat at chance, 0.52 to 0.54. They all measured distance after PCA, which keeps the directions with the most variation, and that variation is mostly not about who is driving: the space was wrong, not the rule. Second, a sweep of 1,300 recipes: ten projections, five transforms, 26 scoring rules, each ingredient chosen by its median across all recipes, never the single best. Third, the recipe that came out, written down before any test data was touched: project with LDA, normalise and whiten, represent each enrolled driver by their average, score a window by one minus its cosine similarity to the nearest enrolled driver, and take the median over a driver's windows. Eight of the 26 rules use no driver labels, and all eight scored below chance: knowing the enrolled drivers is what makes stranger detection work.

### Slide 11 — Four safeguards before any number counts

*306 words · about 2:11*

Four safeguards decide whether any number on the following slides can be believed.

One, the leakage audit you saw: signals were removed only on evidence that they track the day rather than the driver, never because removing them raised accuracy.

Two, the time split, the top bar. Each drive is cut in time: the model learns from the first 70 percent, a 5 percent gap is thrown away so neighbouring windows cannot leak across, and it is tested on the last 25 percent. Why not shuffle windows at random? Because neighbouring windows are near-copies; mixing them across train and test inflates accuracy, which is a trap some earlier studies fell into.

Three, inner validation, the lower bar. The learning part is split again the same way, and every choice, window length, read-out block, scoring recipe, is made there. The test part is scored only after a choice is fixed.

Four, rules written first. Before each comparison I wrote down the decision rule, for example: switch only if the new option wins by two points at three of four window lengths. Several rules said no, and I kept the old choice.

Why this matters, in one example. Of the 1,300 open-set recipes, the single best on validation scored 0.806. On test it collapsed to 0.549, barely above a coin toss: that is what happens when you pick the maximum of many noisy numbers. The recipe chosen by its median, and written down before the test, held at 0.689.

A limitation to own, if asked: the test is the end of the same drive, on the same day, so these numbers are an upper bound on recognising someone on another day. And the last quarter of the drive is the end of the route for everyone, so the model learns on some roads and is tested on others.

---

## Section: Results: four experiment slides ending in the three probes answered

### Slide 12 — A first look, and what pre-training is worth

*246 words · about 1:45*

Results come as experiments, each with its set-up, the reason we ran it, and what it found.

exp03, the first look. Frozen Mantis, reading out after block 3, the summary token, 51-second windows, and the simplest possible read-out: name each window after the nearest driver average. The question was whether frozen Mantis separates drivers at all, or just separates parts of the trip, like the warm-up at the start versus the end of the route. The good news: in its embeddings, drivers separate about four times more strongly than trip phase. The bad news: the nearest-average read-out turned that into only 10.6%, against a chance level of 2.2%. Something is there, but this read-out used very little of it.

exp04, train it. Three versions of the same model on the 36 enrolled drivers of each partition: frozen; fine-tuned, every weight retrained; and from scratch, the same architecture with random starting weights and no pre-training. The from-scratch arm is the control: without it, "the foundation model works" cannot be separated from "a transformer works". Result: fine-tuned 33.2%, from scratch 19.2%, a 14-point gain from pre-training alone. That is the first direct evidence that pre-training transfers. Frozen sat at 28.7% in the same comparison.

But strangers: every scoring rule still sat at chance, around 0.52 to 0.57. We would later find the scoring, not the encoder, was to blame.

A side test here: appending each window's mean and spread to the embedding changed nothing, 28.7 to 29.0 percent.

### Slide 13 — What the frozen encoder needed

*199 words · about 1:25*

exp05 asked what the frozen encoder needs, three questions in one, all cheap because the frozen embeddings are cached.

First, the read-out. On exactly the same embeddings as exp03, swapping the nearest-average read-out for LDA took accuracy from 10.6 to 23.2 percent. The information was there all along; the read-out was the bottleneck.

Second, channels. Because Mantis encodes each channel separately, dropping channels is just deleting their columns, which we verified gives the same numbers as re-encoding. All 50 channels beat every narrower set: 11 pedal, brake-air and transmission channels reached 13.8 percent, 11 random channels 18.2, and 15 picked by an attention model came closest. Breadth matters.

Third, window length. Mantis always takes 512 points, so a longer window buys context and pays in resolution. Longer won: 120 seconds reached 27.7 percent.

exp06 asked which of Mantis's outputs to read. For each channel it produces 33 vectors: one summary token, called CLS, and one per patch. We had been reading the summary token. Averaging the 32 patch vectors instead took us to 36.7 percent at 120 seconds. Same model, same weights, just a better way of reading it. This choice was confirmed on validation data, not on test.

### Slide 14 — Fine-tuning, strangers, and two old defaults

*274 words · about 1:57*

exp07 took the fine-tuned arm end to end. Fine-tuning learns from examples, and a 30-second window gives four times as many as a 120-second one. So the best window flipped: the frozen encoder liked long windows, the fine-tuned one liked 30 seconds. At 30 seconds it names drivers at 43.1 percent among all 46.

The bigger result was on strangers. exp04 had left them at chance, and the question was whether the encoder or the scoring was to blame. The 1,300-recipe sweep answered it: with the same embeddings, the old scoring gave 0.514, and the recipe chosen by its median, and written down before testing, gave 0.689. The scoring was the limit, not the encoder.

exp08 re-tested two defaults fixed at the start and never questioned. Where to read out of Mantis: we had used block 3, following the Mantis paper. And how to resize each channel to 512 points: interpolation, against averaging the samples in each bin. Each switch needed to win by two points at three of four window lengths on validation data.

Reading out after block 1 met that rule at all four window lengths for the frozen arm, so frozen moved to block 1. At 90 seconds that gives our headline: 44.9 percent among 46 drivers, and 0.717 against strangers. For the fine-tuned arm block 1 did not meet the rule, so it stayed at block 3. Bin averaging did not win either: it improved only two of five partitions, so interpolation stayed.

Worth noticing: the earliest block won for the frozen model. The most transferable patterns sit near the input, before the later blocks specialise to the pre-training data.

### Slide 15 — Answering the three probes

*324 words · about 2:19*

Here is the path the evidence picked through the design map, one row per arm. Most of it is shared: all 50 channels, interpolation, the mean of the patches, LDA for naming, and the pre-registered LDA-to-cosine recipe for strangers. The two arms part on exactly two choices, in opposite directions: frozen wants long windows and the earliest block; fine-tuned wants short windows, for more training examples, and a deeper block to adapt.

The whole climb, if asked: 10.6 percent at the first look, 23.2 with LDA, 27.7 with longer windows, 36.7 with the mean of the patches, 44.9 at block 1 and 90 seconds. Every big step came from how we read Mantis and what window it sees, not from training it.

Now the three probes from the start.

Transfer: yes. With its weights untouched, Mantis names the right driver among 46 at 44.9 percent, where chance is 2.2. And the from-scratch control shows the pre-training itself is worth 14 points.

Features: comparable. In exp09, an exploratory check, 100 simple numbers per window, each channel's mean and spread, named enrolled drivers at 48.8 percent but detected strangers at 0.656, against Mantis's 0.717. A breakdown by channel family showed much of their edge comes from engine-condition and aftertreatment channels, whose level reflects the truck's state that day; without them they fall to or below Mantis at three of four window lengths. So a foundation model can stand in for hand-made features, but on this data it does not clearly beat them.

Strangers: partly. AUROC 0.72 means that, given about 11 minutes of driving from an enrolled driver and from a stranger, the model ranks the stranger as less familiar 7 times in 10. The fine-tuned arm reaches 0.689. That is a comparison of two people. A real system must decide on one person at a time against a fixed threshold, and there the scores overlap too much: keep every stranger out and, even in the best case, only 30% of enrolled drivers get in; let 95% of enrolled drivers in and 80% of strangers get in too (fine-tuned: 82%). The model ranks; it cannot yet decide.

If asked what AUROC is not: it measures ordering only, which of two scores is higher, not how far apart they are or how confident the model is. And it is driver level: one median score per driver over the last quarter of the drive, not a single 90-second window, which would score lower.

---

## Section: Limitations, next steps and conclusion

### Slide 16 — Limitations, next steps, and what we learned

*265 words · about 1:54*

To close: what limits these results, what I would do next, and what we learned.

Limitations. The biggest is structural: every driver drove once, so who drove and which day it was are tied together, and no model or split can separate them. Our test is the later part of the same drive, so every number is an upper bound on recognising someone on another day. We tested one foundation model, Mantis; others might behave differently. Mantis reads each channel on its own, so how the engine responds to the driver's pedal is never modelled inside it. And our fine-tuning changed all eight million weights on very little data, which may explain why it gave no gain over the frozen model.

Next steps, in order of value. First, data with several drives per driver on different days, such as the KCID dataset; that is the only way to tell driving style from the day. Second, light fine-tuning, LoRA or BitFit, which change a small fraction of the weights and suit small data better. Third, letting channels interact, with the channel adapters the Mantis authors describe. Fourth, other foundation models. And fifth, a matched comparison: removing the truck-state channels from both Mantis and the simple statistics before comparing them.

The conclusion, in the terms of the probe. Patterns learned from non-vehicle data do transfer to truck drivers: 44.9 percent among 46 and 0.717 against strangers, with the model's weights untouched. On this dataset, simple statistics do as well. Telling which one truly captures driving style needs drives on different days, and that is the next step.

---

## Section: References

### Slide 17 — References

*26 words · about 0:11*

References, grouped by topic: driver identification and the dataset, foundation models and standards, and open-set recognition and scoring. This slide will grow as the deck does.

### Slide 18 — Questions?

*55 words · about 0:24*

Thank you. I am happy to take questions. Likely ones, with short answers in the closing and results notes: why frozen did as well as fine-tuned; why simple statistics did as well; whether the cyberattack affected the data (it hit the dashboard's bus, not J1939); and what one drive per driver means for every number.
