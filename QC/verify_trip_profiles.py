"""Trip shape per driver — duration, stops, and the pull-over confound.

The ORNL protocol differs by awareness group, and one difference writes itself into
the data: G3 drivers were warned *and instructed to pull over* when the attack
occurred. G1 had no warning at all. So some drives contain a deliberate stop that
others do not, which changes drive duration, window count, and the shape of the
speed trace.

That matters for driver identification in two opposite directions:

- a sustained stop is **highly distinctive**, so a model could separate drivers who
  pulled over from those who did not -- but that is the *protocol* speaking, not
  personal driving style, and it is a group-level signature rather than an
  individual one;
- a stop also **consumes drive time**, leaving less continuous driving per driver
  and fewer usable windows, which would make those drivers harder rather than
  easier to identify.

Earlier work found G3 consistently hardest to classify, which fits the second
reading more than the first. This report measures which.

Speed comes from SPN 84 Wheel-Based Vehicle Speed, on the J1939 bus. The attack
spoofed the instrument cluster, not J1939, so this signal is truthful throughout.

Run from the repo root in the `truckidme` env:
    python -m QC.verify_trip_profiles
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.config import (DATA_PROCESSED, EXCLUDE_DRIVERS, OUT_REPORTS,
                        WINDOW_SECONDS)
from src.features.build_windows import filename_to_driver_id

REPORT_PATH = OUT_REPORTS / "trip_profiles.md"
TABLE_PATH = OUT_REPORTS / "trip_profiles.csv"

SPEED_COLUMN = "84 Wheel-Based Vehicle Speed"
SPEED_TIME = "Time84"

STOPPED_KMH = 1.0        # below this the vehicle is not moving
MIN_STOP_SECONDS = 10.0  # shorter than this is a traffic pause, not a pull-over
LONG_STOP_SECONDS = 60.0 # a stop this long on a 20-mile route is deliberate


def stop_segments(times: np.ndarray, speed: np.ndarray) -> list[tuple[float, float]]:
    """Find sustained not-moving segments.

    Args:
        times: speed sample timestamps, ascending.
        speed: speed in km/h, aligned with times.

    Returns:
        (start, duration) per stop lasting at least MIN_STOP_SECONDS.
    """
    stopped = speed < STOPPED_KMH
    if not stopped.any():
        return []
    edges = np.flatnonzero(np.diff(stopped.astype(np.int8)))
    bounds = np.concatenate(([0], edges + 1, [stopped.size]))
    segments = []
    for begin, finish in zip(bounds[:-1], bounds[1:]):
        if not stopped[begin]:
            continue
        duration = float(times[finish - 1] - times[begin])
        if duration >= MIN_STOP_SECONDS:
            segments.append((float(times[begin]), duration))
    return segments


def profile_driver(path) -> dict:
    """Summarise one driver's trip from its speed trace.

    Args:
        path: processed CSV for one driver.

    Returns:
        Duration, stop statistics and window count for this driver.
    """
    frame = pd.read_csv(path, usecols=[SPEED_TIME, SPEED_COLUMN])
    pair = frame.dropna().sort_values(SPEED_TIME)
    times = pair[SPEED_TIME].to_numpy(float)
    speed = pair[SPEED_COLUMN].to_numpy(float)
    span = float(times[-1] - times[0])

    stops = stop_segments(times, speed)
    durations = [d for _, d in stops]
    longest, longest_at = max(((d, s) for s, d in stops), default=(0.0, float("nan")))
    moving = speed[speed >= STOPPED_KMH]

    return {
        "driver": filename_to_driver_id(path.stem),
        "group": filename_to_driver_id(path.stem)[:2],
        "duration_min": span / 60,
        "windows": int(span // WINDOW_SECONDS),
        "n_stops": len(stops),
        "stopped_min": sum(durations) / 60,
        "stopped_share": sum(durations) / span if span > 0 else float("nan"),
        "longest_stop_s": longest,
        "longest_stop_position": (longest_at - times[0]) / span
        if span > 0 and not np.isnan(longest_at) else float("nan"),
        "n_long_stops": sum(1 for d in durations if d >= LONG_STOP_SECONDS),
        "mean_moving_kmh": float(moving.mean()) if moving.size else float("nan"),
        "max_kmh": float(speed.max()),
    }


def flag(row) -> str:
    """Severity marker for how far a trip departs from uninterrupted driving.

    Args:
        row: one driver's profile.

    Returns:
        '🔴' a stop over LONG_STOP_SECONDS · '🟡' any sustained stop · '🟢' none.
    """
    if row.n_long_stops:
        return "🔴"
    if row.n_stops:
        return "🟡"
    return "🟢"


def build_report(table: pd.DataFrame) -> str:
    """Render trip profiles grouped by awareness group.

    Args:
        table: one row per driver.

    Returns:
        The report as markdown.
    """
    by_group = table.groupby("group")
    lines = [
        "# Trip profiles — duration, stops, and the pull-over confound",
        "",
        f"**{len(table)} drivers**, speed from `{SPEED_COLUMN}` on J1939. The "
        "attack spoofed the instrument cluster rather than this bus, so the speed "
        "trace is truthful throughout.",
        "",
        f"A stop is speed < {STOPPED_KMH:g} km/h for at least "
        f"{MIN_STOP_SECONDS:g} s; a **long** stop is at least "
        f"{LONG_STOP_SECONDS:g} s, which on a fixed 20-mile route is deliberate "
        "rather than traffic.",
        "",
        "## Why this matters for driver identification",
        "",
        "G3 drivers were warned **and instructed to pull over**; G1 had no warning. "
        "A deliberate stop is highly distinctive, but it is the *protocol* speaking, "
        "not personal driving style — and it is a group-level signature, not an "
        "individual one. It also consumes drive time, leaving fewer usable windows. "
        "Those two effects push in opposite directions, and the group summary below "
        "shows which dominates.",
        "",
        "## By awareness group",
        "",
        "| Group | Drivers | Duration (min) | Windows | Stops | Stopped (min) | "
        "Long stops | Drivers w/ long stop |",
        "|---|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for group, block in by_group:
        lines.append(
            f"| **{group}** | {len(block)} | {block.duration_min.mean():.1f} | "
            f"{block.windows.mean():.1f} | {block.n_stops.mean():.1f} | "
            f"{block.stopped_min.mean():.2f} | {block.n_long_stops.mean():.2f} | "
            f"{int((block.n_long_stops > 0).sum())}/{len(block)} |")

    lines += [
        "",
        "## Per driver",
        "",
        "| Flag | Driver | Duration (min) | Windows | Stops | Stopped (min) | "
        "Longest stop (s) | At | Mean moving km/h |",
        "|---|---|--:|--:|--:|--:|--:|--:|--:|",
    ]
    for row in table.sort_values(["group", "driver"]).itertuples(index=False):
        position = ("—" if np.isnan(row.longest_stop_position)
                    else f"{row.longest_stop_position:.2f}")
        lines.append(
            f"| {flag(row)} | {row.driver} | {row.duration_min:.1f} | "
            f"{row.windows} | {row.n_stops} | {row.stopped_min:.2f} | "
            f"{row.longest_stop_s:.0f} | {position} | {row.mean_moving_kmh:.1f} |")

    spread = table.groupby("group").windows.agg(["min", "max", "mean"])
    lines += [
        "",
        "## Window budget per group",
        "",
        f"At {WINDOW_SECONDS:g} s windows. Fewer windows means fewer training "
        "examples for that driver, which is the mechanism that would make a group "
        "harder to classify.",
        "",
        "| Group | Min | Max | Mean |",
        "|---|--:|--:|--:|",
    ]
    for group, row in spread.iterrows():
        lines.append(f"| {group} | {int(row['min'])} | {int(row['max'])} | "
                     f"{row['mean']:.1f} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    """Profile every usable driver's trip and write the report."""
    files = sorted(DATA_PROCESSED.glob("G*_Subject*.csv"))
    usable = [f for f in files if filename_to_driver_id(f.stem) not in EXCLUDE_DRIVERS]
    print(f"profiling {len(usable)} drivers")

    rows = []
    for path in usable:
        rows.append(profile_driver(path))
        print(f"  {rows[-1]['driver']}: {rows[-1]['duration_min']:.1f} min, "
              f"{rows[-1]['n_stops']} stops, "
              f"longest {rows[-1]['longest_stop_s']:.0f}s")

    table = pd.DataFrame(rows)
    table.to_csv(TABLE_PATH, index=False)
    REPORT_PATH.write_text(build_report(table))

    print("\nby group:")
    for group, block in table.groupby("group"):
        print(f"  {group}: {len(block)} drivers | "
              f"{block.duration_min.mean():5.1f} min | "
              f"{block.windows.mean():4.1f} windows | "
              f"{block.n_stops.mean():4.1f} stops | "
              f"{int((block.n_long_stops > 0).sum())}/{len(block)} with a long stop")
    print(f"report -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
