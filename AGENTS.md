# Codex repository instructions — Arctic Auctions

## Project mission
This is an individual final-year Computer Science project investigating **a reproducible evaluation and benchmarking framework for algorithms for Arctic auctions**, especially which market structures produce computationally difficult instances. The evaluation framework is the primary research contribution; a **Gurobi-based convex optimisation solver for costless Arctic auctions (quasi-linear Fisher markets)** is a required baseline. Other solvers, such as quasi-linear Proportional Response, are optional extensions, not current prerequisites.

Before making substantial architecture or algorithm decisions, read `PROJECT_CONTEXT.md`, `MILESTONES.md`, and `LITERATURE.md` in the repository root.

## How to work
- Work in small, reviewable steps. Explain the design and tests before modifying many files. Start with the smallest runnable implementation.
- Use Python 3, NumPy, Matplotlib, pytest, and gurobipy when needed. Prefer type hints, docstrings, straightforward data models, and clear separation of generator, solver, validation, experiments, and plotting.
- Write pytest tests for each component and run them after changes. Use seeded NumPy random generators for reproducibility; never seed global random state as a side effect.
- Do not invent academic citations, algorithm guarantees, completed experiments, timings, or solver outcomes. If uncertain about a mathematical formulation, clearly mark it for literature verification.
- Do not implement ordinary linear Fisher-market logic as if it were automatically valid for a costless Arctic auction: buyers may retain unspent budgets. Verify the chosen convex formulation for **quasi-linear** Fisher markets against a source before implementing it.
- Always separate solver status, runtime, correctness/equilibrium residuals, and experimental metadata. Solver optimisation success alone does not prove correctness.
- When comparing market scenarios, change one controlled variable at a time, preserve seed and other inputs, and generally hold total buyer budget fixed for budget-inequality experiments.
- Begin with costless markets; do not implement seller-cost reductions, dashboards, or additional equilibrium algorithms without an explicit new request.
- All financial examples are synthetic or historically inspired; never present assumed creditor preferences as observed data.
- Keep a short `CHANGELOG.md` or dated development notes indicating what is genuinely implemented and tested.

## Definition of done for the first milestone
A basic costless-market generator supports configurable buyer count, good count, valuations, positive budgets, positive supplies, reproducible seeds, and equal/moderate/high budget-inequality scenarios; pytest covers shape/range/reproducibility and fixed-total-budget invariants; a command produces a budget-distribution plot and valuation heatmap from generated data. Do not imply the Gurobi baseline works until it has been implemented and validated.
