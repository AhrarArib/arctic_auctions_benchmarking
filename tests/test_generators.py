import numpy as np
import pytest

from arctic_auctions import BudgetScenario, generate_market


def test_generator_uses_requested_dimensions_and_valuation_range() -> None:
    market = generate_market(
        bidders=12, goods=7, seed=42, valuation_centre=20, valuation_spread=3,
    )

    assert (market.bidders, market.goods) == (12, 7)
    assert market.budgets.shape == (12,)
    assert market.valuations.shape == (12, 7)
    assert np.all((17 <= market.valuations) & (market.valuations <= 23))
    np.testing.assert_array_equal(market.supplies, np.ones(7))
    assert market.generation is not None
    assert market.generation.seed == 42
    assert market.generation.budget_scenario is BudgetScenario.EQUAL
    assert market.generation.valuation_centre == 20
    assert market.generation.valuation_spread == 3


def test_zero_valuation_spread_and_configurable_supplies() -> None:
    market = generate_market(
        bidders=2, goods=3, seed=0, valuation_centre=5, valuation_spread=0,
        supplies=[2, 0.5, 3],
    )
    shared_supply = generate_market(bidders=2, goods=3, seed=0, supplies=2.5)

    np.testing.assert_array_equal(market.valuations, np.full((2, 3), 5.0))
    np.testing.assert_array_equal(market.supplies, [2, 0.5, 3])
    np.testing.assert_array_equal(shared_supply.supplies, [2.5, 2.5, 2.5])


def test_seed_reproduces_market_and_metadata() -> None:
    settings = dict(bidders=8, goods=4, budget_scenario=BudgetScenario.HIGH)
    first = generate_market(**settings, seed=31)
    repeated = generate_market(**settings, seed=31)
    different = generate_market(**settings, seed=32)

    np.testing.assert_array_equal(first.valuations, repeated.valuations)
    np.testing.assert_array_equal(first.budgets, repeated.budgets)
    np.testing.assert_array_equal(first.supplies, repeated.supplies)
    assert first.generation == repeated.generation
    assert not np.array_equal(first.valuations, different.valuations)
    assert not np.array_equal(first.budgets, different.budgets)


def test_changing_valuation_spread_preserves_draws_and_budgets() -> None:
    settings = dict(bidders=3, goods=2, seed=8, budget_scenario=BudgetScenario.HIGH)
    narrow = generate_market(**settings, valuation_spread=1)
    wide = generate_market(**settings, valuation_spread=4)

    np.testing.assert_allclose(wide.valuations - 10, 4 * (narrow.valuations - 10))
    np.testing.assert_array_equal(narrow.budgets, wide.budgets)


@pytest.mark.parametrize("seed", [0, 42, 2026])
def test_budget_scenarios_vary_only_budget_inequality(seed: int) -> None:
    settings = dict(bidders=23, goods=3, seed=seed, total_budget=137.5)
    equal = generate_market(**settings, budget_scenario=BudgetScenario.EQUAL)
    moderate = generate_market(**settings, budget_scenario=BudgetScenario.MODERATE)
    high = generate_market(**settings, budget_scenario=BudgetScenario.HIGH)

    for market in (equal, moderate, high):
        assert market.budgets.sum() == pytest.approx(137.5, rel=1e-14, abs=0)
        assert np.all(market.budgets > 0)
        np.testing.assert_array_equal(market.valuations, equal.valuations)
        np.testing.assert_array_equal(market.supplies, equal.supplies)

    np.testing.assert_array_equal(equal.budgets, np.full(23, equal.budgets[0]))
    assert equal.budgets[0] == pytest.approx(137.5 / 23)
    assert equal.generation and moderate.generation and high.generation
    assert equal.generation.budget_gini == 0
    assert 0 < moderate.generation.budget_gini < high.generation.budget_gini < 1
    assert high.generation.total_budget == 137.5
    assert high.generation.budget_scenario is BudgetScenario.HIGH


def test_single_bidder_gets_entire_budget() -> None:
    market = generate_market(bidders=1, goods=1, seed=1, budget_scenario=BudgetScenario.HIGH)

    np.testing.assert_array_equal(market.budgets, [100.0])
    assert market.generation and market.generation.budget_gini == 0


@pytest.mark.parametrize(
    "overrides, message",
    [
        ({"bidders": 0}, "bidders and goods"),
        ({"goods": -1}, "bidders and goods"),
        ({"seed": -1}, "seed"),
        ({"total_budget": 0}, "total_budget"),
        ({"total_budget": np.inf}, "total_budget"),
        ({"total_budget": np.nextafter(0.0, 1.0)}, "total_budget"),
        ({"valuation_centre": 0}, "valuation_centre"),
        ({"valuation_spread": -1}, "valuation_spread"),
        ({"valuation_spread": 10}, "valuation_spread"),
        ({"supplies": [1]}, "supplies"),
        ({"supplies": 0}, "supplies"),
    ],
)
def test_invalid_generator_settings(overrides: dict, message: str) -> None:
    settings = {"bidders": 2, "goods": 3, "seed": 42} | overrides

    with pytest.raises(ValueError, match=message):
        generate_market(**settings)


@pytest.mark.parametrize("text", ["high", "unknown"])
def test_budget_scenario_rejects_plain_strings(text: str) -> None:
    with pytest.raises(TypeError, match="budget_scenario must be a BudgetScenario member"):
        generate_market(bidders=2, goods=3, seed=42, budget_scenario=text)  # type: ignore[arg-type]
