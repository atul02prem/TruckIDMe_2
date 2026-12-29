# exp22 — Stage 4: read-out block and output token

**Design axis:** `design_space_v3.md`, **Stage 4 (Mantis read-out) 🧪**, chosen on inner folds.
Carries forward Stage 1 (option A), Stage 2 (89.6 s) and Stage 3 (self-ensembling).

## Options

Blocks 1–6 × output token (`mean_token`, `cls_token`, `combined` = both joined): 18 options.
Reference: **block 1, `mean_token`** (the configuration Stages 1–3 used).

| Token | Numbers per channel per size | Self-ensembled, 49 channels |
|---|--:|--:|
| `mean_token` | 256 | 50,176 |
| `cls_token` | 256 | 50,176 |
| `combined` | 512 | 100,352 |

## Settings (only block and token change)

| Setting | Value |
|---|---|
| Windows | the 1,415 windows of 89.6 s, option A, at 256 / 512 / 768 / 1,024 points |
| Encoder | frozen Mantis-8M; one forward pass per size and block with `combined`, split into `cls` and `mean` |
| Read-out | standardise, exact PCA (200), LDA, nearest driver mean; 46-way |
| Protocol | `src/models/time_folds.py`, inner folds only |

## Rule, fixed before any result

Each of the 17 candidates against the reference by `time_folds.adopt`; if several pass, the
highest mean wins; otherwise the reference stays. With 17 comparisons, one may pass by luck:
the margin (2 points, 8 of 12 folds) is the guard, and the full table is reported.

## Data lineage (dimensions)

| Stage | Shape |
|---|---|
| windows per size (cached) | 1,415 × 49 × size |
| embeddings per size and block, `combined` | 1,415 × 25,088 |
| one option, self-ensembled | 1,415 × 50,176 (100,352 for `combined`) |

## Command

```bash
python -u -m experiments.exp22_block_token.run
```

## Results (run 2026-12-25, `results.md`)

🟡 **Block 1, `mean_token` stays.** 41.9%; no candidate higher in more than 2 of 12 folds.
Accuracy falls with every block (`mean_token`: 41.9, 38.0, 33.5, 31.1, 27.3, 25.8%), and
`mean_token` beats `cls_token` at every block; `combined` lies between them.
