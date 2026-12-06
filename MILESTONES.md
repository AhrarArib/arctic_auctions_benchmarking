# Development milestones and academic dates

Current project planning date: 23 November 2026. The second group-meeting slides were due 20 November; the meeting was moved to Monday 23 November.

## Immediate milestone: one working demo
1. Initialise the Python repository and a virtual environment; install required dependencies. Confirm whether `gurobipy` runs and whether a Gurobi academic licence is available, without pretending success.
2. Implement a typed costless-market model and a deterministic generator with `(n, m, budgets, valuations, supplies, seed)`.
3. Provide budget-generation modes: equal, moderate inequality, high inequality; keep total budget fixed and record realised inequality statistics.
4. Write pytest tests for dimensions, allowed values, seed reproducibility and total budget invariance.
5. Generate two actual Matplotlib plots from generator output: comparative budget distributions and a valuation heatmap. Export to an ignored `outputs/` directory.
6. If the above is finished, investigate and implement a **small** Gurobi quasi-linear Fisher convex baseline; check a hand-solvable 2-buyer/2-good example.

## Near-term academic timeline
- **Friday 11 Dec 2026:** Third progress slides due. Target: working generator + tested Gurobi baseline + at least one exploratory, reproducible benchmark.
- **Friday 18 Dec 2026:** Background and Specification Progress Report (BSPR) due. Include problem motivation, literature review, requirements, precise specification, architecture, validation approach and planned experiments.
- **Friday 5 Feb 2027:** BSPR feedback / first individual meeting.
- **Friday 19 Feb 2027:** Fourth progress slides due. Expand benchmark conditions and evaluate difficult instances.
- **Friday 12 Mar 2027:** Fifth progress slides due. Complete experiments and start conclusions.
- **Thursday 22 Apr 2027:** Final report due.
- **Thursday 29 Apr 2027 (TBC):** Final 10-minute presentation.

## Development sequence after the first demo
1. Gurobi model + manual equilibrium sanity checks + independent validator.
2. Benchmark runner with seeded instance generation, timing, outputs and CSV/Parquet result records.
3. Controlled budget-inequality experiment with multiple seeds and visualisations.
4. More challenging conditions: valuation sparsity, preference correlation, market scale and pathological near-indifference.
5. Deeper analysis, profiling, ablation, robustness and dissertation write-up.
6. Optional: quasi-linear Proportional Response, seller costs/reduction, a synthetic sovereign-debt case study. Only add after the core works.

## Preferred architecture (adjust if there is a good reason)
```
arctic-auctions/
  AGENTS.md
  PROJECT_CONTEXT.md
  MILESTONES.md
  README.md
  pyproject.toml
  src/arctic_auctions/
    market.py
    generators.py
    metrics.py
    plotting.py
    solvers/gurobi_baseline.py      # later
    validation.py                   # later
    benchmarks.py                   # later
  tests/
    test_generators.py
    test_market.py
  scripts/
    demo_generator.py
  outputs/                         # generated, gitignored
```

Prefer minimal dependencies and avoid generating massive scaffolding or implementing everything at once.
