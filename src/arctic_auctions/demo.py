"""Export the market-generator demo figures from a terminal."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt

from .generators import generate_market
from .market import BudgetScenario
from .plotting import plot_budget_comparison, plot_competition_by_good, plot_valuation_heatmap


def main() -> None:
    """Generate paired scenarios and save the demo figures as PNGs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    output_dir = parser.parse_args().output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    plt.switch_backend("Agg")
    markets = {
        scenario: generate_market(bidders=20, goods=8, seed=42, budget_scenario=scenario)
        for scenario in BudgetScenario
    }
    figures = {
        "budget_comparison.png": plot_budget_comparison(markets),
        "valuation_heatmap.png": plot_valuation_heatmap(markets[BudgetScenario.EQUAL]),
        "competition_by_good.png": plot_competition_by_good(markets[BudgetScenario.HIGH]),
    }
    for filename, figure in figures.items():
        path = output_dir / filename
        figure.savefig(path, dpi=150)
        plt.close(figure)
        print(path)


if __name__ == "__main__":
    main()
