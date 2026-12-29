"""Compare a rebuilt data directory against a backup of the previous one.

Re-running a stage that overwrites data is only safe if we can show the output
is equivalent. This compares file lists, shapes and column sets for every
driver, and full values for a sample, then prints a verdict.

    python scripts/verify_rebuild.py data/_backup_processed_data_20261012 data/processed_data
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

SAMPLE_FILES = 3          # how many drivers to compare value-by-value
FLOAT_TOLERANCE = 1e-9


def file_sets(old: Path, new: Path) -> tuple[set[str], set[str]]:
    """Driver CSV names in each directory."""
    return ({p.name for p in old.glob("G*_Subject*.csv")},
            {p.name for p in new.glob("G*_Subject*.csv")})


def compare_shapes(old: Path, new: Path, names: list[str]) -> list[str]:
    """Compare row counts and column sets for every driver.

    Args:
        old: backup directory.
        new: rebuilt directory.
        names: driver file names present in both.

    Returns:
        Human-readable differences; empty if identical.
    """
    problems = []
    for name in names:
        old_cols = pd.read_csv(old / name, nrows=0).columns.tolist()
        new_cols = pd.read_csv(new / name, nrows=0).columns.tolist()
        if old_cols != new_cols:
            missing = set(old_cols) - set(new_cols)
            added = set(new_cols) - set(old_cols)
            detail = []
            if missing:
                detail.append(f"missing {sorted(missing)[:4]}")
            if added:
                detail.append(f"added {sorted(added)[:4]}")
            if not detail:
                detail.append("same columns, different order")
            problems.append(f"{name}: columns differ — {'; '.join(detail)}")
            continue
        old_rows = sum(1 for _ in open(old / name)) - 1
        new_rows = sum(1 for _ in open(new / name)) - 1
        if old_rows != new_rows:
            problems.append(f"{name}: {old_rows} rows before, {new_rows} after")
    return problems


def compare_values(old: Path, new: Path, names: list[str]) -> list[str]:
    """Compare full numeric contents for a sample of drivers.

    Args:
        old: backup directory.
        new: rebuilt directory.
        names: driver file names to compare in full.

    Returns:
        Human-readable differences; empty if identical within tolerance.
    """
    problems = []
    for name in names:
        before = pd.read_csv(old / name, low_memory=False)
        after = pd.read_csv(new / name, low_memory=False)
        if before.shape != after.shape:
            problems.append(f"{name}: shape {before.shape} vs {after.shape}")
            continue
        for column in before.columns:
            left, right = before[column], after[column]
            if pd.api.types.is_numeric_dtype(left) and pd.api.types.is_numeric_dtype(right):
                both_nan = left.isna() & right.isna()
                diff = np.abs(left.fillna(0) - right.fillna(0))
                if not ((diff <= FLOAT_TOLERANCE) | both_nan).all():
                    worst = float(diff.max())
                    problems.append(f"{name}.{column}: max difference {worst:.6g}")
            elif not left.equals(right):
                problems.append(f"{name}.{column}: non-numeric values differ")
    return problems


def main() -> int:
    """Compare two directories and report a verdict."""
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    old, new = Path(sys.argv[1]), Path(sys.argv[2])
    if not old.is_dir() or not new.is_dir():
        print(f"not a directory: {old if not old.is_dir() else new}")
        return 2

    old_names, new_names = file_sets(old, new)
    print(f"files: {len(old_names)} before, {len(new_names)} after")
    problems = []
    if old_names - new_names:
        problems.append(f"missing after rebuild: {sorted(old_names - new_names)}")
    if new_names - old_names:
        problems.append(f"new after rebuild: {sorted(new_names - old_names)}")

    shared = sorted(old_names & new_names)
    print(f"comparing shapes and columns for {len(shared)} drivers…")
    problems += compare_shapes(old, new, shared)

    sample = shared[:SAMPLE_FILES]
    print(f"comparing full values for {len(sample)}: {', '.join(sample)}…")
    problems += compare_values(old, new, sample)

    if problems:
        print(f"\nDIFFERENCES ({len(problems)}):")
        for problem in problems[:25]:
            print(f"  - {problem}")
        if len(problems) > 25:
            print(f"  … and {len(problems) - 25} more")
        return 1
    print("\nIDENTICAL: same files, same shapes, same columns, same values in the sample.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
