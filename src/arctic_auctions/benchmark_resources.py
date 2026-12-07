"""Resource estimates and process limits for serial stress tests."""

import multiprocessing as mp
from time import perf_counter

import gurobipy as gp
import psutil

GB = 1_000_000_000
HOST_RESERVE_GB = 0.75
RESOURCE_STOPS = {
    "TIME_LIMIT", "MEM_LIMIT", "PROCESS_MEMORY_LIMIT", "ATTEMPT_TIME_LIMIT",
    "HOST_MEMORY_GUARD", "ESTIMATED_MEMORY_LIMIT", "WORKER_EXIT",
}


def estimate_peak_gb(
    buyers: int, goods: int, observations: list[tuple[int, int, float]],
) -> float:
    """Use a conservative allowance plus same-width observed memory growth."""
    allowance = 0.128 + (1200 * buyers * goods + 4000 * buyers) / GB
    comparable = [
        (observed_buyers, peak)
        for observed_buyers, observed_goods, peak in observations
        if observed_goods == goods and observed_buyers < buyers
    ]
    if comparable:
        observed_buyers, peak = max(comparable)
        extrapolated = 0.085 + 1.25 * max(0, peak - 0.085) * (buyers / observed_buyers) ** 1.25
        return max(allowance, extrapolated)
    return allowance


def _worker(send, measure, kwargs) -> None:
    try:
        with gp.Env(empty=True) as env:
            env.setParam("OutputFlag", 0)
            env.start()
            send.send(measure(env=env, **kwargs))
    except (MemoryError, gp.GurobiError) as error:
        code = getattr(error, "errno", None)
        status = "MEM_LIMIT" if isinstance(error, MemoryError) or code == 10001 else "GUROBI_ERROR"
        send.send(dict(status=status, outcome="solver_failure", error_code=code))
    finally:
        send.close()


def isolated_attempt(measure, kwargs, *, memory_limit_gb: float, wall_limit: float) -> dict:
    """Run one model in a child and record resource stops even with no solution."""
    started = perf_counter()
    ctx = mp.get_context("spawn")
    receive, send = ctx.Pipe(duplex=False)
    worker = ctx.Process(target=_worker, args=(send, measure, kwargs))
    worker.start()
    send.close()
    proc = psutil.Process(worker.pid)
    peak = 0
    status = "WORKER_EXIT"
    result = None
    try:
        while True:
            try:
                info = proc.memory_info()
                peak = max(peak, info.rss, getattr(info, "peak_wset", 0))
            except psutil.NoSuchProcess:
                pass
            if receive.poll(0.05):
                try:
                    result = receive.recv()
                except EOFError:
                    pass
                break
            if peak >= memory_limit_gb * GB:
                status = "PROCESS_MEMORY_LIMIT"
                break
            if psutil.virtual_memory().available < HOST_RESERVE_GB * GB:
                status = "HOST_MEMORY_GUARD"
                break
            if perf_counter() - started >= wall_limit:
                status = "ATTEMPT_TIME_LIMIT"
                break
    finally:
        receive.close()
        if result is not None:
            worker.join(2)
        if worker.is_alive():
            worker.terminate()
            worker.join(2)
        if worker.is_alive():
            worker.kill()
        worker.join()
    if result is None:
        result = dict(status=status, outcome="solver_failure")
    result.update(
        process_peak_memory_gb=peak / GB if peak else None,
        wall_seconds=perf_counter() - started,
    )
    return result
