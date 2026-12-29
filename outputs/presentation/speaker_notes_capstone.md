# Speaker notes — Capstone defence (`Capstone_presentation.pptx`, 23 slides, 30 min)

Written for: you, presenting to your committee. The scripts total about 2,900
words: roughly 21 minutes of continuous speech, and 27–29 minutes once you pause,
point at the slide and move between slides. The slide times below include
that. Rehearse once with a timer and trim where you run long. **If asked**
blocks are not read aloud; they are for questions.

## Timing at a glance

| # | Slide | Time | Clock at end |
|--:|---|--:|--:|
| 1 | Title | 0:30 | 0:30 |
| 2 | Roadmap | 0:30 | 1:00 |
| 3 | The truck already records how it is driven | 1:15 | 2:15 |
| 4 | Three questions | 1:15 | 3:30 |
| 5 | The strongest limitation is structural | 1:15 | 4:45 |
| 6 | Prior results as the cohort grows | 1:45 | 6:30 |
| 7 | The gap is evaluation | 1:15 | 7:45 |
| 8 | Mantis-8M | 1:15 | 9:00 |
| 9 | Open-set recognition | 1:15 | 10:15 |
| 10 | From a drive to a score | 1:15 | 11:30 |
| 11 | Eight choices | 1:15 | 12:45 |
| 12 | Evaluation designed to limit leakage | 1:30 | 14:15 |
| 13 | Multi-rate bus, single-channel encoder | 0:45 | 15:00 |
| 14 | The signal audit | 1:45 | 16:45 |
| 15 | The read-out | 1:30 | 18:15 |
| 16 | Closed set: 44.9% | 2:00 | 20:15 |
| 17 | Open set: AUROC is not a gate | 2:30 | 22:45 |
| 18 | Frozen vs fine-tuned; simple statistics | 1:45 | 24:30 |
| 19 | Answers to the research questions | 1:30 | 26:00 |
| 20 | What the study establishes | 1:30 | 27:30 |
| 21 | Recommendations | 1:15 | 28:45 |
| 22 | References | 0:10 | 28:55 |
| 23 | Thank you | 0:30 | 29:25 |

Checkpoints: at **10:15** you should be finishing slide 9; at **20:15**, slide 16.
If you are late at slide 16, shorten slide 18 (skip the family breakdown) and
slide 21 (read only recommendations 1 and 4).

---

## Section I — Introduction

### Slide 1 — Title · 0:30

Good morning. I'm Atul Prem Patnala, and this is TruckIDMe: open-set driver identification from heavy-duty J1939 CAN data, using a time-series foundation model. The work was mentored by Dr. Ricanek, with Dr. Alamleh and Dr. Shi on my committee. In one line: I took a model pre-trained on 1.89 million time series, none of them from vehicles, and asked whether what it learned transfers to telling 46 truck drivers apart.

### Slide 2 — Roadmap · 0:30

The talk follows the five chapters of the thesis. First the problem and the three research questions; then what prior work found and where it falls short; then the method, including how the data was audited; then the results; and finally what the evidence supports, what it does not, and what should come next.

### Slide 3 — The truck already records how it is driven · 1:15

A heavy truck already broadcasts how it is driven. On its J1939 CAN bus it reports pedal position, engine torque, gear, braking, many times a second, whether anyone listens or not.

Today, a fleet checks identity once: a key, a fob or a PIN at the start of a shift. That check says nothing about who is driving an hour later. Credentials can be shared or stolen, and a driver can be swapped mid-shift. Driving behaviour could be a second, continuous check that needs no new hardware.

This study is a probe, not a leaderboard. I did not set out to build the most accurate driver classifier. The question is narrower: do patterns that Mantis-8M learned from 1.89 million public series, none of them from vehicles, transfer to identifying truck drivers, and to flagging drivers who were never enrolled? The data is the ORNL dataset: 46 usable drivers, one truck, one route.

**If asked — why not just use a classifier trained on CAN data?** Prior work already shows that works on small pools. What nobody has tested is whether a generic pre-trained model transfers here. If it does, a fleet could get a usable representation without collecting large labelled CAN data.

### Slide 4 — Three questions test three parts of transfer · 1:15

Three questions, each with its own comparison.

RQ1, transfer: do pre-trained patterns identify drivers at all? Measured as top-1 accuracy among 46 drivers, and against the same architecture trained from scratch, which isolates what pre-training is worth.

RQ2, features: can the pre-trained model stand in for hand-crafted features? I compare frozen Mantis with simple per-channel statistics, each channel's mean and spread, through the same read-outs.

RQ3, strangers: can the representation turn away drivers it has never enrolled? Measured with driver-level AUROC over five partitions of 36 enrolled drivers and 10 strangers.

The two settings at the bottom matter for the rest of the talk. Closed set: every test driver is enrolled and the model must name one. Open set: some are strangers, and the system must be able to say "I don't know you."

### Slide 5 — The strongest limitation is structural · 1:15

I want to state the main limitation before any result, because it shapes how every number should be read.

Each driver drove once. So the driver and the day are confounded: weather, traffic and the truck's condition on that day are all unique to that driver. A model that recognises the day would look as if it recognises the driver. No split and no metric can separate the two in this data. Every result I show is therefore an upper bound on recognising a driver on another day.

Two assumptions: that decoded CAN values mean what J1939 says they mean, and signals that broke that were excluded, not repaired; and that the scripted cyberattack in the study hit the instrument cluster on a separate network, leaving the J1939 signals truthful.

Other limits: one truck, one route, one city; four of the 50 drivers excluded for logging faults; one foundation model, which encodes channels separately; and fine-tuning that updated all 8.1 million weights.

**If asked — how do you know the attack didn't corrupt the data?** The attack spoofed the speedometer and tachometer on the instrument-cluster network. Vehicle speed and engine speed on J1939 stayed consistent with the rest of the drive throughout.

---

## Section II — Literature review

### Slide 6 — Prior results look different as the cohort grows · 1:45

This table is the literature in one view, and the column to read is the last one.

Small pools look easy. Enev and colleagues reached 100% on 15 drivers, and 87% from the brake pedal alone, but training and test snippets came from the same drives. Kwak reached over 99% on 10 drivers, with no test of strangers at all.

As the pool grows, accuracy falls. Gahr's steering-wheel study dropped from 76% at 15 drivers to 36% at 72.

Time matters too. Shin's model, trained on older sessions, fell from about 66 to 78% to between 28 and 49%: driving drifts.

And "unknown" is often defined generously. Lee reports 99% closed set, but the unknown test is a two-way choice where chance is 50%.

The largest benchmark, DriveDNA, with 465 drivers across many drives, reaches AUROC 0.935 with a purpose-trained encoder, but only 0.636 with the MOMENT foundation model used zero-shot.

The takeaway: driver inputs do carry identity, but small pools and weak stranger tests overstate how ready this is for deployment.

### Slide 7 — The gap is not only model performance; it is evaluation · 1:15

Three pitfalls recur. First, same-drive splits: neighbouring windows from one drive land in both training and test, so the model can memorise the drive. Second, overlapping windows: near-duplicates inflate apparent generalisation. Third, weak unknown tests: choosing between two new drivers is not the same as rejecting a driver who was never enrolled.

What this study adds is a stricter setup on a larger pool: 46 drivers, 50 audited channels, and five open-set partitions where strangers are scored against all enrolled drivers.

What it cannot fix is sessions. With one drive per driver, the confound on the previous slide remains, and I will come back to it when we reach the results.

### Slide 8 — Mantis-8M brings generic time-series patterns · 1:15

A time-series foundation model is pre-trained once on a large, varied collection of series and then reused for new tasks.

Mantis-8M is small, 8.1 million weights, and built for classification. It was pre-trained without labels, by contrastive learning, on 1.89 million public series: sensor data, EEG, ECG, motion, machine faults. No vehicle data at all.

It reads one channel at a time: 512 points, cut into 32 patches, passed through six transformer blocks, and returns 256 numbers per channel. Channels never interact inside the encoder.

Why Mantis? The closest evidence is an EEG study from 2025, where fine-tuned Mantis beat EEG-specific models. There, a frozen encoder lost accuracy. My setting is further from the pre-training data, so whether it transfers here is an open question.

**If asked — why not MOMENT or a larger model?** Mantis is built for classification, is small enough to fine-tune fully on one GPU, and has direct transfer evidence. MOMENT is in my recommendations, and DriveDNA's zero-shot MOMENT result is a useful reference point.

### Slide 9 — Open-set recognition adds a "none of the above" decision · 1:15

A closed-set classifier must always name someone. Show it a stranger and it confidently picks the nearest enrolled driver.

An open-set system has to be able to say "none of the above." For that it needs a score of how unfamiliar an input is. The literature offers three families: distance to what is known, such as cosine or Mahalanobis distance; confidence of a classifier, such as softmax probability or energy; and one-class methods that model the enrolled data, such as the isolation forest. I tested all three families rather than assume one.

The headline metric is AUROC: 0.5 is chance, 1.0 is perfect ranking. Hold on to the word "ranking." It becomes important when we reach the results.

---

## Section III — Methodology

### Slide 10 — From a drive to an identity or strangeness score · 1:15

This is the pipeline. Each drive, as 50 audited channels, is cut into fixed windows; at 90 seconds that gives 1,290 windows from 46 drives. Each channel in a window is resized to the 512 points Mantis expects. Mantis encodes each channel into 256 numbers, and the 50 outputs are placed side by side: 12,800 numbers per window. A read-out on top either names a driver or scores how unfamiliar they are.

Two arms. Frozen: the pre-trained weights never change; only the read-out learns. That tests pure transfer. Fine-tuned: every encoder weight is retrained on the enrolled drivers, for 60 epochs in batches of 64 at a learning rate of ten to the minus four, the rate used in the EEG study. That tests whether adapting helps.

**If asked — isn't fine-tuning usually lighter?** "Fine-tuning" here means full fine-tuning, the standard meaning. Parameter-efficient methods such as LoRA are a recommendation, because with so little data per driver full fine-tuning is a strong test of overfitting.

### Slide 11 — Eight choices define the experiment · 1:15

Between the signals and a decision there are eight choices: which channels, the window length, how to resize, how to train, which transformer block to read from, which output token, the closed-set read-out, and the open-set score.

I did not search all combinations. Each choice was tested in turn, in the experiments listed on the right, and settled on inner validation by a rule written down before the experiment ran. For example: switch only if the new option is at least two points better at three of four window lengths.

The principle at the bottom is the one I would defend first: the validation data decides, and the test set never chose the model or the scoring recipe.

### Slide 12 — The evaluation was designed to limit leakage · 1:30

Every drive is split in time. The first 70% is for learning, then a 5% gap, then the last 25% is the test. The gap keeps neighbouring windows apart, so a test window can never overlap a training window. All tuning happens on an inner validation split nested inside the learning 70%.

The population: 46 of 50 drivers, across the three study groups: 13 not warned about the attack, 16 warned, and 17 warned and told to pull over. Four were excluded for logging faults, one with a sparse CAN log and three with logger-clock errors.

For the open set, five random partitions each hold out 10 drivers as strangers, 3, 3 and 4 from the three groups, so no group is over-represented among strangers. The 36 remaining are enrolled. Strangers are scored on the same last 25% of their drives.

**If asked — why not a random window split?** A random split puts neighbouring windows in train and test, the first pitfall on slide 7, and inflates accuracy.

### Slide 13 — A multi-rate CAN bus meets a single-channel encoder · 0:45

One practical detail. The 50 channels arrive at six different rates, from 1 to 100 hertz. Because Mantis reads each channel separately, each one can simply be resized to 512 points on its own clock, with no common sampling rate to force.

Resizing a fast channel does lower its rate, so I measured aliasing rather than assumed it away: for the median channel, only 0.4% of the signal's power lay above the new limit.

GPS, the motion sensor and the heart-rate wristband were recorded but not used; GPS time served only to audit the logger clocks.

### Slide 14 — The signal audit removed identifiers of the trip, not weak predictors · 1:45

This slide is about the most important safeguard in the study.

With one drive per driver, any signal that records the trip identifies the driver perfectly. The odometer is the extreme case: the odometer ranges of all 46 drives never overlap. A model could name every driver from the odometer alone without learning anything about driving.

So the audit followed one rule: statistics screen, physics decides, data verify. A statistic could flag a signal, but a signal was removed only for a physical reason, such as a counter, a weather-driven temperature, or a decoding fault. No signal was ever removed to raise accuracy.

Each signal was tested in a way suited to its type: continuous signals with eta-squared and mutual information; step signals such as gear with Cramér's V and Theil's U; bursty event signals by how often and where they fire; and every signal for constants and "not available" codes.

The audit took three rounds: 102 signals to 62, removing counters, ambient conditions and weather-driven temperatures; then to 53 on a re-audit by type; then to 50 for data-quality faults.

**If asked — how much did the audit matter?** The temperature and ambient family alone was worth a large share of the apparent accuracy in early baselines. Those signals track the day, not the driver.

### Slide 15 — The read-out is the decision layer · 1:30

The encoder produces features; the read-out makes the decision, and two different questions need two read-outs.

To name a driver: standardise the 12,800 features, reduce them to 200 principal components, project with linear discriminant analysis, which finds the directions where drivers are furthest apart relative to their spread, and pick the nearest enrolled driver's mean.

To score a stranger: standardise and project with LDA; set each window to unit length and whiten; represent each enrolled driver by the mean of their windows; and score a window by one minus its cosine similarity to the nearest enrolled driver. This recipe was written down before any test window was scored, and it borrows from speaker verification, where the same idea has worked for over a decade.

A driver's strangeness is the median over their windows: one score per driver, from about 11 minutes of driving. The AUROC is computed over those driver scores, in each of the five partitions.

---

## Section IV — Results

### Slide 16 — Frozen Mantis reached 44.9% among 46 drivers · 2:00

The closed set. With its weights untouched, Mantis named the right driver among 46 in 44.9% of test windows, where chance is 2.2%.

The left panel shows how we got there, and the lesson is in the steps. The first read-out, the simplest, gave 10.6%. On the same embeddings, LDA more than doubled it to 23.2%: the information was there, and the read-out had been the bottleneck. Longer windows, 27.7%. Averaging the patch tokens instead of the summary token, 36.7%. Reading after the first transformer block at 90 seconds, 44.9%. Every large step came from how Mantis was read, not from training it.

The right panel isolates pre-training. On the 36 enrolled drivers, the same architecture trained from scratch reached 19.2%, fine-tuned from the pre-trained weights 33.2%, and frozen 28.7%. Pre-training is worth 14 percentage points.

That the earliest block worked best for the frozen model suggests the most general patterns sit close to the input.

**If asked — is 44.9% good?** For one 90-second window among 46 drivers, it's twenty times chance. Gahr's study fell to 36% at 72 drivers. But the confound means it's an upper bound.

### Slide 17 — AUROC 0.717 does not translate into a usable rejection threshold · 2:30

The open set, and the result I want to state most carefully.

The left panel: with the original five distance rules, nothing separated strangers, AUROC 0.56 to 0.58, close to chance. On the same fine-tuned embeddings, the pre-registered recipe took it from 0.514 to 0.689. The scoring had been the limit, not the encoder. Frozen Mantis at its best configuration reached 0.717.

What does 0.717 mean? Take about 11 minutes of driving from an enrolled driver and from a stranger. About seven times in ten, the model ranks the stranger as the less familiar of the two. That is a comparison of two people.

A real system cannot compare two people. It must decide on one person at a time, against a fixed threshold. And there the scores overlap too much. At the balanced threshold, the equal error rate is 0.34: about one enrolled driver in three is rejected, and one stranger in three is admitted. Set the threshold so that no stranger gets in, and only 30% of enrolled drivers get in. Count only drivers who are both admitted and named correctly, the full open-set identification task, and it is 25%.

And those are best cases: the threshold was placed using the strangers' own test scores, which no real deployment could do.

So my honest reading is: the model ranks; it cannot yet decide. Open-set identification as a working system was not achieved.

**If asked — then why report AUROC at all?** Because it answers a different question: whether the representation carries information about who is enrolled. It does, well above chance. The gate numbers answer whether that is usable. Both are needed; neither alone is the full picture.

**If asked — why is 25% above 30% × 62%?** If detection and naming were independent, we'd expect about 19%. Five in six of the drivers who pass the gate are also named correctly: the drivers who look most familiar are also the easiest to name.

**If asked — does the one-drive design flatter this?** Yes. Enrolled drivers are tested later in the same drive they were enrolled on, while strangers drove on other days, so strangers are easier to tell apart here than in practice. And yet even here the gate fails.

### Slide 18 — More training did not beat better representation handling · 1:45

Left: the two arms at their own best settings are level. Closed set, 44.9% frozen against 43.1% fine-tuned; open set, 0.717 against 0.689. Fine-tuning all 8.1 million weights brought no gain. The likely reason is data: between about 15 and 60 training windows per driver, from a single drive, against 8.1 million weights. A flexible model can fit the conditions of each drive rather than the driver.

Right: the exploratory comparison for RQ2. One hundred simple numbers per window, each channel's mean and spread, named drivers slightly more often, 48.8% against 44.9%, but detected strangers less well, 0.656 against 0.717.

Where did the statistics' edge come from? Grouping channels by what drives them: nine channels describing engine and aftertreatment state, such as particulate-filter pressures, identified drivers well, while the channels of direct driver requests did no better than random. Remove those nine, and the statistics fall to 38.4%. Their advantage rests largely on the truck's state on the day, which is exactly what the confound predicts.

### Slide 19 — Answers to the research questions · 1:30

So, the three answers.

RQ1, transfer: yes. With its weights untouched, Mantis identified drivers at twenty times chance, and pre-training itself is worth 14 points.

RQ2, features: comparable, not better. Simple statistics matched or beat Mantis on naming drivers, largely through truck-state channels, and were weaker on strangers at 90 seconds.

RQ3, strangers: partly. The model ranks strangers above chance, AUROC 0.717, but at the strictest threshold only 30% of enrolled drivers pass, and 25% pass and are named correctly. Open-set identification as a working system was not achieved.

The interpretation box is the caveat that applies to all three: the strict threshold is a best case, and one drive per driver confounds identity with the day.

---

## Section V — Conclusions

### Slide 20 — What the study establishes, and what it does not · 1:30

Four conclusions.

Pre-trained patterns transfer. A model that never saw a vehicle identifies truck drivers far above chance, and pre-training is worth 14 points over the bare architecture. That extends the EEG evidence to a domain much further from the pre-training data.

Full fine-tuning did not help. With this little data per driver, the frozen model was as good.

Ranking is not rejection. The model notices strangers, but it cannot yet keep them out. This is not a working gate.

And the dataset bounds the claim. One drive per driver confounds identity with the day and the truck's state, and the design makes strangers easier to separate than they would be in deployment. These results show that transfer happens; they cannot show whether Mantis captures driving style more than the day.

### Slide 21 — The next study should fix the data before scaling the model · 1:15

Five recommendations, in order of priority.

First, and most important: repeated sessions. Several drives per driver on different days, as in the KCID dataset. Only that separates driving style from the conditions of a drive.

Second, lighter fine-tuning, LoRA or bias-only tuning, before concluding that adaptation does not help.

Third, channel-mixing adapters, so the encoder can model how the pedal and the engine respond to each other.

Fourth, train the rejection task directly, with score normalisation and more driving per decision. Until then, these scores should flag unusual drives for a human to review, not lock anyone out.

Fifth, matched comparisons: other foundation models, and the statistics comparison repeated with the truck-state channels removed from both sides.

### Slide 22 — References · 0:10

These are the sources cited in the talk; the full bibliography is in the thesis.

### Slide 23 — Thank you · 0:30

To close: pre-trained time-series representations do transfer to J1939 driver identification: 44.9% among 46 drivers, and 14 points from pre-training alone. But the open-set results do not yet support decisions about individuals: with every stranger kept out, only 30% of enrolled drivers get in. And with one drive per driver, all of this is an upper bound. Thank you; I'm happy to take questions.

---

## Likely questions, short answers

- **"Your title says open-set, and it failed. Why should we accept this?"** The research question was whether pre-trained patterns transfer, tested honestly. The ranking shows they carry stranger information above chance; the gate numbers show it isn't enough to deploy. Reporting both is the finding, and the recommendations say what would change it.
- **"Isn't the model just recognising the day?"** It may be, in part. That's the confound I name first. The audit removed every signal with a physical link to the trip or the weather, but only repeated sessions can settle it.
- **"Why LDA and cosine?"** It's the standard recipe in speaker verification, a field with the same structure: enrol people, then judge new samples. It was fixed before the test data was scored.
- **"Why median per driver?"** A decision about a driver should use all their test driving, and the median ignores a few odd windows.
- **"What would you do with six more months?"** Repeated-session data first, then LoRA and a model trained for rejection.
