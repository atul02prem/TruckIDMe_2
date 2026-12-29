"""exp17 — the resampling gate: eight checks of the 10 Hz grid against native data.

Checks, limits and flag rules are fixed in README.md. Writes results.md and
results.csv in this folder.

Run from the repo root, after build.py:
    python -u -m experiments.exp17_grid_10hz.gate
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import welch

from experiments.exp17_grid_10hz.build import (BIN_SECONDS, GRID_DIR,
                                               STEP_SPNS, bin_centres,
                                               bin_means, driver_files,
                                               grid_channels, native_rate,
                                               read_native)
from src.features.build_windows import filename_to_driver_id

GRID_HZ = 1 / BIN_SECONDS
BEHAVIOUR_HZ = 1.0
SEGMENT_SECONDS = 102.4          # Welch segment: 0.01 Hz resolution
MAX_LAG_BINS = 10
SMOOTH_SECONDS = 1.1             # centred smoothing before the lag check: 11 bins
DRIVER_SHARE_LIMIT = 0.10
# check: (limit, "min" if the value must be at least the limit, flag if broken)
LIMITS = {"power_below_1hz": (0.98, "min", "🔴"),
          "variance_retained": (0.95, "min", "🟡"),
          "aliased_power": (0.02, "max", "🔴"),
          "quantile_error": (0.01, "max", "🟡"),
          "invented_values": (0.0, "max", "🔴"),
          "events_on_time": (1.0, "min", "🔴"),
          "lag_bins": (0, "max", "🔴"),
          "longest_fill_ratio": (1.0, "max", "🟡")}
EXP_DIR = Path(__file__).parent
RESULTS_MD = EXP_DIR / "results.md"
RESULTS_CSV = EXP_DIR / "results.csv"


def uniform_native(times: np.ndarray, values: np.ndarray,
                   rate: float) -> np.ndarray:
    """Native samples on an exactly uniform grid at their own rate.

    Args:
        times: native sample times.
        values: native sample values.
        rate: native rate in Hz.

    Returns:
        Values at uniform spacing 1 / rate.
    """
    uniform = np.arange(times[0], times[-1], 1 / rate)
    return np.interp(uniform, times, values)


def spectrum(values: np.ndarray, rate: float) -> tuple[np.ndarray, np.ndarray]:
    """Power spectral density (Welch, mean removed).

    Args:
        values: uniformly sampled series.
        rate: sampling rate in Hz.

    Returns:
        (frequencies, density).
    """
    segment = min(len(values), int(SEGMENT_SECONDS * rate))
    return welch(values, fs=rate, nperseg=segment, detrend="constant")


def band_power(freqs: np.ndarray, density: np.ndarray, low: float,
               high: float) -> float:
    """Power between two frequencies, excluding 0 Hz.

    Args:
        freqs: frequencies.
        density: power spectral density.
        low: lower edge, exclusive of 0.
        high: upper edge, inclusive.

    Returns:
        Integrated power.
    """
    keep = (freqs > low) & (freqs <= high)
    return float(np.trapezoid(density[keep], freqs[keep])) if keep.sum() > 1 \
        else 0.0


def time_weights(times: np.ndarray) -> np.ndarray:
    """How much time each native sample stands for.

    Channels whose rate changes with vehicle state (SPN 5052: 50 Hz or 10 Hz)
    would otherwise count fast stretches more than slow ones, while the grid
    counts every 100 ms equally. Each sample covers the gap to the next one,
    capped at 1 s so a dropout does not dominate.

    Args:
        times: native sample times, ascending.

    Returns:
        Weight per sample.
    """
    gaps = np.diff(times)
    return np.minimum(np.append(gaps, np.median(gaps)), 1.0)


def weighted_percentiles(values: np.ndarray, weights: np.ndarray,
                         percentiles: np.ndarray) -> np.ndarray:
    """Percentiles of values, each counted by its weight.

    Args:
        values: samples.
        weights: weight per sample.
        percentiles: percentiles to return, 0-100.

    Returns:
        Value at each percentile.
    """
    order = np.argsort(values)
    cumulative = np.cumsum(weights[order])
    return np.interp(percentiles / 100 * cumulative[-1], cumulative,
                     values[order])


def check_continuous(times: np.ndarray, values: np.ndarray, grid: np.ndarray,
                     centres: np.ndarray, rate: float, method: str) -> dict:
    """Checks 1, 2, 3, 4 and 7 for one continuous channel.

    Args:
        times: native sample times.
        values: native sample values.
        grid: the channel on the 10 Hz grid.
        centres: bin centres.
        rate: native rate in Hz.
        method: "mean" or "interpolate"; aliasing applies to "mean" only.

    Returns:
        Value per check.
    """
    native_f, native_p = spectrum(uniform_native(times, values, rate), rate)
    grid_f, grid_p = spectrum(grid, GRID_HZ)
    top = min(BEHAVIOUR_HZ, rate / 2, GRID_HZ / 2)
    weights = time_weights(times)
    out = {"power_below_1hz": band_power(grid_f, grid_p, 0, top)
           / band_power(native_f, native_p, 0, top),
           "variance_retained": float(grid.var()
                                      / np.cov(values, aweights=weights))}
    if method == "mean":
        # Power above 5 Hz surviving the 100 ms mean, which folds into 0-5 Hz.
        gain = np.sinc(native_f * BIN_SECONDS) ** 2
        folded = band_power(native_f, native_p * gain, GRID_HZ / 2, rate / 2)
        out["aliased_power"] = folded / band_power(native_f, native_p, 0,
                                                   rate / 2)
    percentiles = np.arange(1, 100)
    native_q = weighted_percentiles(values, weights, percentiles)
    span = native_q[-1] - native_q[0]
    out["quantile_error"] = (float(np.abs(np.percentile(grid, percentiles)
                                          - native_q).max() / span)
                             if span > 0 else 0.0)
    out["lag_bins"] = best_lag(smooth(grid, GRID_HZ), np.interp(
        centres, times, smooth(values, rate)))
    return out


def smooth(values: np.ndarray, rate: float) -> np.ndarray:
    """Centred moving average over SMOOTH_SECONDS.

    The lag check compares slow content only: fast vibration aliases into a
    point-sampled reference and can fake a lag. A centred, odd-length window
    shifts nothing.

    Args:
        values: uniformly or nearly uniformly sampled series.
        rate: its sampling rate in Hz.

    Returns:
        Smoothed series, same length.
    """
    width = max(1, int(round(SMOOTH_SECONDS * rate)) // 2 * 2 + 1)
    padded = np.pad(values, width // 2, mode="edge")
    return np.convolve(padded, np.ones(width) / width, mode="valid")


def best_lag(grid: np.ndarray, reference: np.ndarray) -> int:
    """Shift of the grid against the reference that maximises correlation.

    Args:
        grid: channel on the 10 Hz grid.
        reference: native signal read at the bin centres.

    Returns:
        Absolute lag in bins, 0 when aligned.
    """
    a, b = grid - grid.mean(), reference - reference.mean()
    if a.std() == 0 or b.std() == 0:
        return 0
    scores = []
    for lag in range(-MAX_LAG_BINS, MAX_LAG_BINS + 1):
        x, y = (a[lag:], b[:len(b) - lag]) if lag >= 0 else \
            (a[:lag], b[-lag:])
        scores.append(np.dot(x, y))
    return abs(int(np.argmax(scores)) - MAX_LAG_BINS)


def check_step(times: np.ndarray, values: np.ndarray, grid: np.ndarray,
               centres: np.ndarray) -> dict:
    """Checks 5 and 6 for one step channel.

    Args:
        times: native sample times.
        values: native sample values.
        grid: the channel on the 10 Hz grid.
        centres: bin centres.

    Returns:
        Value per check, plus the count of changes too short to represent.
    """
    invented = float((~np.isin(grid, np.unique(values))).mean())
    change = np.flatnonzero(np.diff(values) != 0) + 1
    change_times = times[change]
    durations = np.diff(np.append(change_times, times[-1]))
    lasting = change_times[durations >= BIN_SECONDS]
    grid_changes = centres[np.flatnonzero(np.diff(grid) != 0) + 1]
    on_time = 1.0
    if len(lasting) and len(grid_changes):
        nearest = np.abs(grid_changes[np.clip(np.searchsorted(
            grid_changes, lasting), 0, len(grid_changes) - 1)] - lasting)
        before = np.abs(grid_changes[np.clip(np.searchsorted(
            grid_changes, lasting) - 1, 0, len(grid_changes) - 1)] - lasting)
        on_time = float((np.minimum(nearest, before)
                         <= 1.5 * BIN_SECONDS).mean())
    elif len(lasting):
        on_time = 0.0
    return {"invented_values": invented, "events_on_time": on_time,
            "changes_shorter_than_bin": int((durations < BIN_SECONDS).sum())}


def longest_fill(times: np.ndarray, centres: np.ndarray, rate: float) -> float:
    """Longest run without a native sample, against the allowed length.

    Args:
        times: native sample times.
        centres: bin centres.
        rate: native rate in Hz.

    Returns:
        Longest gap divided by max(1 s, 2 native periods); above 1 breaks
        the limit.
    """
    inside = times[(times >= centres[0] - BIN_SECONDS / 2)
                   & (times <= centres[-1] + BIN_SECONDS / 2)]
    edges = np.concatenate([[centres[0] - BIN_SECONDS / 2], inside,
                            [centres[-1] + BIN_SECONDS / 2]])
    return float(np.diff(edges).max() / max(1.0, 2.0 / rate))


def check_driver(path: Path, channels: tuple[int, ...]) -> list[dict]:
    """Every check for every channel of one driver.

    Args:
        path: processed CSV of the driver.
        channels: SPNs in grid column order.

    Returns:
        One row per channel.
    """
    driver = filename_to_driver_id(path.stem)
    native, start, end = read_native(path, channels)
    saved = np.load(GRID_DIR / f"{driver}.npz")
    centres = saved["centres"]
    if list(saved["channels"]) != [str(s) for s in channels]:
        raise ValueError(f"{driver}: grid built with other channels")
    methods = dict(zip(channels, saved["methods"]))
    if not np.allclose(centres, bin_centres(start, end)):
        raise ValueError(f"{driver}: grid and native clock differ")
    rows = []
    for column, spn in enumerate(channels):
        times, values = native[spn]
        grid = saved["X"][:, column].astype(float)
        rate = native_rate(times)
        row = {"driver": driver, "spn": spn, "rate_hz": rate,
               "kind": str(methods[spn]),
               "longest_fill_ratio": longest_fill(times, centres, rate)}
        if spn in STEP_SPNS:
            row.update(check_step(times, values, grid, centres))
        else:
            row.update(check_continuous(times, values, grid, centres, rate,
                                        row["kind"]))
        if row["kind"] == "mean":
            row["empty_bins"] = float(bin_means(times, values,
                                                centres)[1].mean())
        rows.append(row)
    return rows


def broken(value: float, check: str) -> bool:
    """Whether one value breaks its limit.

    Args:
        value: measured value.
        check: check name in LIMITS.

    Returns:
        True if the limit is broken.
    """
    limit, direction, _ = LIMITS[check]
    return value < limit - 1e-12 if direction == "min" else \
        value > limit + 1e-12


def summarise(table: pd.DataFrame) -> pd.DataFrame:
    """Flag each channel on each check, by the README's rule.

    Args:
        table: one row per driver and channel.

    Returns:
        One row per channel and check, with median, worst, share broken
        and flag.
    """
    rows = []
    for (spn, kind), part in table.groupby(["spn", "kind"]):
        for check, (limit, direction, severity) in LIMITS.items():
            values = part[check].dropna() if check in part else pd.Series()
            if values.empty:
                continue
            median = float(values.median())
            share = float(values.apply(broken, check=check).mean())
            worst_at = values.idxmin() if direction == "min" else \
                values.idxmax()
            flag = severity if broken(median, check) else \
                ("🟡" if share > DRIVER_SHARE_LIMIT else "🟢")
            rows.append({"spn": spn, "kind": kind,
                         "rate_hz": part["rate_hz"].median(), "check": check,
                         "limit": limit, "median": median,
                         "worst": float(values[worst_at]),
                         "worst_driver": part.loc[worst_at, "driver"],
                         "share_broken": share, "flag": flag})
    return pd.DataFrame(rows)


def write_report(summary: pd.DataFrame, table: pd.DataFrame) -> None:
    """Write results.md: violations first, then every check per channel.

    Args:
        summary: output of summarise.
        table: per-driver rows.
    """
    order = {"🔴": 0, "🟡": 1, "🟢": 2}
    flagged = summary[summary["flag"] != "🟢"].sort_values(
        ["flag", "check"], key=lambda c: c.map(order) if c.name == "flag"
        else c)
    lines = ["# exp17 — resampling gate results", "",
             f"{table['driver'].nunique()} drivers × "
             f"{table['spn'].nunique()} channels. Limits and flag rules: "
             "README.md.", "",
             "## Summary", "",
             "| Check | 🟢 | 🟡 | 🔴 |", "|---|--:|--:|--:|"]
    for check in LIMITS:
        part = summary[summary["check"] == check]
        if len(part):
            counts = part["flag"].value_counts()
            lines.append(f"| {check} | {counts.get('🟢', 0)} | "
                         f"{counts.get('🟡', 0)} | {counts.get('🔴', 0)} |")
    lines += ["", "## Violations (🔴 first, then 🟡)", ""]
    if flagged.empty:
        lines.append("🟢 None.")
    else:
        lines += ["| | SPN | Method | Native Hz | Check | Limit | Median "
                  "driver | Worst driver | Drivers breaking |",
                  "|---|--:|---|--:|---|--:|--:|--:|--:|"]
        for _, r in flagged.iterrows():
            lines.append(f"| {r['flag']} | {r['spn']} | {r['kind']} | "
                         f"{r['rate_hz']:g} | {r['check']} | {r['limit']:g} "
                         f"| {r['median']:.4f} | {r['worst']:.4f} "
                         f"({r['worst_driver']}) | {r['share_broken']:.0%} |")
    steps = table[table["kind"] == "step"]
    lines += ["", "## Step-channel changes shorter than one bin", "",
              "Not representable on any 10 Hz grid; reported, not failed.", "",
              "| SPN | Total over drivers |", "|--:|--:|"]
    for spn, part in steps.groupby("spn"):
        lines.append(f"| {spn} | {int(part['changes_shorter_than_bin'].sum())}"
                     " |")
    means = table[table["kind"] == "mean"]
    lines += ["", f"Empty bins in averaged channels: median "
              f"{means['empty_bins'].median():.3%}, worst "
              f"{means['empty_bins'].max():.3%}.", "",
              "## Every channel, medians over drivers", "",
              "| SPN | Method | Hz | <1 Hz power | Variance | Aliased | "
              "Quantile err. | Invented | On time | Lag | Fill ratio |",
              "|--:|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|"]
    for spn, part in table.groupby("spn"):
        cells = [f"{part[c].median():.4f}" if c in part and
                 part[c].notna().any() else "–" for c in LIMITS]
        lines.append(f"| {spn} | {part['kind'].iloc[0]} | "
                     f"{part['rate_hz'].median():g} | " + " | ".join(cells)
                     + " |")
    RESULTS_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {RESULTS_MD}")


def main() -> None:
    """Run every check for every driver and write the report."""
    channels = grid_channels()
    rows = []
    for path in driver_files():
        rows += check_driver(path, channels)
        print(f"{rows[-1]['driver']} checked", flush=True)
    table = pd.DataFrame(rows)
    table.to_csv(RESULTS_CSV, index=False)
    write_report(summarise(table), table)


if __name__ == "__main__":
    main()
