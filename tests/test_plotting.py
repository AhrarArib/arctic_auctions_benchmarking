import matplotlib.pyplot as plt
import numpy as np

from arctic_auctions import BudgetScenario, Market, generate_market
from arctic_auctions.plotting import (
    plot_budget_comparison,
    plot_competition_by_good,
    plot_valuation_heatmap,
)

plt.switch_backend("Agg")


def test_budget_plot_displays_each_ranked_scenario() -> None:
    markets = {
        scenario: generate_market(bidders=5, goods=3, seed=42, budget_scenario=scenario)
        for scenario in BudgetScenario
    }

    fig = plot_budget_comparison(markets)
    try:
        (ax,) = fig.axes
        assert len(ax.lines) == len(markets)
        for line, (scenario, market) in zip(ax.lines, markets.items()):
            np.testing.assert_array_equal(line.get_xdata(), np.arange(1, 6))
            np.testing.assert_array_equal(line.get_ydata(), np.sort(market.budgets)[::-1])
            assert market.generation is not None
            assert line.get_label() == (
                f"{scenario.value.title()} (Gini {market.generation.budget_gini:.3f})"
            )
    finally:
        plt.close(fig)


def test_valuation_heatmap_uses_the_bidder_by_good_matrix() -> None:
    market = generate_market(bidders=4, goods=2, seed=42)

    fig = plot_valuation_heatmap(market)
    try:
        ax, colourbar = fig.axes
        (image,) = ax.images
        np.testing.assert_array_equal(image.get_array(), market.valuations)
        assert tuple(image.get_extent()) == (0.5, 2.5, 4.5, 0.5)
        assert colourbar.get_ylabel() == "Valuation per unit"
    finally:
        plt.close(fig)


def test_competition_plot_displays_counts_and_budget_shares_by_good() -> None:
    market = Market(budgets=[20, 80], valuations=[[3, 1], [2, 3]], supplies=[1, 1])

    fig = plot_competition_by_good(market)
    try:
        count_ax, share_ax = fig.axes
        np.testing.assert_allclose(count_ax.containers[0].datavalues, [1, 1])
        np.testing.assert_allclose(share_ax.containers[0].datavalues, [0.2, 0.8])
    finally:
        plt.close(fig)
