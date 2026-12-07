import numpy as np
import pytest
from gurobipy import GRB

from arctic_auctions import BudgetScenario, Market, generate_market
from arctic_auctions.solvers.gurobi_baseline import GurobiResult, solve_gurobi
from arctic_auctions.validation import validate_equilibrium


def assert_valid_solution(market: Market, result: GurobiResult) -> None:
    assert result.status == GRB.OPTIMAL
    assert np.isfinite(result.runtime_seconds) and result.runtime_seconds >= 0
    assert result.prices is not None
    assert result.allocations is not None
    assert result.unspent_budgets is not None
    report = validate_equilibrium(
        market, result.prices, result.allocations, result.unspent_budgets,
    )
    assert report.is_valid, report


def test_two_buyer_equilibrium_retains_cash() -> None:
    market = Market([10, 10], [[8, 2], [2, 8]], [1, 1])

    result = solve_gurobi(market)

    assert_valid_solution(market, result)
    np.testing.assert_allclose(result.prices, [8, 8], rtol=0, atol=1e-6)
    np.testing.assert_allclose(result.allocations, [[1, 0], [0, 1]], rtol=0, atol=1e-6)
    np.testing.assert_allclose(result.unspent_budgets, [2, 2], rtol=0, atol=1e-6)


@pytest.mark.parametrize("target_mean_budget", [None, 100.0])
def test_nonunit_supplies_use_original_prices_and_quantities(
    target_mean_budget: float | None,
) -> None:
    market = Market([6, 10], [[8, 0], [0, 6]], [2, 0.5])

    result = solve_gurobi(market, target_mean_budget=target_mean_budget)

    assert_valid_solution(market, result)
    np.testing.assert_allclose(result.prices, [3, 6], rtol=0, atol=1e-6)
    np.testing.assert_allclose(result.allocations, [[2, 0], [0, 0.5]], rtol=0, atol=1e-6)
    np.testing.assert_allclose(result.unspent_budgets, [0, 7], rtol=0, atol=1e-6)


def test_unvalued_good_and_buyer_with_zero_values() -> None:
    market = Market([12, 5], [[0, 2], [0, 0]], [3, 2])

    result = solve_gurobi(market)

    assert_valid_solution(market, result)
    np.testing.assert_allclose(result.prices, [0, 2], rtol=0, atol=1e-6)
    np.testing.assert_allclose(result.allocations, [[0, 2], [0, 0]], rtol=0, atol=1e-6)
    np.testing.assert_allclose(result.unspent_budgets, [8, 5], rtol=0, atol=1e-6)


def test_full_spending_with_competition_for_one_good() -> None:
    market = Market([3, 7], [[8], [12]], [2])

    result = solve_gurobi(market)

    assert_valid_solution(market, result)
    np.testing.assert_allclose(result.prices, [5], rtol=0, atol=1e-6)
    np.testing.assert_allclose(result.allocations, [[0.6], [1.4]], rtol=0, atol=1e-6)
    np.testing.assert_allclose(result.unspent_budgets, [0, 0], rtol=0, atol=1e-6)


def test_full_cash_retention_when_all_valuations_are_zero() -> None:
    market = Market([2, 9], [[0, 0], [0, 0]], [0.5, 3])

    result = solve_gurobi(market)

    assert_valid_solution(market, result)
    np.testing.assert_array_equal(result.prices, [0, 0])
    np.testing.assert_array_equal(result.allocations, [[0, 0], [0, 0]])
    np.testing.assert_array_equal(result.unspent_budgets, [2, 9])


@pytest.mark.parametrize("scenario", list(BudgetScenario))
def test_solver_validates_generated_markets(scenario: BudgetScenario) -> None:
    market = generate_market(
        bidders=5, goods=3, seed=42, budget_scenario=scenario, supplies=[2, 0.5, 1],
    )

    assert_valid_solution(market, solve_gurobi(market))


def test_monetary_scaling_validates_a_large_market_with_small_budgets() -> None:
    market = generate_market(bidders=500, goods=5, seed=0)

    result = solve_gurobi(market, target_mean_budget=100.0, threads=1)

    assert_valid_solution(market, result)


def test_gurobi_time_limit_keeps_runtime_and_construction_diagnostics() -> None:
    market = generate_market(bidders=20, goods=5, seed=0)
    result = solve_gurobi(market, time_limit_seconds=0.0, threads=1)

    assert result.status == GRB.TIME_LIMIT
    assert result.prices is None
    assert result.runtime_seconds >= 0
    assert result.model_build_seconds is not None and result.model_build_seconds > 0
    assert result.gurobi_peak_memory_gb is not None
