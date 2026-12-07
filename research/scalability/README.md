# Arctic Auctions scalability results

The dense grid covered 121 market sizes with three seeds each. All 363 runs
passed independent validation. The largest validated stress case by buyer
count was 20,000 buyers × 10 goods. A separate 50,000 × 5 probe reached
Gurobi's `OPTIMAL` status in 17.14 seconds and failed the independent
budget-balance check at the original tolerance.

- [Research report (PDF)](Arctic_Auctions_Scalability_Report.pdf)
- [Download the report, graphs, and data as a ZIP](Arctic_Auctions_Research_Handoff.zip)
- [Analysis notebook](../../notebooks/scalability_analysis.ipynb)
- [Interactive graphs (HTML)](graphs/interactive_scalability_charts.html).
  Download the HTML file and open it in a browser to use the controls.

## Graphs for slides

| Figure | What it shows |
| --- | --- |
| [3D runtime surface](graphs/01_dense_runtime_surface.png) | Measured median solve time by buyers and goods |
| [Runtime heatmap](graphs/02_dense_runtime_heatmap.png) | The same dense-grid medians in two dimensions |
| [Timing, Work and validation](graphs/03_dense_timing_work_and_validation.png) | Model build and solve times, Gurobi Work, residuals and outcome rates |
| [Stress runtime and coverage](graphs/04_stress_runtime_and_coverage.png) | Measured runtimes, skipped configurations and the separate 50,000-buyer probe |

## Raw measurements

| Experiment | Results | Configuration |
| --- | --- | --- |
| Original pilot | [CSV](data/pilot.csv) | Settings recorded in CSV |
| Original 5 × 5 grid | [CSV](data/full.csv) | Settings recorded in CSV |
| Scaled 5 × 5 replay | [CSV](data/full_scaled.csv) | Settings recorded in CSV |
| Scaled 11 × 11 grid | [CSV](data/dense.csv) | [JSON](data/dense.json) |
| Main stress grid | [CSV](data/stress.csv) | [JSON](data/stress.json) |
| 50,000 × 5 probe under a separate memory cap | [CSV](data/stress_50000_probe.csv) | [JSON](data/stress_50000_probe.json) |

The [reproduction instructions](../../README.md#dense-grid-and-staged-stress-runs)
cover the solver settings, validation threshold, and commands for new runs.
