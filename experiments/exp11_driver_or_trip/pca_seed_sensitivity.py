"""exp11 (add-on) — how much do naming results depend on the PCA seed?

The closed-set read-out uses a randomised PCA. exp11's reproduction check found
that changing only its seed moved the headline accuracy. This measures the
spread over seeds and the exact (seed-free) value, for the closed set and for
the driver-level naming of exp10. Mantis itself is unchanged.

Run from the repo root (CPU only):
    python -u -m experiments.exp11_driver_or_trip.pca_seed_sensitivity
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from experiments.exp08_layer_resampling.round3 import (driver_medians,
                                                       lda_predictions,
                                                       open_scores)
from experiments.exp09_level_features.run import WINDOWS, load_inputs
from experiments.exp10_frozen_operating_point.detect_and_name import (
    STRANGERS_ADMITTED, driver_votes)
from experiments.exp10_frozen_operating_point.strict_gate import accepted_mask
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED, test_indices
from src.models.splits import known_unknown_partitions, split_by_driver

HEADLINE_WINDOW = 90.0
N_SEEDS_CLOSED = 30
N_SEEDS_NAMING = 10
RESULTS_MD = Path(__file__).parent / "pca_seed_sensitivity.md"


def closed_accuracy(inputs: dict, **pca_options) -> float:
    """46-way top-1 accuracy of frozen Mantis on the test windows.

    Args:
        inputs: output of load_inputs.
        pca_options: pca_seed or svd_solver for lda_predictions.

    Returns:
        Top-1 accuracy.
    """
    train, test = split_by_driver(inputs["driver"], inputs["start_time"])
    predicted = lda_predictions(inputs["E"], inputs["driver"], train, test,
                                **pca_options)
    return float((predicted == inputs["driver"][test]).mean())


def naming_rates(inputs: dict, partitions: list, gates: list,
                 **pca_options) -> tuple[float, float]:
    """Driver-vote naming, alone and behind the strictest gate.

    Args:
        inputs: output of load_inputs.
        partitions: (enrolled, stranger) driver ids per partition.
        gates: (driver names, admitted mask) per partition.
        pca_options: pca_seed or svd_solver for lda_predictions.

    Returns:
        (named correctly, admitted and named correctly), partition means.
    """
    drivers = inputs["driver"]
    named, both = [], []
    for (known, unknown), (names, admitted) in zip(partitions, gates):
        train, test, _ = test_indices(drivers, inputs["start_time"], known,
                                      unknown)
        predicted = lda_predictions(inputs["E"], drivers, train, test,
                                    **pca_options)
        correct = driver_votes(predicted, drivers[test], names) == names
        named.append(correct.mean())
        both.append((correct & admitted).mean())
    return float(np.mean(named)), float(np.mean(both))


def strict_gates(inputs: dict, partitions: list) -> list:
    """Admitted drivers per partition; this step has no PCA and no seed.

    Args:
        inputs: output of load_inputs.
        partitions: (enrolled, stranger) driver ids per partition.

    Returns:
        (driver names, admitted mask) per partition.
    """
    features, drivers = inputs["E"], inputs["driver"]
    gates = []
    for known, unknown in partitions:
        train, known_test, unknown_test = test_indices(
            drivers, inputs["start_time"], known, unknown)
        names, inside = driver_medians(
            open_scores(features, drivers, train, known_test),
            drivers[known_test])
        _, outside = driver_medians(
            open_scores(features, drivers, train, unknown_test),
            drivers[unknown_test])
        gates.append((names, accepted_mask(inside, outside,
                                           STRANGERS_ADMITTED)))
    return gates


def table_row(label: str, reported: float, exact: float,
              seeds: np.ndarray) -> str:
    """Format one markdown row.

    Args:
        label: what is measured.
        reported: value with the seed used in the reports.
        exact: value with exact PCA.
        seeds: values over random seeds.

    Returns:
        Markdown table row.
    """
    return (f"| {label} | {reported:.1%} | {exact:.1%} | {seeds.mean():.1%} ± "
            f"{100 * seeds.std():.1f} | {seeds.min():.1%} to "
            f"{seeds.max():.1%} |")


def main() -> None:
    """Measure the spread and write pca_seed_sensitivity.md."""
    rows = []
    for window in WINDOWS:
        inputs = load_inputs(window)
        seeds = np.array([closed_accuracy(inputs, pca_seed=s)
                          for s in range(N_SEEDS_CLOSED)])
        rows.append(table_row(f"Closed set, {window:g} s",
                              closed_accuracy(inputs, pca_seed=SEED),
                              closed_accuracy(inputs, svd_solver="full"),
                              seeds))
        print(rows[-1], flush=True)

    inputs = load_inputs(HEADLINE_WINDOW)
    partitions = known_unknown_partitions(inputs["driver"],
                                          n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)
    gates = strict_gates(inputs, partitions)
    reported = naming_rates(inputs, partitions, gates, pca_seed=0)
    exact = naming_rates(inputs, partitions, gates, svd_solver="full")
    seeds = np.array([naming_rates(inputs, partitions, gates, pca_seed=s)
                      for s in range(N_SEEDS_NAMING)])
    for i, label in enumerate(("Named by driver vote, 90 s",
                               "Admitted and named, 90 s")):
        rows.append(table_row(label, reported[i], exact[i], seeds[:, i]))
        print(rows[-1], flush=True)

    RESULTS_MD.write_text("\n".join([
        "# exp11 add-on — sensitivity to the PCA seed", "",
        "Frozen Mantis-8M, block 1, `mean_token`. Only the PCA seed changes. "
        f"Closed set over {N_SEEDS_CLOSED} seeds, naming over "
        f"{N_SEEDS_NAMING}. Reported seeds: 42 (closed set), 0 (exp10 naming).",
        "", "| Result | Reported seed | Exact PCA | Mean ± sd over seeds | "
        "Range |", "|---|--:|--:|--:|--:|", *rows, "",
        "The open-set AUROC, equal error rate and strict gate never shrink the "
        "embedding with a randomised PCA (only a full-rank whitening after "
        "LDA), so they are unaffected. The channel statistics have 100 features, fewer "
        "than the 200 components, so they lose nothing to PCA."]) + "\n")
    print(f"wrote {RESULTS_MD}")


if __name__ == "__main__":
    main()
