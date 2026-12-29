# RQ2 — does pre-training help? (120s windows, 62 channels)

One architecture, three initialisation/training regimes, identical per-driver chronological split. 46-way closed set, random floor 2.2%. `pooled` = one decision per driver from all of their test windows.

Encoder: `paris-noah/Mantis-8M`, read-out layer 2, `cls_token` tokens. 30 epochs, batch 64, lr 0.0001, AdamW, seed 42. No channel adapter: every channel is encoded separately and concatenated (62 channels into the head).

| Arm | Top-1 | Top-2 | Top-5 | Pooled | Train time |
|---|---:|---:|---:|---:|---:|
| Random init (control) | **23.0%** | 33.6% | 52.7% | 45.7% | 4.5 min |
| Frozen encoder + trained head | **25.0%** | 38.3% | 59.4% | 43.5% | 0.1 min |
| Pre-trained, fine-tuned end to end ✅ | **30.9%** | 43.0% | 59.4% | 52.2% | 4.5 min |

## What the arms mean

- **Pre-training is worth +7.8% top-1** over the identical architecture trained from scratch. That difference *is* the value of the generic temporal prior on this data — the question RQ2 asks.
- If `head` ≈ `scratch`, the frozen representation carries little that is useful for this task; if `full` > `head`, adaptation is doing the work.

## Accuracy by awareness group

| Arm | G1 | G2 | G3 |
|---|---:|---:|---:|
| Random init (control) | 17.4% | 31.1% | 19.6% |
| Frozen encoder + trained head | 15.9% | 25.6% | 30.9% |
| Pre-trained, fine-tuned end to end | 23.2% | 35.6% | 32.0% |

## Caveat

Each driver drove once, so these numbers are same-session and bound the cross-session performance that deployment would need. See `DECISIONS.md` C1.
