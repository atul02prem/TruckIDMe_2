# Feature computation and multi-rate practice: what the literature actually does

Research note for TruckIDMe. Scope: where driver-identification and vehicle
time-series papers compute statistical features relative to resampling, how
multi-rate channels are handled, whether derivative features are rate-comparable,
which aggregates carry discriminative power, and whether RF tuning matters.

Every finding is tagged:

- **VERIFIED-FULL** — I read the source's own text (PDF extracted to text, read directly).
- **VERIFIED-FETCH** — the source page was retrieved and quoted through a fetch tool; quotes are from the source, but I did not read the surrounding full text.
- **SECONDARY** — reached only through another paper's citation or a search-result snippet. Not independently confirmed.

Compiled 2026-11-12.

---

## BOTTOM LINE

The majority of the driver-ID literature resamples every channel onto one common
grid **before** extracting statistical features, so "features from a resampled grid"
is standard practice, not a methodological error — Enev et al. (60 Hz), Fugiglando
et al. (4 Hz) and Li et al. (10 Hz) all do exactly that. The defect in our pipeline
is therefore **not** that we aggregate after resampling; it is *which* grid and
*how* we land on it. Every one of those papers picks a grid rate tied to the data's
own sampling (Enev deliberately resamples *above* his fastest sensor and cites the
Nyquist criterion; Li lowers his grid to 10 Hz precisely "due to a lower sampling
rate at the CAN-bus"), whereas our 17.07 Hz grid sits *below* our fastest channel
(100 Hz, so aliased by point-sampling) and *above* our slowest (1 Hz, so filled with
fabricated interpolant points) at the same time — a configuration I found no
published precedent for. The two concrete, defensible faults are (a) we
**point-sample** where the standard reference on irregular series says to
**bin-average** the observations falling in each interval, and (b) our
first-difference pair is computed at a grid Δt that for a 1 Hz channel measures the
slope of our own interpolation rather than real sample-to-sample behaviour. **How
wrong is it: nobody has published a number, and I will not invent one** — no paper I
found ablates features-on-raw against features-on-resampled. The honest statement
is that the direction of the bias is derivable (slow channels' |Δ| statistics are
degenerate, fast channels' are aliased) but the magnitude is an open question that
our own before/after run would be the first evidence for.

**One correction to the brief's framing.** Moving to native-rate features does not
remove the comparability problem in question 3 — it *relocates* it. On a common
grid, Δt is identical for every channel, so |Δ| features are at least on one scale;
at native rate, |Δ| scales with each channel's own sampling interval and becomes
*less* comparable across channels unless divided by Δt. Fugiglando et al. show the
fix explicitly: they use a **difference quotient**, `(x_{i+1} - x_i)/(t_{i+1} - t_i)`,
not a raw difference. Likewise, Lestyán et al.'s two highest-importance features are
sample *counts* (`count_below_mean`, `count_above_mean`), which are only comparable
across channels because of a fixed window length in samples. So "raw native rate" is
not unambiguously the right answer; "native rate, per-channel, with Δt-normalised
derivatives" is.

---

## 1. Where does the literature compute features — before or after resampling?

This is the central question, and the answer is clear and slightly inconvenient:
**after**, in most of the driver-ID canon.

### Papers that resample to a common grid first, then aggregate

**Enev, Takakuwa, Koscher & Kohno (2016), "Automobile Driver Fingerprinting",
PoPETs 2016(1):34–51 — VERIFIED-FULL.** The most-cited paper in this area. Exact
sequence, from §5.2:

> "Once the decimal values have been processed and linearly transformed within the
> expected ranges, we resample each sensor to 60Hz by applying quadratic
> interpolation and decimation as necessary depending on the inherent sampling rate
> of each sensor."

Then, still before features:

> "After the data is uniformly sampled, we smooth each sensor stream by applying
> wavelet denoising to remove high frequency artifacts."

Only then (§5.4) do they compute 48 features per sensor per window, including
"minimum, maximum, average, quartiles, standard deviation, autocorrelation,
kurtosis, skewness", PAA with 10 subdivisions, and FFT band powers.

The detail that matters for us: **60 Hz is above the native rate of every sensor
they log**, so for the fast channels this is interpolation, not decimation, and no
extremes are lost. They are explicitly aware of the sampling theorem, writing of
their frequency features:

> "we resample at 60Hz, so any data over 30Hz is a harmonic (Nyquist criterion)."

**Fugiglando et al. (2017), "Driving Behavior Analysis through CAN Bus Data in an
Uncontrolled Environment", arXiv:1710.04133 (later IEEE T-ITS) — VERIFIED-FULL.**
The closest published analogue to our pipeline, and the clearest statement of the
multi-rate problem:

> "The sampling is not uniform due to the particular characteristics of the CAN bus
> and the signals. Therefore, high frequency signals are constantly sampled at 20 Hz,
> while low frequency sensors reports their data only when there is a change in
> their value (e.g. rain sensors, seatbelt sensors, etc.) but for the sake of
> simplicity all the signals considered in the analysis have been resampled at 4 Hz
> through linear interpolation."

Note "for the sake of simplicity" — they frame the common grid as a convenience, not
as the correct thing to do. Features are then computed on that 4 Hz grid: raw values,
the difference quotient, time between singular points, local maxima values, and
moving mean / median / standard deviation over a one-minute (240-sample) window.

**Li, Barata, Ryder & Fleisch (2019), "Driver Identification via the Steering
Wheel", arXiv:1909.03953 — VERIFIED-FULL.**

> "In a second step, the data is resampled and quadratically interpolated at a
> frequency of 10 Hz, consistent with prior research [3]."

(Reference [3] is Enev et al.) And on why 10 and not 60:

> "a lower resampling frequency of 10 Hz due to a lower sampling rate at the CAN-bus"

So the grid rate is chosen to match the data, not fixed by the encoder's input
length. They then take `log2(|FFT(window)| + 1)` plus mean velocity as features.
Worth noting for our own expectations: **they could not replicate Enev's headline
accuracy** — "The strong claims of 83% accuracy after a training phase of 90 minutes
of driving data per user [3] could not be replicated in our setting."

### Papers that do NOT resample, and compute features on raw samples

**Lestyán, Ács, Biczók & Szalay (2019), "Extracting vehicle sensor signals from CAN
logs for driver re-identification", VEHITS / arXiv:1902.08956 — VERIFIED-FULL.**
This is the counter-example and it is explicit. They acknowledge the rate spread:

> "sensor signals in CAN variants have a sampling frequency in the order of 10 ms"
> "Sensor signals carried by OBD have a sampling frequency in the order of 1 second"

and then describe **no resampling step anywhere**. Features come straight off the raw
samples in each time-defined sliding window, and they say so:

> "No smoothing, outlier elimination or function approximation are performed on the
> samples before feature extraction. For calculating the above statistics, we used
> the tsfresh python package."

Their windows are defined in **elapsed time**, not sample count ("The sliding window
length (elapsed time) and percentage of overlap..."), which is what makes native-rate
extraction coherent across channels of different rates. Window = 2.5 s, overlap 25%.

**Remeli et al. (2019), "Automatic Driver Identification from In-Vehicle Network
Logs", arXiv:1911.09508 — VERIFIED-FETCH.** Also no resampling, but by sidestepping
the question: they compute no statistical features at all ("the features of a time
series are automatically extracted and learnt by multiple convolution layers"),
train **one model per signal at that signal's own rate**, and fuse the top-10
per-signal models in a mixture layer. This is the "per-channel at native rate, then
combine" strategy, realised at the model level rather than the feature level.

### Honest gap

**I found no paper in the driver-ID literature that states a preference for
native-rate feature computation over resampled-grid feature computation, and none
that ablates the two.** The only explicit methodological argument on this point
comes from general-purpose tooling (tsflex, §2 below), not from vehicle work. That
gap is itself a result: a before/after number from our pipeline would be, as far as
this search goes, novel.

---

## 2. Multi-rate / asynchronous channels

### The recognised best practice, such as it is

**Shukla & Marlin (2021), "A Survey on Principles, Models and Methods for Learning
from Irregularly Sampled Time Series", JMLR / arXiv:2012.00168 — VERIFIED-FULL.**
This is the standard reference, and §4.1 names our exact mistake. Describing the
"temporal discretization" primitive, where m observations of a channel fall inside
one grid interval, it requires a function mapping those m values to a single value,
and states:

> "A common approach is to set this function to be the average of the m values."

**Our pipeline point-samples the interpolant instead of averaging the m values in the
bin.** For our 100 Hz channels at a 17.07 Hz grid, m ≈ 6 and we discard five of every
six samples. The survey also warns about the cost of coarse bins:

> "more values will potentially also fall within the same discretization window
> leading to more aggregation. This may remove information needed to accurately
> perform some tasks. As discretization windows become shorter, aggregation effects
> are reduced, but the length of the time series increase as does the volume of
> missing data. Thus, the window size becomes an important hyperparameter of methods
> based on this approach."

The survey's taxonomy of the available strategies is discretization, interpolation,
similarity, recurrence, attention, and structural invariance — and it treats
interpolation as "closely related to discretization but provid[ing] improved
flexibility with potentially fewer ad-hoc assumptions", typically as a kernel
smoother at K reference points rather than piecewise-linear point sampling.

### The clearest documented pitfall: sample-count windows assume a fixed rate

**Van Der Donckt, Van Der Donckt, Deprost & Van Hoecke (2021), "tsflex: flexible
time series processing & feature extraction", SoftwareX / arXiv:2111.12429 —
VERIFIED-FULL.** This is the strongest explicit statement I found anywhere that
bears on our design:

> "current Python time series packages such as seglearn, tsfresh, TSFEL, and kats
> make strong assumptions about the sampling rate regularity and the alignment of
> modalities."

> "As existing libraries define the window and stride in terms of number of samples,
> they implicitly assume that the sampling rate is fixed and there are no gaps.
> tsflex's flexibility is a direct consequence of not making such assumptions; by
> default, features can be extracted on multivariate time series with varying
> sampling rates and even gaps."

And the motivating claim that the rate itself is signal, not nuisance:

> "the presence or absence of measurements and the varying sampling rate may carry
> information on its own"

Their worked example is precisely our situation: three modalities at **4.0 Hz (skin
temperature), 32.0 Hz (3-axis accelerometer), and "Irregularly sampled"
(inter-beat interval)**, with features extracted **per series at its own native rate**
using **time-based** windows and strides ("window='5min' & stride='30s'"), with no
common-grid resampling anywhere in the pipeline. Different window/stride
configurations are allowed per channel. This is the "per-channel feature extraction
at native rate then concatenation" option from the brief, implemented as the
library's whole design thesis.

### Other options, and what support they have

| Strategy | Support found | Tag |
|---|---|---|
| Per-channel features at native rate, then concatenate | tsflex's design thesis; Lestyán et al. in practice | VERIFIED-FULL |
| Per-channel *models* at native rate, then fuse | Remeli et al. (top-10 ITS models → mixture layer) | VERIFIED-FETCH |
| Resample all to one grid *above* the fastest channel | Enev et al. (60 Hz, quadratic interpolation) | VERIFIED-FULL |
| Resample all down to a slow common grid | Fugiglando et al. (20 Hz → 4 Hz linear), Li et al. (10 Hz quadratic) | VERIFIED-FULL |
| Bin-average the m samples per interval | Shukla & Marlin name it the "common approach" | VERIFIED-FULL |
| Downsample to coarser scale to fix channel asynchrony | MTM (arXiv:2509.17809) reportedly argues this "can be alleviated by down-sampling the time series to coarser timescales" | SECONDARY |
| LOCF / zero-order hold | **No vehicle-ML source found.** Searched explicitly; nothing. Shukla & Marlin list forward-filling only among "many simpler methods ... commonly used" for post-discretization imputation | SECONDARY / gap |
| Time-weighted or duration-weighted statistics | **No source found.** Honest gap. | gap |
| Irregular-TS architectures (GRU-D, mTAND, SeFT, Neural CDE) applied to **vehicle/CAN** data | **No source found.** The methods are well established in general and clinical settings (Kidger et al. 2020 Neural CDE; mTAND; GRU-D) but I found no application to CAN or driver ID | SECONDARY / gap |

Two secondary cautions worth knowing: MTM's authors reportedly argue that
"processing different channels independently, or imputing missing channels ... leads
to poor channel-wise modeling", and TimeCHEAT (arXiv:2412.12886) reportedly notes
that varying sampling rates can make channel-independent strategies fail when
observations are sparse. Both are SECONDARY (search snippets, not read) and both cut
*against* a naive per-channel split — so the question is genuinely contested, not
settled.

**Verdict for question 2: there is no recognised single best practice.** There is a
recognised *pitfall*, stated plainly by tsflex: defining windows and strides in
**samples** rather than **time** silently assumes a fixed rate. A fixed 512-point
grid is a sample-count construct. That is the citable criticism of our design.

---

## 3. First-difference / derivative features and sampling rate

### What is actually published

**Fugiglando et al. — VERIFIED-FULL.** The one vehicle paper that gets the units
right, and it does so deliberately. Feature 2 of 7 is:

> "difference quotient (discrete first derivative) of the signal between two
> consecutive samples: (x_{i+1} − x_i)/(t_{i+1} − t_i). This measure quantifies the
> intensity of signal variation over time."

Dividing by the **actual** elapsed time between the two samples, not by a nominal
grid interval, is the normalisation the brief asks about. Our `mean(|Δ|)` and
`std(|Δ|)` are raw differences, so they carry units of "value per grid step" and
their magnitude is a function of our grid choice. Converting them to quotients
(divide by Δt, or by each channel's native Δt if computed at native rate) is a
one-line change with a direct citation behind it.

**Enev et al. — VERIFIED-FULL.** They compute jerk as a derived sensor and
explicitly treat irregular sampling as a hazard *for the derivative specifically*:

> "To compute forward jerk we used the second derivative of forward velocity, and
> lateral jerk was computed via the derivative of lateral acceleration. In both
> instances we applied an additional layer of smoothing to remove high frequency
> artifacts from non-continuous sampling."

"Non-continuous sampling" is their phrase for exactly the problem in question 3. Their
remedy is extra smoothing before differentiation — which is the signal-processing
answer (low-pass first, then differentiate) applied to vehicle data. Note they already
wavelet-denoised the whole stream in §5.2 and still judged a *second* smoothing layer
necessary before taking derivatives.

**Fulcher & Jones, hctsa manual, "General advice and common pitfalls" —
VERIFIED-FETCH.** The feature-based time-series community's own statement that
features are rate-sensitive and that this is a known hazard:

> "Features assume that the data are sampled at a rate that properly resolves the
> temporal patterns of interest."

> "if the sampling rate is too high, this can lead to trivially autocorrelated time
> series"

> "If your data are over-sampled, then many features will be sensitive to this
> dominating autocorrelation structure"

And, on their mitigation:

> "This reduces, but does not remove, the sensitivity of hctsa features to the
> sampling rate."

hctsa's design decision is to **exclude** features that depend on an absolute
timescale — "methods that rely on quantifying patterns on an absolute timescale (i.e.,
specifiable in seconds)" are not included in any hctsa feature. That is a direct
statement that absolute-timescale quantities (which a raw |Δ| is) are not safely
comparable, and the library's answer is to drop them rather than normalise them.

The "trivially autocorrelated" warning is the precise description of what our 17×
upsampling does to a 1 Hz channel: consecutive grid points lie on the same linear
segment, so the series becomes trivially autocorrelated by construction and the
difference statistics measure the interpolant.

**KCID / Kidmose, Kidmose & Zou (2025), "A Critical Roadmap to Driver Authentication
via CAN Bus", arXiv:2510.25856 — VERIFIED-FETCH (partial; the retrieved text stops
in §4.3, before the proof-of-concept, so I cannot report their own pipeline).** Their
framing of the rate question is directly quotable for us:

> "Raw CAN bus data captures high-frequency information at native temporal resolution"

> "Existing driver authentication datasets collect diagnostic data at 0.5-, 1-, or
> even 7-second intervals."

> "Sampling rates as low as 0.14 Hz fundamentally fail to capture the fine-grained
> driving behaviors"

This is the strongest recent statement that *rate loss destroys driver-discriminative
information* — the premise behind worrying about a 5.9× decimation at all.

### Signal-processing background (all SECONDARY unless noted)

- Differentiation has transfer-function magnitude proportional to frequency, so it
  amplifies high frequencies preferentially; one source phrases it as "for high
  frequencies the modulus of the transfer function goes to infinity, so the high
  frequencies will be stronger amplified than the lower frequencies". Standard
  result, SECONDARY here.
- Anti-aliasing must precede sampling, hence precede any differentiation performed on
  the sampled data. SECONDARY.
- A MATEC 2018 study of differentiating band-unlimited signals reportedly found that
  "regardless sampling frequency the error from AAF is greater than the aliasing
  error" — i.e. the anti-alias filter is not free and its own error must be weighed.
  SECONDARY; I did not read it.
- A Sensors (2009) paper on accelerometer jerk sensors reportedly finds finite
  differencing at the Nyquist rate gives poor signal-to-quantization-noise ratio and
  advocates oversampling plus filtering. SECONDARY.
- Speech recognition's "delta" features are plain first differences between frames
  with no division by the frame interval, so their magnitude is frame-rate dependent —
  the same comparability problem in another field. SECONDARY (the page I tried to
  verify returned 404; treat as unconfirmed).

### Honest gap

**I found no publication that discusses aliasing of derivative features across
channels of differing native rate, in vehicle data or elsewhere.** The components of
the argument are all standard and citable separately (differentiation amplifies HF;
anti-alias before sampling; hctsa's features are rate-sensitive; Fugiglando's
difference quotient; Enev's extra pre-derivative smoothing), but the composite
argument as it applies to a 50-channel multi-rate CAN window does not appear to have
been written down. We would be assembling it, not citing it.

---

## 4. Which statistical aggregates are standard, and which carry the power

### Our 9 against the field

| Aggregate | Enev 2016 (48 feats/sensor) | Lestyán 2019 (15 → 11 feats) | Fugiglando 2017 (7) | Flag |
|---|---|---|---|---|
| mean | yes ("average") | yes | yes (moving mean) | 🟢 universal |
| median | yes (via quartiles) | yes | yes (moving median) | 🟢 universal |
| std | yes | yes (+ variance) | yes (moving std) | 🟢 universal |
| min | yes | yes | — | 🟢 universal |
| max | yes | yes | — (local maxima values) | 🟢 universal |
| p10 / p90 | **yes — "quartiles"; 4th quartile is a top-5 feature** | **no — dropped from the 15 to the 11** | no | 🟡 contested |
| mean(\|Δ\|) | jerk as a derived sensor | **yes — `mean_abs_change`, importance 0.1048** | yes (difference quotient) | 🟢 supported |
| std(\|Δ\|) | — | no (`mean_change` present, not its std) | — | 🟡 weakly supported |
| *(not ours)* count above/below mean | — | **yes — the two HIGHEST importances** | — | 🔴 we are missing these |
| *(not ours)* longest strike above/below mean | — | **yes — 0.0708** | — | 🔴 we are missing these |
| *(not ours)* cid_ce (complexity estimate) | — | **yes — 0.1290, third** | — | 🔴 we are missing this |
| *(not ours)* kurtosis, skewness | yes | yes (in the 20; cut from the 11) | — | 🟡 |
| *(not ours)* autocorrelation, FFT bands, PAA | yes | — | — | 🟡 |

### Published feature rankings (both VERIFIED-FULL)

**Enev et al. §6.3**, by permutation importance on out-of-bag error, combined dataset,
RF:

> "The top 5 features were: min, std, max, range, 4th quartile."

with the authors' interpretation:

> "the top features seem to capture the range of sensor values in the time windows
> of analysis (though we expect the exact order of feature importance to be very
> sensitive to differences in analysis methods)."

Also, on sensors rather than features: brake pedal position is the single most
discriminative sensor, max engine torque second, and 87.33% accuracy was reached from
the brake pedal alone.

**Lestyán et al. Table 2**, average RF feature importances:

| Feature | Importance |
|---|---|
| count below mean | 0.2113 |
| count above mean | 0.1482 |
| cid_ce | 0.1290 |
| mean abs change | 0.1048 |
| maximum | 0.0716 |
| longest strike below mean | 0.0708 |

and for the driver re-identification task they reduced further:

> "we do not use all 15 features, only 11 of them are chosen based on their
> importances: count above mean, count below mean, longest strike above mean,
> longest strike below mean, maximum, mean, mean abs change, median, minimum,
> standard deviation, variance."

Four signals × 11 features = 44 per driver; 33 drivers; 77% average precision on
pairwise binary classification (worst just under 70%, best 87%).

### Direct answer on p10 / p90

**The evidence runs against dropping them, and no paper reports percentile features
as redundant with min/max/median.** I searched for this specifically and found
nothing. What I found instead:

- Enev et al. put **"4th quartile" and "range" inside the top five**, alongside min,
  max and std. Their own reading is that the discriminative content lives in the
  **range and tails** of the window distribution. p10/p90 are the robust,
  outlier-resistant versions of min/max — which on a 512-point grid built partly from
  interpolated points is arguably *more* trustworthy than the raw extremes, not less.
- Lestyán et al. did drop percentiles, but they dropped them to 11 features
  **without reporting a percentile-specific importance**, so this is an absence of
  evidence, not evidence of redundancy.
- The feature-set literature does treat within-set redundancy as a real problem —
  catch22 was built from 4791 hctsa features explicitly to "reduce redundancy among
  the top-performing features" (SECONDARY, Lubba et al. 2019) — but that is a general
  motivation, not a finding about percentiles.

**Recommendation.** Drop p10/p90 only on our own before/after numbers via the
`dimensionality-change` procedure, not on suspicion. The higher-value move that the
literature actually supports is **adding** what we are missing: `count_above_mean`,
`count_below_mean`, `longest_strike_above_mean`, `longest_strike_below_mean` and
`cid_ce` are the top four importances in the only CAN driver-ID importance table I
could verify, and we compute none of them. Note the caveat: all four strike/count
features are **sample-count** quantities, so they are only cross-channel comparable
on a fixed-length grid — they are an argument *for* keeping a common grid, or for
normalising them by window sample count if we move to native rate.

One SECONDARY data point on feature engineering mattering more than model choice: a
2026 arXiv preprint (2602.19531) on irregular multivariate series with summary-statistic
features reportedly concludes "feature extraction — not classifier choice — drives
performance gains". Not read; treat as a pointer only.

---

## 5. Hyperparameter tuning in this literature

### What driver-ID papers actually tune: window geometry, not the classifier

This is the clearest and most actionable finding in the whole note.

**Enev et al. — VERIFIED-FULL.** RF is fixed at 1000 trees with no tuning reported
("Random Forest – 1000 classifier trees (randomforest-matlab 4.5-29 package)"). What
they *do* search is window size and overlap, over "sub-window sizes ... ranged from
200 milliseconds to 15 seconds" (specifically .25 .5 .75 1 1.5 2 3 5 10 15 s) and
overlap 10–50%. The result:

> "the best driver identification was achieved using 3 second windows with 25%
> overlap–91.33% accuracy. The runner up combination was 2 second windows with 33%
> overlap–86.67% accuracy. The average accuracy across all tested combinations was
> 74.27%."

> "The significant boost in performance with tuned settings highlights the importance
> of finding a window size that spans the duration of driving events."

**That is a ~17 percentage-point spread from window geometry alone**, with the
classifier untouched.

They also report, usefully for us, why RF rather than anything else:

> "the Random Forest classifier almost always outperformed the other members of the
> ensemble (better in 97.33% of test cases, tied for first in 99.13% of evaluated
> instances)" — attributed to the fact that "the Random Forest classifier did very
> well because it performs an internal feature selection step."

**Lestyán et al. — VERIFIED-FULL.** Same pattern: the tuned quantities are window
length (2.5 s), overlap (25%), log length (≥30 min) and a variance-pruning threshold
(7). No RF hyperparameters reported.

**Li et al. — VERIFIED-FULL.** Tunes window length, and observes that the literature
does not agree on it: "window sizes for the models are contradictory in the
literature", citing optima of 3 s, ~15 s, 5 s, 4 s, 1 s and one minute across
different papers.

### What RF tuning is worth, from the tuning literature

**Probst, Wright & Boulesteix (2019), "Hyperparameters and Tuning Strategies for
Random Forest", WIREs DMKD / arXiv:1804.03515 — VERIFIED-FETCH.**

- Headline: "RF works reasonably well with the default values of the hyperparameters".
- Magnitude of the prize: "an average increase of the AUC of 0.010 based on the 38
  considered datasets", and "for some datasets it is much higher than 0.01 (e.g.,
  around 0.03)". (These numbers originate in Probst et al.'s *Tunability* paper, so
  within this note they are **SECONDARY**.)
- Their own benchmark: ranger at defaults 0.1054 MMCE vs tuneRanger 0.0923 — about
  **1.3 percentage points** of error rate. Brier 0.1604 → 0.1325.
- Which knobs: "mtry is most influential both according to the literature and in our
  own experiments", with per-hyperparameter AUC gains of mtry 0.006, sample size
  0.004, node size 0.001, replace 0.002. "Sample size and node size have a minor
  influence on the performance but are worth tuning in many cases."
- **On n_estimators specifically: do not tune it.** "The number of trees cannot be
  seen as tuning parameter: higher values are generally preferable", with diminishing
  returns — "the biggest performance gain can often be achieved when growing the
  first 100 trees" and "the improvement obtained by adding trees diminishes as more
  and more trees are added". Typical defaults are 500 or 1000.
- Defaults: mtry = √p for classification, node size 1 for classification.
- Recommended method: "we suggest to use sequential model-based optimization (SMBO)
  to tune the parameters mtry, sample size and node size simultanously", evaluated
  out-of-bag ("we recommend the out-of-bag approach for tuning as an appropriate
  procedure for most datasets").
- Small-data caveat: OOB tuning can be biased "in very small datasets with n<20".
  Our 675–2700 windows are far above that, so OOB tuning is fine for us.

**Oshiro et al. (2012), "How Many Trees in a Random Forest?" — SECONDARY** (reached
through Probst & Boulesteix's description, not read). Reported finding: on 29 datasets
with AUC, performance plateaus and "after having trained a certain number of trees
(in their case 128) the AUC performance gain obtained by adding more trees is
minimal", with the required count growing with the number of features p.

### Direct answer for our setup

Our `n_estimators=500` with sklearn defaults is **a defensible configuration, not a
gap**. 500 is well past Oshiro's ~128 plateau, and the tuning literature says
explicitly not to treat tree count as a tuning parameter. Realistic expectation from
a proper SMBO/grid search over `max_features`, `min_samples_leaf` and `max_samples`
on a 46-class problem with ~675–2700 training windows: **order 1–3 percentage points**,
with `max_features` (sklearn's analogue of mtry) carrying most of it. Set against a
leak-free baseline near 29% and an Enev-style ~17 pp swing from window geometry, RF
tuning is the wrong place to spend effort. The honest ranking of levers the literature
supports is: **window length and overlap ≫ feature set composition > classifier
hyperparameters**.

Two cautions: no driver-ID paper I found reports an `n_estimators`/`max_depth`
sensitivity analysis, so there is no in-domain number to cite. And one SECONDARY
figure worth keeping in view for expectation-setting — a prior-work table reportedly
attributes to Gahr et al. (2018) RF accuracies of 95.0–99.5% with 5 drivers falling
to 70.0–85.0% with 50 drivers; I did not read that paper and the 50-driver figure sits
far above our leak-free 29%, which is itself a reason to suspect the comparison is not
like-for-like (different window definition, split policy, or leakage posture).

---

## Table of sources

| Paper / source | Year | What it did about resampling & features | Tag |
|---|---|---|---|
| Enev, Takakuwa, Koscher & Kohno, "Automobile Driver Fingerprinting", PoPETs 2016(1):34–51 | 2016 | Resamples **all sensors to 60 Hz** (quadratic interpolation + decimation) → wavelet denoise → **then** 48 features/sensor/window (min, max, mean, quartiles, std, autocorr, kurtosis, skew, PAA-10, FFT bands). Jerk as derived sensor with extra pre-derivative smoothing. Cites Nyquist. RF 1000 trees, untuned; window/overlap tuned (3 s / 25% → 91.33%; mean over all combos 74.27%). Top-5 features: min, std, max, range, 4th quartile | VERIFIED-FULL |
| Lestyán, Ács, Biczók & Szalay, "Extracting vehicle sensor signals from CAN logs for driver re-identification", VEHITS; arXiv:1902.08956 | 2019 | **No resampling.** Time-defined sliding windows (2.5 s, 25% overlap) over raw samples; 20 tsfresh statistics → 15 by RF importance → 11 for driver re-ID. "No smoothing, outlier elimination or function approximation ... before feature extraction." Importance table: count_below_mean .2113, count_above_mean .1482, cid_ce .1290, mean_abs_change .1048, maximum .0716, longest_strike_below_mean .0708. 33 drivers, 77% pairwise precision | VERIFIED-FULL |
| Fugiglando et al., "Driving Behavior Analysis through CAN Bus Data in an Uncontrolled Environment", arXiv:1710.04133 | 2017 | 20 Hz fast signals + event-driven slow signals **resampled to 4 Hz by linear interpolation** "for the sake of simplicity"; then 7 features incl. **difference quotient (x_{i+1}−x_i)/(t_{i+1}−t_i)** and 1-min moving mean/median/std. Independent subsampling beats contiguous; 99% data reduction without impairing clustering | VERIFIED-FULL |
| Li, Barata, Ryder & Fleisch, "Driver Identification via the Steering Wheel", arXiv:1909.03953 | 2019 | **Resampled + quadratically interpolated to 10 Hz**, "consistent with prior research", rate lowered from Enev's 60 Hz "due to a lower sampling rate at the CAN-bus". Features = log2(\|FFT(window)\|+1) + mean velocity. Window length tuned; notes literature window optima are contradictory; could not replicate Enev's 83% | VERIFIED-FULL |
| Remeli et al., "Automatic Driver Identification from In-Vehicle Network Logs", arXiv:1911.09508 | 2019 | No resampling and **no statistical features** — CNN+LSTM+attention learns features; **one model per signal at its own rate**, top-10 fused in a mixture layer. Notes CAN ≈10 ms vs OBD ≈1 s. Samples 20/60/120 s, shift 0.1 s | VERIFIED-FETCH |
| Van Der Donckt et al., "tsflex", SoftwareX; arXiv:2111.12429 | 2021 | Argues sample-count windows "implicitly assume that the sampling rate is fixed"; extracts features **per channel at native rate with time-based windows**, no common grid. Worked example mixes 4 Hz, 32 Hz and irregular channels. Names tsfresh/seglearn/TSFEL/kats as making "strong assumptions about the sampling rate regularity and the alignment of modalities" | VERIFIED-FULL |
| Shukla & Marlin, "A Survey on ... Irregularly Sampled Time Series", JMLR; arXiv:2012.00168 | 2021 | Canonical taxonomy. For discretization, "A common approach is to set this function to be the **average of the m values**" in each interval — i.e. bin-average, not point-sample. Warns coarse bins "may remove information needed to accurately perform some tasks"; window size is "an important hyperparameter" | VERIFIED-FULL |
| Fulcher & Jones, hctsa manual, "General advice and common pitfalls" | n.d. | Features "assume that the data are sampled at a rate that properly resolves the temporal patterns of interest"; oversampling yields "trivially autocorrelated time series"; absolute-timescale features **excluded by design**; downsampling by 1/e autocorrelation time added in v3.0.0; "reduces, but does not remove, the sensitivity of hctsa features to the sampling rate" | VERIFIED-FETCH |
| Probst, Wright & Boulesteix, "Hyperparameters and Tuning Strategies for Random Forest", WIREs DMKD; arXiv:1804.03515 | 2019 | "RF works reasonably well with the default values"; mtry most influential (AUC gain .006), sample size .004, node size .001; tuneRanger 0.1054 → 0.0923 MMCE; **"The number of trees cannot be seen as tuning parameter: higher values are generally preferable"**; recommends SMBO on mtry/sample size/node size, OOB evaluation; OOB bias only for n<20 | VERIFIED-FETCH |
| Kidmose, Kidmose & Zou, "A Critical Roadmap to Driver Authentication via CAN Bus (KCID)", arXiv:2510.25856 | 2025 | "Raw CAN bus data captures high-frequency information at native temporal resolution"; criticises prior datasets at 0.5–7 s intervals; "Sampling rates as low as 0.14 Hz fundamentally fail to capture the fine-grained driving behaviors". **Their own preprocessing not recovered — retrieved text stopped before §5** | VERIFIED-FETCH (partial) |
| Probst et al., "Tunability: Importance of Hyperparameters of ML Algorithms", JMLR 20 | 2019 | Average AUC gain of 0.010 from tuning over defaults across 38 OpenML datasets; occasionally ~0.03 | SECONDARY (via WIREs) |
| Oshiro et al., "How Many Trees in a Random Forest?" | 2012 | AUC plateaus; gain beyond ~128 trees "minimal"; required count grows with p | SECONDARY |
| Lubba et al., "catch22: CAnonical Time-series CHaracteristics", DMKD | 2019 | 22 features distilled from 4791 hctsa features to maximise accuracy across 93 tasks **and reduce redundancy** | SECONDARY |
| MTM, "A Multi-Scale Token Mixing Transformer for Irregular MTS Classification", arXiv:2509.17809 | 2025 | Reportedly: channel asynchrony "can be alleviated by down-sampling the time series to coarser timescales"; criticises per-channel-independent and imputation workarounds | SECONDARY |
| TimeCHEAT, arXiv:2412.12886 | 2024 | Reportedly: varying sampling rates can make channel-independent strategies fail when observations are sparse | SECONDARY |
| Kidger et al., "Neural CDEs for Irregular Time Series", NeurIPS; arXiv:2005.08926 | 2020 | Continuous-time method for irregular series; robust to data dropping. **No vehicle/CAN application found** | SECONDARY |
| Gahr et al. | 2018 | Reportedly RF 95.0–99.5% with 5 drivers, 70.0–85.0% with 50 drivers | SECONDARY |
| MATEC CSCC 2018, differentiating band-unlimited signals | 2018 | Reportedly "regardless sampling frequency the error from AAF is greater than the aliasing error" | SECONDARY |
| Sensors 9(5), oversampling for accelerometer jerk sensors | 2009 | Reportedly: Nyquist-rate finite differencing gives poor SQNR; oversample then filter | SECONDARY |

### Explicit gaps — no good published answer found

1. **No driver-ID paper states a preference for native-rate over resampled-grid feature computation, and none ablates the two.** The only explicit argument is from general tooling (tsflex), not vehicle work.
2. **No published quantification of the accuracy cost of resampled-grid aggregation.** Our own before/after would be the first evidence I could locate.
3. **No discussion of aliasing of derivative features across channels of differing native rate**, in vehicle data or elsewhere. The pieces are citable; the composite is not published.
4. **No paper reports percentile features as redundant with min/max/median.** The one verified importance ranking that includes a percentile puts it in the top five.
5. **No LOCF/zero-order-hold treatment in vehicle-ML**, and **no time-weighted / duration-weighted statistics** anywhere I looked.
6. **No application of GRU-D / mTAND / SeFT / Neural CDE to CAN or driver-ID data.** That is an open niche, and relevant to the capstone's time-series-foundation-model hypothesis.
7. **No driver-ID paper reports an n_estimators or max_depth sensitivity analysis.**

---

## Citable sentences for the capstone

Adapt freely; each is anchored to a source I verified at the stated level.

1. "Common-grid resampling prior to feature extraction is the dominant practice in
   CAN-based driver identification: Enev et al. resample every sensor to 60 Hz by
   quadratic interpolation before computing 48 window statistics [Enev et al., PoPETs
   2016], Fugiglando et al. resample a mixture of 20 Hz and event-driven signals to a
   common 4 Hz grid by linear interpolation [Fugiglando et al., 2017], and Li et al.
   quadratically interpolate to 10 Hz 'consistent with prior research' [Li et al.,
   2019]." *(VERIFIED-FULL ×3.)*

2. "Critically, the grid rate in prior work is chosen with reference to the data's own
   sampling: Enev et al. resample *above* their fastest sensor and invoke the Nyquist
   criterion explicitly, while Li et al. lower the grid to 10 Hz 'due to a lower
   sampling rate at the CAN-bus' — neither places the grid between the fastest and
   slowest channel rates, as a fixed-length encoder input requires." *(VERIFIED-FULL.)*

3. "Defining feature windows by sample count rather than elapsed time implicitly
   assumes a fixed sampling rate with no gaps [Van Der Donckt et al., SoftwareX 2021];
   the alternative adopted by that work is to extract features per channel at its
   native rate using time-based windows, demonstrated on 4 Hz, 32 Hz and irregularly
   sampled channels within one pipeline." *(VERIFIED-FULL.)*

4. "Where several native samples fall within one grid interval, the standard treatment
   is to map them to a single representative value by averaging — 'A common approach
   is to set this function to be the average of the m values' — and coarser intervals
   'may remove information needed to accurately perform some tasks' [Shukla & Marlin,
   JMLR 2021]; point-sampling an interpolant discards those samples instead of
   aggregating them." *(VERIFIED-FULL.)*

5. "Derivative features are reported in the vehicle literature as a difference
   quotient normalised by the actual inter-sample interval, (x_{i+1} − x_i)/(t_{i+1} −
   t_i) [Fugiglando et al., 2017], and Enev et al. apply an additional smoothing stage
   before differentiation specifically 'to remove high frequency artifacts from
   non-continuous sampling' [Enev et al., 2016]; feature-based time-series practice
   likewise treats sampling rate as a first-order concern, excluding absolute-timescale
   features by design and warning that oversampling produces 'trivially autocorrelated
   time series' [hctsa manual]." *(VERIFIED-FULL ×2, VERIFIED-FETCH ×1.)*

6. "Published feature-importance rankings for CAN driver identification favour
   distributional extremes and change-rate statistics over central tendency: Enev et
   al. report a top five of min, std, max, range and 4th quartile [Enev et al., 2016],
   while Lestyán et al. rank count-below-mean (0.211), count-above-mean (0.148),
   cid_ce (0.129) and mean-absolute-change (0.105) highest among 20 tsfresh statistics
   [Lestyán et al., 2019]." *(VERIFIED-FULL ×2.)*

7. "Tuning effort in this literature is spent on window geometry rather than classifier
   hyperparameters: Enev et al. fix Random Forest at 1000 trees and instead search
   window length and overlap, reporting 91.33% at 3 s / 25% overlap against a 74.27%
   mean across all tested combinations [Enev et al., 2016], whereas the Random Forest
   tuning literature reports an average AUC gain of about 0.010 over defaults and
   states that 'the number of trees cannot be seen as tuning parameter: higher values
   are generally preferable' [Probst, Wright & Boulesteix, WIREs DMKD 2019]."
   *(VERIFIED-FULL + VERIFIED-FETCH.)*
