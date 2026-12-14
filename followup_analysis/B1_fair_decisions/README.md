# B1 Where FAIR changed decisions

TODO: section 2, "Where FAIR changed decisions and why" (Just Analysis). Script: `code/b1_fair_decisions.py`.
Source: every `dynamic_mci/results/final_report_experiments/<E…>/comparison.csv` (FAIR and NORMAL pairs).

| File | Content |
| --- | --- |
| `fair_by_setting.csv` | One row per FAIR/NORMAL pair: assignments FAIR changed, justified repeats (no other feasible hospital), local extra outbound minutes, FAIR − NORMAL deliveries/expectant/RED delivery time/total travel. Shared settings are listed under each experiment; `first_listing` marks one copy |
| `fair_by_experiment.csv` | Totals per experiment |
| `fair_decisions.png` | Assignments FAIR changed vs FAIR − NORMAL deliveries, one point per unique pair |

Findings:
- FAIR changes many assignments (up to 136 per run) but deliveries move by −9 to +2; it never adds
  more than 2 deliveries in any pair (177 unique pairs, including F1).
- Losses concentrate where beds are ample and ambulances scarce (E6, E7, E9, E10, and F1 with 24 ambulances: 268 vs 277).
- "Extra outbound minutes" is a local, same-patient comparison at the decision time, not a full NORMAL counterfactual.
