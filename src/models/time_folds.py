"""The design_space_v3 evaluation protocol: nested time folds within each drive.

Outer: each driver's windows, in time order, cut into 4 quarters; each quarter is
the test set once, with one window removed on each side. Inner: the remaining
windows cut into 3 blocks in time order; each is the inner test once, with one
window removed on each side. Every choice in Stages 1-5 is made on inner folds;
outer test quarters are only read for the final results.

Gap of one window confirmed by exp18.
"""
from __future__ import annotations

from typing import Callable

import numpy as np

OUTER_FOLDS = 4
INNER_FOLDS = 3
GAP = 1
MARGIN = 0.02            # adoption: at least 2 points on the inner average
FOLDS_NEEDED = 8         # and better in at least 8 of the 12 inner folds


def blocks(n: int, k: int) -> list[np.ndarray]:
    """Cut positions 0..n-1 into k contiguous, nearly equal blocks.

    Args:
        n: number of positions.
        k: number of blocks.

    Returns:
        Positions of each block.
    """
    edges = np.linspace(0, n, k + 1).round().astype(int)
    return [np.arange(edges[i], edges[i + 1]) for i in range(k)]


def remove_near(rest: np.ndarray, test: np.ndarray, gap: int) -> np.ndarray:
    """Drop positions within `gap` of any test position.

    Args:
        rest: candidate training positions.
        test: test positions.
        gap: windows to remove on each side.

    Returns:
        Training positions.
    """
    distance = np.min(np.abs(rest[:, None] - test[None, :]), axis=1)
    return rest[distance > gap]


def outer_split(n: int, outer: int) -> tuple[np.ndarray, np.ndarray]:
    """Outer training and test positions of one drive.

    Args:
        n: windows in the drive.
        outer: test quarter, 0-3.

    Returns:
        (training positions, test positions).
    """
    test = blocks(n, OUTER_FOLDS)[outer]
    return remove_near(np.setdiff1d(np.arange(n), test), test, GAP), test


def inner_split(n: int, outer: int, inner: int) -> tuple[np.ndarray,
                                                         np.ndarray]:
    """Inner training and test positions, inside the outer training data.

    Args:
        n: windows in the drive.
        outer: outer test quarter, never returned.
        inner: inner block, 0-2.

    Returns:
        (training positions, inner test positions).
    """
    usable, _ = outer_split(n, outer)
    test = usable[blocks(len(usable), INNER_FOLDS)[inner]]
    return remove_near(np.setdiff1d(usable, test), test, GAP), test


def fold_rows(drivers: np.ndarray, positions: np.ndarray, splitter
              ) -> tuple[np.ndarray, np.ndarray]:
    """Apply a per-drive split to every driver.

    Args:
        drivers: driver id per window.
        positions: window position within its drive.
        splitter: maps a drive's window count to (train, test) positions.

    Returns:
        (training rows, test rows) into the window arrays.
    """
    train, test = [], []
    for driver in np.unique(drivers):
        rows = np.flatnonzero(drivers == driver)
        order = rows[np.argsort(positions[rows])]
        a, b = splitter(len(order))
        train.append(order[a])
        test.append(order[b])
    return np.concatenate(train), np.concatenate(test)


def inner_scores(score: Callable[[np.ndarray, np.ndarray], float],
                 drivers: np.ndarray, positions: np.ndarray) -> np.ndarray:
    """A score on each of the 12 inner folds.

    Args:
        score: maps (training rows, test rows) to a number.
        drivers: driver id per window.
        positions: window position within its drive.

    Returns:
        Score per fold, outer-major order.
    """
    return np.array([score(*fold_rows(drivers, positions,
                                      lambda n, o=o, i=i: inner_split(n, o, i)))
                     for o in range(OUTER_FOLDS) for i in range(INNER_FOLDS)])


def adopt(candidate: np.ndarray, current: np.ndarray) -> bool:
    """The design's adoption rule.

    Args:
        candidate: inner-fold scores of the new option.
        current: inner-fold scores of the option it would replace.

    Returns:
        True if the candidate is at least MARGIN better on average and better
        in at least FOLDS_NEEDED folds.
    """
    gain = candidate - current
    return bool(gain.mean() >= MARGIN and (gain > 0).sum() >= FOLDS_NEEDED)
