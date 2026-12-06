# First message to paste into Codex (VS Code)

Please read `AGENTS.md`, `PROJECT_CONTEXT.md`, and `MILESTONES.md` in the repository root before coding. These files summarise the decisions from my earlier ChatGPT planning conversation and my supervisor's guidance.

I want to start implementing the Arctic Auctions evaluation framework in Python. The evaluation framework is the main dissertation contribution, and a Gurobi-based convex equilibrium solver is a **required** baseline later. For now, please focus on the smallest complete, tested milestone:

1. Inspect the repository and propose a short, incremental plan.
2. Set up a minimal Python package and `pytest` tests (do not overwrite existing code without discussing it).
3. Implement a typed costless-Arctic market representation and a reproducible NumPy generator with configurable number of bidders, goods, budgets, valuations, and supplies.
4. Add equal, moderately unequal, and highly unequal budget scenarios while holding total market budget constant. Record realised budget-inequality metrics.
5. Add tests for dimensions, positivity/nonnegativity, fixed budget totals and deterministic seeds.
6. Produce two Matplotlib figures from real generated data: a budget-distribution comparison and a valuation-matrix heatmap. Provide a command that runs the demo.
7. Run the tests and demo if the environment permits, and report precisely what passed and what still needs configuring.

Please **do not yet** implement Proportional Response, seller-cost reductions, a dashboard, or a full large-scale benchmark suite. Do not claim Gurobi is working until we have installed, formulated and independently checked it. Explain each key design decision so I can understand and defend it in my dissertation.
