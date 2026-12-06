"""Input data for a costless Arctic auction."""

from dataclasses import dataclass
from enum import Enum

import numpy as np
from numpy.typing import ArrayLike, NDArray


class BudgetScenario(Enum):
    """Available budget inequality scenarios."""

    EQUAL = "equal"
    MODERATE = "moderate"
    HIGH = "high"


@dataclass(frozen=True)
class MarketGeneration:
    """Settings and realised budget inequality for a generated market."""

    seed: int
    total_budget: float
    budget_scenario: BudgetScenario
    valuation_centre: float
    valuation_spread: float
    budget_gini: float


def _finite_array(values: ArrayLike, name: str) -> NDArray[np.float64]:
    """Copy real numeric data into a finite floating-point array."""
    array = np.asarray(values)
    if array.dtype.kind not in "iuf":
        raise ValueError(f"{name} must contain real numbers")
    result = array.astype(np.float64)
    if not np.isfinite(result).all():
        raise ValueError(f"{name} must contain only finite values")
    return result


@dataclass(frozen=True, eq=False, init=False)
class Market:
    """A costless Arctic auction with one row per independent bid.

    ``budgets[i]`` is bidder i's spending cap and ``valuations[i, j]``
    is their value per unit of good j. ``supplies[j]`` is that good's
    available quantity, expressed in its original units.

    Baldwin, Klemperer and Lock (2026, Section 2, Assumption 1) treat
    independent bids as bidders and assume every bidder and good has
    at least one positive valuation. This model requires positive budgets.
    Gao and Kroer (2020, Section 4) model unspent budget as solution slack.
    """

    budgets: NDArray[np.float64]
    valuations: NDArray[np.float64]
    supplies: NDArray[np.float64]
    generation: MarketGeneration | None

    def __init__(
        self,
        budgets: ArrayLike,
        valuations: ArrayLike,
        supplies: ArrayLike,
        *,
        generation: MarketGeneration | None = None,
    ) -> None:
        budget_array = _finite_array(budgets, "budgets")
        valuation_array = _finite_array(valuations, "valuations")
        supply_array = _finite_array(supplies, "supplies")

        if budget_array.ndim != 1 or budget_array.size == 0:
            raise ValueError("budgets must be a nonempty one-dimensional array")
        if supply_array.ndim != 1 or supply_array.size == 0:
            raise ValueError("supplies must be a nonempty one-dimensional array")
        expected_shape = (budget_array.size, supply_array.size)
        if valuation_array.shape != expected_shape:
            raise ValueError(f"valuations must have shape {expected_shape} (buyers, goods)")

        if (budget_array <= 0).any():
            raise ValueError("budgets must be strictly positive")
        if (supply_array <= 0).any():
            raise ValueError("supplies must be strictly positive")
        if (valuation_array < 0).any():
            raise ValueError("valuations must be nonnegative")
        if not valuation_array.any(axis=1).all():
            raise ValueError("each bidder must value at least one good positively")
        if not valuation_array.any(axis=0).all():
            raise ValueError("each good must be valued positively by at least one bidder")

        budget_array.setflags(write=False)
        valuation_array.setflags(write=False)
        supply_array.setflags(write=False)
        object.__setattr__(self, "budgets", budget_array)
        object.__setattr__(self, "valuations", valuation_array)
        object.__setattr__(self, "supplies", supply_array)
        object.__setattr__(self, "generation", generation)

    @property
    def bidders(self) -> int:
        """Number of bidders."""
        return self.budgets.size

    @property
    def goods(self) -> int:
        """Number of divisible goods."""
        return self.supplies.size
