"""Verify each usable driver's drive date, start hour and outside temperature.

exp11 asks whether drivers with similar trip conditions are confused more
often, so the conditions must be right first. Dates are read from the RAW files
using `canloggerTime`, the project's bridge clock (local time, shared with the
CAN timestamps), and cross-checked against `gpsTime` (satellite UTC), the only
clock independent of the logger.

Writes outputs/reports/drive_dates.md and outputs/reports/drive_dates.csv.

Run from repo root:
    python -m QC.verify_drive_dates
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from QC.verify_clock_semantics import filename_to_driver_id
from src.config import DATA_RAW, EXCLUDE_DRIVERS, OUT_REPORTS

LOCAL_ZONE = "America/Denver"
AMBIENT_COL = "171 Ambient Air Temperature"
COLUMNS = ["gpsTime", "canloggerTime", AMBIENT_COL]
MAX_CLOCK_GAP_MIN = 5.0
PLAUSIBLE_C = (-10.0, 50.0)     # Fort Collins, late April to early September
CSV_PATH = OUT_REPORTS / "drive_dates.csv"
MD_PATH = OUT_REPORTS / "drive_dates.md"


def read_conditions(path: Path) -> dict:
    """Read one driver's drive date, start hour and outside temperature.

    Args:
        path: raw CSV file of one driver.

    Returns:
        Dict with both clocks' dates, start hour, duration, temperature and
        the gap between the two clocks in minutes.
    """
    raw = pd.read_csv(path, usecols=COLUMNS, low_memory=False)
    logger = raw["canloggerTime"].dropna()
    gps = raw["gpsTime"].dropna()
    gps = gps[gps > 0]
    ambient = raw[AMBIENT_COL].dropna()
    # The logger stores local wall-clock time as if it were UTC.
    start, end = (pd.to_datetime(t, unit="s")
                  for t in (logger.min(), logger.max()))
    gps_start = (pd.to_datetime(gps.min(), unit="s", utc=True)
                 .tz_convert(LOCAL_ZONE).tz_localize(None))
    return {"driver": filename_to_driver_id(path.stem),
            "date": start.date().isoformat(),
            "end_date": end.date().isoformat(),
            "gps_date": gps_start.date().isoformat(),
            "start_hour": start.hour + start.minute / 60 + start.second / 3600,
            "duration_min": (end - start).total_seconds() / 60,
            "clock_gap_min": (gps_start - start).total_seconds() / 60,
            "ambient_median_c": float(ambient.median()),
            "ambient_min_c": float(ambient.min()),
            "ambient_max_c": float(ambient.max()),
            "ambient_readings": len(ambient)}


def flag(row: pd.Series) -> str:
    """Flag a driver whose date or temperature cannot be trusted.

    Args:
        row: one row of the conditions table.

    Returns:
        🟢 if every check passes, otherwise 🔴.
    """
    dates_agree = row["date"] == row["gps_date"] == row["end_date"]
    clocks_agree = abs(row["clock_gap_min"]) <= MAX_CLOCK_GAP_MIN
    plausible = PLAUSIBLE_C[0] <= row["ambient_median_c"] <= PLAUSIBLE_C[1]
    return "🟢" if dates_agree and clocks_agree and plausible else "🔴"


def write_report(table: pd.DataFrame) -> None:
    """Write the flagged per-driver table, violations first.

    Args:
        table: conditions of every usable driver, with a `flag` column.
    """
    per_day = table["date"].value_counts()
    failures = table[table["flag"] == "🔴"]
    lines = [
        "# Drive dates, verified from the raw files", "",
        f"{len(table)} usable drivers. Date and hour from `canloggerTime` "
        "(the bridge clock, local time), cross-checked against `gpsTime` "
        f"(satellite UTC, converted to {LOCAL_ZONE}). Temperature is SPN 171, median over the drive.", "",
        "## Violations", "",
        ", ".join(failures["driver"]) if len(failures) else "🟢 None.", "",
        "## Shared days", "",
        f"- Different drive days: {len(per_day)}",
        f"- Days by number of drivers: "
        f"{per_day.value_counts().sort_index().to_dict()}",
        f"- Same-day pairs: {int((per_day * (per_day - 1) / 2).sum())}", "",
        "## Per driver", "",
        "| | Driver | Date (logger) | Date (GPS) | Start | Minutes | "
        "Clock gap (min) | Median °C | Range °C |",
        "|---|---|---|---|--:|--:|--:|--:|---|"]
    for _, r in table.iterrows():
        hour = int(r["start_hour"])
        minute = int((r["start_hour"] - hour) * 60)
        lines.append(
            f"| {r['flag']} | {r['driver']} | {r['date']} | {r['gps_date']} "
            f"| {hour:02d}:{minute:02d} | {r['duration_min']:.0f} | "
            f"{r['clock_gap_min']:.2f} | {r['ambient_median_c']:.1f} | "
            f"{r['ambient_min_c']:.1f} to {r['ambient_max_c']:.1f} |")
    MD_PATH.write_text("\n".join(lines) + "\n")


def main() -> None:
    """Read every usable driver, flag problems and write the report."""
    rows = []
    for path in sorted(DATA_RAW.glob("G*_Subject*.csv")):
        if filename_to_driver_id(path.stem) in EXCLUDE_DRIVERS:
            continue
        rows.append(read_conditions(path))
    table = pd.DataFrame(rows).sort_values(["date", "start_hour"])
    table["flag"] = table.apply(flag, axis=1)
    table.to_csv(CSV_PATH, index=False)
    write_report(table)
    print(f"wrote {MD_PATH} and {CSV_PATH}")


if __name__ == "__main__":
    main()
