# exp30 — input length: longer inputs, and native-sized slow channels

**Design axis:** `design_space_v3.md`, Stage 3 (input view), follow-up. In exp27, **1,024 points
alone tied self-ensembling** (45.2% against 45.1%; 512 alone gave 42.6%). Nearly all of
self-ensembling's gain comes from the longer input. This experiment asks whether input length can
be pushed further, and whether the slowest channels are better off at their own length.

🟡 **Asked after exp25 read the outer quarters.** The choice uses inner folds only. Any outer
number is reported as a follow-up, next to exp25's 53.4%.

## Why these options, and why not more

The pre-trained convolution is **256 filters, each 17 points wide** (weights of shape
256 × 1 × 17, learned at 512 points). So the input length sets how many seconds those 17 points
cover in an 89.6 s window: 3.0 s at 512, 1.5 s at 1,024, 0.74 s at 2,048.

- **Longer for all channels (1,536 and 2,048).** This tests whether the trend from 512 → 1,024
  continues. Above 1,024 points (11.4 Hz), the data has almost nothing new to give. exp17's gate
  found the 10 Hz grid keeps **≥ 98.7% of the variance of every 50 and 100 Hz channel**
  (median 99.8%). So longer inputs mainly change the convolution's zoom, not the information it
  sees.
- **Native-sized slow channels.** The 11 channels at 1 and 2 Hz have only about 90 and 180 real
  samples per window. At 1,024 points, the convolution sees about 1.5 s of an interpolated
  straight line. Giving them their own length (96 and 192 points: their real sample count,
  rounded to a multiple of 32) lets each convolution span about 15 s of real changes. The other
  38 channels stay at 1,024.
- **Not tested: fast channels at their native length** (4,480 / 8,960 points). The same exp17
  numbers show there is essentially no variance above 5 Hz to gain. It would only push inputs
  9–17× beyond the pre-training length.

| Option | Lengths |
|---|---|
| **reference** | self-ensembling 256 / 512 / 768 / 1,024, all channels (final configuration) |
| 1,024 only | for information; the same cache as exp27 Stage 3 |
| 1,536 only | all channels |
| 2,048 only | all channels |
| slow native + 1,024 | 1 Hz channels at 96, 2 Hz channels at 192, the other 38 at 1,024 |

Everything else is the final configuration: option A, 89.6 s, block 1 `mean_token`, exact
PCA 300 + LDA, nearest driver mean.

## Rule (fixed before any result)

The usual pooled rule: at least **+2 points** on average **and** better in at least **8 of 12**
inner folds. If several pass, the highest mean wins. "1,024 only" is reported but cannot be
adopted: exp27 already ruled on it. If an option passes, the outer quarters are read once for it
(closed set, driver-resampled interval) and reported as a follow-up.

**Check:** the reference reproduces exp24's PCA-300 inner scores.

## Data lineage (dimensions)

| Stage | Shape |
|---|---|
| option A windows, 89.6 s | 1,415 × 49 × {1,024, 1,536, 2,048} |
| slow channels (rate ≤ 2.5 Hz, from exp17 `rate_hz`, median over drivers; a global choice) | 1,415 × 5 × 96 and 1,415 × 6 × 192 |
| features, one length | 1,415 × 12,544 (49 × 256) |
| features, slow native + 1,024 | 1,415 × 12,544 (5 + 6 + 38 channels × 256) |

Windows are rebuilt with exp19's `windows_a`, for the same 1,415 windows as the reference, and
checked to be finite. Embeddings are cached in `data/interim_data/exp30/` and
`data/interim_data/exp27/`.

## Command

```bash
python -u -m experiments.exp30_input_length.run
```

Runs after exp28, whose GPU work it would otherwise compete with.

## Results (run 2026-12-29, `results.md`)

| Input length | Inner accuracy | vs reference | Folds higher |
|---|--:|--:|--:|
| **self-ensembling (reference)** | **45.1%** | — | — |
| 1,024 only (information) | 45.2% | +0.0 | 4 of 12 |
| 1,536 only | 45.3% | +0.2 | 5 of 12 |
| 2,048 only | 45.6% | +0.4 | 6 of 12 |
| slow native + 1,024 | 41.7% | **−3.5** | 0 of 12 |

- **No option meets the rule. Self-ensembling stays**, so there is no outer read. The reference
  reproduced exp24.
- **Length stops mattering past 1,024.** 1,024 / 1,536 / 2,048 are within 0.4 points of each
  other. The 512 → 1,024 gain (exp27: +2.6) fits capturing the 3–5 Hz band (Nyquist 2.9 Hz at
  512, 5.7 Hz at 1,024). Above that, exp17 found almost no variance, so a longer input only zooms
  the convolution in.
- **Native-sized slow channels hurt (−3.5, worse in all 12 folds).** A likely reason, not tested:
  at 96 points each of the 32 patches holds just 3 points, so the patch mean and standard
  deviation that Mantis encodes are noisy, and the 17-point convolution spans almost 6 patches.
  These inputs sit far from the 512-point pre-training length. Upsampling slow channels to
  1,024 is not the problem it looked like.
