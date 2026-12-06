# Arctic Auctions

Python tools for reproducible experiments with synthetic costless Arctic auctions.

## Generator demo

From the repository root, install the package into your project environment.

```powershell
python -m pip install -e ".[notebook,test]"
```

Open `notebooks/market_generator_demo.ipynb` in VS Code with the Jupyter
extension or in Jupyter. Select the Python kernel for that environment, adjust
the settings cell, and run all cells. The notebook shows ranked budgets for the
three inequality scenarios, the shared valuation heatmap, and the bidder counts
and budget shares by top-valued good for a chosen scenario.
On Windows, the interpreter in a project virtual environment is
`.venv\Scripts\python.exe`.

To export the demo figures to `outputs/` and run the tests from the terminal, use

```powershell
python -m arctic_auctions.demo
python -m pytest
```

The export command accepts `--output-dir` to save the figures elsewhere.

## Costless equilibrium solver

The solver uses Gurobi 14 or later and a configured Gurobi license. To use a
license file outside Gurobi's default locations, set `GRB_LICENSE_FILE` to its
full path before starting Python.

```python
from arctic_auctions import Market
from arctic_auctions.solvers.gurobi_baseline import solve_gurobi
from arctic_auctions.validation import validate_equilibrium

market = Market([10, 10], [[8, 2], [2, 8]], [1, 1])
result = solve_gurobi(market)
if result.prices is None:
    raise RuntimeError(f"Gurobi returned no solution (status {result.status})")

report = validate_equilibrium(
    market, result.prices, result.allocations, result.unspent_budgets,
)
print(report.is_valid, report.max_residual)
```

Prices are per original unit of supply. The validation report checks the
candidate separately from the solver status and runtime.

## Scalability experiment

Run the pilot before the full grid from the repository root.

```powershell
python -m arctic_auctions.benchmarks --preset pilot
python -m arctic_auctions.benchmarks --preset full
python -m arctic_auctions.benchmarks --preset full --target-mean-budget 100 --output outputs/scalability/full_scaled.csv
```

The pilot uses 20, 50, and 100 buyers, with 5, 10, and 20 goods and seeds 0–2.
The full grid uses 20, 50, 100, 250, and 500 buyers, with 5, 10, 20, 50, and
100 goods and seeds 0–9. Each run uses equal shares of a total budget of 100,
uniform per-unit valuations in [8, 12], one unit per good, one Gurobi thread,
and a 30-second solve limit. As the buyer count grows, the per-buyer budget
falls under the fixed-total-budget design. Total supply grows with the good
count under the fixed per-good supply rule.

For a custom grid, set `--buyers`, `--goods`, `--seeds`, and an unused
`--output` path. The CLI also accepts `--first-seed` and `--time-limit`.
By default, the CSVs are written to `outputs/scalability/pilot.csv` and
`outputs/scalability/full.csv`. Each row records the controls, model size,
solver status and timing, Gurobi Work, and independent validation residuals.
The solve time covers `optimize()`. Market generation, model build, and
total attempt time are recorded separately.

The scaled full grid uses the same markets and validation threshold. It
changes the numerical currency unit inside Gurobi so the average budget is
100, then converts prices and retained cash back before validation.

Run [the scalability notebook](notebooks/scalability_analysis.ipynb) using the
project's notebook environment. It reads `full_scaled.csv` by default. Set
`RUN = "full"` or `RUN = "pilot"` to read the original runs. The notebook displays the 3D surface,
heatmap, and per-configuration summary and saves a standalone interactive
`*_runtime_surface.html` next to the CSV. Only optimal runs that pass
independent validation contribute to the runtime summaries.
