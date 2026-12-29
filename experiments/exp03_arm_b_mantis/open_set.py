"""Step 5 of Arm B: can either representation say "I do not know you"?

This is the one question a tree model cannot answer. RandomForest has 46 fixed
output classes; admitting a 47th driver means retraining the whole model. A
prototype method stores one centroid per person, so enrolling someone new is a
write, not a retrain. That capability -- not accuracy -- is the argument for a
frozen encoder here, and this is where it gets tested.

Protocol, per window length, over 5 partitions:

* **36 known / 10 unknown**, drawn stratified by awareness group so no partition
  holds out most of G3.
* Known drivers are **enrolled from their early windows**; every query comes from
  late windows with a discarded gap, so no window is matched against its neighbour.
* The accept/reject threshold is calibrated on **known-driver training distances
  only** -- the unknown set is used for evaluation and nothing else.
* The headline is **AUROC**, which needs no threshold at all. 0.5 is chance.

Five scoring rules are compared, including `msp` (max softmax probability), which
is the confidence rule a classifier would use -- so the "tree threshold versus
prototype distance" comparison is a row in the table rather than a separate study.

**Both representations get the same treatment**: the frozen Mantis embeddings and
the 9-aggregate classical features, on identical tensors, identical partitions and
identical splits.

An expectation worth recording before the run: the previous open-set attempt, on 62
channels, returned AUROC 0.513 +/- 0.025 -- chance. Removing leaky channels makes
separation harder rather than easier, so a null here is the likely outcome and is
itself the answer to "can a frozen TSFM flag an unenrolled driver".

**One confound that cannot be removed.** Each unknown driver also drove on a
different day, so a positive result would conflate "new driver" with "new day".
With one drive per driver the two are inseparable. A null makes the point moot,
since nothing is being detected to attribute.

Run from the repo root in the `truckidme` env:
    /home/ap9107/anaconda3/envs/truckidme/bin/python \\
        -m experiments.exp03_arm_b_mantis.open_set
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from src.config import DATA_INTERIM
from src.models.baseline_window_rf import aggregate_windows
from src.models.open_set import (evaluate_partition, N_PARTITIONS, N_UNKNOWN,
                                 SCORE_RULES, summarise)
from src.models.splits import known_unknown_partitions

EXPERIMENT_DIR = Path(__file__).resolve().parent
REPORT_PATH = EXPERIMENT_DIR / "open_set.md"

WINDOW_LENGTHS: tuple[float, ...] = (30.0, 51.2, 90.0, 120.0)
SEED = 42
CHANCE_AUROC = 0.5


def tensor_path(window_seconds: float) -> Path:
    """Where `build_tensors.py` saved one window length's tensor."""
    return DATA_INTERIM / f"windows_armB_{window_seconds:g}s.npz"


def embedding_path(window_seconds: float) -> Path:
    """Where `embed.py` saved one window length's embeddings."""
    return DATA_INTERIM / f"embeddings_armB_{window_seconds:g}s.npz"


def load_representations(window_seconds: float
                         ) -> tuple[dict[str, np.ndarray], np.ndarray, np.ndarray]:
    """Both feature sets for one window length, from the same tensors.

    Args:
        window_seconds: window length.

    Returns:
        (representations, drivers, start_times), where representations maps a
        readable name to its feature matrix.

    Raises:
        ValueError: if the two files disagree on driver labels, which would mean
            they were built from different tensors.
    """
    tensors = np.load(tensor_path(window_seconds), allow_pickle=False)
    embeddings = np.load(embedding_path(window_seconds), allow_pickle=False)
    if not np.array_equal(tensors["driver"], embeddings["driver"]):
        raise ValueError(f"{window_seconds:g}s: tensor and embedding driver labels "
                         "differ; they are not from the same build")
    return (
        {"frozen Mantis embeddings": embeddings["E"],
         "expert aggregates": aggregate_windows(tensors["X"])},
        tensors["driver"], tensors["start_time"],
    )


def run_window(window_seconds: float) -> dict[str, dict]:
    """Run the open-set protocol for both representations at one window length.

    Args:
        window_seconds: window length.

    Returns:
        Representation name to its summarised metrics.
    """
    representations, drivers, starts = load_representations(window_seconds)
    partitions = known_unknown_partitions(drivers, N_UNKNOWN, N_PARTITIONS, SEED)

    out = {}
    for name, features in representations.items():
        rows = [evaluate_partition(features, drivers, starts, known, unknown)
                for known, unknown in partitions]
        out[name] = summarise(rows)
        best = max(SCORE_RULES, key=lambda r: out[name][f"auroc:{r}"][0])
        print(f"  {window_seconds:>6g}s  {name:<26} "
              f"top1={out[name]['top1'][0]:.1%}  "
              f"best AUROC={out[name][f'auroc:{best}'][0]:.3f} ({best})")
    return out


def build_report(results: dict[float, dict[str, dict]], n_known: int) -> str:
    """Render the open-set outcome.

    Args:
        results: window length to representation to summarised metrics.
        n_known: enrolled driver count.

    Returns:
        Markdown report.
    """
    lines = [
        "# Arm B open set — can either representation reject an unenrolled driver?",
        "",
        f"**{N_PARTITIONS} partitions of {n_known} known / {N_UNKNOWN} unknown "
        "drivers**, stratified by awareness group. Known drivers are enrolled from "
        "early windows; all queries come from late windows with a discarded gap. "
        "Thresholds are calibrated on **known-driver training distances only** — "
        "the unknown set is used for evaluation and nothing else. Values are "
        "mean ± sd across partitions.",
        "",
        "**This is the question a tree model cannot answer.** A classifier with "
        "fixed output classes must be retrained to admit a new driver; a prototype "
        "method stores one centroid, so enrolment is a write. That capability, not "
        "accuracy, is the argument for a frozen encoder.",
        "",
        f"## Closed set — naming the {n_known} enrolled drivers",
        "",
        f"Nearest prototype, {n_known}-way, random floor {1 / n_known:.1%}.",
        "",
        "| Window | Representation | Top-1 | Top-2 | Top-5 |",
        "|--:|---|--:|--:|--:|",
    ]
    for window_seconds, per_rep in results.items():
        for name, metrics in per_rep.items():
            lines.append(
                f"| {window_seconds:g}s | {name} "
                f"| **{metrics['top1'][0]:.1%}** ± {metrics['top1'][1]:.1%} "
                f"| {metrics['top2'][0]:.1%} | {metrics['top5'][0]:.1%} |")

    lines += [
        "",
        "## Open set — rejecting the never-enrolled",
        "",
        f"AUROC by scoring rule; **{CHANCE_AUROC} is chance**. Every rule is "
        "computed from known drivers only. `msp` is max softmax probability, the "
        "confidence rule a classifier would threshold — so the tree-versus-"
        "prototype comparison is a column here rather than a separate study.",
        "",
        "| Window | Representation | " + " | ".join(f"`{r}`" for r in SCORE_RULES) + " |",
        "|--:|---|" + "--:|" * len(SCORE_RULES),
    ]
    for window_seconds, per_rep in results.items():
        for name, metrics in per_rep.items():
            cells = " | ".join(
                f"{metrics[f'auroc:{rule}'][0]:.3f} ± {metrics[f'auroc:{rule}'][1]:.3f}"
                for rule in SCORE_RULES)
            lines.append(f"| {window_seconds:g}s | {name} | {cells} |")

    best_overall = max(
        ((w, n, r, m[f"auroc:{r}"][0])
         for w, per in results.items() for n, m in per.items() for r in SCORE_RULES),
        key=lambda t: t[3])
    lines += [
        "",
        "## Reading this",
        "",
        f"Best AUROC anywhere: **{best_overall[3]:.3f}** "
        f"({best_overall[1]}, `{best_overall[2]}`, {best_overall[0]:g}s window).",
        "",
        "An AUROC near 0.5 means the distance to the nearest enrolled prototype "
        "carries **no information** about whether the driver was enrolled at all — "
        "unknown drivers sit as close to someone else's centroid as known drivers "
        "sit to their own. That is a null result, and it is the honest answer to "
        "whether a frozen general-purpose encoder can flag an unenrolled driver on "
        "this data.",
        "",
        "**A confound that cannot be removed.** Each unknown driver also drove on a "
        "different day, so a positive result would conflate 'new driver' with 'new "
        "day' — inseparable with one drive per driver. A null makes it moot: "
        "nothing is detected, so there is nothing to attribute.",
        "",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    """Run the open-set protocol at every window length."""
    for window_seconds in WINDOW_LENGTHS:
        for path in (tensor_path(window_seconds), embedding_path(window_seconds)):
            if not path.exists():
                raise FileNotFoundError(f"missing {path}; run build_tensors.py "
                                        "and embed.py first")

    results = {w: run_window(w) for w in WINDOW_LENGTHS}
    drivers = np.load(tensor_path(WINDOW_LENGTHS[0]), allow_pickle=False)["driver"]
    REPORT_PATH.write_text(build_report(results,
                                        len(np.unique(drivers)) - N_UNKNOWN))
    print(f"\nreport -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
