import numpy as np

from arctic_auctions.scalability_analysis import runtime_grid, summarize_runs


def row(buyers, goods, runtime, outcome="success", valid=True):
    return {
        "buyers": str(buyers), "goods": str(goods), "runtime_seconds": str(runtime),
        "outcome": outcome, "equilibrium_valid": str(valid),
    }


def test_summary_excludes_invalid_and_timed_out_runs() -> None:
    (summary,) = summarize_runs([
        row(20, 5, 1), row(20, 5, 3), row(20, 5, 30, "solver_failure"),
        row(20, 5, 0.01, "invalid_equilibrium", False),
    ])
    assert summary.median_seconds == 2
    assert summary.iqr_seconds == 1
    assert summary.attempts == 4
    assert summary.successful == 2
    assert summary.failures == 2
    assert summary.solver_failures == summary.invalid_equilibria == 1


def test_plot_grid_preserves_failed_and_unmeasured_cells() -> None:
    summaries = summarize_runs([
        row(20, 5, 0.2), row(50, 5, 30, "solver_failure", False),
        row(50, 10, 0.7),
    ])
    assert summaries[0].iqr_seconds is None
    x, y, z = runtime_grid(summaries)
    assert x == [20, 50]
    assert y == [5, 10]
    np.testing.assert_array_equal(z, [[0.2, np.nan], [np.nan, 0.7]])


def test_rates_include_unsuccessful_attempts_and_leave_skips_unmeasured() -> None:
    summaries = summarize_runs([
        dict(row(20, 5, 1), model_build_seconds="2", gurobi_work="0.5", max_residual="1e-8"),
        dict(row(20, 5, 30, "solver_failure", False), status="TIME_LIMIT", gurobi_work="99"),
        dict(row(20, 5, "", "skipped", False), status="SKIPPED"),
        dict(row(50, 5, "", "skipped", False), status="SKIPPED"),
    ])
    measured, skipped = summaries
    assert measured.attempts == 2 and measured.skipped == 1
    assert measured.failure_rate == measured.timeout_rate == measured.validation_rate == 0.5
    assert measured.median_build_seconds == 2 and measured.median_work == 0.5
    assert measured.worst_residual == 1e-8
    assert skipped.failure_rate is None
    _, _, z = runtime_grid(summaries, expected_buyers=[20, 50, 100], expected_goods=[5, 10])
    np.testing.assert_array_equal(z, [[1, np.nan, np.nan], [np.nan, np.nan, np.nan]])
