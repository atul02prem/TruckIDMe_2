"""exp17 — build the 10 Hz grid of all 50 channels for every driver.

Methods per channel are fixed in README.md: mean per 100 ms bin for continuous
channels faster than 10 Hz, linear interpolation at bin centres for slower
continuous channels, zero-order hold for the six step channels.

Run from the repo root:
    python -u -m experiments.exp17_grid_10hz.build
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src.config import DATA_INTERIM, DATA_PROCESSED, EXCLUDE_DRIVERS
from src.features.build_tensors import arm_b_channels
from src.features.build_windows import filename_to_driver_id, resolve_channels

BIN_SECONDS = 0.1
STEP_SPNS = (523, 524, 573, 574, 2945, 4816)        # DECISIONS.md S5
# Excluded after the first gate run: the sensor is silent for minutes at the start
# of most drives (DECISIONS.md S7).
GATE_EXCLUDED = (3226,)
GRID_DIR = DATA_INTERIM / "grid10hz"


def grid_channels() -> tuple[int, ...]:
    """The audited channels minus those the gate excluded.

    Returns:
        SPNs in grid column order.
    """
    return tuple(s for s in arm_b_channels() if s not in GATE_EXCLUDED)


def driver_files() -> list[Path]:
    """Processed CSVs of the usable drivers.

    Returns:
        Paths, sorted.
    """
    return [p for p in sorted(DATA_PROCESSED.glob("G*_Subject*.csv"))
            if filename_to_driver_id(p.stem) not in EXCLUDE_DRIVERS]


def read_native(path: Path, channels: tuple[int, ...]
                ) -> tuple[dict[int, tuple[np.ndarray, np.ndarray]], float, float]:
    """Read every channel's own samples and the drive's clock range.

    Args:
        path: processed CSV of one driver.
        channels: SPNs to read.

    Returns:
        ({spn: (times, values)} sorted by time with duplicates removed,
        first canloggerTime, last canloggerTime).
    """
    header = pd.read_csv(path, nrows=0).columns.tolist()
    columns = resolve_channels(header, channels)
    needed = ["canloggerTime"] + [c for pair in columns.values() for c in pair]
    frame = pd.read_csv(path, usecols=sorted(set(needed)))
    clock = frame["canloggerTime"].dropna()
    native = {}
    for spn in channels:
        value_col, time_col = columns[spn]
        pair = (frame[[time_col, value_col]].dropna()
                .drop_duplicates(subset=time_col).sort_values(time_col))
        native[spn] = (pair[time_col].to_numpy(dtype=float),
                       pair[value_col].to_numpy(dtype=float))
    return native, float(clock.min()), float(clock.max())


def native_rate(times: np.ndarray) -> float:
    """Native sampling rate from the most common sample spacing.

    Args:
        times: sample times in seconds, ascending.

    Returns:
        Rate in Hz.
    """
    spacing = np.round(np.diff(times), 4)
    values, counts = np.unique(spacing[spacing > 0], return_counts=True)
    return float(1.0 / values[counts.argmax()])


def bin_centres(start: float, end: float) -> np.ndarray:
    """Centres of the 100 ms bins covering the drive.

    Args:
        start: first clock time.
        end: last clock time.

    Returns:
        Bin centre times.
    """
    n_bins = int((end - start) // BIN_SECONDS)
    return start + (np.arange(n_bins) + 0.5) * BIN_SECONDS


def bin_means(times: np.ndarray, values: np.ndarray,
              centres: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Mean of the native samples in each bin; empty bins interpolated.

    Args:
        times: native sample times.
        values: native sample values.
        centres: bin centres.

    Returns:
        (value per bin, True where the bin held no native sample).
    """
    edges = np.append(centres - BIN_SECONDS / 2, centres[-1] + BIN_SECONDS / 2)
    index = np.searchsorted(edges, times, side="right") - 1
    inside = (index >= 0) & (index < len(centres))
    sums = np.bincount(index[inside], weights=values[inside],
                       minlength=len(centres))
    counts = np.bincount(index[inside], minlength=len(centres))
    empty = counts == 0
    out = np.divide(sums, counts, out=np.zeros(len(centres)), where=~empty)
    if empty.any():
        out[empty] = np.interp(centres[empty], centres[~empty], out[~empty])
    return out, empty


def zero_order_hold(times: np.ndarray, values: np.ndarray,
                    centres: np.ndarray) -> np.ndarray:
    """Last native value at or before each bin centre.

    Args:
        times: native sample times.
        values: native sample values.
        centres: bin centres.

    Returns:
        Value per bin; bins before the first sample take the first value.
    """
    index = np.searchsorted(times, centres, side="right") - 1
    return values[np.clip(index, 0, None)]


def channel_methods(channels: tuple[int, ...]) -> dict[int, str]:
    """Choose each channel's method once, for every driver.

    A channel's rate is the median, over drivers, of each driver's modal rate.
    Choosing per driver made SPN 5052, whose rate depends on transmission
    state, averaged for some drivers and interpolated for others.

    Args:
        channels: SPNs.

    Returns:
        {spn: "step", "mean" or "interpolate"}.
    """
    rates = {spn: [] for spn in channels}
    for path in driver_files():
        native, _, _ = read_native(path, channels)
        for spn in channels:
            rates[spn].append(native_rate(native[spn][0]))
    methods = {}
    for spn in channels:
        if spn in STEP_SPNS:
            methods[spn] = "step"
        elif np.median(rates[spn]) > 1 / BIN_SECONDS + 1e-6:
            methods[spn] = "mean"
        else:
            methods[spn] = "interpolate"
    return methods


def to_grid(times: np.ndarray, values: np.ndarray, centres: np.ndarray,
            method: str) -> np.ndarray:
    """Put one channel on the 10 Hz grid.

    Args:
        times: native sample times.
        values: native sample values.
        centres: bin centres.
        method: "step", "mean" or "interpolate", from channel_methods.

    Returns:
        Value per bin.
    """
    if method == "step":
        return zero_order_hold(times, values, centres)
    if method == "mean":
        return bin_means(times, values, centres)[0]
    return np.interp(centres, times, values)


def main() -> None:
    """Build and save the grid for every usable driver."""
    channels = grid_channels()
    methods = channel_methods(channels)
    GRID_DIR.mkdir(parents=True, exist_ok=True)
    for path in driver_files():
        driver = filename_to_driver_id(path.stem)
        native, start, end = read_native(path, channels)
        centres = bin_centres(start, end)
        grid = np.column_stack([to_grid(*native[spn], centres, methods[spn])
                                for spn in channels]).astype(np.float32)
        if not np.isfinite(grid).all():
            raise ValueError(f"{driver}: non-finite values on the grid")
        np.savez_compressed(GRID_DIR / f"{driver}.npz", X=grid,
                            centres=centres,
                            channels=np.asarray([str(s) for s in channels]),
                            methods=np.asarray([methods[s] for s in channels]))
        print(f"{driver}: {grid.shape[0]:,} bins x {grid.shape[1]}, "
              "nulls 0", flush=True)


if __name__ == "__main__":
    main()
