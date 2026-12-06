"""Descriptive statistics for market inputs."""

import numpy as np
from numpy.typing import NDArray

from .market import Market


def budget_gini(budgets: NDArray[np.float64]) -> float:
    """Return the Gini coefficient of a nonempty vector of positive budgets."""
    ordered = np.sort(budgets)
    scaled = ordered / ordered[-1]
    ranks = np.arange(1, scaled.size, dtype=np.float64)
    # Each gap separates rank lower budgets from size - rank higher budgets.
    weights = (ranks / scaled.size) * (scaled.size - ranks)
    return float(np.dot(weights, np.diff(scaled)) / scaled.sum())


def top_choice_by_good(market: Market) -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    """Return bidder counts and total budget shares by highest per-unit value.

    Each bidder contributes one count and their share of the total budget.
    Exact ties split both contributions evenly across the tied goods.
    """
    valuations = market.valuations
    is_top_choice = valuations == valuations.max(axis=1, keepdims=True)
    choice_weights = is_top_choice / is_top_choice.sum(axis=1, keepdims=True)
    scaled_budgets = market.budgets / market.budgets.max()
    bidder_budget_shares = scaled_budgets / scaled_budgets.sum()
    return choice_weights.sum(axis=0), bidder_budget_shares @ choice_weights
