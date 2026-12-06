"""Reproducible synthetic markets for controlled comparisons."""

from operator import index

import numpy as np
from numpy.typing import ArrayLike

from .market import BudgetScenario, Market, MarketGeneration
from .metrics import budget_gini


_BUDGET_LOG_SPREAD: dict[BudgetScenario, float] = {
    BudgetScenario.EQUAL: 0.0,
    BudgetScenario.MODERATE: 0.5,
    BudgetScenario.HIGH: 1.5,
}


def generate_market(
    *,
    bidders: int,
    goods: int,
    seed: int,
    total_budget: float = 100.0,
    budget_scenario: BudgetScenario = BudgetScenario.EQUAL,
    valuation_centre: float = 10.0,
    valuation_spread: float = 2.0,
    supplies: ArrayLike = 1.0,
) -> Market:
    """Generate valuations uniformly within centre +/- spread and positive budgets.

    ``supplies`` can be a common quantity or a vector with one entry per good.
    Budget scenarios scale the same seeded normal draws in log space before
    normalising to the requested total. The total is subject to float rounding.
    Valuations have a separate random stream for paired comparisons.
    """
    bidders, goods, seed = index(bidders), index(goods), index(seed)
    if bidders <= 0 or goods <= 0:
        raise ValueError("bidders and goods must be positive")
    if seed < 0:
        raise ValueError("seed must be nonnegative")
    if not np.isfinite(total_budget) or total_budget <= 0:
        raise ValueError("total_budget must be finite and strictly positive")
    if not isinstance(budget_scenario, BudgetScenario):
        raise TypeError("budget_scenario must be a BudgetScenario member")
    if not np.isfinite(valuation_centre) or valuation_centre <= 0:
        raise ValueError("valuation_centre must be finite and strictly positive")
    if not 0 <= valuation_spread < valuation_centre:
        raise ValueError("valuation_spread must be nonnegative and smaller than valuation_centre")
    if not np.isfinite(float(valuation_centre) + float(valuation_spread)):
        raise ValueError("valuation_centre plus valuation_spread must be finite")

    valuation_seed, budget_seed = np.random.SeedSequence(seed).spawn(2)
    valuation_rng = np.random.default_rng(valuation_seed)
    valuation_offsets = valuation_rng.uniform(-1.0, 1.0, size=(bidders, goods))
    valuations = valuation_centre + valuation_spread * valuation_offsets

    budget_rng = np.random.default_rng(budget_seed)
    log_weights = _BUDGET_LOG_SPREAD[budget_scenario] * budget_rng.standard_normal(bidders)
    weights = np.exp(log_weights - log_weights.max())
    budgets = (weights / weights.sum()) * total_budget
    if (budgets == 0).any() or not np.isclose(
        (budgets / total_budget).sum(), 1.0, rtol=1e-12, atol=0,
    ):
        raise ValueError("total_budget is too small to represent this budget split accurately")

    supply_array = np.asarray(supplies)
    if supply_array.ndim == 0:
        supply_array = np.repeat(supply_array, goods)
    if supply_array.shape != (goods,):
        raise ValueError(f"supplies must be a scalar or have shape ({goods},)")

    generation = MarketGeneration(
        seed=seed,
        total_budget=total_budget,
        budget_scenario=budget_scenario,
        valuation_centre=valuation_centre,
        valuation_spread=valuation_spread,
        budget_gini=budget_gini(budgets),
    )
    return Market(budgets, valuations, supply_array, generation=generation)
