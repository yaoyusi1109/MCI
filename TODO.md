# TODO

## 1. Real ambulance placement

Ambulances sit at the 12 City career stations nearest the pickup point (`apply_real_baltimore_data.py`). This is an assumption: `stations_baltimore.csv` has station locations but not which units are based where.

- [x] Station list with coordinates (`stations_baltimore.csv`, 99 stations)
- [ ] Find the units at each BCFD station (battalion pages on baltimorecity.gov). For each unit, record ALS/BLS, 24/7 or peak hours, and the source
- [ ] Add the units to the reference data, then place ambulances by them in `apply_real_baltimore_data.py`
- [ ] Check Fire Station 26 (6 S Gay St): not in `stations_baltimore.csv`. Its engine F004 is at Station 24 for now

## 2. Dynamic hospital beds

Beds are unlimited for now: every scenario sets `available_beds` to a placeholder of 999, so the capacity check never binds.

- [ ] Define how free beds change during the MCI (initial intake, release over time, diversion)
- [ ] Replace `BED_PLACEHOLDER` in `apply_real_baltimore_data.py` with that model
- [ ] Describe bed capacity in `MODELS_SUMMARY.md`

## 3. Final-report experiments (40 runs) — done 2026-12-08

Full plan, metrics and output format: `documents/experiment_plan.md`. Run from branch `clean`.
Every configuration runs as a NORMAL/FAIR pair on the same 300 patients, resources and saved draws (seed 42). Baseline: 49 ambulances, ED capacity fraction 0.29, GREEN hold on, NORMAL observation, 1,440-minute horizon.

Setup
- [x] Route replay instead of live Valhalla: `routing_mode: "REPLAY"` (reproduces the published FAIR run event-for-event); record the Gurobi version used
- [x] Matrix runner `experiments/run_final_report_matrix.py` (`--list`, `--run all`): isolated copy, recomputed capacity, resolved config, triage preview, integrated run, audit, publication. Smoke-tested on 11 runs, all PASS
- [x] Comparison script `reporting/final_report_comparison.py`: per-experiment comparison, paired FAIR minus NORMAL, XLSX, index README

Runs
- [x] E1 Capacity: fraction 0.15 / 0.29 / 0.45 / 0.60 (8 runs)
- [x] E2 Ambulance count: first N = 2 / 6 / 12 / 24 / 49, at fractions 0.29 and 0.60 (16 new runs)
- [x] E2 Timing: request time for hospital-staged and depot units 0 / 15 / 30 min, N = 49, both fractions (8 new runs)
- [x] E4 Robustness: GREEN hold off; DELAYED observation; 100 patients; 1,000 patients (8 runs)
- [x] E1c Uneven bed availability: total ED spaces 0.75 / 1.0 / 1.5 × transport need (297), uniform split vs three random lognormal splits (24 runs)
- [x] E6 FAIR-contrast scenario `camden_yards_fair_contrast` (25 RED + 45 YELLOW, fraction 1.0, N = 6 / 12 / 24, plus 0.29 control; 8 runs): FAIR delivers 5 fewer at N = 12
- [x] E5 Deterioration speed: saved stage intervals ×0.5 and ×2 at (0.29, N49), (0.60, N49), (0.60, N24); ×1 reuses existing runs (12 new runs)

Results
- [x] All 84 runs audited PASS (59 checks each); 13,074 Gurobi solves, all OPTIMAL
- [x] Comparison tables: `dynamic_mci/results/final_report_experiments/<experiment>/comparison.csv|xlsx`, `paired_differences.csv`
- [x] Findings and tables: `documents/experiment_results.md`; Results draft in `documents/final_report/final_report.tex`
- [ ] Repeat the main comparisons over several random seeds (single-seed results cannot separate small effects from noise)
- [ ] Decide how to treat crew reassessment vs transport priority at low fleet sizes (N = 2, 6)
- [ ] Push the local commits on `clean`
- [ ] Deterioration calibration (E5 shows expectant vs unserved counts depend on it): report as a stated assumption, or recalibrate (only some GREEN deteriorate, GREEN stops at YELLOW, literature-based curves). Recalibration is a clinical-logic change needing approval and a full rerun

Needs approval first
- [x] 1,000-patient cohort: separate scenario `camden_yards_dynamic_1000` (`experiments/build_cohort_1000.py`); patients 1–300 and their draws identical to Dynamic
- [ ] E3 policy improvements (joint batch assignment, capacity-aware hospital choice, GREEN overflow): each is a model change. Results point to GREEN overflow into unused monitored spaces as the largest lever
- [ ] E1b: relax the trauma designation rule (code change in `treatment_spaces.py`)

## Owners

- **Alina:** expand the current model to multiple ambulances
- **Andzani:** make the numbers more realistic, with literature to back them
- **Yusi:** research the uncertainty part and decide whether it's worth adding
