import numpy as np
import pytest

from arctic_auctions import Market
from arctic_auctions.metrics import budget_gini, top_choice_by_good


def test_budget_gini_matches_pairwise_definition() -> None:
    budgets = np.array([9.0, 2.0, 4.0, 1.0])
    pairwise_differences = np.abs(budgets[:, None] - budgets).sum()
    expected = pairwise_differences / (2 * budgets.size * budgets.sum())

    assert budget_gini(budgets) == pytest.approx(expected)
    assert budget_gini(budgets * 100) == pytest.approx(expected)


def test_top_choice_counts_and_budget_shares_split_ties() -> None:
    market = Market(
        budgets=[30, 50, 20],
        valuations=[[4, 4, 0, 1], [1, 0, 5, 1], [0, 2, 0, 1]],
        supplies=[1, 1, 1, 1],
    )

    counts, shares = top_choice_by_good(market)

    np.testing.assert_allclose(counts, [0.5, 1.5, 1, 0])
    np.testing.assert_allclose(shares, [0.15, 0.35, 0.5, 0])
    assert counts.sum() == pytest.approx(market.bidders)
    assert shares.sum() == pytest.approx(1)


def test_top_choice_shares_stay_finite_for_large_budgets() -> None:
    market = Market(budgets=[1e308, 1e308], valuations=[[1, 1], [1, 1]], supplies=[1, 1])

    counts, shares = top_choice_by_good(market)

    np.testing.assert_allclose(counts, [1, 1])
    np.testing.assert_allclose(shares, [0.5, 0.5])
