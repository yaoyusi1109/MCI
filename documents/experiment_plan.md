# Final-report experiment plan

Status 2026-12-08: all 40 runs completed and audited PASS. E5 (deterioration speed, 12 new runs:
saved stage intervals ×0.5 and ×2 at 0.29/N49, 0.60/N49 and 0.60/N24, ×1 reusing existing runs) was
added afterwards and also passed; run keys carry `_det050` / `_det200`.
E6 (FAIR-contrast scenario `camden_yards_fair_contrast`, 8 runs, keys `fc_*`) shows FAIR and NORMAL
diverging when the nearest trauma hospital has spare beds and ambulances are scarce. E7 (24 runs,
keys `fc_split<even|near|twonear|far>_*`) holds that cohort's RED/YELLOW spaces at 84 and makes the
split very uneven: the gap is largest when the nearest hospital holds the beds and vanishes when the
farthest does. E1c (uneven bed
availability, 24 runs: total ED spaces 0.75 / 1.0 / 1.5 × transport need, uniform vs three random
per-hospital splits; keys `beds<ratio>_<uniform|r1-r3>_...`) also passed. E8 (24 runs, keys `dist<profile>_*`) replays synthetic time-scaled hospital legs on `simulate_camden_yards_distance_edge` (profiles real / compressed ×0.1 / stretched ×6 / equal 15 min / inverted / trauma_far ×6, at 49 and 12 ambulances). E9 (18 runs, keys `all<red|yellow|green>_pool<050|100|200>_*`) uses 60-patient single-triage scenarios `simulate_camden_yards_all_<red|yellow|green>` with compatible beds at 0.5 / 1 / 2 × need and 12 ambulances; `reporting/optimality_check.py` compares each run with incident-level bounds and re-derives every decision's lexicographic optimum. E11 (150 runs, keys `mix<red|yellow|green|real|thirds>_r<1-5>_*`) changes only the triage mix on 75 scenarios under `simulate_camden_yards_triage_mix/` (same 30 usable beds at fraction 0.075, 12 ambulances, N = 15 / 30 / 60, 5 common-random-number patient samples per cell); `reporting/triage_mix_summary.py` averages over samples with 95% CIs. All 332 matrix runs PASS. Results and findings are in
`documents/experiment_results.md`; comparison tables are in `dynamic_mci/results/final_report_experiments/`.

Drafted 2026-12-07; runs start from branch `clean` (`origin/clean` at `aebf979` plus the local `.gitignore` commit `f0fb903`).
The reference run is the published ED-capacity FAIR experiment
`integrated_20261208_040408_0d09b73c`.

## 1. Common settings (unless an experiment varies them)

| Setting | Value |
| --- | --- |
| Scenario | `camden_yards_dynamic`, isolated copy per run |
| Patients | first 300 (3 BLACK, 21 RED, 75 YELLOW, 201 GREEN), saved deterioration draws, seed 42 |
| Resources | 49 ambulances, 3 fire/EMS units, 110 personnel |
| Capacity | `ED_TREATMENT_SPACE_ESTIMATE`, availability fraction 0.29 |
| Optimizer | sequential dispatch, MIP gaps 0 / 0, native Gurobi reports on |
| GREEN hold | on |
| Optimizer observation | `NORMAL` |
| Horizon | 1,440 minutes |
| Hospital policy | **every configuration is run twice, NORMAL and FAIR**, with the same patients, resources and draws |

Each run gets a new run ID and does not overwrite an existing run.

## 2. Experiments

### E1. Hospital capacity sensitivity

| Factor | Levels |
| --- | --- |
| `mci_availability_fraction` | 0.15, 0.29, 0.45, 0.60 |
| Policy | NORMAL, FAIR |

8 runs. The 0.29 FAIR run already exists; it is rerun under the current code
so every run in the comparison uses the same code version.

**E1b (optional, needs approval: code change).** Relax the trauma designation
rule so YELLOW, or YELLOW and GREEN, can use the 101 monitored spaces at
non-trauma hospitals. That rule is hard-coded in `designation_allowed`
(`simulation/treatment_spaces.py`), so this is a model change, not a
configuration setting. If approved: 4 fractions × 2 policies = 8 more runs.

Question answered: how much receiving capacity is needed to clear the incident?

### E2. Ambulance count and timing

| Factor | Levels |
| --- | --- |
| Ambulance count, first N in fixed order | 2, 6, 12, 24, 49 |
| Capacity fraction | 0.29 and 0.60 |
| Policy | NORMAL, FAIR |

20 runs, of which 4 (N = 49) are shared with E1, so 16 new.

Timing sub-study, at N = 49 and both capacity fractions:

| Factor | Levels |
| --- | --- |
| `resource_request_times_min` for hospital-staged and depot units | 0 (current), 15, 30 min |
| Policy | NORMAL, FAIR |

12 runs, of which 4 (request at 0) are shared, so 8 new.

Question answered: where does adding ambulances, or requesting them earlier,
stop helping?

### E3. Improving the current policy (design first, then runs)

The current per-ambulance solve is itself a priority–wait–nearest greedy rule,
so comparing it to a simple greedy rule would show nothing. Candidate
improvements, each **a formulation or policy change that needs explicit
approval before coding**:

1. **Joint batch assignment** at each decision time, using the midterm model
   that already exists in `mci_ambulance_gurobi.py`. It matters when beds are
   scarce. A first, cheap check replays the saved decision snapshots offline,
   with no simulation change.
2. **Capacity-aware hospital choice**: when monitored trauma spaces are scarce,
   avoid filling a hospital that is some other waiting patient's only option.
3. **Overflow rule**: allow GREEN into unused monitored spaces once
   non-monitored space runs out. This overlaps with E1b.

Each approved variant is run as NORMAL and FAIR at capacity fractions 0.29 and
0.60: 4 runs per variant.

### E4. Robustness and stress tests (capacity 0.29, N = 49)

| Test | Levels | New runs (NORMAL + FAIR) |
| --- | --- | --- |
| GREEN hold | on (baseline), off | 2 |
| Optimizer observation | `NORMAL` (baseline), `DELAYED` (release at 120 min, the code default) | 2 |
| Cohort size | 100, 300 (baseline), 1,000 | 2 for 100; 2 for 1,000, see note |

Note on 1,000 patients: only the first 300 Gold patients have saved randomized
stage draws (`green_to_yellow_minutes`, etc.). Running 1,000 needs draws for
patients 301–1,000, drawn once with seed 42 and saved, without changing
patients 1–300. That is a patient-input change and needs approval.

### Run count

| Experiment | New runs |
| --- | ---: |
| E1 | 8 |
| E1b (optional) | 8 |
| E2 count + timing | 24 |
| E3 | 4 per approved variant |
| E4 | 8 |
| **Total without E1b and E3** | **40** |

One 300-patient run currently takes about 40 s of computation.

## 3. Storage

- Raw runs, local and git-ignored: `dynamic_mci/outputs/<scenario copy>/integrated_tests/<run_id>/`,
  with triage previews in `.../triage_tests/<run_id>/` and isolated inputs and backups under
  `dynamic_mci/outputs/<controls>/<token>/`.
- Published screened copies: each run once under
  `dynamic_mci/results/final_report_experiments/runs/<run_key>/<run_id>/`, where `<run_key>` encodes the
  setting and policy, e.g. `frac029_N49_req00_P300_fair`. Settings shared by several experiments
  (for example the 0.29 / 49-ambulance baseline) are run once and reused.
  Git tracks only the lightweight files of each run. Full outputs (about 120 MB per run, 4.3 GB in total)
  stay local; see `dynamic_mci/.gitignore`.
- Per experiment: `dynamic_mci/results/final_report_experiments/<experiment>/comparison.csv`,
  `paired_differences.csv` (FAIR minus NORMAL) and `comparison.xlsx`, plus an index `README.md`.
- Commands, from `dynamic_mci/`:
  `python -B -m experiments.run_final_report_matrix --run all`, then
  `python -B -m reporting.final_report_comparison`.
- The runner defines 40 runs. The 1,000-patient pair uses the separate scenario `camden_yards_dynamic_1000`.

## 4. Readiness check on `clean` (2026-12-08)

- `clean` differs from `brianna-dynamic-mci` (`1e2c2b0`) only by the dashboard commit `aebf979`. That
  commit changes no dispatch or scheduler logic; it removes the 2014 flood-closure data, which no run
  in this plan uses.
- Unit tests: 107 of 108 pass. The failing `test_direct` needs `data/baltimore_direct.graphml`, a
  git-ignored legacy road-network file not used by the integrated scheduler.
- Every setting already exists in configuration; see the readiness table in the TODO.
- Valhalla is not used. Runs set `routing_mode: "REPLAY"`, which answers every route from
  `data/route_cache/camden_yards_valhalla_routes.json` (133 recorded pairs; all 78 pairs this
  scenario needs are covered). Replaying the published FAIR run from its snapshot reproduced all
  133 assignments, all patient outcomes and all 27,506 events exactly, using Gurobi 14.0.0 here
  (the published runs used 13.0.3).
- Changing the capacity fraction requires recomputing `hospitals.csv` in each isolated copy;
  the code rejects a mismatch.

### Smoke test (2026-12-08, scratch results, not published)
11 runs, all with audit PASS (59 checks each):
- 0.15 capacity, NORMAL and FAIR;
- 2 ambulances, NORMAL and FAIR;
- private request at 15 min, NORMAL;
- GREEN hold off, NORMAL and FAIR;
- DELAYED observation, NORMAL and FAIR;
- 100 patients, NORMAL and FAIR.

The generalised audit re-checked the published FAIR run and gave an identical summary and tables.
Its only failure was the expected code-hash check, because the simulation code has changed since that run.

Findings to keep in mind:
- At 0.29 capacity, NORMAL and FAIR fill the same compatible beds, so total outbound travel and hospital
  load spread are identical. FAIR changes which patient goes where and when, so compare delivery times
  and expectant counts.
- With 2 ambulances there are no deliveries between minute 14 and minute 803. The four ambulance crew
  members are busy reassessing waiting patients (3,945 person-minutes), and a crew must be free before
  it can load. This is existing shared-personnel behaviour, not a runner fault.

## 5. Outputs for every run (current format, unchanged)

Each run folder keeps the same files as the reference run:

- **Run identity and reproducibility:** `README.md`, `run_manifest.json`,
  `run_preflight.json`, `resolved_config.json`, `inventory_selection.json`,
  `scenario_snapshot/`, `source_provenance/`, `publication_manifest.json`.
- **Logs and full results:** `integrated_results.json` (full event log),
  `simulation_summary.json`, `stage_execution.json`, `triage_preview/`,
  `triage_results.json`.
- **Patients:** `patient_results.csv`, `unserved_patients.csv`,
  `ed_unserved_patients.csv`, `ed_outcome_transitions.csv`.
- **Timing ("span") tables:** `ed_delivery_statistics.csv`.
- **Capacity:** `capacity_by_space.csv`, `space_capacity_timeline.csv`,
  `ed_hospital_space_utilization.csv`, `unserved_capacity_reasons.csv`,
  `dispatch_blockages.csv`, `ed_blockage_counts.csv`,
  `ed_no_dispatch_checks.csv`, `ed_no_dispatch_observations.csv`.
- **Resources:** `ambulance_utilization.json`,
  `ed_ambulance_category_utilization.csv`, `ed_personnel_utilization.csv`,
  `ed_personnel_activity_utilization.csv`, `personnel_validation.json`.
- **FAIR:** `ed_fair_decisions.csv`, produced for FAIR runs.
- **Solver:** `gurobi/decision_NNN/` per solve, holding `model.lp`,
  `solution.sol`, `variable_mapping.csv` and `decision_summary.json`. Raw
  `gurobi.log` stays local and is not published.
- **Routing:** `routing/`, with current and historical Valhalla routes.
- **Summary and validation:** `ed_experiment_summary.json`,
  `ed_experiment_report.txt`, `ed_experiment_validation.json`,
  `software_test_evidence.json`.
- **Workbooks:** `MCI_Dynamic_Results.xlsx`, `MCI_ED_Experiment_Analysis.xlsx`.

Each experiment also gets one comparison folder containing a side-by-side
table (CSV + XLSX) of the metrics in Section 6, one row per run and NORMAL
next to FAIR.

## 6. Metrics documented for comparison

Unless noted, every metric comes from `ed_experiment_summary.json` or the
per-run CSVs above.

### A. Patient outcomes
1. Delivered: total, by initial triage, and by optimizer-known triage at assignment.
2. Expectant: total, split into initially BLACK and deteriorated to BLACK.
3. Unserved or in transport at the horizon, by initial, final true, and final observed triage.
4. Final status counts (DELIVERED / EXPECTANT / WAITING / REASSESSING / in transport).
5. Deterioration transitions (GREEN→YELLOW, YELLOW→RED, RED→BLACK).

### B. Time span
6. Observed last delivery time (delivery makespan).
7. Incident fully cleared (yes/no). If no, the makespan is reported only together with the unserved count.
8. Delivery time by initial triage: mean, median, max.
9. Waiting time at assignment by optimizer-known triage: mean, max (from `decision_summary.json` → `selected_waiting_min`).
10. First urgent assignment, completion of initial triage, GREEN hold release time.

### C. Hospital capacity and load
11. Initial / used / remaining capacity by hospital × space type, and when each first reaches zero.
12. Unused capacity incompatible with the waiting patients, e.g. monitored spaces at non-trauma hospitals.
13. Patients blocked by capacity, by reason, and patients still blocked at the horizon.
14. **Hospital load spread** (key for NORMAL vs FAIR): number of hospitals used, deliveries per hospital, max/min, and coefficient of variation. This is new, but computed from `patient_results.csv` only.

### D. Policy effect (FAIR vs NORMAL)
15. Total outbound travel in ambulance-minutes, for both policies.
16. FAIR only: assignments affected, consecutive-hospital exceptions, extra travel compared with the nearest feasible hospital.
17. Paired differences between FAIR and NORMAL for metrics 1, 2, 6, 8, 14 and 15.

### E. Resources
18. Ambulance trips and utilization by category (standby, municipal, hospital-staged, depot).
19. Personnel activity utilization (person-minutes by activity).
20. Requested / available / selected counts of ambulances and patients.

### F. Computation
21. Number of Gurobi solves and status counts (all OPTIMAL expected).
22. Total solver runtime, and mean / max per solve.
23. Model size per solve: variables and constraints, mean / max.
24. Integrated simulation runtime, triage-preview runtime, total runtime.
25. Configured MIP gaps (relative / absolute).

### G. Validity
26. Validation status and number of checks passed; software test count.
27. Valhalla routes successful / total.
28. Run ID, git commit, seed, and resolved configuration hash.

Reporting rules (from AGENTS.md):
- Makespan is always shown together with the delivered, expectant and remaining counts and whether the incident cleared.
- Expectant/BLACK is never called death.
- Zero-gap optimality applies to each single dispatch, not to the incident.
