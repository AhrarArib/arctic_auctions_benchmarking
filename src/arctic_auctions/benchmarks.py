"""Run a serial, seeded scalability grid and write one CSV row per attempt."""

import argparse
import csv
from dataclasses import dataclass
from itertools import product
from pathlib import Path
from time import perf_counter
from typing import Iterator

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from .generators import generate_market
from .market import BudgetScenario
from .solvers.gurobi_baseline import solve_gurobi
from .validation import validate_equilibrium


@dataclass(frozen=True)
class ScalabilityGrid:
    buyers: tuple[int, ...]
    goods: tuple[int, ...]
    seed_count: int
    time_limit_seconds: float = 30.0
    first_seed: int = 0
    target_mean_budget: float | None = None

    def __post_init__(self) -> None:
        for counts in (self.buyers, self.goods):
            if not counts or min(counts) <= 0 or len(counts) != len(set(counts)):
                raise ValueError("buyer and good counts must be distinct positive integers")
        if self.seed_count <= 0 or self.first_seed < 0:
            raise ValueError("seed_count must be positive and first_seed nonnegative")
        if not np.isfinite(self.time_limit_seconds) or self.time_limit_seconds <= 0:
            raise ValueError("time_limit_seconds must be finite and positive")
        target = self.target_mean_budget
        if target is not None and (not np.isfinite(target) or target <= 0):
            raise ValueError("target_mean_budget must be finite and positive")

    def instances(self) -> Iterator[tuple[int, int, int]]:
        seeds = range(self.first_seed, self.first_seed + self.seed_count)
        return product(self.buyers, self.goods, seeds)


PILOT = ScalabilityGrid((20, 50, 100), (5, 10, 20), 3)
FULL = ScalabilityGrid((20, 50, 100, 250, 500), (5, 10, 20, 50, 100), 10)
TOTAL_BUDGET = 100.0
BUDGET_SCENARIO = BudgetScenario.EQUAL
VALUATION_CENTRE = 10.0
VALUATION_SPREAD = 2.0
SUPPLY_PER_GOOD = 1.0
THREADS = 1
VALIDATION_TOLERANCE = 1e-6

RESIDUALS = (
    "budget_residual", "supply_residual", "clearance_residual", "price_residual",
    "buyer_optimality_residual", "max_residual",
)
CSV_FIELDS = (
    "buyers", "goods", "seed", "allocation_variables", "buyer_to_good_ratio",
    "total_budget", "budget_scenario", "valuation_centre", "valuation_spread",
    "supply_per_good", "threads", "time_limit_seconds", "validation_tolerance",
    "target_mean_budget",
    "gurobi_version", "numpy_version", "generation_seconds", "model_build_seconds",
    "runtime_seconds", "gurobi_work", "attempt_seconds", "status_code", "status",
    "equilibrium_valid", "outcome", "error_code",
) + RESIDUALS

STATUS_NAMES = {
    getattr(GRB.Status, name): name for name in dir(GRB.Status) if name.isupper()
}
OPTIMAL_STATUSES = {GRB.OPTIMAL, GRB.LOCALLY_OPTIMAL}


def measure_instance(
    buyers: int, goods: int, seed: int, time_limit_seconds: float, *, env: gp.Env,
    target_mean_budget: float | None = None,
) -> dict[str, str | int | float | bool | None]:
    """Measure a single run and retain solver outcomes even when validation fails."""
    started = perf_counter()
    row = dict.fromkeys(CSV_FIELDS)
    row.update(
        buyers=buyers, goods=goods, seed=seed, allocation_variables=buyers * goods,
        buyer_to_good_ratio=buyers / goods, total_budget=TOTAL_BUDGET,
        budget_scenario=BUDGET_SCENARIO.value, valuation_centre=VALUATION_CENTRE,
        valuation_spread=VALUATION_SPREAD, supply_per_good=SUPPLY_PER_GOOD,
        threads=THREADS, time_limit_seconds=time_limit_seconds,
        validation_tolerance=VALIDATION_TOLERANCE,
        target_mean_budget=target_mean_budget,
        gurobi_version=".".join(map(str, gp.gurobi.version())), numpy_version=np.__version__,
    )
    market = generate_market(
        bidders=buyers, goods=goods, seed=seed, total_budget=TOTAL_BUDGET,
        budget_scenario=BUDGET_SCENARIO, valuation_centre=VALUATION_CENTRE,
        valuation_spread=VALUATION_SPREAD, supplies=SUPPLY_PER_GOOD,
    )
    row["generation_seconds"] = perf_counter() - started
    try:
        result = solve_gurobi(
            market, time_limit_seconds=time_limit_seconds, threads=THREADS, env=env,
            target_mean_budget=target_mean_budget,
        )
    except gp.GurobiError as error:
        row.update(outcome="solver_failure", status="GUROBI_ERROR", error_code=error.errno)
    else:
        row.update(
            runtime_seconds=result.runtime_seconds, gurobi_work=result.work,
            model_build_seconds=result.model_build_seconds, status_code=result.status,
            status=STATUS_NAMES.get(result.status, f"STATUS_{result.status}"),
            outcome="solver_failure",
        )
        if result.prices is not None and result.allocations is not None and result.unspent_budgets is not None:
            try:
                report = validate_equilibrium(
                    market, result.prices, result.allocations, result.unspent_budgets,
                    tolerance=VALIDATION_TOLERANCE,
                )
            except ValueError:
                row["equilibrium_valid"] = False
            else:
                row["equilibrium_valid"] = report.is_valid
                row.update({name: getattr(report, name) for name in RESIDUALS})
        if result.status in OPTIMAL_STATUSES:
            row["outcome"] = "success" if row["equilibrium_valid"] else "invalid_equilibrium"
    row["attempt_seconds"] = perf_counter() - started
    return row


def run_grid(grid: ScalabilityGrid, output: Path) -> None:
    """Write a new CSV, flushing each attempt so completed runs survive interruption."""
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise FileExistsError(f"results already exist at {output}")
    with gp.Env(empty=True) as env:
        env.setParam("OutputFlag", 0)
        env.start()
        with output.open("x", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS)
            writer.writeheader()
            for buyers, goods, seed in grid.instances():
                writer.writerow(measure_instance(
                    buyers, goods, seed, grid.time_limit_seconds, env=env,
                    target_mean_budget=grid.target_mean_budget,
                ))
                stream.flush()
                if seed == grid.first_seed + grid.seed_count - 1:
                    print(f"Completed {buyers} buyers × {goods} goods", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preset", choices=("pilot", "full"), default="pilot")
    parser.add_argument("--buyers", nargs="+", type=int)
    parser.add_argument("--goods", nargs="+", type=int)
    parser.add_argument("--seeds", type=int, help="number of consecutive seeds")
    parser.add_argument("--first-seed", type=int, default=0)
    parser.add_argument("--time-limit", type=float, help="per-solve limit in seconds")
    parser.add_argument(
        "--target-mean-budget", type=float, help="rescale monetary inputs inside Gurobi",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    preset = PILOT if args.preset == "pilot" else FULL
    try:
        grid = ScalabilityGrid(
            tuple(args.buyers) if args.buyers is not None else preset.buyers,
            tuple(args.goods) if args.goods is not None else preset.goods,
            args.seeds if args.seeds is not None else preset.seed_count,
            args.time_limit if args.time_limit is not None else preset.time_limit_seconds,
            args.first_seed,
            args.target_mean_budget,
        )
        run_grid(grid, args.output or Path(f"outputs/scalability/{args.preset}.csv"))
    except (ValueError, FileExistsError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
