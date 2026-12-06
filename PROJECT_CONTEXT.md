# Project context: Algorithms for Arctic Auctions

**Student:** Individual final-year Computer Science dissertation, King's College London.  
**Supervisor:** Edwin Lock.  
**Current direction:** A systematic evaluation framework for Arctic auctions, with a Gurobi convex solver as a necessary benchmark.

## Supervisor guidance
After the first project proposal, Edwin replied:

> "Your proposal below looks good (I’ll look over your slides soon). It would be great if your thesis could focus on the evaluation framework: a systematic way to evaluate different algorithms, generating interesting and varied market scenarios, and investigating particularly 'hard' settings. (E.g. a wide spread of bid budgets.) This would distinguish your thesis nicely from the others."

Treat this as the central design requirement. The dissertation should investigate what makes auction instances computationally difficult; it is **not** primarily a contest to implement the largest number of algorithms.

## Mathematical subject
An Arctic auction is a budget-constrained multi-good market. In the **costless** case it is equivalent to a **quasi-linear Fisher market**. This differs from the usual linear Fisher formulation because bidders can choose to **retain unspent money**.

For initial simulations, represent a market by:
- `n`: number of buyers/bidders
- `m`: number of divisible goods
- `budgets`: positive vector, shape `(n,)`
- `valuations`: nonnegative matrix of per-unit valuations, shape `(n, m)`
- `supplies`: positive vector, shape `(m,)`; for the earliest prototype, unit supply is acceptable
- `seed`, scenario parameters and metadata needed to reproduce the instance

An instance generator produces **market inputs**, not equilibrium prices or allocations. A solver computes the latter. Validation independently checks relevant feasibility and approximate equilibrium conditions.

## Agreed project scope and priorities
**Must have:**
1. Modular, reproducible synthetic market generator.
2. Controlled experimental factors: bidder count, good count, budget heterogeneity; then valuation sparsity, valuation similarity/correlation, supply and preference competition.
3. A **Gurobi convex optimisation baseline** that solves costless Arctic/quasi-linear Fisher instances. Verify the correct formulation against Gao & Kroer (2020), including retained cash and supply normalisation.
4. Independent result validation, recorded solver performance/accuracy and a repeatable benchmark runner.
5. Useful Matplotlib plots: budget distributions, valuation-matrix heatmaps, then runtime/error/scaling visualisations when measured data exist.
6. Well-documented experiments identifying computationally challenging configurations. Use repeats, shared seeds and controlled comparisons.

**Optional, only if time allows:** quasi-linear Proportional Response as an additional solver; seller-cost removal reduction; increasingly realistic sovereign debt restructuring scenarios and other financial applications; richer interface/dashboard. No web frontend is needed for the core dissertation.

## Core research question
How do auction-instance characteristics — especially budget inequality — affect the practical runtime, robustness and approximate equilibrium accuracy of solution methods for costless Arctic auctions?

Potential **hypotheses to test**, not established results:
- A wider spread of bidder budgets could create numerically or computationally challenging markets.
- Sparse or highly correlated valuations could affect difficulty.
- Increasing market size could change scalability.

## Experimental design guardrails
- When testing budget inequality, hold the buyer count, good count, valuation matrix, total budget and supply fixed while adjusting budget distribution; retain the random seed.
- Include several independent seeds and report distribution of results rather than a single run.
- Use meaningful inequality measures (e.g. Gini, coefficient of variation, max/min) and explain how the distributions were constructed.
- Record solver status, elapsed time, iterations where applicable, constraints/residuals and software/configuration version.
- Do not confuse elapsed time with auction quality; equilibrium feasibility and accuracy matter too.
- For financially motivated case studies, clearly distinguish historical public data from synthetic assumptions. Do not claim that computational feasibility proves real-world legal/economic feasibility.

## Readings to consult when implementing algorithms
- Gao & Kroer, *First-Order Methods for Large-Scale Market Equilibrium Computation* (2020), https://arxiv.org/abs/2006.06747 — quasi-linear Fisher convex formulation, Proportional Response, and alternatives.
- Baldwin, Klemperer & Lock (2026), Arctic/product-mix auction reductions, https://arxiv.org/abs/2609.36346 — background and future seller-cost reduction.
- Consult the original project description and meeting materials for formal project scope and assessment requirements.

## What has actually happened
A project direction, literature shortlist, second progress slides and a catch-up plan were discussed. **Do not assume any Python code, Gurobi licence, verified solver, market generator or benchmark experiments already exist** without inspecting this repository or getting explicit confirmation.
