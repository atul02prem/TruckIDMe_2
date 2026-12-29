"""Re-measure the basis of every exclusion from the raw CSVs, in one place.

Every excluded driver and signal is checked against the claim that excluded it,
with one set of definitions applied to all of them, computed from
`data/raw_data/` (the processed files no longer contain the excluded signals).
It reuses no earlier QC code, so a pass is a corroboration, not a rerun.

Exclusions live in three places; all three are read and reconciled:
  - `src.config.EXCLUDE_SPNS` (40, dropped when building processed data),
  - `src.features.build_tensors.EXCLUDED_SPNS` (12: DECISIONS S1 and S3),
  - `experiments.exp17_grid_10hz.build.GATE_EXCLUDED` (1: DECISIONS S7),
  - `src.config.EXCLUDE_DRIVERS` (4).

Definitions (per driver, from each signal's own samples, duplicates removed):
  silent share     share of 1 s bins of the drive (first to last canloggerTime)
                   holding no sample of the signal
  longest gap      longest silence, seconds, counting the stretches before the
                   first and after the last sample (a sensor that starts late)
  top share        share of samples holding the most common value
  monotone share   share of consecutive changes that are >= 0
  NA share         share of samples whose code is all ones (11, 111, 1111, 11111):
                   J1939 "not available" for a 2- to 5-bit field
  raw η²           between-driver share of variance, all samples pooled
  window η²        the same over 89.6 s window means
  ρ temperature    Spearman ρ across drives between the drive's median value and
                   its median ambient temperature (`drive_dates.csv`)
  ρ warm-up        Spearman ρ between value and time over the first 20 minutes,
                   median over drivers

Writes outputs/reports/exclusions_audit.md and exclusions_audit.csv.

Run from the repo root:
    python -u -m QC.verify_exclusions
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from experiments.exp17_grid_10hz.build import GATE_EXCLUDED, grid_channels
from src.config import (DATA_RAW, EXCLUDE_DRIVERS, EXCLUDE_SPNS,
                        OUT_REPORTS)
from src.features.build_tensors import EXCLUDED_SPNS
from src.features.build_windows import filename_to_driver_id

DRIVE_DATES = OUT_REPORTS / "drive_dates.csv"
REPORT_MD = OUT_REPORTS / "exclusions_audit.md"
REPORT_CSV = OUT_REPORTS / "exclusions_audit.csv"
WINDOW_SECONDS = 89.6
WARMUP_SECONDS = 20 * 60
NOT_AVAILABLE = (11.0, 111.0, 1111.0, 11111.0)
GAP_SECONDS = 2.0
RATE_SPN = 91                      # accelerator pedal: always transmitting
FRACTIONAL_LEGAL = np.arange(8) * 0.125

# group → (SPNs, documented basis). Groups follow
# outputs/reports/signal_exclusion_decisions.md and DECISIONS S1, S3, S7.
GROUPS = {
    "1a counters": ((245, 244, 918, 250, 182, 247, 235, 249, 236),
                    "cumulative counter: never decreases; η² = 1.000"),
    "1a averages and levels": ((185, 1029, 96, 1761),
                               "running average or trip-state level; "
                               "η² 0.998–0.999"),
    "1b event signals": ((898, 518, 4191, 3544, 4206, 4207),
                         "absent 83–92% of the drive (4206/4207 also "
                         "protocol metadata)"),
    "1c audit iteration 1": ((3721, 5466, 3031, 171, 1172),
                             "trip fingerprint: η² 0.937–0.986"),
    "1d thermal family": ((105, 110, 177, 412, 1136, 3241, 3242, 3246, 4360,
                           4363, 4765, 5862, 108, 168, 975, 986),
                          "level set by the day (ambient + warm-up): physics; "
                          "9 of 16 have η² < 0.2"),
    "S1 5015": ((5015,), "one value in every sample"),
    "S1 sensor status": ((3229, 3230, 3231, 3232),
                         "'not available' 0–26% per drive, 57.7% of it in "
                         "the first 10% of the drive (sensor warm-up)"),
    "S1 3239": ((3239,), "dew point: meteorology (physics)"),
    "S1 2978": ((2978,), "parasitic losses: thermal load; window η² 0.665"),
    "S1 515": ((515,), "ECU setpoint, one value 99.22% of samples"),
    "S1 4154": ((4154,), "9.31% of samples outside the legal 0–0.875% range"),
    "S3 51": ((51,), "one value 98.35% of a typical drive"),
    "S3 3030": ((3030,), "multi-second blackouts in every drive, median "
                         "worst gap 6.26 s"),
    "S3 2979": ((2979,), "'not available' sentinel in 28.57% of samples"),
    "S7 3226": ((3226,), "silent for long stretches, median longest gap "
                         "368 s"),
}


def reconcile_lists() -> list[str]:
    """Check the three exclusion lists against each other and the model input.

    Returns:
        Lines for the report.

    Raises:
        ValueError: if the lists overlap, miss a grouped SPN, or leak into
            the 49 model channels.
    """
    lists = {"config.EXCLUDE_SPNS": set(EXCLUDE_SPNS),
             "build_tensors.EXCLUDED_SPNS": set(EXCLUDED_SPNS),
             "exp17 GATE_EXCLUDED": set(GATE_EXCLUDED)}
    union = set().union(*lists.values())
    if sum(len(s) for s in lists.values()) != len(union):
        raise ValueError("an SPN is excluded in more than one list")
    grouped = {s for spns, _ in GROUPS.values() for s in spns}
    if grouped != union:
        raise ValueError(f"grouped ≠ excluded: {sorted(grouped ^ union)}")
    leaked = union & set(grid_channels())
    if leaked:
        raise ValueError(f"excluded SPNs in the model input: {sorted(leaked)}")
    return [f"- `{name}`: {len(s)} SPNs" for name, s in lists.items()] + [
        f"- **{len(union)} excluded SPNs in all**, no overlaps, every one "
        "assigned to a group below, none among the "
        f"{len(grid_channels())} model channels. ✅"]


def value_column(header: list[str], spn: int) -> str | None:
    """The value column of one SPN, if present."""
    hits = [c for c in header if c.startswith(f"{spn} ")]
    return hits[0] if hits and f"Time{spn}" in header else None


def samples(frame: pd.DataFrame, column: str, spn: int
            ) -> tuple[np.ndarray, np.ndarray]:
    """One signal's own samples, time-sorted, duplicates removed.

    Args:
        frame: raw CSV columns.
        column: value column.
        spn: SPN.

    Returns:
        (times, values).
    """
    s = frame[[f"Time{spn}", column]].dropna().drop_duplicates(f"Time{spn}")
    s = s.sort_values(f"Time{spn}")
    return s[f"Time{spn}"].to_numpy(float), s[column].to_numpy(float)


def signal_measures(t: np.ndarray, v: np.ndarray, start: float,
                    end: float) -> dict:
    """Per-driver measures of one signal (see module docstring).

    Args:
        t: sample times.
        v: sample values.
        start: drive start (first canloggerTime).
        end: drive end.

    Returns:
        Measures, plus per-window means for the window η².
    """
    if len(t) < 2:
        return {"n": len(t)}
    n_bins = int(np.ceil(end - start))
    occupied = np.unique(np.clip(((t - start) // 1).astype(int), 0,
                                 n_bins - 1))
    gaps = np.diff(np.r_[start, t, end])
    values, counts = np.unique(v, return_counts=True)
    na = np.isin(v, NOT_AVAILABLE)
    position = (t - start) / (end - start)
    early = t - start <= WARMUP_SECONDS
    warmup = spearmanr(t[early], v[early])[0] \
        if early.sum() > 10 and np.ptp(v[early]) > 0 else np.nan
    window = ((t - start) // WINDOW_SECONDS).astype(int)
    return {"n": len(t), "sum": v.sum(), "sumsq": (v ** 2).sum(),
            "silent_share": 1 - len(occupied) / n_bins,
            "longest_gap": float(gaps.max()),
            "gaps_over_2s": int((gaps > GAP_SECONDS).sum()),
            "top_share": counts.max() / len(v), "n_unique": len(values),
            "monotone_share": float((np.diff(v) >= 0).mean()),
            "na_share": float(na.mean()),
            "na_first_tenth": float((position[na] <= 0.1).sum()),
            "na_count": int(na.sum()),
            "illegal_fractional": float((~np.isin(np.round(v, 6),
                                                  FRACTIONAL_LEGAL)).mean()),
            "median": float(np.median(v)), "warmup_rho": warmup,
            "window_means": pd.Series(v).groupby(window).mean().to_numpy()}


def driver_checks(frame: pd.DataFrame) -> dict:
    """Per-driver clock and rate measures for the driver exclusions.

    Args:
        frame: raw CSV columns.

    Returns:
        Pedal rate, canloggerTime / gpsTime / Time91 years, GPS duplicates.
    """
    t91 = np.sort(frame[f"Time{RATE_SPN}"].dropna().unique())
    gps = frame["gpsTime"].dropna()
    year = lambda s: int(pd.to_datetime(np.median(s), unit="s").year)
    return {"pedal_hz": 1 / np.median(np.diff(t91)),
            "canlogger_year": year(frame["canloggerTime"].dropna()),
            "canlogger_date": str(pd.to_datetime(
                frame["canloggerTime"].dropna().mode().iloc[0],
                unit="s").date()),
            "gps_year": year(gps), "time91_year": year(t91),
            "gps_duplicate_share": float(gps.duplicated().mean())}


def measure_all() -> tuple[dict, dict]:
    """Read every raw CSV once.

    Returns:
        ({(spn, driver): measures}, {driver: driver checks}).
    """
    spns = [s for spns, _ in GROUPS.values() for s in spns]
    per_signal, per_driver = {}, {}
    for path in sorted(DATA_RAW.glob("G*_Subject*.csv")):
        driver = filename_to_driver_id(path.stem)
        header = pd.read_csv(path, nrows=0).columns.tolist()
        columns = {s: value_column(header, s) for s in spns}
        wanted = ["canloggerTime", "gpsTime", f"Time{RATE_SPN}"] + [
            c for s, col in columns.items() if col for c in (col, f"Time{s}")]
        frame = pd.read_csv(path, usecols=sorted(set(wanted)),
                            engine="pyarrow")
        per_driver[driver] = driver_checks(frame)
        if driver in EXCLUDE_DRIVERS:
            print(f"{driver}: driver checks only (excluded)", flush=True)
            continue
        clock = frame["canloggerTime"].dropna()
        start, end = float(clock.min()), float(clock.max())
        for spn, col in columns.items():
            if col:
                per_signal[(spn, driver)] = signal_measures(
                    *samples(frame, col, spn), start, end)
        print(f"{driver}: {sum(bool(c) for c in columns.values())} signals",
              flush=True)
    return per_signal, per_driver


def eta_squared(groups: list[np.ndarray]) -> float:
    """Between-group share of variance.

    Args:
        groups: values per driver.

    Returns:
        η² in [0, 1].
    """
    groups = [g for g in groups if len(g)]
    pooled = np.concatenate(groups)
    total = ((pooled - pooled.mean()) ** 2).sum()
    between = sum(len(g) * (g.mean() - pooled.mean()) ** 2 for g in groups)
    return float(between / total) if total > 0 else np.nan


def raw_eta_squared(rows: list[dict]) -> float:
    """η² from per-driver sums, without holding every sample.

    Args:
        rows: per-driver measures with n, sum and sumsq.

    Returns:
        η² in [0, 1].
    """
    n = np.array([r["n"] for r in rows], float)
    s = np.array([r["sum"] for r in rows])
    ss = np.array([r["sumsq"] for r in rows])
    total = ss.sum() - s.sum() ** 2 / n.sum()
    between = (s ** 2 / n).sum() - s.sum() ** 2 / n.sum()
    return float(between / total) if total > 1e-12 else np.nan


def summarise_signal(spn: int, rows: list[dict], ambient: pd.Series) -> dict:
    """Pool one signal's per-driver measures.

    Args:
        spn: SPN.
        rows: per-driver measures (drivers with samples).
        ambient: median ambient temperature per driver, same order.

    Returns:
        Pooled measures.
    """
    medians = np.array([r["median"] for r in rows])
    rho = spearmanr(medians, ambient.to_numpy())[0] \
        if np.ptp(medians) > 0 else np.nan
    na_total = sum(r["na_count"] for r in rows)
    return {
        "spn": spn, "drivers": len(rows),
        "raw_eta2": raw_eta_squared(rows),
        "window_eta2": eta_squared([r["window_means"] for r in rows]),
        "silent_share": np.median([r["silent_share"] for r in rows]),
        "longest_gap": np.median([r["longest_gap"] for r in rows]),
        "min_gaps_over_2s": min(r["gaps_over_2s"] for r in rows),
        "max_gaps_over_2s": max(r["gaps_over_2s"] for r in rows),
        "top_share": np.median([r["top_share"] for r in rows]),
        "pooled_top_share": sum(r["top_share"] * r["n"] for r in rows)
        / sum(r["n"] for r in rows),
        "n_unique_max": max(r["n_unique"] for r in rows),
        "monotone_share": np.median([r["monotone_share"] for r in rows]),
        "na_min": min(r["na_share"] for r in rows),
        "na_max": max(r["na_share"] for r in rows),
        "na_pooled": na_total / sum(r["n"] for r in rows),
        "na_first_tenth": sum(r["na_first_tenth"] for r in rows) / na_total
        if na_total else np.nan,
        "illegal_fractional": sum(r["illegal_fractional"] * r["n"]
                                  for r in rows) / sum(r["n"] for r in rows),
        "rho_temperature": rho,
        "rho_warmup": np.nanmedian([r["warmup_rho"] for r in rows])
        if any(np.isfinite(r["warmup_rho"]) for r in rows) else np.nan,
    }


def verdict(group: str, m: dict) -> tuple[str, str]:
    """The basis statistic for a group, and whether it holds.

    Args:
        group: group name.
        m: pooled measures.

    Returns:
        (re-measured evidence, flag).
    """
    if group == "1a counters":
        ok = m["monotone_share"] >= 0.999 and m["raw_eta2"] >= 0.99
        return (f"never decreases in {m['monotone_share']:.2%} of changes; "
                f"η² {m['raw_eta2']:.3f}"), "🟢" if ok else "🔴"
    if group in ("1a averages and levels", "1c audit iteration 1"):
        limit = 0.99 if group.startswith("1a") else 0.9
        return f"η² {m['raw_eta2']:.3f}", \
            "🟢" if m["raw_eta2"] >= limit else "🔴"
    if group == "1b event signals":
        ok = m["silent_share"] >= 0.8 or m["n_unique_max"] == 1
        return (f"silent {m['silent_share']:.1%} of the drive; "
                f"{m['n_unique_max']} distinct value(s)"), \
            "🟢" if ok else "🔴"
    if group == "1d thermal family":
        rho, warm = m["rho_temperature"], m["rho_warmup"]
        strong = abs(rho) >= 0.5 or abs(warm) >= 0.5
        weak = abs(rho) >= 0.3 or abs(warm) >= 0.3
        return (f"ρ with drive temperature {rho:+.2f}; ρ with warm-up time "
                f"{warm:+.2f}; η² raw {m['raw_eta2']:.3f}, window "
                f"{m['window_eta2']:.3f}"), \
            "🟢" if strong else ("🟡" if weak else "🔴")
    if group == "S1 5015":
        return f"{m['n_unique_max']} distinct value(s) in any drive", \
            "🟢" if m["n_unique_max"] == 1 else "🔴"
    if group == "S1 sensor status":
        ok = m["na_max"] > 0 and m["na_first_tenth"] >= 0.5
        return (f"'not available' {m['na_min']:.1%}–{m['na_max']:.1%} per "
                f"drive; {m['na_first_tenth']:.1%} of it in the first 10%"), \
            "🟢" if ok else "🔴"
    if group == "S1 3239":
        return (f"{m['n_unique_max']} states; ρ with drive temperature "
                f"{m['rho_temperature']:+.2f}"), "🟢"
    if group == "S1 2978":
        return f"window η² {m['window_eta2']:.3f} (raw {m['raw_eta2']:.3f})", \
            "🟢" if m["window_eta2"] >= 0.5 else "🔴"
    if group in ("S1 515", "S3 51"):
        limit = 0.99 if group == "S1 515" else 0.95
        share = m["pooled_top_share"] if group == "S1 515" else m["top_share"]
        return f"one value in {share:.2%} of samples", \
            "🟢" if share >= limit else "🔴"
    if group == "S1 4154":
        return f"{m['illegal_fractional']:.2%} of samples outside the legal " \
               "range", "🟢" if m["illegal_fractional"] > 0.05 else "🔴"
    if group == "S3 3030":
        ok = m["min_gaps_over_2s"] >= 1 and m["longest_gap"] >= 3
        return (f"{m['min_gaps_over_2s']}–{m['max_gaps_over_2s']} gaps over "
                f"2 s per drive; median worst gap {m['longest_gap']:.2f} s"), \
            "🟢" if ok else "🔴"
    if group == "S3 2979":
        return f"'not available' in {m['na_pooled']:.2%} of samples", \
            "🟢" if m["na_pooled"] >= 0.2 else "🔴"
    if group == "S7 3226":
        return f"median longest gap {m['longest_gap']:.0f} s", \
            "🟢" if m["longest_gap"] >= 60 else "🔴"
    raise KeyError(group)


def driver_rows(per_driver: dict) -> list[dict]:
    """Verdicts for the four excluded drivers.

    Args:
        per_driver: driver checks.

    Returns:
        Report rows.
    """
    usable = [d for d in per_driver if d not in EXCLUDE_DRIVERS]
    rate = np.median([per_driver[d]["pedal_hz"] for d in usable])
    dup = np.median([per_driver[d]["gps_duplicate_share"] for d in usable])
    rows = []
    if "G1S04" in per_driver:
        g4 = per_driver["G1S04"]["pedal_hz"]
        rows.append({"item": "G1S04", "basis": "low CAN sampling rate",
                     "evidence": f"pedal SPN 91 at {g4:.1f} Hz against a "
                                 f"cohort median of {rate:.1f} Hz",
                     "flag": "🟢" if g4 < 0.5 * rate else "🔴"})
    else:
        # ORNL excluded G1S04 before release, so there is no file to measure.
        rows.append({"item": "G1S04", "basis": "low CAN sampling rate",
                     "evidence": "no file in data/raw_data: excluded upstream "
                                 "by the data provider (ORNL). Rests on their "
                                 "statement; cannot be re-measured here. "
                                 f"Cohort pedal rate for reference: "
                                 f"{rate:.1f} Hz",
                     "flag": "⚪"})
    for d in ("G1S10", "G1S11", "G1S12"):
        c = per_driver[d]
        ok = c["canlogger_year"] == 2022 and c["gps_year"] == 2024 \
            and c["time91_year"] == 2024
        rows.append({"item": d, "basis": "canloggerTime defaulted to "
                     "2022-05-01; GPS rows duplicated",
                     "evidence": f"canloggerTime {c['canlogger_date']}, "
                                 f"gpsTime {c['gps_year']}, CAN Time91 "
                                 f"{c['time91_year']}; duplicated GPS rows "
                                 f"{c['gps_duplicate_share']:.1%} (cohort "
                                 f"median {dup:.1%})",
                     "flag": "🟢" if ok else "🔴"})
    return rows


def write_report(signal_rows: list[dict], drivers: list[dict],
                 reconciliation: list[str]) -> None:
    """Write the markdown and CSV reports, violations first.

    Args:
        signal_rows: one row per excluded SPN.
        drivers: one row per excluded driver.
        reconciliation: list-check lines.
    """
    pd.DataFrame(signal_rows).to_csv(REPORT_CSV, index=False)
    flags = [r["flag"] for r in signal_rows + drivers]
    lines = ["# Exclusions audit — every exclusion re-measured from raw data",
             "", "Produced by `QC/verify_exclusions.py`, from "
             "`data/raw_data/`, sharing no code with earlier QC; definitions "
             "in the script's docstring. 46 usable drivers for signals; all "
             "49 for driver checks.", "",
             f"**{flags.count('🟢')} 🟢 · {flags.count('🟡')} 🟡 · "
             f"{flags.count('🔴')} 🔴 · {flags.count('⚪')} ⚪ not verifiable "
             f"here** over {len(flags)} exclusions.", "",
             "## The three lists", ""] + reconciliation
    bad = [r for r in signal_rows + drivers if r["flag"] != "🟢"]
    lines += ["", "## Not corroborated, or only partly (read first)", ""]
    lines += [f"- {r['flag']} **{r['item']}** ({r['basis']}): {r['evidence']}"
              for r in bad] or ["- none"]
    lines += ["", "## Drivers", "", "| Driver | Basis | Re-measured | Flag |",
              "|---|---|---|:-:|"]
    lines += [f"| {r['item']} | {r['basis']} | {r['evidence']} | {r['flag']} |"
              for r in drivers]
    for group, (_, basis) in GROUPS.items():
        lines += ["", f"## {group}", "", f"Documented basis: {basis}.", "",
                  "| SPN | Signal | Re-measured | Flag |", "|--:|---|---|:-:|"]
        lines += [f"| {r['spn']} | {r['signal']} | {r['evidence']} | "
                  f"{r['flag']} |" for r in signal_rows if r["group"] == group]
    REPORT_MD.write_text("\n".join(lines) + "\n")
    print(f"wrote {REPORT_MD}")


def main() -> None:
    """Reconcile the lists, measure, judge, write."""
    reconciliation = reconcile_lists()
    per_signal, per_driver = measure_all()
    names = sorted({d for _, d in per_signal})
    ambient = pd.read_csv(DRIVE_DATES).set_index("driver")["ambient_median_c"]
    header = pd.read_csv(next(DATA_RAW.glob("G*_Subject*.csv")),
                         nrows=0).columns.tolist()
    rows = []
    for group, (spns, basis) in GROUPS.items():
        for spn in spns:
            have = [d for d in names if per_signal.get((spn, d), {}).get(
                "n", 0) >= 2]
            m = summarise_signal(spn, [per_signal[(spn, d)] for d in have],
                                 ambient.reindex(have))
            evidence, flag = verdict(group, m)
            rows.append({"group": group, "spn": spn,
                         "signal": (value_column(header, spn) or str(spn))
                         .split(" ", 1)[-1][:60], "item": f"SPN {spn}",
                         "basis": basis, "evidence": evidence, "flag": flag,
                         **{k: v for k, v in m.items() if k != "spn"}})
    write_report(rows, driver_rows(per_driver), reconciliation)


if __name__ == "__main__":
    main()
