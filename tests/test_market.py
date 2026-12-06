import numpy as np
import pytest
from numpy.typing import ArrayLike

from arctic_auctions import Market


def test_market_preserves_per_unit_values_and_nonunit_supplies() -> None:
    market = Market(
        budgets=[10, 20],
        valuations=[[4, 0, 2], [0, 5, 1]],
        supplies=[2, 0.5, 3],
    )

    assert (market.bidders, market.goods) == (2, 3)
    np.testing.assert_array_equal(market.budgets, [10, 20])
    np.testing.assert_array_equal(market.valuations, [[4, 0, 2], [0, 5, 1]])
    np.testing.assert_array_equal(market.supplies, [2, 0.5, 3])
    assert market.valuations.dtype == np.float64


def test_market_copies_inputs_and_blocks_array_writes() -> None:
    budgets = np.array([10.0])
    valuations = np.array([[2.0]])
    supplies = np.array([3.0])
    market = Market(budgets, valuations, supplies)

    budgets[0] = valuations[0, 0] = supplies[0] = 100

    assert market.budgets[0] == 10
    assert market.valuations[0, 0] == 2
    assert market.supplies[0] == 3
    for array in (market.budgets, market.valuations, market.supplies):
        with pytest.raises(ValueError, match="read-only"):
            array.flat[0] = 0


def test_market_accepts_a_bidder_and_good_with_no_positive_valuations() -> None:
    market = Market([10, 20], [[0, 0], [0, 5]], [2, 3])

    np.testing.assert_array_equal(market.valuations, [[0, 0], [0, 5]])


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("budgets", [], "nonempty one-dimensional"),
        ("budgets", [[10], [20]], "nonempty one-dimensional"),
        ("supplies", [], "nonempty one-dimensional"),
        ("supplies", [[1, 2]], "nonempty one-dimensional"),
        ("valuations", [[2, 3]], "must have shape"),
        ("valuations", [2, 3], "must have shape"),
        ("budgets", [0, 20], "strictly positive"),
        ("supplies", [1, -2], "strictly positive"),
        ("valuations", [[-2, 3], [4, 5]], "nonnegative"),
        ("budgets", [np.inf, 20], "finite values"),
        ("supplies", [1, np.nan], "finite values"),
        ("valuations", [[2, np.nan], [4, 5]], "finite values"),
        ("valuations", np.array([[2 + 1j, 3], [4, 5]]), "real numbers"),
    ],
)
def test_market_rejects_invalid_inputs(field: str, value: ArrayLike, message: str) -> None:
    inputs: dict[str, ArrayLike] = {
        "budgets": [10, 20],
        "valuations": [[2, 3], [4, 5]],
        "supplies": [1, 2],
    }
    inputs[field] = value

    with pytest.raises(ValueError, match=message):
        Market(**inputs)
