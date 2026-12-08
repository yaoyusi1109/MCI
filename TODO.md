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

## 3. Final-report experiments (40 runs)

Full plan, metrics and output format: `documents/experiment_plan.md`. Run from branch `clean`.
Every configuration runs as a NORMAL/FAIR pair on the same 300 patients, resources and saved draws (seed 42). Baseline: 49 ambulances, ED capacity fraction 0.29, GREEN hold on, NORMAL observation, 1,440-minute horizon.

Setup
- [x] Route replay instead of live Valhalla: `routing_mode: "REPLAY"` (reproduces the published FAIR run event-for-event); record the Gurobi version used
- [x] Matrix runner `experiments/run_final_report_matrix.py` (`--list`, `--run all`): isolated copy, recomputed capacity, resolved config, triage preview, integrated run, audit, publication. Smoke-tested on 11 runs, all PASS
- [x] Comparison script `reporting/final_report_comparison.py`: per-experiment comparison, paired FAIR minus NORMAL, XLSX, index README

Runs
- [ ] E1 Capacity: fraction 0.15 / 0.29 / 0.45 / 0.60 (8 runs)
- [ ] E2 Ambulance count: first N = 2 / 6 / 12 / 24 / 49, at fractions 0.29 and 0.60 (16 new runs)
- [ ] E2 Timing: request time for hospital-staged and depot units 0 / 15 / 30 min, N = 49, both fractions (8 new runs)
- [ ] E4 Robustness: GREEN hold off; DELAYED observation; 100 patients; 1,000 patients (8 runs)

Needs approval first
- [ ] 1,000-patient cohort: generate and save deterioration draws for patients 301–1,000 (seed 42)
- [ ] E3 policy improvements (joint batch assignment, capacity-aware hospital choice, GREEN overflow): each is a model change
- [ ] E1b: relax the trauma designation rule (code change in `treatment_spaces.py`)

## Owners

- **Alina:** expand the current model to multiple ambulances
- **Andzani:** make the numbers more realistic, with literature to back them
- **Yusi:** research the uncertainty part and decide whether it's worth adding
