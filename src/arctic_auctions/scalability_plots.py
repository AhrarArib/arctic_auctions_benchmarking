"""Plot measured scalability diagnostics and the staged stress-run coverage."""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from itertools import product

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .scalability_analysis import RuntimeSummary


def diagnostics_figure(summaries: Sequence[RuntimeSummary], validation_tolerance: float) -> go.Figure:
    """Compare successful-run timings and report quality across all attempts."""
    fig = make_subplots(
        rows=2, cols=2, horizontal_spacing=0.13, vertical_spacing=0.15,
        subplot_titles=(
            "Model construction and optimisation", "Gurobi Work",
            "Worst measured equilibrium residual", "Validation and solver outcomes",
        ),
    )
    markers = [
        ("Median model build", "median_build_seconds", 1, 1, "#086678"),
        ("Median optimisation", "median_seconds", 1, 1, "#635fc7"),
        ("Median Gurobi Work", "median_work", 1, 2, "#086678"),
        ("Worst residual", "worst_residual", 2, 1, "#635fc7"),
        ("Independently validated", "validation_rate", 2, 2, "#22855b"),
        ("Solver failure", "solver_failure_rate", 2, 2, "#bf4254"),
        ("Timeout", "timeout_rate", 2, 2, "#e09025"),
    ]
    for title, metric, chart_row, col, color in markers:
        x, y, labels = [], [], []
        for summary in summaries:
            value = getattr(summary, metric)
            if value is None or (col == 1 and value <= 0):
                continue
            x.append(summary.buyers * summary.goods)
            y.append(value)
            labels.append(f"{summary.buyers} buyers × {summary.goods} goods")
        fig.add_trace(go.Scatter(
            x=x, y=y, text=labels, name=title, mode="markers",
            marker=dict(color=color, opacity=0.72, size=7),
            hovertemplate="%{text}<br>%{y:.4g}",
        ), row=chart_row, col=col)
    fig.add_hline(y=validation_tolerance, row=2, col=1, line_dash="dash", line_color="#b6532b")
    fig.update_xaxes(type="log", title_text="Allocation variables")
    fig.update_yaxes(type="log", title_text="Seconds", row=1, col=1)
    fig.update_yaxes(title_text="Work units", row=1, col=2)
    fig.update_yaxes(type="log", title_text="Relative residual", row=2, col=1)
    fig.update_yaxes(tickformat=".0%", range=[-0.03, 1.03], row=2, col=2)
    fig.update_layout(template="plotly_white", height=730, legend=dict(orientation="h", y=-0.17))
    return fig


def stress_figure(
    rows: Sequence[Mapping[str, str]], planned_buyers: Sequence[int], planned_goods: Sequence[int],
    *, probes: Sequence[Mapping[str, str]] = (),
) -> go.Figure:
    """Show measured stress runtimes alongside status for the entire planned grid."""
    fig = make_subplots(
        rows=1, cols=2, horizontal_spacing=0.15,
        subplot_titles=("Measured optimisation time", "Configuration outcomes"),
    )
    palette = {
        "Validated": ("#087c75", "circle"),
        "Invalid equilibrium": ("#9a4b85", "diamond"),
        "Timed out": ("#c96b24", "x"),
        "Resource stop": ("#b54958", "triangle-up"),
        "Solver failure": ("#b54958", "x"),
        "Skipped": ("#607187", "square-open"),
        "Missing": ("#acb8c5", "circle-open"),
    }
    grouped = defaultdict(list)
    observed = set()
    for row in rows:
        b, g = int(row["buyers"]), int(row["goods"])
        observed.add((b, g))
        status, outcome = row["status"], row["outcome"]
        if outcome == "skipped":
            label = "Skipped"
        elif status in {"TIME_LIMIT", "ATTEMPT_TIME_LIMIT"}:
            label = "Timed out"
        elif status in {"MEM_LIMIT", "PROCESS_MEMORY_LIMIT", "HOST_MEMORY_GUARD"}:
            label = "Resource stop"
        else:
            label = {
                "success": "Validated", "invalid_equilibrium": "Invalid equilibrium",
            }.get(outcome, "Solver failure")
        runtime = float(row["runtime_seconds"]) if row.get("runtime_seconds") else None
        detail = row.get("resource_reason") or status
        grouped[label].append((b, g, runtime, detail))
    for b, g in product(planned_buyers, planned_goods):
        if (b, g) not in observed:
            grouped["Missing"].append((b, g, None, "No recorded attempt"))

    for label, (color, symbol) in palette.items():
        group = grouped[label]
        if not group:
            continue
        marker = dict(color=color, symbol=symbol, size=10)
        measured = [(b, g, t, d) for b, g, t, d in group if t is not None and t > 0]
        if measured:
            fig.add_trace(go.Scatter(
                x=[b for b, _, _, _ in measured], y=[t for _, _, t, _ in measured],
                text=[f"{b} buyers × {g} goods<br>{d}" for b, g, _, d in measured],
                name=label, legendgroup=label, showlegend=False, mode="markers", marker=marker,
                hovertemplate="%{text}<br>%{y:.3f} s",
            ), row=1, col=1)
        fig.add_trace(go.Scatter(
            x=[b for b, _, _, _ in group], y=[g for _, g, _, _ in group],
            text=[d for _, _, _, d in group],
            name=label, legendgroup=label, mode="markers", marker=marker,
            hovertemplate="%{x} buyers × %{y} goods<br>%{text}",
        ), row=1, col=2)
    measured_probes = [r for r in probes if r.get("runtime_seconds") and float(r["runtime_seconds"]) > 0]
    if measured_probes:
        fig.add_trace(go.Scatter(
            x=[int(r["buyers"]) for r in measured_probes],
            y=[float(r["runtime_seconds"]) for r in measured_probes],
            text=[
                f"{r['buyers']} buyers × {r['goods']} goods<br>{r['status']} · {r['outcome']}<br>"
                f"{r['memory_limit_gb']} GB cap"
                for r in measured_probes
            ],
            name="Separate memory-cap probe", mode="markers",
            marker=dict(symbol="star", color="#3d4f9e", size=14),
            hovertemplate="%{text}<br>%{y:.3f} s",
        ), row=1, col=1)
    fig.update_xaxes(type="log", title_text="Buyers", tickvals=planned_buyers)
    fig.update_yaxes(type="log", title_text="Optimisation time (s)", row=1, col=1)
    fig.update_yaxes(type="log", title_text="Goods", tickvals=planned_goods, row=1, col=2)
    fig.update_layout(template="plotly_white", height=510, legend=dict(orientation="h", y=-0.21))
    return fig
