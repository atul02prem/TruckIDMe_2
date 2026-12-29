# exp14 — Mantis, Saturn and MOMENT, frozen

**Status: code written and tested on random numbers; not run on project data.**

## Objective

Does the way an encoder was pre-trained change how well it names drivers, how well it
spots strangers, and how much it reads the trip? And what does pre-training add over the
same encoder with random weights?

| Model | Pre-training | Parameters | Blocks | Numbers per channel | Channels | Window level and scale |
|---|---|--:|--:|--:|---|---|
| Mantis-8M | contrastive | 8.1M | 6 | 256 | separate | kept (per-patch statistics) |
| Saturn-10M | JEPA | 10.6M | 8 | 320 | attend to each other | kept (extra input) |
| MOMENT-1-small | masked reconstruction | 18.9M used (37.9M in the file, the rest mostly an unused word table) | 8 | 512 | separate | **removed** (RevIN) |

MOMENT-small is the closest in size, and scored best of the three MOMENT sizes in an
independent frozen comparison (arXiv 2610.30950). DriveDNA does not state which it used.

## Rules, fixed before any result

1. **Same recipe for all:** frozen, per-channel mean over time patches, channels
   concatenated, exact PCA (200) + LDA + nearest mean; pre-registered open-set recipe.
2. **Block:** chosen per encoder by 46-way accuracy on **inner validation** (training
   windows only). Ties go to the earlier block. Random-weight copies choose theirs the
   same way. Test data never chooses anything.
3. **Primary:** test accuracy of Saturn and of MOMENT against Mantis. A difference is
   claimed only if the 95% interval, from resampling the 46 drivers, excludes zero.
4. **Pre-training helps** an encoder if it beats **all five** random-weight copies.
5. **Cross-model fusion:** Mantis + Saturn and Mantis + MOMENT, each at the block it chose
   alone, embeddings joined, same read-out. Fusion helps only if it beats Mantis alone and
   the 95% interval over drivers excludes zero. A null result cannot separate "no new
   information" from "the read-out cannot use more features".
6. **Trip link** (exp11 closeness to temperature and date) and driver AUROC are
   reported, not tested between models.
7. Check: the saved Mantis block-1 embedding and its 43.5% must be reproduced, or the
   run stops.

## Data lineage (dimensions)

| Stage | What | Shape |
|---|---|---|
| tensor | 90 s windows resampled to 512 steps, 50 channels | (1,290, 50, 512) |
| Mantis | per block | (1,290, 12,800) |
| Saturn | per block | (1,290, 16,000) |
| MOMENT | per block | (1,290, 25,600) |
| fusion | two chosen blocks joined | (1,290, 28,800) or (1,290, 38,400) |
| inner validation | 70 / 5 / 25 split inside the training windows | chooses the block |
| split | per-driver chronological 70 / 5 / 25 | 878 train, 336 test |
| open set | five 36 / 10 partitions | driver AUROC |

`EXCLUDE_DRIVERS`: G1S04, G1S10, G1S11, G1S12. Seeds 42 (splits), 0 to 4 (random
weights). Embeddings with a non-finite value stop the run.

## Limits

- The models differ in size, architecture and input handling as well as pre-training,
  so a difference cannot be credited to pre-training style alone. The random-weight
  copies help with this, within each model.
- MOMENT never sees a window's level, which the other two do.
- One drive per driver: driver and trip stay confounded for all three.

## Environment

The two new packages go into a separate environment that borrows PyTorch and
scikit-learn from `truckidme`, so `truckidme` itself is not changed.

```bash
bash experiments/exp14_three_encoders/setup_env.sh
~/.venvs/truckidme-tsfm/bin/python -u -m experiments.exp14_three_encoders.run
```

One GPU. Finished encoders are saved in `cells/`, so an interrupted run continues.
