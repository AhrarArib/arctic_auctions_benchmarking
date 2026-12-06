# Literature Guide — Arctic Auctions Evaluation Framework

**Project:** Algorithms for Arctic Auctions (KCL final-year dissertation)  
**Supervisor:** Edwin Lock  
**Last checked:** 23 November 2026

## Purpose and scope

This is the reading map for a **systematic evaluation framework for Arctic auctions**, not a plan to implement every algorithm in the literature. The core implementation is:

1. A reproducible generator of diverse, controlled **costless Arctic / quasi-linear Fisher** market instances.
2. A **Gurobi convex-optimisation baseline** that produces equilibrium prices, allocations and retained budgets.
3. Independent validation, benchmarking and visualisation, with emphasis on difficult scenarios (especially heterogeneous bidder budgets).

**Optional, only once the core works:** quasi-linear Proportional Response (PR), seller-cost-removal reductions, extra algorithms and financially motivated case studies.

## Quick reading map

| Priority | Source | Read it for | Implementation status |
|---|---|---|---|
| **1 — essential** | Gao & Kroer (2020) | Quasi-linear Fisher equilibrium, convex formulation, Gurobi baseline and optional PR | Baseline formulation must be checked here |
| **1 — essential** | Baldwin, Klemperer & Lock (2026) | Exact Arctic model, equilibrium conditions, costless case and reductions | Defines problem; reduction optional |
| **2 — useful context** | Fichtl (2022) | Direct candidate-price approach to budget-constrained product-mix auctions | Background / optional algorithm |
| **2 — useful context** | Garg, Taherijam & Vazirani (2026) | Strongly polynomial algorithm for costless Arctic auctions | Advanced alternative; not required |
| **3 — extension** | Nan, Gao & Kroer (2023) | Block-coordinate algorithms for Fisher markets | Optional; confirm market type / reduction |
| **3 — extension** | Garg, Lock & Vazirani (2026) | Direct handling of convex seller costs | Optional seller-cost scenarios |
| **3 — applied setting** | Willems (2026) | Auction-based sovereign debt restructuring motivation | Optional realistic case-study design |
| **Background only** | Orlin (2010); Devanur et al. (2008) | Exact linear Fisher algorithms | Not part of the initial implementation |

---

## 1. Essential — Gao & Kroer (2020)

**Yuan Gao and Christian Kroer.** *First-Order Methods for Large-Scale Market Equilibrium Computation.* NeurIPS 2020.

- Paper: https://arxiv.org/abs/2006.06747
- PDF: https://arxiv.org/pdf/2006.06747
- Publisher: https://papers.nips.cc/paper_files/paper/2020/hash/f75526659f31040afeb61cb7133e4e6d-Abstract.html

**Why it matters:** This is the primary implementation reference for the **quasi-linear Fisher** baseline and the most approachable optional specialised algorithm (quasi-linear Proportional Response).

**What to read:**
- Section 1: market-equilibrium terminology and distinction between utility classes.
- **Section 4 (Quasi-linear utilities):** quasi-linear market formulation; **QL-Shmyrev** convex programme; retained-budget/slack variables; PR dynamics.
- Relevant numerical-experiment section: performance/accuracy comparison ideas, including PR versus projected-gradient approaches.
- Appendix C: supporting derivations, if implementing a solver from the paper.

**How this informs our code:**
- Record buyer budgets, valuations, goods, prices, allocations **and unspent money**.
- Formulate a **quasi-linear** optimisation problem; don't silently substitute the ordinary linear Fisher model.
- Verify the objective, signs, variable domains, equations and recovery of equilibrium outputs from the paper **before writing the Gurobi model**.
- Test small cases against a hand-checked equilibrium; independently check market clearing, budget feasibility and buyers' optimality conditions.
- If PR is added, implement **QL-PR**, not the ordinary linear-Fisher PR updates.

**Caution:** The paper's convex programme is mathematical. Gurobi's support for logarithmic/nonlinear expressions does **not automatically imply** that a particular translation is the best numerical convex model. Confirm the formulation and Gurobi's solver semantics and diagnostics before relying on it as a reference baseline.

## 2. Essential — Baldwin, Klemperer & Lock (2026)

**Elizabeth Baldwin, Paul Klemperer and Edwin Lock.** *Solving the Arctic Product-Mix Auction.* arXiv preprint, 2026.

- Paper: https://arxiv.org/abs/2609.36346
- PDF: https://arxiv.org/pdf/2609.36346
- HTML: https://arxiv.org/html/2609.36346

**Why it matters:** Direct reference for the **Arctic auction problem** your dissertation studies. It explains the mechanism and gives algorithmic reductions, including auctions with separable convex piecewise-linear seller costs to costless Arctic auctions, as well as a connection to standard linear Fisher markets.

**What to read:**
- Introduction and **Section 2**: definitions, assumptions and equilibrium conditions.
- **Section 3**: cost-removal construction and solution recovery (only if this optional extension is implemented).
- Later Fisher-market reduction sections: background for possible extensions, not needed for the first Gurobi baseline.

**How this informs our code:**
- Define instance and solution schemas unambiguously.
- Separate **costless** auction instances from auctions with seller-cost curves.
- Design validation conditions from the mathematical equilibrium definition.
- If implementing cost removal, verify both the forward transformation and the reverse mapping on small worked examples.

**Caution:** The reduction to standard linear Fisher markets is a distinct, potentially more involved path. It is **not necessary** to generate costless Arctic instances or to solve them directly with an appropriate quasi-linear convex formulation.

## 3. Background / optional — Fichtl (2022)

**Maximilian Fichtl.** *Computing Candidate Prices in Budget-Constrained Product-Mix Auctions.* arXiv preprint, 2022.

- Paper: https://arxiv.org/abs/2208.02633
- PDF: https://arxiv.org/pdf/2208.02633
- HTML (experimental): https://arxiv.org/html/2208.02633

**Why it matters:** Describes and analyses a candidate-price computation method for a budget-constrained variant of the product-mix auction. Useful context on approaches that target auction prices more directly, especially in smaller markets.

**Use in dissertation:** Compare the algorithmic families in the literature review. **Do not** prioritise implementing this while the core evaluation framework or Gurobi solver is incomplete.

## 4. Background / ambitious optional — Garg, Taherijam & Vazirani (2026)

**Jugal Garg, Shayan Taherijam and Vijay V. Vazirani.** *A Strongly Polynomial Algorithm for Arctic Auctions.* arXiv preprint, 2026.

- Paper: https://arxiv.org/abs/2604.24756
- PDF: https://arxiv.org/pdf/2604.24756

**Why it matters:** Provides a strongly polynomial algorithm directly for **costless Arctic auctions**, building on strongly polynomial work on linear Fisher markets.

**Use in dissertation:** Evidence that theoretically efficient specialised methods exist, and motivation for empirical benchmarking. Re-implementation is likely too demanding relative to the supervisor's framework-focused scope.

---

## 5. Further algorithms, seller costs and financial use cases

### Nan, Gao & Kroer (2023): block-coordinate methods

**Tianlong Nan, Yuan Gao and Christian Kroer.** *Fast and Interpretable Dynamics for Fisher Markets via Block-Coordinate Updates.* 2023.

- Paper: https://arxiv.org/abs/2303.00506
- PDF: https://arxiv.org/pdf/2303.00506

**Use:** Optional additional algorithm family. Read the assumptions carefully: an algorithm for ordinary linear Fisher markets is **not automatically** a drop-in solution for costless Arctic markets.

### Garg, Lock & Vazirani (2026): seller-cost algorithms

**Jugal Garg, Edwin Lock and Vijay V. Vazirani.** *Efficiently Restructuring Sovereign Debt via Arctic Auctions with Convex Costs.* 2026.

- Paper: https://arxiv.org/abs/2606.09631
- PDF: https://arxiv.org/pdf/2606.09631

**Use:** Theory for direct algorithms with nontrivial convex seller costs; relevant if the evaluation framework later supports stepwise marginal costs.

### Willems (2026): sovereign debt restructuring

**Tim Willems.** *An Auction-Based Sovereign Debt Restructuring Mechanism.* *Oxford Review of Economic Policy* 42(2), 349–361 (2026).

- Journal / DOI: https://doi.org/10.1093/oxrep/grag021
- Earlier freely accessible IMF presentation paper: https://www.imfconnect.org/content/dam/imf/Spring-Annual%20Meetings/SM21/openevents/An%20Auction-Based%20Sovereign%20Debt%20Restructuring%20Mechanism.pdf

**Use:** Optional financially motivated tests, e.g. simulated creditors with unequal claim holdings and preferences over replacement bonds. **Keep actual public debt facts distinct from synthetic individual creditor valuations.** Computational feasibility is not proof of economic, contractual or legal feasibility.

### Orlin (2010): strongly polynomial linear Fisher

**James B. Orlin.** *Improved Algorithms for Computing Fisher's Market Clearing Prices.* 2010.

- Paper: https://drops.dagstuhl.de/entities/document/10.4230/DagSemProc.10171.2

**Use:** Background when discussing strongly polynomial algorithms and the standard *linear* Fisher literature. An Arctic solver would need an appropriate reduction/adaptation.

### Devanur et al. (2008): primal-dual linear Fisher

**Nikhil R. Devanur, Christos H. Papadimitriou, Amin Saberi and Vijay V. Vazirani.** *Market Equilibrium via a Primal–Dual Algorithm for a Convex Program.* *Journal of the ACM*, 55(5) (2008).

- DOI: https://doi.org/10.1145/1411509.1411512
- Author-hosted PDF: https://ics.uci.edu/~vazirani/market.pdf

**Use:** Background on exact combinatorial methods for ordinary linear Fisher markets, not a starting-point implementation for the evaluation framework.

---

## 6. Gurobi documentation (software references, not research papers)

- **Academic licence:** https://www.gurobi.com/academics
- **Python model reference:** https://docs.gurobi.com/projects/optimizer/en/current/reference/python/model.html
- **Python nonlinear expressions (`nlfunc.log`, etc.):** https://docs.gurobi.com/projects/optimizer/en/current/reference/python/nlexpr.html
- **Constraints and numerical modelling concepts:** https://docs.gurobi.com/projects/optimizer/en/current/concepts/modeling/constraints.html

Check the installed Gurobi version, availability of academic licensing, supported nonlinear modelling features, appropriate tolerances and runtime settings. Avoid reporting a solver's `OPTIMAL` status as proof of competitive equilibrium without **independent residual / feasibility checks**.

## 7. Experiment design: what the papers do *not* directly give you

The core original contribution of this dissertation should be the **evaluation framework** and the controlled stress tests. Do not assert that a particular market is computationally difficult without evidence.

Candidate controls:
- Number of bidders and goods.
- **Budget heterogeneity**: equal, moderate, high; measure realised spread and keep total market budget fixed.
- Valuation sparsity and correlation / near indifference.
- Goods' supply and competition for particular goods.
- Optional seller-cost step counts and financial-inspired creditor classes.

Benchmark guidelines:
- Use reproducible random seeds and a configuration file for each experiment.
- Keep other experimental factors fixed when varying one property; compare repeated seeds.
- Log generation time separately from model-building time and solver time.
- Report Gurobi version, parameters, solver status and numeric tolerances.
- Validate inputs, allocations, budget usage, market clearing and approximate optimality independently.
- Plot *measured* runtime and residuals; never invent experimental results.
- Investigate failures and difficult instances, not just averages.

## 8. Instructions for Codex

Before implementing any mathematical solver:

1. Read **Gao & Kroer (2020), Section 4**, and **Baldwin, Klemperer & Lock (2026), Section 2** from the actual paper, not just this guide.
2. State clearly which auction model is being solved, how supplies are normalised and where unspent budgets appear.
3. Transcribe the exact convex optimisation formulation with definitions and cite the paper section/equation in source-code docstrings or comments.
4. Build a tiny hand-checkable case and independent equilibrium-validation tests **before** large benchmarks.
5. If access to the paper is unavailable, ask for the PDF or mark the relevant implementation step as blocked; do not improvise the mathematics.
6. Keep the evaluation framework as the primary contribution. Do not begin optional algorithms or financial case studies without explicit instruction.

### First reading order

1. Gao & Kroer (2020): Section 4; then the experiment section.
2. Baldwin, Klemperer & Lock (2026): Introduction, Section 2; then Section 3 only if implementing cost removal.
3. Gurobi Python and nonlinear-modelling docs.
4. Fichtl (2022) and Garg et al. (2026) for the background review.
5. Remaining papers only as the relevant optional extensions are undertaken.
