"""Matplotlib figures for inspecting generated market inputs."""

from collections.abc import Mapping

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator, PercentFormatter

from .market import BudgetScenario, Market
from .metrics import budget_gini, top_choice_by_good


def plot_budget_comparison(markets: Mapping[BudgetScenario, Market]) -> Figure:
    """Plot the ranked budgets and realised Gini for each supplied scenario."""
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for scenario, market in markets.items():
        ranks = np.arange(1, market.bidders + 1)
        ax.plot(
            ranks,
            np.sort(market.budgets)[::-1],
            marker="." if market.bidders <= 30 else None,
            label=f"{scenario.value.title()} (Gini {budget_gini(market.budgets):.3f})",
        )

    ax.set(
        title="Budget distribution by scenario",
        xlabel="Bidder rank (highest budget first)",
        ylabel="Budget",
        ylim=(0, None),
    )
    ax.xaxis.set_major_locator(MaxNLocator(nbins=8, integer=True))
    ax.grid(axis="y", alpha=0.25)
    ax.legend()
    return fig


def plot_valuation_heatmap(market: Market) -> Figure:
    """Plot each bidder's per-unit valuation for each good."""
    fig, ax = plt.subplots(figsize=(7, 5), layout="constrained")
    image = ax.imshow(
        market.valuations,
        aspect="auto",
        interpolation="nearest",
        extent=(0.5, market.goods + 0.5, market.bidders + 0.5, 0.5),
        cmap="viridis",
    )
    ax.set(title="Valuation matrix", xlabel="Good", ylabel="Bidder")
    ax.xaxis.set_major_locator(MaxNLocator(nbins=8, integer=True))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=8, integer=True))
    fig.colorbar(image, ax=ax, label="Valuation per unit")
    return fig


def plot_competition_by_good(market: Market) -> Figure:
    """Show top-choice bidder counts and budget shares before prices are known."""
    bidder_counts, budget_shares = top_choice_by_good(market)
    goods = np.arange(1, market.goods + 1)
    fig, (count_ax, share_ax) = plt.subplots(
        nrows=2, sharex=True, figsize=(8, 5.5), layout="constrained",
    )

    title = "Top choices by good"
    if market.generation is not None:
        title += f" ({market.generation.budget_scenario.value} budget inequality)"
    fig.suptitle(title)

    count_ax.bar(goods, bidder_counts, color="tab:blue")
    count_ax.set_ylabel("Bidder count")
    share_ax.bar(goods, budget_shares, color="tab:orange")
    share_ax.set(xlabel="Good", ylabel="Share of total budget")
    share_ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    share_ax.xaxis.set_major_locator(MaxNLocator(nbins=10, integer=True))
    share_ax.set_xlim(0.4, market.goods + 0.6)
    for ax in (count_ax, share_ax):
        ax.set_axisbelow(True)
        ax.grid(axis="y", alpha=0.25)
    return fig
