# B2 (F1) All published ED spaces (fraction 1.0)

TODO: section 1, "300 patients at all published spaces (fraction 1.0), NORMAL vs FAIR" (Need Exp, configuration only).
Runs: experiment `F1_full_capacity` in `dynamic_mci/experiments/run_final_report_matrix.py`
(6 runs, all audits PASS); tables in `dynamic_mci/results/final_report_experiments/F1_full_capacity/`.
Script: `code/b2_full_capacity.py`.

| File | Content |
| --- | --- |
| `full_capacity_outcomes.csv` | Fraction 0.29 / 0.60 / 1.0 × 12/24/49 ambulances × NORMAL/FAIR, plus the legacy run |
| `full_capacity_outcomes.png` | Delivered / expectant / unserved |

Findings:
- 49 ambulances, fraction 1.0: all 297 patients needing transport are delivered under both policies; the incident
  clears at 552 min (NORMAL) / 564 min (FAIR). The legacy near-unconstrained run gave 297 at 514.5 min.
  So fraction 1.0 is effectively "unconstrained" for this cohort with the full fleet.
- 24 ambulances: NORMAL 277 delivered / 23 expectant, FAIR 268 / 32. Both clear; the largest FAIR cost in the
  300-patient runs.
- 12 ambulances: 171 (NORMAL) and 166 (FAIR) delivered; the fleet binds and beds do not.
- Expectant is a modeled disposition, not death. Single seed.
