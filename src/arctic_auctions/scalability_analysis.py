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
    skipped: int
    timeouts: int
    independently_valid: int
    median_build_seconds: float | None
    median_work: float | None
    worst_residual: float | None

    @property
    def failures(self) -> int:
        return self.attempts - self.successful

    @property
    def failure_rate(self) -> float | None:
        return self.failures / self.attempts if self.attempts else None

    @property
    def timeout_rate(self) -> float | None:
        return self.timeouts / self.attempts if self.attempts else None

    @property
    def solver_failure_rate(self) -> float | None:
        return self.solver_failures / self.attempts if self.attempts else None

    @property
    def validation_rate(self) -> float | None:
        return self.independently_valid / self.attempts if self.attempts else None


def _measured(rows: Iterable[Mapping[str, str]], field: str) -> list[float]:
    values = [float(row[field]) for row in rows if row.get(field)]
    return [v for v in values if np.isfinite(v) and v >= 0]


def _median(values: list[float]) -> float | None:
    return float(np.median(values)) if values else None


def summarize_runs(rows: Iterable[Mapping[str, str]]) -> list[RuntimeSummary]:
    """Use optimal, independently validated runs for medians and IQRs."""
    grouped = defaultdict(list)
    for row in rows:
        grouped[int(row["buyers"]), int(row["goods"])].append(row)

    summaries = []
    for (buyers, goods), runs in sorted(grouped.items()):
        attempted = [run for run in runs if run["outcome"] != "skipped"]
        valid = [
            run for run in attempted
            if run["outcome"] == "success" and run["equilibrium_valid"] == "True"
        ]
        times = _measured(valid, "runtime_seconds")
        if len(times) != len(valid):
            raise ValueError("a successful run must have a finite nonnegative runtime")
        iqr = None
        if len(times) >= 2:
            q1, q3 = np.percentile(times, [25, 75])
            iqr = float(q3 - q1)
        summaries.append(RuntimeSummary(
            buyers=buyers, goods=goods, attempts=len(attempted), successful=len(valid),
            solver_failures=sum(run["outcome"] == "solver_failure" for run in attempted),
            invalid_equilibria=sum(run["outcome"] == "invalid_equilibrium" for run in attempted),
            median_seconds=_median(times), iqr_seconds=iqr,
            skipped=len(runs) - len(attempted),
            timeouts=sum(run.get("status") in {"TIME_LIMIT", "ATTEMPT_TIME_LIMIT"} for run in attempted),
            independently_valid=sum(run.get("equilibrium_valid") == "True" for run in attempted),
            median_build_seconds=_median(_measured(valid, "model_build_seconds")),
            median_work=_median(_measured(valid, "gurobi_work")),
            worst_residual=max(_measured(attempted, "max_residual"), default=None),
        ))
    return summaries


def runtime_grid(
    summaries: Sequence[RuntimeSummary],
    *,
    expected_buyers: Sequence[int] | None = None,
    expected_goods: Sequence[int] | None = None,
) -> tuple[list[int], list[int], NDArray[np.float64]]:
    """Return buyers on X, goods on Y, and NaN for cells without a valid median."""
    buyers = sorted(expected_buyers if expected_buyers is not None else {row.buyers for row in summaries})
    goods = sorted(expected_goods if expected_goods is not None else {row.goods for row in summaries})
    medians = {
        (row.buyers, row.goods): row.median_seconds
        for row in summaries if row.median_seconds is not None
    }
    z = np.array([[medians.get((b, g), np.nan) for b in buyers] for g in goods])
    return buyers, goods, z.reshape(len(goods), len(buyers))
