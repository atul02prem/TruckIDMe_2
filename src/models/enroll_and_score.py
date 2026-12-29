"""RQ3 — open-set driver identification: name the known, reject the unknown.

Protocol, repeated over several driver partitions:

* 36 drivers are **known**, 10 are **unknown** and never enrolled, stratified by
  awareness group so no partition holds out most of G3.
* Each known driver is represented by a **prototype**: the mean of their early
  windows. Enrolling a driver therefore needs no training.
* A query window is assigned to the nearest prototype (closed-set accuracy), and
  its **distance to that prototype** is the rejection score (open-set).
* The accept/reject threshold is calibrated on **known drivers only** — never on
  the unknown set — and the headline metric is AUROC, which needs no threshold.

Both representations are scored under the identical protocol: frozen Mantis
embeddings and the nine expert aggregates per channel.

Run from the repo root in the `truckidme` env:
    python -m src.models.enroll_and_score
"""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import roc_curve

from src.config import DATA_INTERIM, OUT_FIGURES, OUT_REPORTS, WINDOW_SECONDS
from src.models.open_set import (CALIBRATION_PERCENTILE, evaluate_partition,
                                 N_PARTITIONS, N_UNKNOWN, PCA_COMPONENTS,
                                 SCORE_RULES, SEED, summarise)
from src.models.splits import known_unknown_partitions
from src.models.splits import known_unknown_partitions

EMBEDDINGS_PATH = DATA_INTERIM / f"embeddings_{WINDOW_SECONDS}s.npz"
AGGREGATES_PATH = DATA_INTERIM / f"window_aggregates_{WINDOW_SECONDS}s.npz"
REPORT_PATH = OUT_REPORTS / "open_set_results.md"
ROC_PATH = OUT_FIGURES / "open_set_roc.png"
SCORE_PATH = OUT_FIGURES / "open_set_score_distributions.png"

# Five standard ways to turn "how familiar is this window?" into one number.
# Higher always means "more likely to be an unknown driver".


def plot_results(results: dict[str, list[dict]], rule: str) -> None:
    """Save ROC curves and score distributions for the chosen scoring rule.

    Args:
        results: {representation_name: per-partition rows}.
        rule: which scoring rule to plot.
    """
    figure, axes = plt.subplots(1, len(results), figsize=(6 * len(results), 5.2),
                                squeeze=False)
    for column, (name, rows) in enumerate(results.items()):
        axis = axes[0][column]
        for index, row in enumerate(rows):
            known, unknown = row["known_score"][rule], row["unknown_score"][rule]
            labels = np.r_[np.zeros(len(known)), np.ones(len(unknown))]
            fpr, tpr, _ = roc_curve(labels, np.r_[known, unknown])
            axis.plot(fpr, tpr, alpha=0.75, lw=1.4,
                      label=f"partition {index + 1} (AUC {row['auroc'][rule]:.3f})")
        axis.plot([0, 1], [0, 1], "k--", lw=1, label="chance")
        axis.set_title(f"Unknown-driver detection — {name}\n({rule} score)")
        axis.set_xlabel("false positive rate (known flagged unknown)")
        axis.set_ylabel("true positive rate (unknown detected)")
        axis.legend(fontsize=8, loc="lower right")
    figure.tight_layout()
    OUT_FIGURES.mkdir(parents=True, exist_ok=True)
    figure.savefig(ROC_PATH, dpi=150)
    plt.close(figure)

    figure, axes = plt.subplots(1, len(results), figsize=(6 * len(results), 4.6),
                                squeeze=False)
    for column, (name, rows) in enumerate(results.items()):
        axis = axes[0][column]
        axis.hist(rows[0]["known_score"][rule], bins=40, alpha=0.65, density=True,
                  label="known drivers")
        axis.hist(rows[0]["unknown_score"][rule], bins=40, alpha=0.65, density=True,
                  label="unknown drivers")
        axis.axvline(rows[0]["threshold"][rule], color="k", ls="--", lw=1.2,
                     label=f"threshold (p{CALIBRATION_PERCENTILE} of known train)")
        axis.set_title(f"{rule} score — {name}")
        axis.set_xlabel("score (higher = less familiar)")
        axis.set_ylabel("density")
        axis.legend(fontsize=8)
    figure.tight_layout()
    figure.savefig(SCORE_PATH, dpi=150)
    plt.close(figure)


def main() -> None:
    """Run the open-set protocol for both representations and report."""
    embeddings = np.load(EMBEDDINGS_PATH, allow_pickle=False)
    aggregates = np.load(AGGREGATES_PATH, allow_pickle=False)
    drivers, starts = embeddings["driver"], embeddings["start_time"]

    representations = {
        "frozen Mantis embeddings": embeddings["Z"],
        "expert aggregates": aggregates["F"],
    }
    partitions = known_unknown_partitions(drivers, N_UNKNOWN, N_PARTITIONS, SEED)

    results: dict[str, list[dict]] = {}
    stats: dict[str, dict] = {}
    for name, features in representations.items():
        rows = [evaluate_partition(features, drivers, starts, known, unknown)
                for known, unknown in partitions]
        results[name] = rows
        stats[name] = summarise(rows)
        best_rule = max(SCORE_RULES, key=lambda r: stats[name][f"auroc:{r}"][0])
        print(f"{name}: top-1 {stats[name]['top1'][0]:.1%} | best rule {best_rule} "
              f"AUROC {stats[name][f'auroc:{best_rule}'][0]:.3f}")

    # the rule to plot: best average AUROC across representations
    plot_rule = max(SCORE_RULES,
                    key=lambda r: np.mean([stats[n][f"auroc:{r}"][0] for n in stats]))
    plot_results(results, plot_rule)

    floor = 1.0 / (len(np.unique(drivers)) - N_UNKNOWN)
    lines = [
        f"# RQ3 — open-set driver identification ({WINDOW_SECONDS}s windows)",
        "",
        f"{N_PARTITIONS} partitions of {len(np.unique(drivers)) - N_UNKNOWN} known / "
        f"{N_UNKNOWN} unknown drivers, stratified by awareness group. Known drivers "
        "are enrolled from their early windows; all queries come from late windows "
        "with a discarded gap. Features are standardised and PCA-reduced to "
        f"{PCA_COMPONENTS} components, **fitted on known-driver training windows "
        "only**. Values are mean ± std across partitions.",
        "",
        "## Closed-set: naming the enrolled drivers",
        "",
        f"Nearest prototype, {len(np.unique(drivers)) - N_UNKNOWN}-way, random floor "
        f"{floor:.1%}.",
        "",
        "| Representation | Top-1 | Top-2 | Top-5 |",
        "|---|---:|---:|---:|",
    ]
    for name in results:
        lines.append(f"| {name} | **{stats[name]['top1'][0]:.1%}** ± "
                     f"{stats[name]['top1'][1]:.1%} | {stats[name]['top2'][0]:.1%} | "
                     f"{stats[name]['top5'][0]:.1%} |")
    lines += [
        "",
        "## Open-set: rejecting the never-enrolled",
        "",
        "AUROC by scoring rule. 0.5 is chance. Every rule is computed from known "
        "drivers only; the unknown set is used for evaluation and nothing else.",
        "",
        "| Scoring rule | " + " | ".join(f"{n} (window)" for n in results) +
        " | " + " | ".join(f"{n} (driver)" for n in results) + " |",
        "|---|" + "---:|" * (2 * len(results)),
    ]
    for rule in SCORE_RULES:
        row = [f"| `{rule}`"]
        row += [f"| {stats[n][f'auroc:{rule}'][0]:.3f} ± "
                f"{stats[n][f'auroc:{rule}'][1]:.3f}" for n in results]
        row += [f"| {stats[n][f'driver_auroc:{rule}'][0]:.3f}" for n in results]
        lines.append("".join(row) + " |")
    best_overall = max(
        ((n, r, stats[n][f"auroc:{r}"][0]) for n in results for r in SCORE_RULES),
        key=lambda t: t[2])
    lines += [
        "",
        f"**Best combination:** {best_overall[1]} score on {best_overall[0]} — "
        f"AUROC {best_overall[2]:.3f}.",
        "",
        "Scoring rules: `euclidean` distance to the nearest prototype; `cosine` "
        "distance to the nearest prototype; `ratio` of nearest to second-nearest "
        "distance; `mahalanobis` distance using a shared within-driver covariance; "
        "`msp` = one minus the maximum class probability of a Random Forest trained "
        "on the known drivers.",
        "",
        "## Behaviour at the calibrated threshold",
        "",
        f"Threshold = {CALIBRATION_PERCENTILE}th percentile of known-driver "
        f"*training* scores for the `{plot_rule}` rule.",
        "",
        "| Representation | Known accepted (want high) | Unknown accepted (want low) |",
        "|---|---:|---:|",
    ]
    for name in results:
        lines.append(
            f"| {name} | {stats[name][f'known_accept:{plot_rule}'][0]:.1%} | "
            f"{stats[name][f'unknown_accept:{plot_rule}'][0]:.1%} |")
    lines += [
        "",
        "## Caveat that bounds every number here",
        "",
        "Each driver drove **once**, so an unknown driver is also an unknown *day*. "
        "A rejection may fire because the conditions are unfamiliar rather than "
        "because the person drives differently; these AUROCs are an upper bound on "
        "genuine behavioural rejection. See `DECISIONS.md` C1.",
        "",
        "## Figures",
        "",
        f"- `{ROC_PATH.relative_to(OUT_FIGURES.parent.parent)}` — ROC per partition "
        f"({plot_rule} score)",
        f"- `{SCORE_PATH.relative_to(OUT_FIGURES.parent.parent)}` — score "
        "distributions with the calibrated threshold",
    ]
    REPORT_PATH.write_text("\n".join(lines) + "\n")
    print(f"report -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
