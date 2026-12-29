"""RQ2 core — does the pre-trained prior actually help?

Three arms of the same architecture under one protocol, which is the comparison
the EEG study used and the only way to separate "the model helps" from "this
architecture helps":

* **scratch** — identical network, random initialisation. The control.
* **head** — frozen pre-trained encoder, trained classification head only.
* **full** — pre-trained encoder, fine-tuned end to end.

Closed-set, 46-way, per-driver chronological split, so the numbers sit directly
beside the expert-aggregate Random Forest on the same windows.

Run from the repo root in the `truckidme` env:
    python -m src.models.finetune_mantis
"""

import time

import numpy as np
import torch
from mantis.adapters import LinearChannelCombiner
from mantis.architecture import MantisV1
from mantis.trainer import MantisTrainer

from src.config import (DATA_INTERIM, MANTIS_CHECKPOINT, MANTIS_LAYER,
                        MANTIS_OUTPUT_TOKEN, OUT_REPORTS, WINDOW_SECONDS)
from src.models.baseline_window_rf import top_k_accuracy
from src.models.splits import driver_group, split_by_driver

WINDOWS_PATH = DATA_INTERIM / f"windows_{WINDOW_SECONDS}s.npz"
REPORT_PATH = OUT_REPORTS / "finetune_results.md"

CHECKPOINT = MANTIS_CHECKPOINT
LAYER = MANTIS_LAYER
OUTPUT_TOKEN = MANTIS_OUTPUT_TOKEN
NUM_EPOCHS = 30
BATCH_SIZE = 64
LEARNING_RATE = 1e-4      # as used for EEG fine-tuning
DEVICE = "cuda"
SEED = 42                 # training was unseeded until 2026-10-11; see DECISIONS B5
ARMS = ("scratch", "head", "full")

# No channel adapter. `MantisTrainer.predict_proba` applies the encoder to each
# raw channel and concatenates, ignoring any adapter passed to `fit`, so an
# adapted model trains with one head width and predicts with another. Running
# all channels through directly costs time but keeps the arms comparable and
# avoids depending on that behaviour.
ADAPTER_CHANNELS = None


def build_network(pretrained: bool) -> MantisV1:
    """Create the encoder, optionally loading pre-trained weights.

    Args:
        pretrained: load the published checkpoint if True, else random init.

    Returns:
        A MantisV1 network configured for the recommended read-out.
    """
    network = MantisV1(device=DEVICE, return_transf_layer=LAYER,
                       output_token=OUTPUT_TOKEN)
    if pretrained:
        network = network.from_pretrained(CHECKPOINT)
    return network


def run_arm(arm: str, windows: np.ndarray, labels: np.ndarray,
            train_index: np.ndarray, test_index: np.ndarray,
            classes: np.ndarray) -> dict:
    """Train and evaluate one arm.

    Args:
        arm: 'scratch', 'head' or 'full'.
        windows: (n_windows, n_channels, seq_len) tensor.
        labels: integer driver label per window.
        train_index: training window positions.
        test_index: test window positions.
        classes: driver ids indexed by label.

    Returns:
        Accuracy metrics and wall-clock time for this arm.
    """
    torch.manual_seed(SEED)       # same initialisation and batch order per arm
    np.random.seed(SEED)
    network = build_network(pretrained=(arm != "scratch"))
    model = MantisTrainer(device=DEVICE, network=network)
    n_channels = windows.shape[1]
    adapter = (LinearChannelCombiner(num_channels=n_channels,
                                     new_num_channels=ADAPTER_CHANNELS)
               if ADAPTER_CHANNELS else None)

    clock = time.perf_counter()
    model.fit(windows[train_index], labels[train_index],
              fine_tuning_type=("scratch" if arm == "scratch" else arm),
              adapter=adapter, num_epochs=NUM_EPOCHS, batch_size=BATCH_SIZE,
              base_learning_rate=LEARNING_RATE)
    duration = time.perf_counter() - clock

    probabilities = model.predict_proba(windows[test_index], batch_size=256)
    truth = labels[test_index]
    label_space = np.arange(len(classes))
    scores = {k: top_k_accuracy(probabilities, label_space, truth, k)
              for k in (1, 2, 5)}

    # pooled: one decision per driver from all of their test windows
    pooled_correct = 0
    for label in np.unique(truth):
        pooled_correct += int(probabilities[truth == label].sum(axis=0).argmax() == label)
    pooled = pooled_correct / len(np.unique(truth))

    predicted = probabilities.argmax(axis=1)
    per_group = {}
    for group in sorted({driver_group(c) for c in classes}):
        mask = np.array([driver_group(classes[t]) == group for t in truth])
        per_group[group] = float((predicted[mask] == truth[mask]).mean())

    return {"arm": arm, "top1": scores[1], "top2": scores[2], "top5": scores[5],
            "pooled": pooled, "per_group": per_group, "minutes": duration / 60}


def main() -> None:
    """Run all three arms and write the comparison report."""
    bundle = np.load(WINDOWS_PATH, allow_pickle=False)
    windows, drivers, starts = bundle["X"], bundle["driver"], bundle["start_time"]
    classes, labels = np.unique(drivers, return_inverse=True)
    train_index, test_index = split_by_driver(drivers, starts)
    print(f"windows {windows.shape} | train {len(train_index)} | test {len(test_index)} "
          f"| {len(classes)} drivers")

    rows = []
    for arm in ARMS:
        print(f"\n=== arm: {arm} ===")
        row = run_arm(arm, windows, labels, train_index, test_index, classes)
        rows.append(row)
        print(f"  top-1 {row['top1']:.1%} | top-5 {row['top5']:.1%} | "
              f"pooled {row['pooled']:.1%} | {row['minutes']:.1f} min")

    floor = 1.0 / len(classes)
    best = max(rows, key=lambda r: r["top1"])
    arm_label = {"scratch": "Random init (control)",
                 "head": "Frozen encoder + trained head",
                 "full": "Pre-trained, fine-tuned end to end"}
    lines = [
        f"# RQ2 — does pre-training help? ({WINDOW_SECONDS}s windows, "
        f"{windows.shape[1]} channels)",
        "",
        "One architecture, three initialisation/training regimes, identical "
        f"per-driver chronological split. {len(classes)}-way closed set, random "
        f"floor {floor:.1%}. `pooled` = one decision per driver from all of their "
        "test windows.",
        "",
        f"Encoder: `{CHECKPOINT}`, read-out layer {LAYER}, `{OUTPUT_TOKEN}` tokens. "
        f"{NUM_EPOCHS} epochs, batch {BATCH_SIZE}, lr {LEARNING_RATE}, AdamW, "
        f"seed {SEED}. "
        "No channel adapter: every channel is encoded separately and "
        f"concatenated ({windows.shape[1]} channels into the head).",
        "",
        "| Arm | Top-1 | Top-2 | Top-5 | Pooled | Train time |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        mark = " ✅" if row is best else ""
        lines.append(f"| {arm_label[row['arm']]}{mark} | **{row['top1']:.1%}** | "
                     f"{row['top2']:.1%} | {row['top5']:.1%} | {row['pooled']:.1%} | "
                     f"{row['minutes']:.1f} min |")

    pretrained_gain = (max(r["top1"] for r in rows if r["arm"] != "scratch")
                       - next(r["top1"] for r in rows if r["arm"] == "scratch"))
    lines += [
        "",
        "## What the arms mean",
        "",
        f"- **Pre-training is worth {pretrained_gain:+.1%} top-1** over the identical "
        "architecture trained from scratch. That difference *is* the value of the "
        "generic temporal prior on this data — the question RQ2 asks.",
        "- If `head` ≈ `scratch`, the frozen representation carries little that is "
        "useful for this task; if `full` > `head`, adaptation is doing the work.",
        "",
        "## Accuracy by awareness group",
        "",
        "| Arm | " + " | ".join(sorted(rows[0]["per_group"])) + " |",
        "|---|" + "---:|" * len(rows[0]["per_group"]),
    ]
    for row in rows:
        lines.append(f"| {arm_label[row['arm']]} | " +
                     " | ".join(f"{row['per_group'][g]:.1%}"
                                for g in sorted(row["per_group"])) + " |")
    lines += [
        "",
        "## Caveat",
        "",
        "Each driver drove once, so these numbers are same-session and bound the "
        "cross-session performance that deployment would need. See `DECISIONS.md` C1.",
    ]
    REPORT_PATH.write_text("\n".join(lines) + "\n")
    print(f"\nreport -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
