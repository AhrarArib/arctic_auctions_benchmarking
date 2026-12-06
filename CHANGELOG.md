# Development notes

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
