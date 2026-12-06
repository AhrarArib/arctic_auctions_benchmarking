# Development notes

## 6 December 2026

- Added optional monetary scaling to the Gurobi baseline. Repeated the full
  grid with a target mean solver budget of 100 and validated in the original
  currency at the same tolerance. All 250 runs passed, with a largest
  residual of 1.24e-7 and 58.90 s of total solve time. The refreshed notebook
  defaults to the scaled CSV and displays all 25 measured cells. The medians
  at 250 and 500 buyers with 5 goods are 0.039 s and 0.079 s. All 74 tests passed.
- Ran the 27-solve scalability pilot before the full grid. Gurobi reported
  optimality on all runs. Independent validation rejected two, both at
  50 buyers and 5 goods. The 25 valid runs had a 0.013 s median solve time.
  The pilot used 0.456 s of solve time and 0.764 s across attempts.
  A log-linear fit of each configuration's median time against buyer and good
  counts estimated about 20 s of solve time and 31 s across full-grid attempts.
- Ran the 250-solve grid under the same 30-second limit and market rules.
  Gurobi reported optimality on all runs. Independent validation accepted
  224 and rejected 26, including all runs at 250 or 500 buyers with 5 goods.
  The grid used 41.01 s of solve time and 56.82 s across attempts.
  At 500 buyers and 100 goods, all ten runs passed with a 1.2985 s median.
- Verified the CSV grid coverage, interactive surface, heatmap, summary table,
  and standalone HTML export on both datasets. All 72 pytest cases passed.

- Declared `gurobipy` as a project dependency. Verified the editable install
  with `pip check` and ran all 44 pytest cases successfully.
- Implemented the quasi-linear Eisenberg–Gale baseline from Gao and Kroer
  (2020), Appendix C.1, Equation (24), using Gurobi 14's nonlinear API.
  Added an independent equilibrium validator and support for entirely
  zero-valued buyers and goods.
- Verified a licensed Gurobi 14.0.0 smoke test and all 63 pytest cases,
  including the two-buyer example with prices `[8, 8]` and retained budgets
  `[2, 2]`, non-unit supplies, zero valuations, full spending, and full
  cash retention.

## 23 November 2026

- Implemented the costless `Market` input model with budget, valuation and
  supply arrays, shape and value validation, and read-only array copies.
- Named the derived market counts `bidders` and `goods`.
- Verified the package import and a hand-built market. All 17 market-model
  pytest cases passed.
- Added seeded market generation with configurable uniform valuations, supplies,
  and equal, moderate, and high budget inequality at a fixed total budget.
- Recorded generator settings and realised budget Gini on each generated market.
  All 38 pytest cases passed, and a seed-42 smoke check confirmed that the three
  scenarios kept the same total budget and produced increasing Gini values.
- Made `BudgetScenario` a public enum and required enum members in the
  generator. All 39 pytest cases passed.
- Added the Jupyter generator demo, shared plotting functions and a terminal
  export command. Verified both inline figures in Jupyter and both PNG exports.
  All 41 pytest cases passed.
- Added competition by good to the notebook and PNG export, with fractional
  bidder counts and budget shares for tied top valuations. Verified the
  notebook across budget scenarios and the PNG export. All 44 pytest cases passed.
