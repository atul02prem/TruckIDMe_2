"""exp33 — channel mean and std per window, on the exp25 protocol.

Settings and the pre-set reading are in README.md.

Run from the repo root:
    python -u -m experiments.exp33_channel_statistics.run
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from experiments.exp11_driver_or_trip.run import (closeness_ranks,
                                                  load_conditions)
from experiments.exp22_block_token.run import windows
from experiments.exp25_final.run import closed_set, open_set
from experiments.exp31_thermal_attribution.run import window_stats
from src.models.open_set import N_PARTITIONS, N_UNKNOWN, SEED
from src.models.splits import known_unknown_partitions

STEPS = 1024
COMPONENTS = 300                  # keeps all 98 directions: plain LDA
MARGIN = 0.02
EXP25_RESULTS = Path("experiments/exp25_final/results.json")
EXP31_RESULTS = Path("experiments/exp31_thermal_attribution/results.json")
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_JSON = EXP_DIR / "results.json"


def write_report(stats: dict, mantis: dict, classical: dict) -> None:
    """Write results.md.

    Args:
        stats: closed and open results of channel statistics.
        mantis: exp25 final results.
        classical: exp31 current-arm forest and boosting results.
    """
    c, o = stats["closed"], stats["open"]
    mc, mo = mantis["closed"], mantis["open"]
    lo, hi = c["interval"]
    mlo, mhi = mc["interval"]
    gap = mc["accuracy"] - c["accuracy"]
    link = c["closeness_temperature"] - mc["closeness_temperature"]
    lines = ["# exp33 — channel statistics on the exp25 protocol", "",
             "Outer quarters, the same 1,415 windows, 46 drivers.", "",
             "| | Channel statistics (98) | Frozen Mantis (exp25) |",
             "|---|--:|--:|",
             f"| Closed set, LDA | **{c['accuracy']:.1%}** ({lo:.1%}–{hi:.1%}) "
             f"| **{mc['accuracy']:.1%}** ({mlo:.1%}–{mhi:.1%}) |",
             "| by quarter | " + " / ".join(f"{q:.1%}" for q in c["quarters"])
             + " | " + " / ".join(f"{q:.1%}" for q in mc["quarters"]) + " |",
             f"| Random forest / boosting (exp31) | "
             f"{classical['forest']['accuracy']:.1%} / "
             f"{classical['boosting']['accuracy']:.1%} | — |",
             f"| Driver AUROC | {np.mean(o['auroc']):.3f} ± "
             f"{np.std(o['auroc']):.3f} | {np.mean(mo['auroc']):.3f} ± "
             f"{np.std(mo['auroc']):.3f} |",
             f"| Strict gate, admitted | {np.mean(o['admitted']):.1%} | "
             f"{np.mean(mo['admitted']):.1%} |",
             f"| Temperature link | {c['closeness_temperature']:.3f} | "
             f"{mc['closeness_temperature']:.3f} |",
             f"| Date link | {c['closeness_date']:.3f} | "
             f"{mc['closeness_date']:.3f} |", "",
             "## Reading (fixed in README before the run)", "",
             f"- Mantis − channel statistics: **{100 * gap:+.1f} points** → "
             + ("🟢 Mantis earns its place (≥ 2 points)." if gap >= MARGIN
                else "🟡 Mantis does **not** beat channel statistics by 2 "
                     "points: report that it matches them."),
             f"- Trip link, statistics − Mantis: {link:+.3f} → "
             + ("🟡 statistics lean more on the day." if link <= -MARGIN
                else "no stronger trip link than Mantis's.")]
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Compute the statistics and read the outer quarters once."""
    data = windows(STEPS)
    drivers, positions = data["driver"], data["position"]
    x = window_stats(data["X"])
    if x.shape != (len(drivers), 98) or not np.isfinite(x).all():
        raise ValueError(f"unexpected statistics: {x.shape}")
    conditions = load_conditions(np.unique(drivers))
    ranks = {c: closeness_ranks(conditions[c]) for c in ("temperature",
                                                          "date")}
    partitions = known_unknown_partitions(drivers, n_unknown=N_UNKNOWN,
                                          n_partitions=N_PARTITIONS, seed=SEED)
    stats = {"closed": closed_set(x, drivers, positions, COMPONENTS, ranks),
             "open": open_set(x, drivers, positions, COMPONENTS, partitions)}
    RESULTS_JSON.write_text(json.dumps(stats, indent=2))
    print(f"statistics: {stats['closed']['accuracy']:.3f}, AUROC "
          f"{np.mean(stats['open']['auroc']):.3f}", flush=True)
    write_report(stats, json.loads(EXP25_RESULTS.read_text())["final"],
                 json.loads(EXP31_RESULTS.read_text())["current"])


if __name__ == "__main__":
    main()
