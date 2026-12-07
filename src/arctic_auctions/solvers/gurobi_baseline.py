"""Gurobi baseline for costless Arctic auctions."""

from contextlib import ExitStack
from dataclasses import dataclass
from time import perf_counter

import gurobipy as gp
import numpy as np
from gurobipy import GRB, nlfunc
from numpy.typing import NDArray

from ..market import Market


@dataclass(frozen=True, eq=False)
class GurobiResult:
    """Candidate equilibrium and Gurobi diagnostics.

    Prices are per original unit, allocations have shape (buyers, goods),
    and unspent budgets have shape (buyers,). All three are None when Gurobi
    reports no solution. Status is a Gurobi status code and runtime_seconds
    is the wall-clock time spent in optimize(), as reported by Gurobi.
    Work is Gurobi's work-unit count. Model build time stops before optimize().
    """

    prices: NDArray[np.float64] | None
    allocations: NDArray[np.float64] | None
    unspent_budgets: NDArray[np.float64] | None
    status: int
    runtime_seconds: float
    work: float | None = None
    model_build_seconds: float | None = None
    gurobi_peak_memory_gb: float | None = None


def solve_gurobi(
    market: Market,
    *,
    time_limit_seconds: float | None = None,
    threads: int | None = None,
    env: gp.Env | None = None,
    target_mean_budget: float | None = None,
    memory_limit_gb: float | None = None,
) -> GurobiResult:
    """Solve Gao and Kroer (2020), Appendix C.1, Equation (24).

    Maximise sum_i (B_i log(u_i) - c_i), subject to u_i <= v_i @ x_i + c_i,
    column sums of x <= supplies, and x, c >= 0. Here c is retained cash.
    Quantities retain their original units. If target_mean_budget is given,
    scale all monetary inputs by a common factor and convert prices and
    retained cash back to the original currency before returning.
    See https://arxiv.org/pdf/2006.06747#page=24.
    """
    budgets, values, supplies = market.budgets, market.valuations, market.supplies
    with ExitStack() as stack:
        if env is None:
            env = stack.enter_context(gp.Env(empty=True))
            env.setParam("OutputFlag", 0)
            env.start()
        build_start = perf_counter()
        money_scale = 1.0
        if target_mean_budget is not None:
            if not np.isfinite(target_mean_budget) or target_mean_budget <= 0:
                raise ValueError("target_mean_budget must be finite and positive")
            max_budget = budgets.max()
            mean_budget = max_budget * (budgets / max_budget).mean()
            with np.errstate(over="ignore", under="ignore", divide="ignore"):
                money_scale = target_mean_budget / mean_budget
                budgets = budgets * money_scale
                values = values * money_scale
            if (
                not np.isfinite(money_scale) or (budgets <= 0).any()
                or not np.isfinite(budgets).all() or not np.isfinite(values).all()
                or ((market.valuations > 0) & (values == 0)).any()
            ):
                raise ValueError("monetary scaling exceeds floating-point range")
        with gp.Model("quasi_linear_eisenberg_gale", env=env) as model:
            # The log hypograph is convex, so a local optimum is global.
            model.Params.OptimalityTarget = 1
            model.Params.BarConvTol = 1e-10
            model.Params.FeasibilityTol = 1e-9
            model.Params.OptimalityTol = 1e-9
            if time_limit_seconds is not None:
                model.Params.TimeLimit = time_limit_seconds
            if threads is not None:
                model.Params.Threads = threads
            if memory_limit_gb is not None:
                model.Params.MemLimit = memory_limit_gb
                model.Params.SoftMemLimit = 0.8 * memory_limit_gb

            # Zero-value pairs can be omitted. An unvalued good can remain
            # unsold at zero price, and a buyer valuing nothing keeps all cash.
            buyers, goods = range(market.bidders), range(market.goods)
            allocation_bounds = {
                (i, j): GRB.INFINITY if values[i, j] > 0 else 0.0
                for i in buyers for j in goods
            }
            x = model.addVars(buyers, goods, ub=allocation_bounds)
            cash = model.addVars(buyers)
            # The exact optimum has u_i >= B_i. A looser lower bound keeps the
            # log away from zero without adding an active bound at u_i = B_i.
            utility = model.addVars(buyers, lb=(0.5 * budgets).tolist())
            log_utility = model.addVars(buyers, lb=-GRB.INFINITY)
            for j in goods:
                model.addConstr(x.sum("*", j) <= supplies[j])
            for i, budget in enumerate(budgets):
                value = gp.quicksum(values[i, j] * x[i, j] for j in goods)
                model.addConstr(utility[i] <= value + cash[i])
                # t_i <= log(u_i / B_i) shifts the objective by a constant.
                model.addNLConstr(
                    log_utility[i] - nlfunc.log(utility[i]),
                    GRB.LESS_EQUAL, -float(np.log(budget)),
                )
            model.setObjective(
                gp.quicksum(budgets[i] * log_utility[i] - cash[i] for i in buyers),
                GRB.MAXIMIZE,
            )
            model.update()
            build_seconds = perf_counter() - build_start
            model.optimize()

            status, runtime, work = model.Status, model.Runtime, model.Work
            peak_memory = model.MaxMemUsed
            if model.SolCount == 0:
                return GurobiResult(
                    None, None, None, status, runtime, work, build_seconds, peak_memory,
                )

            allocations = np.array([[x[i, j].X for j in goods] for i in buyers])
            # Reoptimise cash analytically at fixed x. The derivative of the
            # objective with respect to cash is B_i/(v_i @ x_i + c_i) - 1.
            goods_value = (values * allocations).sum(axis=1)
            unspent_budgets = np.maximum(budgets - goods_value, 0.0)
            utility_values = np.maximum(budgets, goods_value)
            # KKT stationarity gives beta_i = B_i/u_i. Minimising the dual
            # price term supplies[j]*p_j sets p_j = max_i v_ij*beta_i.
            prices = (values * (budgets / utility_values)[:, None]).max(axis=0)
            if target_mean_budget is not None:
                prices /= money_scale
                unspent_budgets /= money_scale
            for array in (prices, allocations, unspent_budgets):
                array.setflags(write=False)
            return GurobiResult(
                prices, allocations, unspent_budgets, status, runtime, work, build_seconds,
                peak_memory,
            )
