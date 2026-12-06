"""Independent equilibrium checks for costless quasi-linear Fisher markets."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike

from .market import Market, _finite_array


@dataclass(frozen=True)
class EquilibriumValidation:
    """Maximum relative violations by condition, with zero meaning satisfied."""

    budget_residual: float
    supply_residual: float
    clearance_residual: float
    price_residual: float
    buyer_optimality_residual: float
    tolerance: float

    @property
    def max_residual(self) -> float:
        """Largest violation across all checked conditions."""
        return max(
            self.budget_residual, self.supply_residual, self.clearance_residual,
            self.price_residual, self.buyer_optimality_residual,
        )

    @property
    def is_valid(self) -> bool:
        """Whether all checks meet the requested tolerance."""
        return self.max_residual <= self.tolerance


def validate_equilibrium(
    market: Market,
    prices: ArrayLike,
    allocations: ArrayLike,
    unspent_budgets: ArrayLike,
    *,
    tolerance: float = 1e-6,
) -> EquilibriumValidation:
    """Check a candidate using only original market data and returned arrays.

    Budget and buyer optimality residuals are fractions of each buyer's
    budget. Supply and clearance residuals are fractions of each good's
    supply. Negative prices are scaled by the highest value for the good
    (or by one for an unvalued good). Malformed inputs raise ValueError.
    """
    if not np.isfinite(tolerance) or tolerance < 0:
        raise ValueError("tolerance must be finite and nonnegative")
    p = _finite_array(prices, "prices")
    x = _finite_array(allocations, "allocations")
    cash = _finite_array(unspent_budgets, "unspent_budgets")
    if p.shape != market.supplies.shape or x.shape != market.valuations.shape:
        raise ValueError("prices and allocations must match the market's shapes")
    if cash.shape != market.budgets.shape:
        raise ValueError("unspent_budgets must match the market's budget shape")

    budgets, values, supplies = market.budgets, market.valuations, market.supplies
    price_scale = values.max(axis=0)
    price_scale = np.where(price_scale > 0, price_scale, 1.0)
    with np.errstate(over="ignore", invalid="ignore"):
        spending = x @ p
        budget_errors = np.maximum.reduce([
            np.abs(spending + cash - budgets), spending - budgets, -cash,
        ])
        supply_fraction = x / supplies
        sold_fraction = supply_fraction.sum(axis=0)
        supply_error = max(
            np.max(-supply_fraction, initial=0.0),
            np.max(sold_fraction - 1, initial=0.0),
        )
        unsold_fraction = np.where(p > 0, 1 - sold_fraction, 0.0)

        # Treat cash as an option with price and value one. The inverse of
        # the best value per unit of money is beta. A free, valued good gives
        # beta = 0, so a budget-feasible finite bundle fails the demand check.
        nonnegative_prices = np.maximum(p, 0)
        price_per_value = np.divide(
            nonnegative_prices, values, out=np.full_like(values, np.inf),
            where=values > 0,
        )
        beta = np.minimum(1, price_per_value.min(axis=1))
        good_slack = np.maximum(nonnegative_prices - beta[:, None] * values, 0)
        buyer_gap = (
            (good_slack * np.maximum(x, 0)).sum(axis=1)
            + (1 - beta) * np.maximum(cash, 0)
        )
        residuals = np.array([
            np.max(budget_errors / budgets),
            supply_error,
            np.max(unsold_fraction, initial=0.0),
            np.max(-p / price_scale, initial=0.0),
            np.max(buyer_gap / budgets),
        ])
    residuals[~np.isfinite(residuals)] = np.inf
    return EquilibriumValidation(*map(float, residuals), tolerance=tolerance)
