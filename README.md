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
project's notebook environment. It defaults to `dense.csv`. Set `RUN` to
`"full_scaled"`, `"full"`, or `"pilot"` to view earlier runs. The notebook
shows the measured 3D surface and heatmap, construction and optimisation
times, Work, residuals, and validation and failure rates. It reads
`stress.csv` for the separate stress charts and saves a standalone
`*_runtime_surface.html` under `outputs/scalability/`. A fresh clone can
use the [published datasets and figures](research/scalability/README.md).

### Dense grid and staged stress runs

Run the dense grid first and inspect its results before starting the stress
grid. Use the same output and grid settings on resume.

```powershell
python -m arctic_auctions.benchmarks --preset dense
python -m arctic_auctions.benchmarks --preset stress --through-buyers 1000
python -m arctic_auctions.benchmarks --preset stress --resume --through-buyers 5000
python -m arctic_auctions.benchmarks --preset stress --resume
```

The dense grid has 11 buyer counts from 20 to 1,000 and 11 good counts from
5 to 100. It uses seeds 0–2. Override `--buyers`, `--goods`, and `--seeds`
to run a finer grid, with a new `--output` path.

The stress grid progresses through 1,000, 2,500, 5,000, 10,000, 20,000 and
50,000 buyers with 5, 10, 20, 50 and 100 goods and uses seed 0. It launches one
isolated worker per attempt. After a timeout or memory stop, configurations
with at least as many buyers and goods are recorded as skipped. Review each
stage before resuming. The CLI accepts `--memory-limit-gb`, `--time-limit`,
and `--attempt-time-limit`. The presets use a 1 GB native Gurobi memory
limit, a 30-second optimisation limit and, for stress workers, a 60-second
end-to-end limit. The stress run also checks the estimated peak and polls
worker memory, reserving 0.75 GB of available host memory. Estimates use
model size and observed peaks at the same good count.

Each completed attempt is flushed to CSV, with the grid, software, hardware
and solver settings in an adjacent JSON file. `runtime_seconds` is time
reported by Gurobi. `model_build_seconds` covers construction before the
solve. `wall_seconds` includes the full attempt and, for stress, worker
startup. The native Gurobi peak covers the environment's lifetime, and
the stress worker peak covers the isolated process. Missing measurements
are blank. Failure and timeout rates use all attempted solves. Skipped
configurations have no attempt.

The measured 50,000 × 5 follow-up used a separate 1.25 GB cap after the
main grid's memory estimate exceeded 1 GB. Its result (including the
validation outcome) is kept in `stress_50000_probe.csv` and plotted as a
separate marker alongside the main stress grid.

```powershell
python -m arctic_auctions.benchmarks --preset stress --buyers 50000 --goods 5 --memory-limit-gb 1.25 --output outputs/scalability/stress_50000_probe.csv
```

Both grids retain the earlier market rules. Total budget stays at 100,
so the budget per buyer is 100 divided by the buyer count. Each good adds
one unit to total supply. Gurobi receives budgets and valuations multiplied
by the same factor to reach a mean solver budget of 100. Prices and
retained cash are converted back before applying the original validation
tolerance of `1e-6`. Allocations stay in the original goods units.
