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
