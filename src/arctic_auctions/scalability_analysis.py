"""Summarise observed runtime and failure counts from the scalability CSV."""

from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray


@dataclass(frozen=True)
class RuntimeSummary:
    buyers: int
    goods: int
    attempts: int
    successful: int
    solver_failures: int
    invalid_equilibria: int
    median_seconds: float | None
    iqr_seconds: float | None

    @property
    def failures(self) -> int:
        return self.attempts - self.successful


def summarize_runs(rows: Iterable[Mapping[str, str]]) -> list[RuntimeSummary]:
    """Use optimal, independently validated runs for medians and IQRs."""
    grouped = defaultdict(list)
    for row in rows:
        grouped[int(row["buyers"]), int(row["goods"])].append(row)

    summaries = []
    for (buyers, goods), runs in sorted(grouped.items()):
        times = []
        for run in runs:
            if run["outcome"] == "success" and run["equilibrium_valid"] == "True":
                runtime = float(run["runtime_seconds"])
                if not np.isfinite(runtime) or runtime < 0:
                    raise ValueError("a successful run must have a finite nonnegative runtime")
                times.append(runtime)
        median, iqr = None, None
        if times:
            median = float(np.median(times))
        if len(times) >= 2:
            q1, q3 = np.percentile(times, [25, 75])
            iqr = float(q3 - q1)
        summaries.append(RuntimeSummary(
            buyers=buyers, goods=goods, attempts=len(runs), successful=len(times),
            solver_failures=sum(run["outcome"] == "solver_failure" for run in runs),
            invalid_equilibria=sum(run["outcome"] == "invalid_equilibrium" for run in runs),
            median_seconds=median, iqr_seconds=iqr,
        ))
    return summaries


def runtime_grid(
    summaries: Sequence[RuntimeSummary],
) -> tuple[list[int], list[int], NDArray[np.float64]]:
    """Return buyers on X, goods on Y, and NaN for cells without a valid median."""
    buyers = sorted({row.buyers for row in summaries})
    goods = sorted({row.goods for row in summaries})
    medians = {
        (row.buyers, row.goods): row.median_seconds
        for row in summaries if row.median_seconds is not None
    }
    z = np.array([[medians.get((b, g), np.nan) for b in buyers] for g in goods])
    return buyers, goods, z.reshape(len(goods), len(buyers))
