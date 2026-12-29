# Standard practice for resampling multi-rate CAN bus data onto a fixed-length uniform grid for neural networks

Scope note for the report writer: the single most important finding across all seven questions is
**there is no established standard for this step in the CAN driver-behaviour literature.** Papers
that state a method at all usually state it in one sentence, with no ablation. The only places the
problem is *formalised* are engineering tools (MATLAB `VariableContinuity`, asammdf interpolation
modes), and I found **no academic CAN/driver-behaviour paper that cites either convention**. Treat
every "practice" below as an existence proof of what someone did, not as a community consensus.

---

## Q1. What resampling methods are used in published CAN / vehicle-telemetry ML work?

### Takeaway
Four distinct families appear in the literature — forward-fill / zero-order hold (dominant in
signal-level intrusion detection), linear interpolation followed by decimation (dominant in
driver-behaviour / workload work), resampling everything onto one high common grid, and avoiding a
uniform grid entirely via event-indexed queues. No paper I found compares them head-to-head on a
driver-identification task; binned mean aggregation per window appears in feature-engineering
pipelines but I found no CAN paper that justifies it as a *resampling* choice.

### Cited Findings
- **Forward-fill / zero-order hold, stated explicitly and justified semantically.** CANShield
  decodes CAN payloads to signals and builds an image-like `m x w` tensor; signals not updated by
  the incoming message are forward-filled: "For the rest signals, which are not updated by the new
  message, we adopt a forward-filling technique", and "at every time step, the missing/unreported
  signals are copied from the previous time step." Its justification is a physical one: "We assume
  that until an ECU sends a further CAN message, its signals are still the same as the latest
  reported ones." — [CANShield, arXiv:2205.01306](https://arxiv.org/abs/2205.01306)
- CANShield states the motivation for needing *any* such step: the raw decoded signal table
  "contains many missing entries" and therefore "cannot be directly fed to the ML-based IDS
  models." — [CANShield, arXiv:2205.01306](https://ar5iv.labs.arxiv.org/html/2205.01306)
- **CANShield does not compare forward-fill against interpolation** — the paper offers no ablation
  of the imputation choice. — [CANShield, arXiv:2205.01306](https://ar5iv.labs.arxiv.org/html/2205.01306)
- **Linear interpolation then decimation.** A driver-profiling / Bayesian workload-estimation study
  on naturalistic CAN data states: "a linear interpolation was used to fill in for the missing
  values of the inherently asynchronous and irregularly spaced CANbus data streams. Second, the data
  set was downsampled by a factor of ten." (Retrieved from search snippet; the full PDF exceeded my
  fetch limit, so I could not verify the surrounding context or whether anti-alias filtering was
  applied before the decimation.) — [arXiv:2303.14720](https://arxiv.org/abs/2303.14720)
- **Resample all channels onto one common high rate.** A multivariate CAN anomaly-detection /
  temporal-cross-validation paper resamples every decoded signal to a shared 100 Hz grid, justified
  by the observation that most CAN IDs do not transmit faster than that: they "resampled the time
  series at a common rate of 100 Hz, reflecting the observation that most IDs do not transmit data
  at frequencies exceeding this threshold." (From search snippet.) —
  [arXiv:2506.12183](https://arxiv.org/pdf/2506.12183)
- **Fixed-interval resampling then sliding windows** (smartphone sensors, same structural problem):
  "resampling will occur every 250 milliseconds so all captured signals from sensors will be
  available every 250 milliseconds." (From search snippet.) —
  [arXiv:2202.01893](https://arxiv.org/pdf/2202.01893)
- **No uniform grid at all (event-indexed).** CANShield's queue is indexed by message arrival, not
  by wall-clock time — "every new CAN message is a new entry in Q" — i.e. the time axis is implicit
  and non-uniform; uniformity is then imposed only by the per-view sampling period. —
  [CANShield, arXiv:2205.01306](https://ar5iv.labs.arxiv.org/html/2205.01306)
- **Image-transform route that sidesteps the question.** At least one driver-behaviour study converts
  CAN throttle and speed signals into recurrence plots and trains CNNs on the images, which removes
  the rectangular-tensor problem rather than solving it. (From search snippet; I did not retrieve
  the primary paper.) — surfaced via search over
  [arXiv driver-behaviour CAN literature](https://arxiv.org/pdf/1710.04133)
- **Several driver-ID papers state no resampling method at all.** Lestyán et al., one of the most
  methodologically detailed CAN driver re-identification papers, describes normalisation (divide
  each series by its maximum), sliding windows ("We divided logs into overlapping sliding windows
  from which we extracted our features for machine learning"), and GPS-derived velocity — but
  **never describes interpolation, forward fill, or binned aggregation** for aligning signals of
  different rates. — [Lestyán et al., arXiv:1902.08956](https://ar5iv.arxiv.org/html/1902.08956)

### Inferences
- The split is task-driven, not evidence-driven: IDS work needs to preserve *exact* reported values
  (a spoofed constant must stay constant), which favours zero-order hold; behaviour/workload work
  treats signals as samples of smooth physical quantities, which favours interpolation.
- Because Lestyán et al. is unusually explicit about every other preprocessing step yet silent on
  multi-rate alignment, the silence is likely genuine — the field has not treated this as a decision
  requiring documentation.

### Gaps
- I found **no published head-to-head comparison** of forward-fill vs linear interpolation vs binned
  mean for a CAN driver-identification or driver-behaviour classifier. If the parent project needs
  that number, it will have to generate it.
- I could not verify the arXiv:2303.14720 interpolation/decimation quote against the full text
  (PDF > 10 MB fetch limit). It should be re-checked before being cited in a proposal.
- I found no CAN paper that explicitly describes **binned mean aggregation per fixed window** as its
  resampling operator (as opposed to as a feature).

---

## Q2. Is anti-alias filtering before decimation standard practice here, or routinely skipped? Does skipping it measurably hurt classification?

### Takeaway
It is routinely skipped in CAN/vehicle ML work — I found **zero** CAN papers that mention an
anti-alias filter before downsampling. The evidence that skipping it hurts comes entirely from
adjacent ML domains (time-series forecasting, temporal action localization, image CNNs), where it is
demonstrated, plus classical DSP where it is axiomatic. There is **no CAN-domain measurement** of
the effect size.

### Cited Findings
- **Classical requirement.** Downsampling without a preceding low-pass filter folds content above
  the new Nyquist frequency back into the retained band; the textbook fix is a low-pass filter before
  decimation. Selesnick's multirate notes state the dual fact for the other direction: "No
  information is lost when a signal is up-sampled" but "the up-sampler introduces spectral images"
  that must be filtered out. —
  [Selesnick, multirate signal processing notes (NYU EL713)](https://eeweb.engineering.nyu.edu/iselesni/EL713/zoom/mrate.pdf)
- **Forecasting, stated as a named defect.** The DMANet paper (ICML 2026) argues that downsampling
  to build multiscale features is a common approach but that "conventional downsampling causes
  high-frequency components above the new Nyquist frequency to undergo spectral folding," and
  proposes pre-sampling anti-aliasing filtering plus post-sampling interpolation as the fix. —
  [Anti-Aliasing Matters: A Dynamic Network for Time Series Forecasting, ICML 2026](https://icml.cc/virtual/2026/poster/62513)
- **Temporal (1-D) downsampling in video models, with measured gains.** Inserting low-pass filters
  before temporal downsampling steps (pooling, frame sampling, strided convolution) improved
  detection performance; the paper also names the trade-off: "as the cutoff frequency increases, more
  high-frequency information can be reserved while the anti-aliasing effect decreases." —
  [Low Pass Filter for Anti-aliasing in Temporal Action Localization, arXiv:2104.11403](https://arxiv.org/pdf/2104.11403)
- **Networks do not fix it for you.** A study of aliasing in CNNs found that trained CNNs "do not
  learn anti-aliasing filters" on their own — they learn to tolerate oscillations at their input
  rather than suppressing them. — [How Convolutional Neural Networks Deal with Aliasing, arXiv:2102.07757](https://arxiv.org/pdf/2102.07757)
- **Explicit anti-aliasing can improve accuracy, not just robustness** (image domain, cited as
  background within the above): anti-aliasing filters before downsampling yield shift-invariant CNNs
  with added robustness and, in some cases, improved accuracy. —
  [arXiv:2102.07757](https://arxiv.org/pdf/2102.07757)
- **Practitioner guidance in a vibration/sensor context.** A vendor engineering blog recommends
  applying a low-pass filter before thinning (decimating) vibration data, because it prevents
  spurious frequencies appearing after downsampling. (Vendor blog — low authority, but it is the
  closest thing I found to practitioner guidance in a vehicle-sensor context.) —
  [Macnica engineering blog](https://www.macnica.co.jp/en/business/ai/blog/142026/)

### Inferences
- The combination of "CAN papers never mention it" + "CNNs demonstrably do not learn it" means a CAN
  pipeline that decimates a 50 Hz channel to a low grid rate without filtering is very likely
  aliasing, and the resulting artefacts will be *driver-correlated* if the high-frequency content is
  (e.g. steering or pedal micro-corrections). That is a plausible mechanism for both inflated and
  deflated accuracy, and it is untested in this domain.
- Note the important asymmetry for the parent project: **binned mean aggregation is itself a
  (crude) anti-alias filter** — a boxcar low-pass followed by decimation — whereas picking the
  nearest sample, or linear interpolation at a lower rate, is not. If the project's choice is
  between "mean per 100 ms bin" and "interpolate to grid", the mean is the one with the
  DSP-defensible story. I found no source stating this specifically for CAN, so this is inference.

### Gaps
- **No published experiment quantifying the accuracy cost of skipping anti-aliasing on CAN data,
  for any task.** This is a clean, publishable gap.
- I found no signal-processing text that addresses the specific case of *non-uniformly sampled*
  input (CAN is event-triggered, so classical decimation theory does not strictly apply before the
  data has been put on a grid). The literature I found assumes a uniformly sampled starting point.

---

## Q3. What target rate do CAN driver-behaviour papers choose, and how do they justify it?

### Takeaway
Reported targets span 1 Hz to 100 Hz with almost no justification offered. Where a rate is
justified, the justification is either (a) a data-availability constraint (OBD delivers ~1 Hz) or
(b) "most CAN IDs do not exceed this rate" — never a bandwidth/Nyquist argument about driver
behaviour itself. Window *duration* is far better studied than target *rate*.

### Cited Findings
- **The native-rate reference point.** Lestyán et al. state both scales plainly: "Generally, sensor
  signals in CAN variants have a sampling frequency in the order of 10 ms" (~100 Hz), whereas
  "Sensor signals carried by OBD have a sampling frequency in the order of 1 second" (~1 Hz). —
  [arXiv:1902.08956](https://ar5iv.arxiv.org/html/1902.08956)
- Lestyán et al. **do not analyse how this rate difference affects signal extraction or
  re-identification** — they state the rates and move on. —
  [arXiv:1902.08956](https://ar5iv.arxiv.org/html/1902.08956)
- **100 Hz, justified by channel census.** The CAN anomaly-detection paper picked 100 Hz "reflecting
  the observation that most IDs do not transmit data at frequencies exceeding this threshold." (From
  search snippet.) — [arXiv:2506.12183](https://arxiv.org/pdf/2506.12183)
- **4 Hz (250 ms), no stated justification** beyond ensuring all sensors have a value each step. —
  [arXiv:2202.01893](https://arxiv.org/pdf/2202.01893)
- **~10x decimation of native rate, no stated justification** beyond tractability. —
  [arXiv:2303.14720](https://arxiv.org/abs/2303.14720)
- **Example dataset rates for driver-behaviour work:** one dataset table lists most CAN-bus signals
  at 32 Hz and IMU at 10 Hz, e.g. "Steering wheel angle (SWA) CAN-Bus 32 Hz degrees" — i.e. even
  within one dataset the channels are multi-rate. (From search snippet over Lestyán-adjacent
  literature.) — [arXiv:1902.08956](https://arxiv.org/pdf/1902.08956)
- **Window duration is the parameter the field actually argues about.** A steering-wheel driver-ID
  paper states that "the main discrepancies in prior machine-learning designs concern the window
  length parameter" and proposes a method for setting it. —
  [Driver Identification via the Steering Wheel, arXiv:1909.03953](https://ar5iv.labs.arxiv.org/html/1909.03953)
- **Reported window durations, with physical justification.** Lestyán et al. use 2.5 s with 25%
  overlap: "the length of windows is set to 2.5 seconds, which is sufficiently large to capture
  different driver reactions", justified by needing to contain events such as accelerating 0–30 km/h
  or braking to a stop. (Caveat: the paper states this in the signal-extraction section and says the
  re-identification experiments use "the same parameter settings as in Section 6.3", which does not
  itself restate a window length — so the 2.5 s value is not explicitly confirmed for the
  re-identification result.) — [arXiv:1902.08956](https://ar5iv.arxiv.org/html/1902.08956)
- **Longer windows elsewhere.** One deep-learning driver-ID paper reports its architecture needs
  ~40 s versus at least 60 s in prior work; another reports 75–85% mean driver classification
  accuracy on CAN traces shorter than 2 minutes. (From search snippets.) —
  [Automatic Driver Identification from In-Vehicle Network Logs, arXiv:1911.09508](https://ar5iv.labs.arxiv.org/html/1911.09508)

### Inferences
- There is a ~2 orders-of-magnitude spread (1 Hz to 100 Hz) in stated target rates with no shared
  rationale, which is the clearest single piece of evidence that **practice here is ad hoc.**
- The field's implicit model is that driver identity lives in *events lasting seconds* (braking,
  accelerating), not in high-frequency micro-structure. If that is right, aggressive decimation is
  cheap; if driver identity also lives in high-frequency pedal/steering jitter, it is not. I found
  no paper that tests which.

### Gaps
- I found **no paper that sweeps target sample rate** (holding window duration fixed) for CAN driver
  identification. Window-length sweeps exist; rate sweeps appear not to.
- I could not find preprocessing details for the ORNL / Kenworth J1939 driver-identification dataset
  specifically, nor for Kwak et al.'s driver-fingerprinting work; searches surfaced Enev et al. 2016
  only second-hand (described by Lestyán et al. as relying "mostly on statistical features as input
  for binary (one-vs-one) classification of driving behavior").

---

## Q4. Is there guidance against UPSAMPLING a slow channel to match fast ones?

### Takeaway
I found **no explicit prohibition in the ML literature**, but the DSP framing is unambiguous and the
tooling encodes it: upsampling adds no information, and the interpolated values are only valid under
an assumption (bandlimiting / continuity) about the underlying signal. The tool convention (Q5) is
the closest thing to actionable guidance: upsample a *continuous* physical quantity by interpolation,
but never interpolate a *step* or *event* channel — hold the last value, or mark it missing.

### Cited Findings
- **Upsampling adds no information.** "No information is lost when a signal is up-sampled" — but the
  operation "introduces spectral images" requiring a filter; the new samples carry no measurement
  content of their own. —
  [Selesnick multirate notes](https://eeweb.engineering.nyu.edu/iselesni/EL713/zoom/mrate.pdf)
- **Interpolated values are assumption-dependent, not measured.** "Without some prior knowledge or
  assumption about the nature of the signal, reconstruction is indeed a hopeless task. For any set of
  samples, there are infinitely many continuous signals that could have produced them" — the usable
  constraint being one on the signal's frequency content. —
  [Signal processing and systems modeling: interpolation and its frequency-domain characterization](https://scipedia.bohrium.com/en/sciencepedia/feynman/signal_processing_and_systems_modeling_graduate-interpolation_and_its_frequency-domain_characterization)
- **The aim of interpolation is approximation of the true continuous signal**: "the new (interpolated)
  sample values are close to the values of the continuous signal at the sample times" — which
  presupposes a meaningful continuous signal exists between samples. —
  [DSPRelated, Interpolation Basics](https://dsprelated.com/showabstract/3983.php)
- **CANShield's reasoning is the ML-side analogue of "hold, don't interpolate".** Its stated
  assumption — "until an ECU sends a further CAN message, its signals are still the same as the
  latest reported ones" — is a zero-order-hold model of the *bus*, not of the physical quantity. —
  [arXiv:2205.01306](https://ar5iv.labs.arxiv.org/html/2205.01306)
- **CANShield also argues forward-fill is what makes a sparse/low-rate view usable**: "The
  forward-filling mechanism helps to preserve the short-term or fast-changing attributes in this
  long-term view." — [arXiv:2205.01306](https://ar5iv.labs.arxiv.org/html/2205.01306)
- **Tool default for the ambiguous case is "hold", not "interpolate".** asammdf's default
  `integer_interpolation` is `0` = "repeat previous sample"; only floats default to linear
  interpolation (`float_interpolation` default `1`). —
  [asammdf API documentation](https://asammdf.readthedocs.io/en/master/api.html)
- **MATLAB's default for an unclassified variable is "fill with missing", not "interpolate".** With
  `VariableContinuity` unset, `retime` will "Fill in values using the missing data indicator for that
  type (such as NaN for numeric variables)." —
  [MathWorks, Retime and Synchronize Timetable Variables Using Different Methods](https://www.mathworks.com/help/matlab/matlab_prog/retime-and-synchronize-timetables-using-different-methods.html)

### Inferences
- The defensible reading of the sources: upsampling a slow channel is acceptable **when the channel
  is a sample of a smooth physical quantity** (coolant temperature, engine load) and you hold or
  interpolate consistently; it is not acceptable to treat the upsampled series as if it carried
  information at the target rate — e.g. computing derivative/jerk/std features on an upsampled
  0.9 Hz channel at 50 Hz manufactures structure that is a property of the interpolator, not the
  driver. No source states this for CAN explicitly; it follows from the Scipedia/Selesnick points.
- A 0.9 Hz channel upsampled onto a 50 Hz grid is ~55x replication/interpolation per real sample.
  Nothing in the literature forbids it, but nothing supports extracting dynamics from it either.

### Gaps
- **I found no paper or standard that states an explicit rule such as "do not upsample beyond the
  native rate" for CAN or vehicle telemetry.** The guidance is implicit in tool defaults only. This
  is a genuine absence, not a failure to find it — flag it as such.
- I found no source discussing whether a slow channel should instead be fed to the model as a
  *static per-window scalar* (its mean) rather than as a time-varying channel, which would be the
  obvious alternative. No literature located.

---

## Q5. How do automotive data tools formalise this? (MATLAB `VariableContinuity`, asammdf interpolation modes)

### Takeaway
Both tools encode the same three-way semantic taxonomy — continuous physical quantity → interpolate;
stepwise/state signal → hold previous value; discrete event → do not synthesise a value, mark it
missing. This is the only place the problem is properly formalised. **I found no academic CAN or
driver-behaviour paper that cites either convention.**

### Cited Findings — MATLAB
- `retime`/`synchronize` apply a *per-variable* method driven by `VariableContinuity`: "retime
  applies a different method to each timetable variable, depending on the corresponding
  VariableContinuity value." —
  [MathWorks](https://www.mathworks.com/help/matlab/matlab_prog/retime-and-synchronize-timetables-using-different-methods.html)
- Exact prescriptions (verbatim from the doc page):
  - `unset`: "Fill in values using the missing data indicator for that type (such as NaN for numeric variables)."
  - `continuous`: "Fill in values using linear interpolation."
  - `step`: "Fill in values using previous value." (i.e. zero-order hold)
  - `event`: "Fill in values using the missing data indicator for that type." (e.g. `<undefined>` for categorical)
  — [MathWorks](https://www.mathworks.com/help/matlab/matlab_prog/retime-and-synchronize-timetables-using-different-methods.html)
- The doc page's own worked example assigns the taxonomy by physical type —
  `["continuous" "continuous" "step" "event"]` for two temperature variables, precipitation, and a
  weather-event column — i.e. the decision is made from signal semantics, not from rate. —
  [MathWorks](https://www.mathworks.com/help/matlab/matlab_prog/retime-and-synchronize-timetables-using-different-methods.html)
- An explicitly passed method **overrides** the taxonomy: "If you specify a method, then retime
  applies that method to all variables, overriding the values in VariableContinuity." — i.e. a
  single global `method='linear'` silently discards the per-signal distinction. —
  [MathWorks](https://www.mathworks.com/help/matlab/matlab_prog/retime-and-synchronize-timetables-using-different-methods.html)

### Cited Findings — asammdf
- `integer_interpolation` (default `0`): `0` = "repeat previous sample"; `1` = "linear
  interpolation"; `2` = "hybrid interpolation: channels with integer data type (raw values)" — under
  mode 2, integer channels whose conversion outputs floats are linearly interpolated, otherwise the
  previous sample is repeated. —
  [asammdf API docs](https://asammdf.readthedocs.io/en/master/api.html)
- `float_interpolation` (default `1`, added in 6.2.0): `0` = "repeat previous sample"; `1` = "linear
  interpolation". Only these two values are valid for floats. —
  [asammdf API docs](https://asammdf.readthedocs.io/en/master/api.html)
- These are set globally via `configure()`; `resample()`'s documentation says "See configure to
  select the interpolation method for integer and float channels." `resample(raster=...)` accepts a
  float step, a channel name whose timestamps become the grid, or an explicit array. —
  [asammdf API docs](https://asammdf.readthedocs.io/en/master/api.html)
- `get()` with `raster is not None` means "the output is interpolated accordingly"; the page does not
  restate which mode `get()` uses (presumably the `configure()` setting — not confirmed in the doc
  text I read). — [asammdf API docs](https://asammdf.readthedocs.io/en/master/api.html)
- `to_dataframe()` / `iter_to_dataframe()` expose `use_interpolation` (default `True`): "Option to
  perform interpolations when multiple timestamp rasters are present." Set to `False`, columns are
  filled with NaN where the index value is absent from that channel's own timestamps — i.e. asammdf
  offers an explicit **"do not invent values"** mode. —
  [asammdf API docs](https://asammdf.readthedocs.io/en/master/api.html)

### Inferences
- The two tools agree, and the agreement maps cleanly onto the three physically distinct CAN signal
  kinds: analogue sensor readings (continuous → interpolate), gear/state/switch/counter signals
  (step → hold), and fault/event signals (event → missing, never synthesised). The defaults encode a
  conservative bias: integers hold, unclassified variables go missing.
- asammdf's integer-vs-float default split is effectively a *proxy* for the continuous/step
  distinction (raw integer → likely a state or counter; converted float → likely a physical
  quantity). That is a heuristic, and mode `2` exists precisely because the proxy is imperfect.
- Practical consequence for the parent project: a single global interpolation choice applied to all
  54 channels is exactly the thing both tools are designed to prevent. The literature gives no cover
  for it; the tooling actively argues against it.

### Gaps
- **I found no academic paper citing `VariableContinuity` or asammdf's interpolation modes as
  methodological justification.** I searched the CAN ML literature and did not encounter the
  convention referenced once. If the parent project adopts it, it will be citing documentation, not
  a paper — which is itself worth stating in a proposal as a gap in the field.
- I did not locate the equivalent formalisation in the ASAM MDF/ASAM MCD standards themselves (MDF4
  invalidation bits are the obvious related mechanism) — not checked, insufficient tool budget.
- Vector CANape / ETAS INCA conventions were not checked.

---

## Q6. For fixed-input-length encoders: per-window resampling to a fixed number of points, or sliding windows at a fixed rate?

### Takeaway
Both exist and both are accepted. Time-series *foundation models* overwhelmingly use per-window
resizing to a fixed length (Mantis resizes to 512 with linear interpolation, as its own authors
recommend), while the classical TSC literature prefers either fixed-rate sliding windows or
architectural length-invariance (global/adaptive/spectral pooling). The best available general
evidence says resizing is the right choice *specifically when the length variation comes from
sampling-rate differences*, which is the parent project's case.

### Cited Findings
- **Foundation models: resize to a fixed length, by interpolation.** Mantis "set[s] the input
  sequence length of Mantis to 512 and resize[s] inputs using PyTorch's interpolation function." —
  [Mantis, arXiv:2502.15637](https://www.arxiv.org/pdf/2502.15637)
- The Mantis package relaxes this: it "accepts any time series whose sequence length is a multiple
  of 32, which corresponds to the number of tokens fixed in our model", and ships a sample resize
  helper using `F.interpolate(..., size=512, mode='linear')`. —
  [Mantis GitHub](https://github.com/vfeofanov/mantis)
- The authors' stated rationale for 512 is pretraining match, hedged: "since Mantis was pre-trained
  on sequences of length 512, interpolating to this length looks reasonable in most of cases." —
  [Mantis-8M model card, Hugging Face](https://huggingface.co/paris-noah/Mantis-8M)
- MantisV2 keeps the same shape contract: token count fixed at 32, so "length must be proportional
  to 32, and by default, we resize all inputs to length 512." —
  [MantisV2, arXiv:2602.17868](https://arxiv.org/html/2602.17868v1)
- **Classical TSC: resizing wins when rate is the cause of length variation.** Tan et al. separate
  two mechanisms — length variation from differing sampling rates vs from differing start/end points
  — and find rescaling is the right tool for the former ("rescaling recovers the correct classes")
  and padding for the latter ("padding recovers the correct classes"). Overall: "Uniform Scaling
  achieves a better rank than any alternative preprocessor when coupled with any classifier" on the
  sampling-rate mechanisms. — [Tan et al., arXiv:1910.04341](https://ar5iv.labs.arxiv.org/html/1910.04341)
- Tan et al.'s meta-conclusion: "matching the right processing technique for an underlying mechanism
  is critical", and choosing the technique automatically "remains an open problem." For real-world
  (mechanism-unknown) variable-length data, suffix noise padding "works best overall". —
  [arXiv:1910.04341](https://ar5iv.labs.arxiv.org/html/1910.04341)
- **ROCKET itself chose per-dataset by cross-validation**, not by principle: variable-length series
  were "rescaled or used 'as is'", selected by 10-fold CV; the authors note the best method "depends
  on whether differing lengths reflect subsampling or variable sampling frequencies" and that
  adapting methods to variable-length series "is nontrivial." —
  [ROCKET, arXiv:1910.13051](https://arxiv.org/pdf/1910.13051)
- **End-to-end length handling beats preprocessing, per the largest benchmark.** Wu et al. compared
  "22 previously widely-used length normalization methods across 14 publicly available datasets and
  8 backbones", concluding that end-to-end methods generally beat pre-processing approaches, and
  proposed a spectral-pooling layer (frequency-domain truncation to a predefined length T) that
  reached SOTA across all eight backbones; they argue existing methods "cause varying amounts of
  information loss and distortion." —
  [Wu et al., Information Fusion](https://wcxie.github.io/Weicheng-Xie/pdf/InformationFusion-Wu.pdf);
  [record](https://research.nottingham.edu.cn/en/publications/variable-length-time-series-classification-benchmarking-analysis-/)
- **Architectural alternative.** CNN classifiers absorb length differences via pooling; global
  pooling enables fully convolutional architectures that accept variable-length input. Sawada et al.
  propose adaptive multi-scale pooling for partial/variable-length series. —
  [Sawada et al., arXiv:2207.03718](https://arxiv.org/pdf/2207.03718)
- **The preprocessing step is under-studied, stated explicitly.** A 2022 IEEE Access study of three
  preprocessing pipelines for making variable-length multivariate series usable by ROCKET states:
  "The literature of this domain does not pay enough attention to data processing pipelines for
  variable-length time series." —
  [IEEE Access 2022 (DOAJ record)](https://doaj.org/article/531453c9740d4afea0fe914250b615fd)

### Inferences
- For a *fixed-context encoder* like Mantis, resizing per window is not merely accepted — it is what
  the model authors prescribe, and there is no alternative short of modifying the architecture. The
  open question is not *whether* to resize but *what the window should contain* (Q7).
- Tan et al.'s mechanism taxonomy is the cleanest citable justification available for the parent
  project: multi-rate CAN channels are precisely "length variation caused by differing sampling
  rates", the case where uniform scaling/resizing is empirically best.
- Caution for the report: Tan et al. and Wu et al. address *series of differing length being made
  equal*, not *channels of differing rate within one multivariate series*. The transfer is by
  analogy and should be stated as such.

### Gaps
- I found no study of fixed-length resizing applied **per-channel at different ratios within one
  multivariate sample** — which is the exact operation implied by resampling 0.9 Hz and 50 Hz
  channels onto one 512-point grid. The literature treats length normalisation as a whole-series
  operation.
- I did not retrieve Wu et al.'s numeric results or the IEEE Access paper's pipeline rankings
  (fetch budget).

---

## Q7. Published discussion of the window-duration vs effective-sample-rate trade-off under a fixed input length

### Takeaway
The trade-off is explicitly recognised and well studied — but in human activity recognition (HAR),
not in CAN work. The identity `duration = N / rate` is stated plainly in practitioner material, and
HAR has both window-length sweeps and joint window-size × sampling-rate studies showing both matter.
I found **no CAN driver-behaviour paper that discusses the trade-off under a fixed input length.**

### Cited Findings
- **The constraint stated directly.** With a fixed sample count, the rate determines duration: "At a
  sampling rate of 100 Hz, a window of 128 samples captures 1.28 seconds of data." The same source
  gives the governing rule: "The window length must capture the full duration of the event being
  classified." —
  [Applied-EE embedded ML, Time-Series Classification](https://applied-ee.github.io/embedded/docs/edge-ai/sensor-ml-pipelines/time-series-classification/)
- **Joint effect is understudied, stated explicitly.** A statistical study of window size and
  sampling rate in HAR found "the sampling rate and window size can have a significant impact on the
  accuracy of the trained classifier", while noting little research had examined their joint effect.
  — [Statistical Analysis of Window Sizes and Sampling Rates in Human Activity Recognition, SciTePress 2017](https://scitepress.org/PublishedPapers/2017/61485/pdf/index.html)
- **Window-length sweep with a stated optimum.** A HAR study sweeping windows from 0.25 s to 7 s
  concluded the 1–2 s interval "provides the best trade-off between recognition speed and accuracy".
  (Surfaced via search over the window-size-impact HAR literature; I did not fetch the primary
  paper, so attribute cautiously.) —
  [Window size impact in human activity recognition](https://typeset.io/pdf/window-size-impact-in-human-activity-recognition-1ne72d19c7.pdf)
- **Fixed sample counts compared directly.** A smartphone HAR study comparing 32, 64 and 128 samples
  found "the 128 window length yields the best accuracy for all the algorithms tested" — i.e. at
  fixed rate, more samples (longer duration) helped. (From search snippet.) —
  [The effect of window length on accuracy of smartphone-based activity recognition](https://rgu-repository.worktribe.com/output/246471/the-effect-of-window-length-on-accuracy-of-smartphone-based-activity-recognition)
- **Deliberately lowering rate as a resource lever.** A 2024 IoT time-series-classification paper
  explores lowering sampling frequency specifically to reduce RAM, energy and compute demands — i.e.
  rate is treated as a budget knob, not an information-theoretic one. (From search snippet.) —
  [arXiv:2409.10942](https://www.arxiv.org/pdf/2409.10942)
- **Fixed windows have a named cost.** A 2025 HAR paper notes a fixed window size "limits the
  model's ability to capture inter-window temporal dependencies, making the choice of window length
  a critical factor in HAR performance." (From search snippet.) —
  [arXiv:2505.20894](https://arxiv.org/pdf/2505.20894v1)
- **Mixing durations can beat picking one.** An animal-behaviour sensor study found "simultaneous
  inclusion of features derived from mixed time window sizes of sensor signal data significantly
  improved the ... classification accuracy." —
  [Hu et al. 2020](https://acuresearchbank.acu.edu.au/download/14fcd3312e8c6bfb2082222202400d3cf034ab50473e9641ae6822568636d036/1208125/AM_Hu_2020_Inclusion_of_features_derived_from_a.pdf)
- **The multi-rate / multi-duration answer already exists in CAN IDS.** CANShield resolves the
  trade-off by refusing to pick: it builds n views of the same queue at sampling periods
  T1 < T2 < ... < Tn, each with the *same* number of columns w — so every view is an `m x w` image
  but covers a different duration. Its stated reasoning: the shortest-period view "has a more
  detailed view but contains a very limited historical trend" while the longest "has most of the
  temporal trend ... but with the lowest details"; a short window alone misses slow signals
  "especially for the ones with longer reporting cycles"; and a very large w is rejected because it
  "makes the input image too large." The paper summarises the aim as "seeing more with a less complex
  model." — [CANShield, arXiv:2205.01306](https://ar5iv.labs.arxiv.org/html/2205.01306)

### Inferences
- CANShield's multi-view design is, to my knowledge from this search, the **only published CAN-domain
  treatment of exactly this trade-off under a fixed tensor width** — and its answer is to build an
  ensemble of fixed-width views at different rates rather than choose one. That is directly
  transferable to a fixed-512-input encoder (e.g. one 512-point window at a high rate plus one at a
  low rate, scored jointly).
- HAR's 1–2 s consensus does not transfer to driver identification, where the CAN literature's own
  window choices (2.5 s to 40–120 s, Q3) are one to two orders of magnitude longer. Driver identity
  appears to need far more context than an activity label, so under a fixed 512 points the implied
  effective rate is low (512 points over 40 s ≈ 12.8 Hz; over 120 s ≈ 4.3 Hz). This arithmetic is
  mine, not from a source.

### Gaps
- **No CAN driver-behaviour paper I found states the duration-vs-rate trade-off under a fixed input
  length, let alone sweeps it.** The nearest analogue is CANShield (IDS, not behaviour).
- I found no published guidance on whether, under a fixed point budget, it is better to spend points
  on duration (long window, low effective rate) or resolution (short window, high rate) for
  *identity* tasks specifically.

---

## Cross-cutting note: IDS vs driver-behaviour practice (requested by the assignment)

### Takeaway
The two sub-fields genuinely differ, and the difference is traceable to what they need preserved.

### Cited Findings
- **Much IDS work never decodes signals at all.** A CAN NIDS technical report surveys frame-level
  systems, with a taxonomy built on frame count, the data used (arbitration ID, payload, or timing),
  and model construction — and explicitly sets aside electrical-signal ECU fingerprinting as a
  separate topic. — [Network intrusion detection systems for in-vehicle network, arXiv:1905.11587](https://arxiv.org/pdf/1905.11587)
- **The payload/signal split is named in the dataset literature.** A CAN dataset survey distinguishes
  payload-based methods, which treat the data field as raw bits, from signal-based methods, which
  first decode those bits into signals, and provides signal time-series versions of datasets for
  benchmarking. — [arXiv:2012.14600](https://arxiv.org/pdf/2012.14600v3)
- **Signal-level IDS names multi-rate handling as a core challenge.** CANShield describes decoding
  payloads to real-valued time series via a DBC (or an approximate reverse-engineered one) and
  identifies handling missing signal entries as a key preprocessing challenge for signal-level IDS.
  — [arXiv:2205.01306](https://arxiv.org/abs/2205.01306)
- **A review organises ML-based CAN IDS by the level of domain knowledge used** — timing and signal
  shapes at the low level, payload and semantic values at the high level. —
  [Zhou et al., Springer chapter](https://link.springer.com/chapter/10.1007/978-3-031-28016-0_9)

### Inferences
- Frame-level IDS has no multi-rate problem by construction (the frame stream is the time series), so
  its literature offers nothing on this question. Only **signal-level** IDS (CANShield and kin) is
  methodologically comparable to driver-behaviour work — and it is where the forward-fill convention
  and the fixed-width multi-view idea come from.
- Driver-behaviour work is signal-level by necessity (identity is in pedal/steering/speed dynamics,
  not in arbitration IDs or timing), yet it has produced *less* explicit methodology on resampling
  than signal-level IDS has. CANShield is the better methodological template despite the task
  mismatch.

### Gaps
- I found **no survey that compares signal-level and frame-level preprocessing head-to-head**;
  searches returned frame-level surveys and signal-level primary papers but no bridging review.
