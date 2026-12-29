# Handling of intermittent / state-conditional CAN & OBD-II signals in driver-identification and driver-behaviour literature

Scope note: findings below come from full-text reads where marked **[full text]**, from
partial fetches where marked **[partial]**, and from search-engine snippets only where
marked **[snippet only — unverified]**. Snippet-only items must not be quoted as
verbatim paper text in a write-up.

## Q1. What do papers actually do when a CAN/OBD-II signal is absent for a large fraction of a drive because the ECU only transmits it in certain vehicle states?

### Takeaway
No paper found in this literature distinguishes *state-conditional absence* (ECU silent by
design) from *sensor failure* or *logger dropout*. The observed practice is one of three
things: (a) resample/interpolate everything onto a uniform grid with no missingness model,
(b) impute generically (KNN or window-based), or (c) drop the channel — and the dominant
outcome is that the question is never raised in print. Silence is the single most reproducible
finding.

### Cited Findings
- Enev et al. 2016 (PoPETs 2016(1):34–50, 15 drivers, 2009 sedan, 16 CAN sensors) state their
  entire missing-data policy as resampling: "Once the decimal values have been processed and
  linearly transformed within the expected ranges, we resample each sensor to 60Hz by applying
  quadratic interpolation and decimation as necessary depending on the inherent sampling rate
  of each sensor." No mention of gaps, absence, staleness, or imputation anywhere in the paper
  **[full text]** — [Enev et al., Automobile Driver Fingerprinting](https://homes.cs.washington.edu/~yoshi/papers/auto-fingerprint.pdf)
- Enev et al. additionally apply "wavelet denoising to remove high frequency artifacts …
  multi-level stationary wavelet decomposition and subsequent reconstruction using the Haar
  wavelet (a.k.a. Daubechies 1) with the default denoising threshold of the MATLAB iswt
  command". For derived jerk channels they note "we applied an additional layer of smoothing
  to remove high frequency artifacts from non-continuous sampling" — the closest the paper comes
  to acknowledging irregular sampling, and it is treated as a *smoothing* problem, not a
  missingness problem **[full text]** — [Enev et al. 2016](https://homes.cs.washington.edu/~yoshi/papers/auto-fingerprint.pdf)
- Gahr et al. 2019 (72 drivers, road-assistance patrollers, 10 base locations) delete rather
  than model: "We first cleaned the data by removing all erroneous queried values, such as NaNs",
  GPS-outage points are also removed, and then "the data is resampled and quadratically
  interpolated at a frequency of 10 Hz". Trips must have "a minimum length of 5 minutes".
  There is no separate imputation step for signals that are not always transmitted
  **[full text, arXiv HTML]** — [Gahr et al., Driver Identification via the Steering Wheel](https://arxiv.org/html/1909.03953v1)
- Ezzini, Berrada & Ghogho 2018 (J Big Data 5:9) is the one paper found that names an imputation
  algorithm explicitly: "Data preparation and cleaning constant and identical columns are removed.
  For example, the engine torque value is identical to the correction of engine torque value.
  After deleting redundant features, we replace the missing values or wrong ones using the KNN
  method." Note that "missing values or wrong ones" are collapsed into one category — absence and
  corruption get the same treatment **[full text]** — [Ezzini et al. 2018](https://d-nb.info/1156598753/34)
- Ezzini et al. also drop entire modalities rather than align them: for the UAH-DriveSet, "only
  the GPS-related features were used in the classification, since the sensors have different
  sampling frequencies and are not synchronized" **[full text]** — [Ezzini et al. 2018](https://d-nb.info/1156598753/34)
- Lee, Chang & Li 2025 (prototypical network + attention encoder) explicitly declare *no*
  preprocessing for CAN: "There is no preprocessing if the data source is CAN-bus because it is
  assumed that CAN-bus data have sufficient features for the model to learn." GPS/IMU sources do
  get statistical features (min, max, mean, 25th/50th/75th quantile) and MinMax normalisation to
  [0,1] **[full text, pdftotext]** — [Lee et al., arXiv 2510.17250](https://arxiv.org/pdf/2510.17250)
- TEMPEST (2026, uses the ORNL truck dataset, 45 drivers in its processed version) removes
  channels on semantic grounds and resamples everything else: "After filtering, resampling to a
  common 1 Hz rate, and removing signals encoding vehicle state rather than driving behavior
  (e.g., GPS coordinates, aftertreatment temperatures), 19 behavioral features were retained",
  down from "816 raw features". The filter type, the resampling method (aggregation vs
  interpolation), and the 19 retained names are not specified; missingness is not discussed at all
  **[partial, via fetch of arXiv HTML]** — [TEMPEST, arXiv 2610.06855](https://arxiv.org/html/2610.06855)
- Lestyán et al. (raw-CAN driver re-identification) drop channels for *cross-vehicle availability*
  rather than within-drive availability: per the KCID review, they excluded two signals because
  "these signals were not present across all vehicles" (clutch position was extracted for one
  vehicle but excluded from cross-vehicle use) **[partial, quoted inside KCID review]** —
  [KCID review, arXiv 2510.25856](https://arxiv.org/html/2510.25856v1); primary:
  [Lestyán et al., arXiv 1902.08956](https://arxiv.org/pdf/1902.08956)
- A window-based imputation comparison does exist in the SAE connected-vehicle data-wrangling
  literature: three windowing schemes for filling missing CAN values (whole time course per
  vehicle ID, per day, per trip), with the vehicle-ID-wise and day-wise schemes yielding a
  dataset "around 37% more" in size than trip-wise imputation, applied to a driver-behaviour
  classification experiment **[snippet only — unverified; paywalled]** —
  [SAE 2017-01-0069](https://saemobilus.sae.org/papers/challenges-approaches-connected-vehicles-data-wrangling-2017-01-0069)

### Inferences
- The field's de-facto default is **interpolation onto a uniform grid with no missingness model**
  (Enev 60 Hz quadratic; Gahr 10 Hz quadratic). Because quadratic interpolation across a long
  silent interval invents a smooth trajectory, these pipelines would silently fabricate values for
  a state-conditionally absent signal — the ORNL-style case (SPN silent ~90%+ of a drive) is
  outside what any of these pipelines were designed for.
- Forward-fill / zero-order hold, which is the natural CAN-native choice (each signal holds its
  last transmitted value, which is what the receiving ECU itself sees), is **not reported as an
  explicit named choice in any driver-ID paper located**. It may be happening implicitly inside
  logging tools or `pandas.resample().ffill()` steps that papers do not describe.
- Mask channels and explicit missingness-indicator channels — standard in clinical irregular
  time-series ML (GRU-D-style) — appear to have **no uptake at all** in CAN driver-ID work.

### Gaps
- No paper found states a policy specifically for "ECU transmits this PGN only in state X".
  I could not confirm whether any paper even reports per-signal duty cycle / silence fraction.
- Gahr et al. 2018 brake-pedal paper (ETH, cocoa.ethz.ch) was located but not read; its
  preprocessing section may add detail.
- Hu et al. 2023 (IET ITS) and the MDPI Sensors sparse-learning paper were both HTTP-403 to the
  fetch tool; their preprocessing sections remain unread.

## Q2. Does anyone report an ablation or numeric comparison between these imputation choices?

### Takeaway
I found **no driver-identification paper that ablates imputation strategy with accuracy numbers**.
The only numeric comparison of missing-data handling in this vehicle-data space is a dataset-size
comparison (not an accuracy comparison) in an SAE data-wrangling paper, and the only numeric
ablations in driver-ID papers are over *feature/sensor subsets* and *window length*, not over
missingness handling.

### Cited Findings
- Enev et al. ablate sensors, not imputation: 100% accuracy with all sensors when training on 90%
  of each person's data; 87% accuracy on 15 drivers "using just the brake pedal position from 15
  minutes" of open-road driving; brake pedal ranked most informative, "The next most relevant
  sensor is the max engine torque" **[full text]** —
  [Enev et al. 2016](https://homes.cs.washington.edu/~yoshi/papers/auto-fingerprint.pdf)
- Gahr et al. ablate window length and cohort size, not imputation: window sizes tested "between
  2.5 and 10 seconds", "the best performance was at 3.5 seconds"; at ~15 min of observation
  accuracy is "76% for 15 drivers", "41% (30 drivers)" and "36% (72 drivers)"; the abstract claims
  improvement over random guessing "by a factor of 25" **[full text]** —
  [Gahr et al. 2019](https://arxiv.org/html/1909.03953v1)
- The SAE comparison of imputation windows reports only a data-volume consequence (~37% larger
  dataset for vehicle-ID-wise and day-wise vs trip-wise imputation), with no reported accuracy
  delta in the snippet **[snippet only — unverified]** —
  [SAE 2017-01-0069](https://saemobilus.sae.org/papers/challenges-approaches-connected-vehicles-data-wrangling-2017-01-0069)
- Feature-subset ablation on the 51-signal HCRL/OCSLab OBD-II data: using the 15 most important
  features gave "an expression rate of 87.05%" and improved accuracy across classifiers; a
  separate deep-learning framework claims it "outperforms traditional methods without any feature
  selection" **[snippet only — unverified; source papers not fetched]** — surfaced via search over
  [MDPI Sensors 20(18):5030](https://www.mdpi.com/1424-8220/20/18/5030) and
  [MDPI Sensors 19(6):1356](https://www.mdpi.com/1424-8220/19/6/1356)

### Inferences
- An imputation-strategy ablation with driver-ID accuracy numbers appears to be a genuine open
  gap in the literature. A study that reports drop vs ZOH vs linear-interp vs mean-impute vs
  mask-channel on the same channel set would be novel, not a replication.

### Gaps
- I cannot rule out that such an ablation exists in a paywalled IEEE/Elsevier paper; the searches
  that would surface it ("driver identification CAN preprocessing ablation", "driver fingerprinting
  missing data") returned generic traffic-data imputation reviews instead, which is itself weak
  evidence of absence.

## Q3. Which signals do these papers select, and do they exclude transmission / torque-converter signals?

### Takeaway
**No. The opposite.** The canonical paper in the field (Enev et al.) deliberately *includes* four
transmission-module signals and two engine-torque signals among its 16, and a widely cited survey
ranks transmission oil temperature as one of its most discriminative features. Exclusion, where it
happens, is justified by *cross-vehicle unavailability* or by "encodes vehicle state not driving
behaviour" — never by torque-converter / transmission-state semantics.

### Cited Findings
- Enev et al.'s Table 1 ("Sensors Included in Data Collection") lists control module and update
  rate per signal. Transmission-module signals included: **Gear Shift Lever** (1–6, 50 ms, "An
  indication of the state of the transmission shift lever position as selected by the driver");
  **Vehicle Speed** (0–317.46 mph, 100 ms, "computed using the angular velocity of the primary
  (high torque) axle"); **Estimated Gear** (1–6, 60 ms, "An estimate of the gear that the
  transmission has achieved (will not change its value until a shift is complete)"); **Shaft
  Angular Velocity** (0–16383.8 rpm, 25 ms, "Speed of the transmission output shaft"). Engine
  module: Accelerator Pedal Position (20 ms), Engine Speed (15 ms), **Driver Requested Torque**
  (60 ms), **Maximum Engine Torque** (125 ms), Fuel Consumption Rate. Brake module: Brake Pedal
  Position (15 ms), steering wheel angle (20 ms), Lateral Acceleration (25 ms), Yaw Rate (30 ms)
  **[full text]** — [Enev et al. 2016](https://homes.cs.washington.edu/~yoshi/papers/auto-fingerprint.pdf)
- Enev et al. cluster their sensors into four groups and place gear with vehicle state rather than
  discarding it: "(1) acceleration … [accelerator pedal, torque requested, etc.], (2) turning …
  [steering angle, lateral accel, etc.], (3) vehicle state … [velocity, gear, RPMs], (4)
  deceleration … [brake pedal, maximum achivable torque]" **[full text]** —
  [Enev et al. 2016](https://homes.cs.washington.edu/~yoshi/papers/auto-fingerprint.pdf)
- Ezzini et al. 2018 rank features with an Extra Trees classifier and report: "Top of the
  importance list are 'Long-term fuel trims bank1' … Thus, fuel-related features seem to be the
  most telling indicators of a driver's driving style. Transmission oil temperature (a fluid
  temperature inside the transmission) and the 'Friction torque', known as 'brake pedal', are the
  next most discriminative features for classifying drivers." They also note these distributions
  "change with the driving environment such as start-up, idling in heavy traffic, cruising down the
  highway" **[full text]** — [Ezzini et al. 2018](https://d-nb.info/1156598753/34)
- Signal sets catalogued by the KCID review: Enev et al. — "16 parameters, including brake pedal
  position, steering wheel angle, and lateral acceleration"; Lestyán et al. (raw CAN) — "brake
  pedal position, accelerator pedal position, clutch position, engine RPM, and speed", reaching
  "77% average precision" on a 2018 Opel Astra; HCRL — "Fuel_consumption, Accelerator_Pedal_value,
  and Throttle_position_signal"; UK Driving 19 Drivers — features chosen because "universally
  available in automotive OBD-II data, such as torque and RPMs"; "This Car is Mine!" — "a limited
  feature set of 51 parameters". The review's own text does **not** mention transmission or
  torque-converter signals as an exclusion category **[partial]** —
  [KCID review, arXiv 2510.25856](https://arxiv.org/html/2510.25856v1)
- TEMPEST's exclusion criterion is semantic, not availability-based: it removes "signals encoding
  vehicle state rather than driving behavior (e.g., GPS coordinates, aftertreatment temperatures)",
  cutting 816 raw features to 19 **[partial]** — [TEMPEST](https://arxiv.org/html/2610.06855)
- Ezzini et al. also drop redundant/degenerate channels on a structural rule: "constant and
  identical columns are removed" **[full text]** — [Ezzini et al. 2018](https://d-nb.info/1156598753/34)

### Inferences
- There is a live, unresolved tension in the literature that is directly relevant to any
  leakage-audited pipeline: Ezzini et al. find thermal/fuel-trim channels (transmission oil
  temperature, long-term fuel trim) *most* discriminative, while TEMPEST explicitly strips thermal
  channels (aftertreatment temperatures) as vehicle state rather than behaviour. Both are published;
  they cannot both be right about what the classifier is learning. The TEMPEST position is the one
  consistent with treating slow thermal drift as a session/trip fingerprint rather than behaviour.
- Because Enev et al. keep Estimated Gear and transmission output shaft speed and still report
  brake pedal as the top sensor, the literature gives no empirical basis for an *a priori*
  transmission-signal exclusion; any such exclusion has to be argued from leakage or from
  intermittency, not from precedent.

### Gaps
- I found **no paper that discusses torque-converter lockup, retarder, or transmission-state SPNs
  at all**, in either direction. For heavy-duty J1939 specifically (vs light-duty OBD-II), the only
  located paper on the ORNL truck data is TEMPEST, and it does not name its 19 channels.

## Q4. How do papers describe preprocessing of multi-rate CAN data — do they state resampling rate and method?

### Takeaway
Rate is usually stated; method is stated about half the time; the *aggregation semantics* (mean
over window vs point interpolation vs last-value hold) are almost never stated. Reported target
rates span 0.14 Hz to 60 Hz, a ~400x spread, with 1 Hz and 10 Hz the most common.

### Cited Findings
- Enev et al. 2016: 60 Hz target, "quadratic interpolation and decimation as necessary depending on
  the inherent sampling rate of each sensor" — i.e. explicit per-signal multi-rate handling. Their
  native CAN update rates range 15 ms (brake pedal, engine speed) to 125 ms (max engine torque),
  so their 60 Hz grid *upsamples every channel*. They justify the frequency-feature band structure
  by Nyquist: "we resample at 60Hz, so any data over 30Hz is a harmonic (Nyquist criterion)", and
  argue it is "highly unlikely that drivers perform many actions at a rate higher than 10 times per
  second" **[full text]** — [Enev et al. 2016](https://homes.cs.washington.edu/~yoshi/papers/auto-fingerprint.pdf)
- Gahr et al. 2019: 10 Hz target by quadratic interpolation, described as consistent with prior
  work, and they acknowledge their raw CAN sampling rate was lower than in earlier studies; their
  dongle data is prone to "the inconsistent sampling, Bluetooth data transmission errors"
  **[full text]** — [Gahr et al. 2019](https://arxiv.org/html/1909.03953v1)
- Hu et al. 2023 (IET ITS, ensemble deep learning): collected at 1000 Hz then "the data-sampling
  frequency degraded to 10Hz" to make the algorithm more efficient — a 100x decimation with no
  stated aggregation method **[snippet only — unverified; full text 403]** —
  [Hu et al. 2023](https://ietresearch.onlinelibrary.wiley.com/doi/full/10.1049/itr2.12311)
- TEMPEST: "All data streams were timestamped and aligned to form a unified multimodal time series
  for each driver, with 816 raw features", then "resampling to a common 1 Hz rate". Method
  unspecified **[partial]** — [TEMPEST](https://arxiv.org/html/2610.06855)
- KCID's rate audit of public datasets: HCRL 1 Hz decoded OBD-II ("The dataset does not provide raw
  CAN data"); Barreto dailyRoutes / 19drivers ~0.14 Hz ("Approximately seven-second interval
  (0.14 Hz)", "Data was collected every seven seconds, yielding 8,261 data entries"); AEGIS 20 Hz
  ("relatively high sampling frequency of 20 Hz"); "This Car is Mine!" 1 Hz, 51 parameters; UK
  Driving 19 Drivers 1 Hz; Enev et al. rate "Not stated" in the review's own table
  **[partial]** — [KCID review](https://arxiv.org/html/2510.25856v1)
- KCID's methodological critique of the diagnostic-query collection style that most driver-ID
  papers rely on: the "query-response approach fails to capture the continuous, high-frequency
  nature" of in-vehicle communication and introduces "latency as requests must be sent and
  responses received, potentially missing transient driving behaviors"; diagnostic collection
  "often involves filtering, converting, and aggregating data, meaning that some fine-grained data
  is lost", whereas raw data "maintains the original precision and the original data volume";
  ELM327 dongles suffer "communication delays and data gaps" and "If the device is receiving data
  faster than it can transmit data, then the buffer will fill up, and data will be lost"; "Sampling
  rates as low as 0.14 Hz fundamentally fail to capture the fine-grained driving behaviors"; "The
  1 Hz sampling rate introduces significant information loss compared to the high-frequency nature
  of actual CAN bus communications" **[partial]** — [KCID review](https://arxiv.org/html/2510.25856v1)
- Ezzini et al. tie their decision granularity to the slowest channel: "Since the minimum (over the
  studied datasets) sampling frequency of driving records is nearly 1 Hz, the driver identification
  process was performed every minute, so that the number of records per feature in the
  identification task is at least 60" **[full text]** — [Ezzini et al. 2018](https://d-nb.info/1156598753/34)
- Availability is vehicle-dependent even within raw CAN: on the 2022 Honda CR-V, "limited CAN
  traffic (six arbitration IDs) demonstrates how dramatically vehicles can differ in data
  availability"; "The Honda CR-V provides markedly different CAN traffic, with a mere six unique
  arbitration IDs observed" **[partial]** — [KCID review](https://arxiv.org/html/2510.25856v1)
- Windowing conventions reported alongside resampling: Enev et al. use "overlapping sliding windows"
  with length and overlap "free variables which we set to default values and subsequently
  optimized", best ~2.5 s in secondary accounts; a CNN+RNN+attention study on the 10-driver Ocslab
  data reports best accuracy 98.36% at "a window size of sixty seconds and a six-second overlap";
  an autoencoder study reports "99.65% accuracy using a thirty second time window"
  **[Enev full text; the two others as quoted inside Lee et al. 2025, full text]** —
  [Enev et al. 2016](https://homes.cs.washington.edu/~yoshi/papers/auto-fingerprint.pdf);
  [Lee et al., arXiv 2510.17250](https://arxiv.org/pdf/2510.17250)

### Inferences
- Papers that state a single target rate without stating the aggregation function are
  under-specified for reproduction: at 1 Hz from 1000 Hz, mean-aggregation and point-interpolation
  give materially different channels for a bursty or state-conditional signal, and the choice is
  invisible in the published method.
- The KCID review is the strongest available citation for the claim that this literature's
  preprocessing is systematically lossy, but note it critiques *collection* (query-response, low
  rate, dongle buffering) far more than it critiques *imputation*, on which it is also silent.

### Gaps
- None of the located papers report per-channel native cycle times for their own data except Enev
  et al. (via Table 1's "Update Rate" column), so there is no published baseline for how much of a
  drive a given SPN is actually present.

## Q5. Does any paper treat the pattern of missingness itself as a feature for driver identification?

### Takeaway
I found **no driver-identification paper that uses missingness, signal presence/absence, or
message-presence patterns as a behavioural feature**. The adjacent idea exists only in CAN
intrusion detection (message frequency as an anomaly feature) and in one patent, and neither is a
driver-ID missingness-as-signal result.

### Cited Findings
- Message frequency and recurring-ID patterns are established features in CAN *intrusion
  detection*, not driver ID: frequency anomalies are a common attack signal and reference models
  are built from recurring patterns in CAN message IDs **[snippet only — unverified]** —
  [Review of the Security of Backward-Compatible Automotive Inter-ECU Communication, arXiv 1910.04150](https://arxiv.org/pdf/1910.04150)
- A 2026 CAN question-answering benchmark treats "which IDs are active in a window, and their
  distribution and timing" as distinct analysis categories, showing the representation is
  recognised as informative in general CAN analytics **[snippet only — unverified]** —
  [CAN-QA, arXiv 2604.24935](https://arxiv.org/pdf/2604.24935)
- A driver-identification patent describes matching a driver's feature representation against
  stored models, updating models with new behaviour, and "removing features that rarely occur" —
  i.e. rare-occurrence features are treated as noise to discard, the opposite of
  missingness-as-signal **[snippet only — unverified]** —
  [USPTO 11237184](https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/11237184)
- Lestyán et al.'s exclusion of signals "not present across all vehicles" treats presence as a
  nuisance variable to be removed for generalisation, again the opposite framing
  **[partial, via KCID]** — [KCID review](https://arxiv.org/html/2510.25856v1)
- Searches for CAN-specific zero-order-hold / forward-fill practice in driver-behaviour work
  returned only generic DSP and time-series material (ZOH "fails to reconstruct continuity or
  trend in series whose first derivative is non-zero"; ZOH introduces a fixed delay of half the
  sampling period), with no CAN driver-ID application — recorded here because the absence is the
  finding **[search result, generic sources]** —
  [ZeLiC/ZeChipC interpolation for event-based sampling, arXiv 1906.03110](https://arxiv.org/pdf/1906.03110)

### Inferences
- Treating the silence pattern of a state-conditional SPN (e.g. a transmission/torque-converter
  PGN that only transmits in certain gears or lockup states) as a derived behavioural channel
  appears to be unclaimed in the driver-ID literature. It is also a leakage hazard that no paper
  has characterised: presence patterns can encode route, traffic and session as readily as driver.
- Because the field's own precedent is to *delete* presence information (Lestyán; the patent's
  rare-feature removal), a missingness-indicator-channel experiment would need its own leakage
  audit rather than a literature precedent to lean on.

### Gaps
- I could not verify the intrusion-detection and patent items from full text; they are
  snippet-level and should be re-checked before citation.
- The ORNL dataset's own documentation (DOI 10.13139/ORNLNCCS/2513388; authors Reid, Powers,
  Gallegos, Daily, Biggs, Lanigan; released March 2025; 50 drivers, 2014 Kenworth T270, Fort
  Collins CO) was located but its metadata pages do not contain preprocessing guidance on
  intermittent SPNs — [OSTI 2513388](https://www.osti.gov/biblio/2513388);
  [ORNL Constellation record](https://doi.ccs.ornl.gov/dataset/8e55a1d4-95fb-5f77-952f-c889db9fa539)
- A paper named in the assignment, "Shin et al. 2025", could not be located by the searches run;
  no transformer-based CAN driver-ID paper from 2025 surfaced at all.

## Cross-cutting: what papers DO vs what they CLAIM is best practice

### Takeaway
Claims about best practice in this literature are almost entirely about *sampling rate and data
provenance* (raw CAN good, decoded low-rate diagnostic data bad). No paper claims a best practice
for missing or state-conditionally absent signals, and several papers' actual conduct (quadratic
interpolation over arbitrary gaps; generic KNN imputation of "missing values or wrong ones";
declaring CAN needs no preprocessing) would not survive the standard they themselves imply.

### Cited Findings
- Normative claims found are about collection and rate, e.g. existing datasets "rely on decoded
  diagnostic data collected at low sampling rates over artificial fixed routes", and raw CAN
  "captures high-frequency information at native temporal resolution" **[partial]** —
  [KCID review](https://arxiv.org/html/2510.25856v1)
- Against that standard: Lee et al.'s stated rationale for skipping CAN preprocessing entirely is
  an assumption, not a result — "it is assumed that CAN-bus data have sufficient features for the
  model to learn" **[full text]** — [Lee et al. 2025](https://arxiv.org/pdf/2510.17250)
- KCID's own scale and design, for reference when citing it: raw CAN from 16 drivers across four
  vehicles, with both daily driving and controlled fixed-route data, plus a single-board-computer
  anti-theft prototype tested on an unaltered passenger vehicle; "KCID prioritizes realistic daily
  driving data over fixed-route experiments", with the trade-off that it has "less controlled route
  data" and "Decoded OBD-II data exists for only one driver" **[partial]** —
  [KCID review, arXiv 2510.25856](https://arxiv.org/html/2510.25856v1)

### Inferences
- The defensible position for a new paper is therefore: the literature provides *no* precedent to
  cite for handling state-conditional absence, so the choice must be justified empirically
  (ablation) rather than by convention — and reporting that ablation would fill a documented gap.

### Gaps
- Paywalled/403 sources not read: Hu et al. 2023 (IET ITS 10.1049/itr2.12311), MDPI Sensors
  20(18):5030 and 19(6):1356 (403 to the fetch tool despite being open access), SAE 2017-01-0069,
  Kwak/Woo/Kim PST 2016 "Know Your Master". Any of these could contain preprocessing statements
  that would change the "silence" finding for that specific paper.
