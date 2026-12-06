import numpy as np
import pytest
from numpy.typing import ArrayLike

from arctic_auctions import Market
from arctic_auctions.validation import validate_equilibrium


def test_validates_hand_computed_equilibrium_without_a_solver() -> None:
    market = Market([10, 10], [[8, 2], [2, 8]], [1, 1])

    report = validate_equilibrium(market, [8, 8], [[1, 0], [0, 1]], [2, 2])

    assert report.is_valid
    assert report.max_residual == 0


@pytest.mark.parametrize(
    ("prices", "allocations", "cash", "failed_check", "expected_residual"),
    [
        ([8, 8], [[1, 0], [0, 1]], [1, 2], "budget_residual", 0.1),
        ([8, 8], [[1.1, 0], [0, 1]], [1.2, 2], "supply_residual", 0.1),
        ([8, 8], [[0.5, 0], [0, 1]], [6, 2], "clearance_residual", 0.5),
        ([-1, 8], [[0, 0], [0, 1]], [10, 2], "price_residual", 0.125),
        ([8, 8], [[0, 1], [1, 0]], [2, 2], "buyer_optimality_residual", 0.6),
        ([0, 8], [[0, 0], [0, 1]], [10, 2], "buyer_optimality_residual", 1.0),
        ([4, 4], [[1, 0], [0, 1]], [6, 6], "buyer_optimality_residual", 0.3),
    ],
)
def test_independently_reports_equilibrium_violations(
    prices: ArrayLike, allocations: ArrayLike, cash: ArrayLike,
    failed_check: str, expected_residual: float,
) -> None:
    market = Market([10, 10], [[8, 2], [2, 8]], [1, 1])

    report = validate_equilibrium(market, prices, allocations, cash)

    assert not report.is_valid
    assert getattr(report, failed_check) == pytest.approx(expected_residual)


def test_allows_an_unvalued_good_to_remain_unsold() -> None:
    market = Market([10], [[0]], [2.5])

    assert validate_equilibrium(market, [0], [[0]], [10]).is_valid


@pytest.mark.parametrize(
    ("prices", "allocations", "cash", "message"),
    [
        ([np.nan], [[1]], [0], "finite"),
        ([8], [1], [0], "shapes"),
        ([8], [[1]], [[0]], "budget shape"),
    ],
)
def test_rejects_malformed_candidate_arrays(
    prices: ArrayLike, allocations: ArrayLike, cash: ArrayLike, message: str,
) -> None:
    market = Market([8], [[8]], [1])

    with pytest.raises(ValueError, match=message):
        validate_equilibrium(market, prices, allocations, cash)
