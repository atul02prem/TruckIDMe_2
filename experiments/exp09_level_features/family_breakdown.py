"""exp09 — which channel family carries `level_only`'s identity?

## Why this exists

On inner validation, the 100 level features alone (per-window, per-channel mean
and std) beat the frozen Mantis embedding at every window in 46-way closed set
(`results.md`: 50.4% vs 43.4% at 90 s). Two readings fit that:

- **A — driving.** Level carries driving style that Mantis's per-window
  normalisation discards.
- **B — the day.** Level carries the truck's state on the day of the drive
  (aftertreatment soot load, regeneration, temperatures). With one drive per
  driver, the day is the label (`DECISIONS.md` C1).

Splitting the 50 channels into mechanism-based families and scoring each family
alone, and each family removed, shows where the accuracy lives.

## Families — fixed by mechanism before any result

Seven families, assigned by what sets each channel's value, each cited to the
dataset's data dictionary in `family_definitions.md`. exp05's `actuated11` is
not reused: by the dictionary, six of its eleven channels are brake-air supply
or transmission-controller state, not driver actions.

## Pre-registered reading — fixed before any result

Metric: 46-way closed set, LDA + centroid, inner validation; 4 windows.
Size control: five random channel sets of each family's size, drawn from all 50
(exp05's control). "Beats" means by >= 2pp at >= 3 of 4 windows.

- **A supported** if `driver_request` alone beats its size-matched random
  control.
- **B supported** if `state` (`engine_condition` + `aftertreatment_state`)
  alone beats its size-matched random control, **or** dropping `state` from
  `level_only` costs >= 2pp at >= 3 of 4 windows.
- Both, neither, or one: reported as found. This attributes accuracy to
  families; it cannot prove a leak. Physics decides; data verifies.

Open-set driver AUROC (five partitions) is reported for family-alone and
drop-one cells; random controls are closed set only, to bound run time.

`--split test` scores the same cells on the test period. It is EXPLORATORY:
the reading above is decided on inner validation only.

## Commands

```bash
python -u -m experiments.exp09_level_features.family_breakdown --split inner
python -u -m experiments.exp09_level_features.family_breakdown --split test
```
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from experiments.exp06_encoder_readout.rescore_frozen import (score_closed46,
                                                             score_partitions)
from experiments.exp08_layer_resampling.layer_profile import closed46_inner
from experiments.exp09_level_features.run import (CELL_DIR, load_inputs,
                                                  score_inner, WINDOWS)
from src.models.open_set import SEED

# Each assignment is cited in family_definitions.md (dictionary line numbers).
FAMILIES: dict[str, tuple[str, ...]] = {
    "driver_request": ("91", "512", "7319", "187"),
    "engine_response": ("92", "513", "2432", "190", "183", "184", "1242",
                        "102", "103", "132", "641", "157", "5313", "27",
                        "2659", "1209", "3216"),
    "engine_condition": ("514", "5398", "3357", "1717", "100", "101"),
    "driveline": ("161", "191", "5052", "526", "523", "524", "574", "573",
                  "4816", "2945"),
    "vehicle_motion": ("84", "904", "905", "906", "907", "908"),
    "aftertreatment_state": ("3251", "3610", "3226"),
    "air_brake_supply": ("117", "118", "1087", "1088"),
}
# Hypothesis B's group: set by history and conditions, not the current request.
STATE = FAMILIES["engine_condition"] + FAMILIES["aftertreatment_state"]
# Families plus the B group, each scored alone and dropped.
GROUPS: dict[str, tuple[str, ...]] = {**FAMILIES, "state": STATE}
N_RANDOM_DRAWS = 5
MARGIN_PP = 2.0
WINDOWS_NEEDED = 3
EXPERIMENT_DIR = Path(__file__).resolve().parent


def level_columns(channels: np.ndarray, subset: tuple[str, ...]) -> np.ndarray:
    """Column positions of a channel subset's level features.

    `level_features` stores all 50 means, then all 50 stds, in channel order.

    Args:
        channels: the tensor's channel names, in order.
        subset: channel names to keep.

    Returns:
        Column indices into the (n, 100) level matrix.
    """
    positions = np.flatnonzero(np.isin(channels, subset))
    if len(positions) != len(subset):
        raise ValueError(f"channels not found: {set(subset) - set(channels)}")
    return np.concatenate([positions, positions + len(channels)])


def check_families(channels: np.ndarray) -> None:
    """Fail unless the families partition the 50 channels exactly.

    Args:
        channels: the tensor's channel names.
    """
    members = [c for family in FAMILIES.values() for c in family]
    if sorted(members) != sorted(channels.tolist()) or len(set(members)) != 50:
        raise ValueError("families do not partition the 50 channels")


def random_subsets(channels: np.ndarray, size: int) -> list[tuple[str, ...]]:
    """Size-matched random channel sets, fixed by the seed.

    Args:
        channels: the tensor's channel names.
        size: number of channels per set.

    Returns:
        N_RANDOM_DRAWS channel tuples.
    """
    rng = np.random.default_rng(SEED + size)
    return [tuple(rng.choice(channels, size=size, replace=False))
            for _ in range(N_RANDOM_DRAWS)]


def cell_specs(channels: np.ndarray) -> list[tuple[str, tuple[str, ...], bool]]:
    """Every cell to score: name, channel subset, whether to score open set.

    Args:
        channels: the tensor's channel names.

    Returns:
        List of (cell name, channels, with_open_set).
    """
    all_channels = tuple(channels.tolist())
    specs = [("level_only", all_channels, True)]
    for group, members in GROUPS.items():
        specs.append((f"only_{group}", members, True))
        kept = tuple(c for c in all_channels if c not in members)
        specs.append((f"drop_{group}", kept, True))
    for size in sorted({len(m) for m in GROUPS.values()}):
        for draw, subset in enumerate(random_subsets(channels, size)):
            specs.append((f"random{size}_{draw}", subset, False))
    return specs


def score_cell(inputs: dict, subset: tuple[str, ...], with_open: bool,
               split: str) -> dict:
    """Score one channel subset's level features.

    Args:
        inputs: output of `load_inputs`.
        subset: channel names.
        with_open: also score the five-partition open set.
        split: 'inner' or 'test'.

    Returns:
        {"closed46": {...}, optionally "partitions": [...]}.
    """
    features = inputs["level"][:, level_columns(inputs["channels"], subset)]
    drivers, starts = inputs["driver"], inputs["start_time"]
    if split == "inner":
        if with_open:
            return score_inner(features, drivers, starts)
        return {"closed46": closed46_inner(features, drivers, starts)}
    data = {"E": features, "driver": drivers, "start_time": starts}
    out = {"closed46": score_closed46(data)}
    if with_open:
        out["partitions"] = score_partitions(data)
    return out


def run_split(split: str) -> dict:
    """Score every cell at every window, caching one file per cell.

    Args:
        split: 'inner' or 'test'.

    Returns:
        {(window, cell name): cell}.
    """
    out_dir = CELL_DIR / f"family_{split}"
    out_dir.mkdir(parents=True, exist_ok=True)
    cells = {}
    for window in WINDOWS:
        inputs = load_inputs(window)
        check_families(inputs["channels"])
        clock = time.perf_counter()
        for name, subset, with_open in cell_specs(inputs["channels"]):
            path = out_dir / f"{window:g}s_{name}.json"
            if path.exists():
                cells[(window, name)] = json.loads(path.read_text())
                continue
            cell = score_cell(inputs, subset, with_open, split)
            cell["channels"] = list(subset)
            path.write_text(json.dumps(cell, indent=2))
            cells[(window, name)] = cell
        print(f"{split} {window:>5g}s done | "
              f"{(time.perf_counter() - clock) / 60:.1f} min", flush=True)
    return cells


def lda(cell: dict) -> float:
    """46-way LDA top-1 in percent.

    Args:
        cell: one scored cell.

    Returns:
        Accuracy, percent.
    """
    return cell["closed46"]["lda_centroid"] * 100


def random_mean(cells: dict, window: float, size: int) -> float:
    """Mean 46-way LDA over the size-matched random draws.

    Args:
        cells: scored cells.
        window: window length.
        size: channel-set size.

    Returns:
        Mean accuracy, percent.
    """
    return float(np.mean([lda(cells[(window, f"random{size}_{d}")])
                          for d in range(N_RANDOM_DRAWS)]))


def read_evidence(cells: dict) -> dict:
    """Apply the pre-registered reading.

    Args:
        cells: inner cells.

    Returns:
        Windows won per test, and the A / B verdicts.
    """
    def wins(gaps: list[float]) -> int:
        return sum(g >= MARGIN_PP for g in gaps)

    gaps = {}
    for group, members in GROUPS.items():
        gaps[f"only_{group}_vs_random"] = [
            lda(cells[(w, f"only_{group}")]) - random_mean(cells, w, len(members))
            for w in WINDOWS]
        gaps[f"cost_drop_{group}"] = [
            lda(cells[(w, "level_only")]) - lda(cells[(w, f"drop_{group}")])
            for w in WINDOWS]
    a = wins(gaps["only_driver_request_vs_random"]) >= WINDOWS_NEEDED
    b = (wins(gaps["only_state_vs_random"]) >= WINDOWS_NEEDED
         or wins(gaps["cost_drop_state"]) >= WINDOWS_NEEDED)
    return {"gaps_pp": {k: [round(v, 2) for v in vals]
                        for k, vals in gaps.items()},
            "A_driving_supported": a, "B_day_supported": b}


def flag(gap_pp: float) -> str:
    """Flag a gap against the pre-registered margin.

    Args:
        gap_pp: difference in percentage points.

    Returns:
        🔴 at or above the margin, 🟡 between 0 and the margin, 🟢 at or below 0.
    """
    if gap_pp >= MARGIN_PP:
        return "🔴"
    return "🟡" if gap_pp > 0 else "🟢"


def write_report(split: str, cells: dict, evidence: dict) -> None:
    """Write family_breakdown_<split>.md.

    Args:
        split: 'inner' or 'test'.
        cells: scored cells for this split.
        evidence: `read_evidence` on the inner cells.
    """
    path = EXPERIMENT_DIR / f"family_breakdown_{split}.md"
    head = ["# exp09 — level features by channel family "
            f"({'inner validation' if split == 'inner' else 'TEST, exploratory'})",
            ""]
    if split == "test":
        head += ["> **⚠️ EXPLORATORY.** The reading is decided on inner "
                 "validation (`family_breakdown_inner.md`); these test numbers "
                 "are descriptive and change no decision.", ""]
    verdict = lambda ok: "🟢 supported" if ok else "🔴 not supported"
    head += ["## Reading (from inner validation)", "",
             f"- **A — driving** (`driver_request` alone beats size-matched random by "
             f"≥ {MARGIN_PP:g}pp at ≥ {WINDOWS_NEEDED} of 4 windows): "
             f"{verdict(evidence['A_driving_supported'])}",
             f"- **B — state** (`state` = engine condition + aftertreatment alone beats size-matched random, "
             f"or dropping it costs ≥ {MARGIN_PP:g}pp, at ≥ {WINDOWS_NEEDED} "
             f"of 4 windows): {verdict(evidence['B_day_supported'])}",
             "", "Attribution, not proof of a leak: physics decides, data "
             "verifies.", "",
             "## Each group vs its size-matched random control, 46-way LDA "
             "(🔴 ≥ 2pp ahead)", "",
             "| Group | n | " + " | ".join(f"{w:g} s" for w in WINDOWS) + " |",
             "|---|--:|" + "--:|" * len(WINDOWS)]
    for family, members in GROUPS.items():
        texts = []
        for w in WINDOWS:
            own, rand = lda(cells[(w, f"only_{family}")]), random_mean(
                cells, w, len(members))
            texts.append(f"{flag(own - rand)} {own:.1f} vs {rand:.1f}")
        head.append(f"| `{family}` | {len(members)} | " + " | ".join(texts) + " |")

    head += ["", "## Cost of dropping each family from `level_only`, 46-way LDA "
             "(🔴 ≥ 2pp lost)", "",
             "| Dropped | " + " | ".join(f"{w:g} s" for w in WINDOWS) + " |",
             "|---|" + "--:|" * len(WINDOWS)]
    head.append("| none (`level_only`) | "
                + " | ".join(f"{lda(cells[(w, 'level_only')]):.1f}%"
                             for w in WINDOWS) + " |")
    for family in GROUPS:
        texts = []
        for w in WINDOWS:
            cost = lda(cells[(w, "level_only")]) - lda(cells[(w, f"drop_{family}")])
            texts.append(f"{flag(cost)} {lda(cells[(w, f'drop_{family}')]):.1f}% "
                         f"({-cost:+.1f})")
        head.append(f"| `{family}` | " + " | ".join(texts) + " |")

    head += ["", "## Open set, driver AUROC, mean ± sd over 5 partitions", "",
             "| Cell | " + " | ".join(f"{w:g} s" for w in WINDOWS) + " |",
             "|---|" + "--:|" * len(WINDOWS)]
    for name in (["level_only"] + [f"only_{f}" for f in GROUPS]
                 + [f"drop_{f}" for f in GROUPS]):
        texts = []
        for w in WINDOWS:
            values = [r["driver_auroc"] for r in cells[(w, name)]["partitions"]]
            texts.append(f"{np.mean(values):.3f} ± {np.std(values):.3f}")
        head.append(f"| `{name}` | " + " | ".join(texts) + " |")

    head += ["", "## Families (cited in `family_definitions.md`)", ""]
    head += [f"- `{family}` ({len(m)}): " + ", ".join(f"SPN {c}" for c in m)
             for family, m in FAMILIES.items()]
    head += ["", "## Limitations", "",
             "- Families are assigned by mechanism from the data dictionary; "
             "the *(reasoning)* calls in `family_definitions.md` (gear, oil "
             "pressure, relative wheel speeds) are contestable.",
             "- Random controls are closed set only, five draws per size.",
             "- One drive per driver (C1): no family can be cleared of the day "
             "by this design; only a second drive per driver could."]
    path.write_text("\n".join(head) + "\n")
    print(f"wrote {path}")


def main() -> None:
    """Score the requested split and write its report."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", required=True, choices=("inner", "test"))
    split = parser.parse_args().split

    inner = run_split("inner") if split == "inner" else None
    if split == "test":
        inner_dir = CELL_DIR / "family_inner"
        if not inner_dir.exists():
            raise RuntimeError("Run --split inner first: the reading is decided there.")
        inner = run_split("inner")              # loads the cached inner cells
    evidence = read_evidence(inner)
    (EXPERIMENT_DIR / "family_reading.json").write_text(json.dumps(evidence,
                                                                   indent=2))
    cells = inner if split == "inner" else run_split("test")
    write_report(split, cells, evidence)


if __name__ == "__main__":
    main()
