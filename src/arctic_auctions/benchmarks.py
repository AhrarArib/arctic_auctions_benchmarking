"""Run a serial, seeded scalability grid and write one CSV row per attempt."""

import argparse
import csv
import json
import os
import platform
from contextlib import ExitStack
from dataclasses import asdict, dataclass, replace
from itertools import product
from pathlib import Path
from time import perf_counter
from typing import Iterator

import gurobipy as gp
import numpy as np
import psutil
from gurobipy import GRB

from .benchmark_resources import GB, HOST_RESERVE_GB, RESOURCE_STOPS, estimate_peak_gb, isolated_attempt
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
    memory_limit_gb: float | None = None
    progressive: bool = False
    attempt_limit_seconds: float | None = None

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
        for name in ("memory_limit_gb", "attempt_limit_seconds"):
            limit = getattr(self, name)
            if limit is not None and (not np.isfinite(limit) or limit <= 0):
                raise ValueError(f"{name} must be finite and positive")
        if self.progressive and (self.memory_limit_gb is None or self.attempt_limit_seconds is None):
            raise ValueError("stress grids require both memory and attempt limits")
        if self.progressive and (tuple(sorted(self.buyers)) != self.buyers or tuple(sorted(self.goods)) != self.goods):
            raise ValueError("stress counts must be in ascending order")

    def instances(self) -> Iterator[tuple[int, int, int]]:
        seeds = range(self.first_seed, self.first_seed + self.seed_count)
        return product(self.buyers, self.goods, seeds)


PILOT = ScalabilityGrid((20, 50, 100), (5, 10, 20), 3)
FULL = ScalabilityGrid((20, 50, 100, 250, 500), (5, 10, 20, 50, 100), 10)
DENSE = ScalabilityGrid(
    (20, 35, 50, 75, 100, 150, 250, 350, 500, 750, 1000),
    (5, 10, 15, 20, 30, 40, 50, 60, 75, 90, 100),
    3, target_mean_budget=100, memory_limit_gb=1,
)
STRESS = ScalabilityGrid(
    (1000, 2500, 5000, 10000, 20000, 50000), (5, 10, 20, 50, 100), 1,
    target_mean_budget=100, memory_limit_gb=1, progressive=True, attempt_limit_seconds=60,
)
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
    "target_mean_budget", "memory_limit_gb", "estimated_peak_memory_gb",
    "gurobi_peak_memory_gb", "process_peak_memory_gb", "available_memory_gb",
    "gurobi_version", "numpy_version", "generation_seconds", "model_build_seconds",
    "runtime_seconds", "gurobi_work", "attempt_seconds", "wall_seconds", "status_code", "status",
    "equilibrium_valid", "outcome", "error_code", "resource_reason",
) + RESIDUALS

STATUS_NAMES = {
    getattr(GRB.Status, name): name for name in dir(GRB.Status) if name.isupper()
}
OPTIMAL_STATUSES = {GRB.OPTIMAL, GRB.LOCALLY_OPTIMAL}


def _instance_row(buyers, goods, seed, time_limit_seconds, target_mean_budget, memory_limit_gb):
    row = dict.fromkeys(CSV_FIELDS)
    row.update(
        buyers=buyers, goods=goods, seed=seed, allocation_variables=buyers * goods,
        buyer_to_good_ratio=buyers / goods, total_budget=TOTAL_BUDGET,
        budget_scenario=BUDGET_SCENARIO.value, valuation_centre=VALUATION_CENTRE,
        valuation_spread=VALUATION_SPREAD, supply_per_good=SUPPLY_PER_GOOD,
        threads=THREADS, time_limit_seconds=time_limit_seconds,
        validation_tolerance=VALIDATION_TOLERANCE,
        target_mean_budget=target_mean_budget,
        memory_limit_gb=memory_limit_gb,
        gurobi_version=".".join(map(str, gp.gurobi.version())), numpy_version=np.__version__,
    )
    return row


def measure_instance(
    buyers: int, goods: int, seed: int, time_limit_seconds: float, *, env: gp.Env,
    target_mean_budget: float | None = None, memory_limit_gb: float | None = None,
) -> dict[str, str | int | float | bool | None]:
    """Measure a single run and retain solver outcomes even when validation fails."""
    started = perf_counter()
    row = _instance_row(buyers, goods, seed, time_limit_seconds, target_mean_budget, memory_limit_gb)
    market = generate_market(
        bidders=buyers, goods=goods, seed=seed, total_budget=TOTAL_BUDGET,
        budget_scenario=BUDGET_SCENARIO, valuation_centre=VALUATION_CENTRE,
        valuation_spread=VALUATION_SPREAD, supplies=SUPPLY_PER_GOOD,
    )
    row["generation_seconds"] = perf_counter() - started
    try:
        limits = {"memory_limit_gb": memory_limit_gb} if memory_limit_gb is not None else {}
        result = solve_gurobi(
            market, time_limit_seconds=time_limit_seconds, threads=THREADS, env=env,
            target_mean_budget=target_mean_budget, **limits,
        )
    except (gp.GurobiError, MemoryError) as error:
        code = getattr(error, "errno", None)
        status = "MEM_LIMIT" if isinstance(error, MemoryError) or (memory_limit_gb is not None and code == GRB.Error.OUT_OF_MEMORY) else "GUROBI_ERROR"
        row.update(outcome="solver_failure", status=status, error_code=code)
    else:
        row.update(
            runtime_seconds=result.runtime_seconds, gurobi_work=result.work,
            model_build_seconds=result.model_build_seconds, status_code=result.status,
            gurobi_peak_memory_gb=result.gurobi_peak_memory_gb,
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
    row["wall_seconds"] = row["attempt_seconds"]
    return row


def _manifest(grid: ScalabilityGrid) -> dict:
    return {
        "grid": asdict(grid),
        "market": dict(
            budget_scenario=BUDGET_SCENARIO.value, total_budget=TOTAL_BUDGET,
            valuation_centre=VALUATION_CENTRE, valuation_spread=VALUATION_SPREAD,
            supply_per_good=SUPPLY_PER_GOOD,
        ),
        "environment": dict(
            python=platform.python_version(), numpy=np.__version__,
            gurobi=gp.gurobi.version(), os=platform.platform(),
            processor=os.environ.get("PROCESSOR_IDENTIFIER") or platform.processor(),
            physical_cores=psutil.cpu_count(logical=False),
            logical_cores=psutil.cpu_count(), total_memory_gb=psutil.virtual_memory().total / GB,
        ),
        "solver": dict(
            threads=THREADS, OptimalityTarget=1, BarConvTol=1e-10, FeasibilityTol=1e-9,
            OptimalityTol=1e-9, validation_tolerance=VALIDATION_TOLERANCE,
            native_soft_memory_fraction=0.8, host_reserve_gb=HOST_RESERVE_GB,
        ),
    }


def run_grid(
    grid: ScalabilityGrid, output: Path, *, resume: bool = False,
    through_buyers: int | None = None,
) -> None:
    """Write completed attempts immediately and resume the exact same configuration."""
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest_path = output.with_suffix(".json")
    if not resume and (output.exists() or manifest_path.exists()):
        raise FileExistsError(f"results already exist at {output}")
    config = json.dumps(_manifest(grid), indent=2) + "\n"
    old_rows = []
    if resume:
        if not output.exists() or not manifest_path.exists():
            raise ValueError("resume requires the existing CSV and its configuration JSON")
        if json.loads(manifest_path.read_text(encoding="utf-8")) != json.loads(config):
            raise ValueError("resume configuration differs from the original run")
        with output.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            if tuple(reader.fieldnames or ()) != CSV_FIELDS:
                raise ValueError("CSV schema differs from the original run")
            old_rows = list(reader)
    done = {(int(r["buyers"]), int(r["goods"]), int(r["seed"])) for r in old_rows}
    if len(done) != len(old_rows) or any(not r.get("outcome") for r in old_rows):
        raise ValueError("CSV contains duplicate or incomplete results")
    observations = [
        (int(r["buyers"]), int(r["goods"]), float(r["process_peak_memory_gb"]))
        for r in old_rows if r["process_peak_memory_gb"] and r["status"] not in RESOURCE_STOPS
    ]
    blocked = [
        (int(r["buyers"]), int(r["goods"]), r["status"])
        for r in old_rows if r["status"] in RESOURCE_STOPS
    ]
    with ExitStack() as stack:
        env = None
        if not grid.progressive:
            env = stack.enter_context(gp.Env(empty=True))
            env.setParam("OutputFlag", 0)
            env.start()
        with output.open("a" if resume else "x", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=CSV_FIELDS)
            if not resume:
                with manifest_path.open("x", encoding="utf-8") as manifest:
                    manifest.write(config)
                writer.writeheader()
                stream.flush()
            for buyers, goods, seed in grid.instances():
                if (buyers, goods, seed) in done or (through_buyers is not None and buyers > through_buyers):
                    continue
                kwargs = dict(
                    buyers=buyers, goods=goods, seed=seed, time_limit_seconds=grid.time_limit_seconds,
                    target_mean_budget=grid.target_mean_budget,
                    memory_limit_gb=grid.memory_limit_gb,
                )
                row = _instance_row(**kwargs)
                available_gb = psutil.virtual_memory().available / GB
                row["available_memory_gb"] = available_gb
                estimate = estimate_peak_gb(buyers, goods, observations)
                row["estimated_peak_memory_gb"] = estimate
                dominated = next(((b, g, status) for b, g, status in blocked if b <= buyers and g <= goods), None)
                budget = min(grid.memory_limit_gb or float("inf"), available_gb - HOST_RESERVE_GB)
                if grid.progressive and dominated:
                    b, g, status = dominated
                    row.update(status="SKIPPED", outcome="skipped", resource_reason=f"{b}x{g}: {status}")
                elif grid.memory_limit_gb is not None and estimate > budget:
                    row.update(status="ESTIMATED_MEMORY_LIMIT", outcome="skipped",
                               resource_reason=f"estimated {estimate:.3f} GB > usable {budget:.3f} GB")
                elif grid.progressive:
                    row.update({k: v for k, v in isolated_attempt(
                        measure_instance, kwargs, memory_limit_gb=grid.memory_limit_gb,
                        wall_limit=grid.attempt_limit_seconds,
                    ).items() if v is not None})
                else:
                    measured = measure_instance(env=env, **kwargs)
                    row.update({k: v for k, v in measured.items() if v is not None})
                if row["status"] in RESOURCE_STOPS:
                    blocked.append((buyers, goods, row["status"]))
                elif row["process_peak_memory_gb"] is not None:
                    observations.append((buyers, goods, row["process_peak_memory_gb"]))
                writer.writerow(row)
                stream.flush()
                os.fsync(stream.fileno())
                if seed == grid.first_seed + grid.seed_count - 1:
                    print(f"{buyers} buyers x {goods} goods: {row['status']}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    presets = {"pilot": PILOT, "full": FULL, "dense": DENSE, "stress": STRESS}
    parser.add_argument("--preset", choices=presets, default="pilot")
    parser.add_argument("--buyers", nargs="+", type=int)
    parser.add_argument("--goods", nargs="+", type=int)
    parser.add_argument("--seeds", type=int, help="number of consecutive seeds")
    parser.add_argument("--first-seed", type=int, default=0)
    parser.add_argument("--time-limit", type=float, help="per-solve limit in seconds")
    parser.add_argument(
        "--target-mean-budget", type=float, help="rescale monetary inputs inside Gurobi",
    )
    parser.add_argument("--output", type=Path)
    parser.add_argument("--memory-limit-gb", type=float)
    parser.add_argument("--attempt-time-limit", type=float)
    parser.add_argument("--through-buyers", type=int, help="stop after this buyer count")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    preset = presets[args.preset]
    try:
        grid = replace(
            preset, first_seed=args.first_seed,
            **{key: value for key, value in dict(
                buyers=tuple(args.buyers) if args.buyers else None,
                goods=tuple(args.goods) if args.goods else None,
                seed_count=args.seeds, time_limit_seconds=args.time_limit,
                target_mean_budget=args.target_mean_budget, memory_limit_gb=args.memory_limit_gb,
                attempt_limit_seconds=args.attempt_time_limit,
            ).items() if value is not None},
        )
        run_grid(
            grid, args.output or Path(f"outputs/scalability/{args.preset}.csv"),
            resume=args.resume, through_buyers=args.through_buyers,
        )
    except (ValueError, FileExistsError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
