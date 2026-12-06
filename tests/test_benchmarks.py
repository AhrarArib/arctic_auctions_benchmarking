from pathlib import Path

import gurobipy as gp
import numpy as np
import pytest
from gurobipy import GRB

from arctic_auctions import benchmarks
from arctic_auctions.benchmarks import FULL, PILOT, ScalabilityGrid, measure_instance
from arctic_auctions.solvers.gurobi_baseline import GurobiResult


def test_presets_cover_every_combination_with_the_same_seed_schedule() -> None:
    pilot, full = set(PILOT.instances()), set(FULL.instances())
    assert len(pilot) == 27
    assert len(full) == 250
    assert pilot < full
    assert PILOT.time_limit_seconds == FULL.time_limit_seconds == 30
    assert (500, 100, 9) in full


def test_custom_grid_and_duplicate_input_validation() -> None:
    grid = ScalabilityGrid((4, 6), (2,), 2, first_seed=20)
    assert list(grid.instances()) == [(4, 2, 20), (4, 2, 21), (6, 2, 20), (6, 2, 21)]
    with pytest.raises(ValueError, match="distinct"):
        ScalabilityGrid((4, 4), (2,), 2)


@pytest.mark.parametrize(
    ("status", "valid_allocation", "expected_status", "outcome", "target_mean_budget"),
    [
        (GRB.OPTIMAL, True, "OPTIMAL", "success", 100),
        (GRB.OPTIMAL, False, "OPTIMAL", "invalid_equilibrium", None),
        (GRB.TIME_LIMIT, True, "TIME_LIMIT", "solver_failure", None),
    ],
)
def test_measures_all_incumbents_even_if_solver_or_validation_fails(
    monkeypatch: pytest.MonkeyPatch, status: int, valid_allocation: bool,
    expected_status: str, outcome: str, target_mean_budget: float | None,
) -> None:
    env = object()

    def fake_solve(market, **kwargs):
        assert kwargs == {
            "time_limit_seconds": 30, "threads": 1, "env": env,
            "target_mean_budget": target_mean_budget,
        }
        price = market.valuations[0, 0]
        assert market.budgets[0] == 100
        assert market.supplies[0] == 1
        return GurobiResult(
            np.array([price]), np.array([[float(valid_allocation)]]),
            np.array([100 - price * valid_allocation]), status, 0.2, 0.3, 0.1,
        )

    monkeypatch.setattr(benchmarks, "solve_gurobi", fake_solve)
    row = measure_instance(1, 1, 20, 30, env=env, target_mean_budget=target_mean_budget)
    assert tuple(row) == benchmarks.CSV_FIELDS
    assert row["outcome"] == outcome
    assert row["status"] == expected_status
    assert row["equilibrium_valid"] == valid_allocation
    assert row["allocation_variables"] == 1
    assert row["buyer_to_good_ratio"] == 1
    assert row["runtime_seconds"] == 0.2
    assert row["gurobi_work"] == 0.3
    assert row["target_mean_budget"] == target_mean_budget
    assert all(row[name] is not None for name in benchmarks.RESIDUALS)


def test_records_gurobi_error_without_inventing_diagnostics(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(*args, **kwargs):
        raise gp.GurobiError(10001, "example")

    monkeypatch.setattr(benchmarks, "solve_gurobi", fail)
    row = measure_instance(20, 5, 0, 30, env=object())
    assert row["outcome"] == "solver_failure"
    assert row["status"] == "GUROBI_ERROR"
    assert row["error_code"] == 10001
    assert row["runtime_seconds"] is None
    assert all(row[name] is None for name in benchmarks.RESIDUALS)


def test_runner_preserves_existing_measurements(tmp_path: Path) -> None:
    output = tmp_path / "results.csv"
    output.write_text("keep me", encoding="utf-8")
    with pytest.raises(FileExistsError):
        benchmarks.run_grid(PILOT, output)
    assert output.read_text(encoding="utf-8") == "keep me"
