# Follow-up analysis (after the 12/12 meeting)

Plan and status: [`TODO.md`](TODO.md). Small aggregation/plot scripts: [`code/`](code/)
(read-only on run outputs; run with a Python that has matplotlib, e.g. `conda run -n ml python code/<script>.py`
from this folder's `code/`).

| Folder | TODO item | Type |
| --- | --- | --- |
| [`B1_beds_needed/`](B1_beds_needed/) | How many beds are needed | Just Analysis (+ F1 runs) |
| [`B1_fair_decisions/`](B1_fair_decisions/) | Where FAIR changed decisions | Just Analysis |
| [`B1_ambulance_utilization/`](B1_ambulance_utilization/) | Ambulances busy over time | Just Analysis |
| [`B1_command_cost/`](B1_command_cost/) | Cost of incident command | Just Analysis |
| [`B2_full_capacity/`](B2_full_capacity/) | Fraction 1.0, NORMAL vs FAIR | Need Exp (configuration only) |

Full run outputs stay in `dynamic_mci/results/final_report_experiments/`; this folder holds only the
aggregated CSVs, figures and the code that made them.
