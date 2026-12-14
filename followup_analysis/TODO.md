# Follow-up analysis TODO (after the 12/12 post-presentation meeting)

Sources combined here:
- Meeting notes (`Image.jpeg`: OR Project notes, 12/8 changes and 12/12 post-presentation meeting)
- Team chat (`Screenshot 2026-12-14 ... .png`: relax beds, penalize overages, bed release)
- Current results: `documents/experiment_results.md` (E1–E14, 17 key findings) and the report draft
  `documents/final_report/final_report.tex`
- Open items from the old root `TODO.md` (deleted 2026-12-14; last version is in git at `0db6cc2:TODO.md`)

Labels:
- **[Already Done]**: results exist; at most cite them.
- **[Just Analysis]**: the data already exist; needs processing, tables, figures or writing. No new runs.
- **[Need Exp]**: new runs are needed. "(no code change)" means the matrix runner can do it with
  configuration only. "(model change, needs approval)" means the simulator or optimizer must change
  first, which AGENTS.md says needs explicit approval.
- **[SKIP]** (crossed out, light grey): judged not worth doing this round, with the reason below the item. Kept as
  future work for the report; not deleted.

---

## 0. Where the existing data are (check here before rerunning anything)

| What | Where | Notes |
| --- | --- | --- |
| E1–E14 run folders (288 runs, NORMAL + FAIR pairs) | `dynamic_mci/results/final_report_experiments/runs/<run_key>_<policy>/<run_id>/` | Run key encodes the setting, e.g. `frac060_N49_req00_P300_normal` = capacity 0.60, 49 ambulances, request 0 min, 300 patients |
| Per-experiment comparison tables | `dynamic_mci/results/final_report_experiments/<E…>/comparison.csv`, `.xlsx`, `paired_differences.csv` | Index: `final_report_experiments/README.md` |
| Lightweight per-run files (in git) | each run folder: `patient_results.csv`, `capacity_by_space.csv`, `ed_hospital_space_utilization.csv`, `ed_unserved_patients.csv`, `unserved_capacity_reasons.csv`, `dispatch_blockages.csv`, `ed_fair_decisions.csv`, `ed_personnel_*`, `ambulance_utilization.json`, `simulation_summary.json`, `resolved_config.json` | Enough for most new tables |
| Heavy per-run files (local only, git-ignored) | same folders: `integrated_results.json` (full event log), `space_capacity_timeline.csv` (beds over time), `gurobi/`, `routing/`, `MCI_Dynamic_Results.xlsx`, `ed_no_dispatch_*.csv` | Only on this machine (~19 GB). Needed for anything "over time" |
| Near-unconstrained beds, 300 patients, NORMAL | `dynamic_mci/results/expanded_300_normal_baseline/integrated_20261208_023023_ab90e7ce/` | Old capacity method (1,371 licensed-inpatient beds, no monitored/non-monitored split). 297 delivered, 3 expectant (initially BLACK), cleared, last delivery 514.5 min. `hospital_utilization.csv` gives beds actually used per hospital |
| First ED-space run (FAIR, capacity 0.29) | `dynamic_mci/results/expanded_300_fair_ed_capacity/` | 133 delivered, 98 expectant, 69 unserved |
| All published ED spaces (fraction 1.0) | E6/E7 `fc_*` runs (70 urgent patients), E10 `go_*`/`glr_*` runs (200 patients) | Not the 300-patient cohort |
| Bed totals as a multiple of need (0.75/1.0/1.5×) | E1c `beds075/100/150_*` runs | Uneven splits r1–r3 + uniform |
| Rule baselines (no optimizer) | E14 `*_rule_fcfs`, `*_rule_randhosp_s1..3` | NORMAL only |
| Late ambulance requests (0/15/30 min) | E2 timing `frac0xx_N49_req15/req30_*` | |
| Deterioration ×0.5 / ×2 | E5 `*_det050`, `*_det200` | |
| Figures | `documents/figures/` | |
| Scenario inputs | `dynamic_mci/data/scenarios/` (`camden_yards_dynamic`, `camden_yards_fair_contrast`, `simulate_*`) | |
| Optimality bounds | `dynamic_mci/reporting/optimality_check.py` (E9) | |

Runner: `dynamic_mci/experiments/run_final_report_matrix.py` (`--list`, `--run <keys>`), then
`dynamic_mci/reporting/final_report_comparison.py`. Routes replay from
`dynamic_mci/data/route_cache/`, so runs do not need Valhalla.

---

## 1. Hospital beds: how many are needed, max capacity, relaxing beds (meeting points 1 and 3; chat)

- [x] **[Already Done] How many beds are needed?** → [`B1_beds_needed/`](B1_beds_needed/) (2026-12-14).
  Need: 96 monitored (RED/YELLOW) + 201 non-monitored (GREEN) by initial triage; 124 + 173 actually used when every
  published space is available. Smallest uniform fraction: monitored 0.37–0.48, non-monitored 0.80–0.94; the GREEN
  pool binds.
- [x] **[Already Done] 300 patients at all published spaces (fraction 1.0), NORMAL vs FAIR, N = 12/24/49.**
  → [`B2_full_capacity/`](B2_full_capacity/); experiment `F1_full_capacity`, 6 runs, all PASS (2026-12-14).
  49 ambulances: all 297 delivered under both policies, cleared at 552/564 min. 24: NORMAL 277 vs FAIR 268.
  12: 171 vs 166 (fleet binds).
- [x] **[Already Done] Unconstrained beds, NORMAL vs FAIR.** Covered by F1: at fraction 1.0 nobody is left
  unserved for lack of beds with 24 or 49 ambulances, and 49 ambulances deliver all 297 (legacy near-unconstrained
  run: 297 at 514.5 min). Capacity above the published spaces is not possible through configuration (the code caps
  the fraction at 1.0); it comes with the bed-extension code below (penalty 0, unlimited extension).
- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Need Exp] (model change, needs approval) Bed release** ("every 2 hours some % of beds are freed", or 15%
  reopen at random). The model has no discharge process on purpose. Proposal: a deterministic release schedule,
  e.g. 10/15/25% of the initial pool every 120 min, logged in the capacity ledger as a separate "released" column.~~
  *Why skip:* needs a new simulation process (bed discharge/release), out of scope this round (team decision 2026-12-14).</span>
- [ ] **[Need Exp] (model change, needs approval) Bed extension with a penalty** (meeting point 1; chat "penalty
  for extended beds"). Each hospital gets an extension pool per space type on top of its primary pool; using an
  extension bed costs a penalty. Option off by default, so every old configuration runs unchanged. Files:
  `simulation/run_config.py`, `simulation/treatment_spaces.py`, `simulation/gurobi_dispatch.py`,
  `simulation/integrated_scheduler.py`, new `tests/test_bed_extension.py`; audit update in
  `reporting/ed_experiment_audit.py`. **Open decision:** penalty in minutes added to objective 3 (tunable; changes
  an objective) or extension only when no primary bed is feasible (no objective change). GREEN overflow into
  monitored space is not part of this (team decision 2026-12-14).
- [ ] **[Just Analysis] Boston Marathon bombing ED capacity and surge expansion.** Literature: how many patients each
  Boston hospital took and how quickly EDs expanded. Turn it into a defensible secondary-capacity number for JHH
  (H002) and the other hospitals. This sets the parameters for the item above.
- [ ] **[Already Done]** Capacity sweep 0.15/0.29/0.45/0.60 (E1), uneven splits (E1c, E7), beds as a multiple of need
  (E1c, E9), and the finding that capacity binds and GREEN is blocked by non-monitored space.

## 2. FAIR rule (meeting point 2)

- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Need Exp] (model change, needs approval) FAIR rotation among hospitals of similar capacity.** Rotate only
  inside a group of comparable hospitals. Edge case: when the group is at maximum, go to secondary capacity (needs
  section 1 first). Define "similar" (same trauma level and bed type, or capacity within a range) before coding.~~
  *Why skip:* no hospital congestion in the model, so any FAIR variant can only add travel (E6, E7, E9 already show this). Revisit only after an ED intake/congestion limit exists.</span>
- [x] **[Already Done] Where FAIR changed decisions and why.** → [`B1_fair_decisions/`](B1_fair_decisions/).
  Up to 136 changed assignments per run; deliveries move by −9 to +2 (177 pairs).
- [ ] **[Already Done]** FAIR vs NORMAL across E1–E14: no benefit here, small cost in RED delivery time; a large gap
  only when the nearest hospital holds the beds (E6, E7). The model has no hospital congestion, so FAIR cannot help.

## 3. Write the policies as constraints (meeting: "how do you write those constraints")

- [ ] **[Just Analysis] Add the missing constraints to `final_report.tex`.** The report now has a single bed pool
  (C3) and FAIR in words (C6). Add:
  - C3 by space type: monitored/non-monitored pools per hospital, and the triage-to-space compatibility.
  - Trauma-designation compatibility (RED/YELLOW only at Level I/II/PARC monitored space).
  - GREEN hold as an eligibility condition: GREEN patients are not eligible while released casualties are untriaged.
  - FAIR as a constraint: x_{p,k,h_last} = 0 unless h_last is the patient's only feasible hospital.
  - No code changes; check each against `gurobi_dispatch.py` and `treatment_spaces.py`.
- [ ] **[Just Analysis] Check how this is done in practice (interview).** GREEN hold, hospital rotation and surge
  capacity: one interview with EMS/MCI staff, or published MCI plans. Record what matches and what differs from
  the model.

## 4. Ambulances: underestimation, calling more later, larger fleets (notes header; meeting)

- [ ] **[Already Done]** Ambulances arrive over time (10/15-min mobilization) and late requests (E2 timing, 15/30 min):
  later requests delay RED delivery by 13–24 min with 0.29 capacity.
- [x] **[Already Done] Ambulance utilization over time.** → [`B1_ambulance_utilization/`](B1_ambulance_utilization/).
  At 0.29 with 49 ambulances at most 46 are busy and all are busy for only ~16 min; with 12 all are busy 280–360 min.
- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Need Exp] (model change, needs approval) Commander underestimates the fleet, which grows over time.**
  The optimizer plans with a smaller assumed fleet; extra units are revealed later. Needs a planning-count input
  separate from the true fleet, with no information leakage.~~
  *Why skip:* the fleet is not the bottleneck while beds bind; changes the information model. Future work.</span>
- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Need Exp] (model change, needs approval) Call for more units at a cost**, so Gurobi is not greedy. Needs a
  cost term or a request rule; changes the objective, so formulation first.~~
  *Why skip:* changes the objective, and extra units do not help while beds bind (E2). Future work.</span>
- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Need Exp] (needs approval) More than 49 ambulances.** All existing ambulance records are already used;
  more needs new synthetic resources, which AGENTS.md forbids without approval. With beds binding, E2 already shows
  12, 24 and 49 deliver the same 133 at 0.29, so do this only together with section 1's relaxed beds.~~
  *Why skip:* E2: 12, 24 and 49 ambulances all deliver 133 when beds bind; needs synthetic resources. Reconsider only after the unconstrained-bed runs.</span>

## 5. Incident command edge case (meeting)

- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Need Exp] (model change, needs approval) Incident command held by someone outside the ambulance/triage crews**
  (e.g. police). Today command starts with a MedStar clinician and passes to fire personnel, taking a clinician
  out of care. Variant: commander is a non-clinical person, so all EMS crews are free. Needs a new personnel role.~~
  *Why skip:* command takes about 1 of 110 personnel, so the possible gain is small. Mention as a limitation; the cheap "cost of command" analysis below gives the number.</span>
- [x] **[Already Done] Cost of command today.** → [`B1_command_cost/`](B1_command_cost/). One person for 1,440 min
  in every run (0.9–6.3% of personnel time); an ambulance clinician holds command only for the first 4.5 min.

## 6. Uncertainty ("leave uncertainty in analysis for now")

- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Need Exp] (no code change) Repeat the main comparisons over several seeds.** Single-seed results cannot
  separate small effects from noise. Start with E1 0.29/0.60 at N = 12/49 and the new unconstrained run, 5 seeds.
  Needs new deterioration draws per seed: `experiments/randomize_deterioration.py` takes a seed but writes into the
  scenario, so run it only on isolated scenario copies and never overwrite the saved seed-42 draws. Small wrapper
  needed; no simulator change.~~
  *Why skip:* uncertainty is out of scope this round (team decision 2026-12-14). Results stay single-seed; say so in the report.</span>
- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Just Analysis] Report uncertainty from existing replicates.** E11 already has 5 patient samples per cell
  (mean ± 95% CI) and E14 R3 has 3 seeds; E1c has 3 random bed splits. Use these as a first spread estimate.~~
  *Why skip:* uncertainty is out of scope this round (team decision 2026-12-14). Results stay single-seed; say so in the report.</span>
- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Just Analysis] Deterioration as a stated assumption.** E5 shows the expectant/unserved split depends on it.
  Report "not delivered" with the split and the assumption. Recalibration is a clinical-logic change (needs approval).~~
  *Why skip:* uncertainty is out of scope this round (team decision 2026-12-14). Results stay single-seed; say so in the report.</span>

## 7. Carried over from the old TODO

- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Just Analysis]** Decide how to treat crew reassessment vs transport priority at N = 2/6 (finding 3: crew
  time, not vehicles, is the bottleneck). Data in E2 `ed_personnel_activity_utilization.csv`.~~
  *Why skip:* old TODO items are out of scope this round (team decision 2026-12-14). Future work.</span>
- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Need Exp] (model change, needs approval)** E1b: relax the trauma-designation rule (`treatment_spaces.py`).~~
  *Why skip:* old TODO items are out of scope this round (team decision 2026-12-14). Future work.</span>
- [ ] <span style="color:#a0a0a0">**[SKIP]** ~~**[Just Analysis]** Real ambulance placement: find BCFD units per station (battalion pages), ALS/BLS and hours;
  check Fire Station 26 (6 S Gay St), not in `stations_baltimore.csv`. Data collection first; re-placement later.~~
  *Why skip:* data collection with little effect on findings, since beds dominate. Future work.</span>
- [ ] **[Already Done]** 12/8 changes: monitored/non-monitored beds at 29%, 300 patients with random deterioration,
  FAIR vs NORMAL, 12 municipal + 3 fire + 28 hospital-staged + 7 depot + 2 MedStar ambulances.
- [ ] **[Already Done]** Push the local commits on `clean` (pushed 2026-12-14, `0db6cc2`).

## Schedule and status

- Batch 0 (smoke test, 2026-12-14): 3 existing settings rerun with replayed routes; patient results, capacity
  ledger and every decision identical to the saved runs (only solver runtimes differ). Done.
- Batch 1 (Just Analysis, existing data): beds needed, FAIR decisions, ambulances busy, command cost. Done.
- Batch 2 (configuration only): F1 fraction 1.0, 6 runs. Done.
- Batch 3: constraints in `final_report.tex`, bed-extension formulation, interview question list. **Next.**
  Ends with the penalty-design decision.
- Batch 4: bed-extension code (off by default) + tests; old settings must reproduce exactly.
- Batch 5: Boston Marathon surge numbers, then bed-extension runs.

## Owners (from the old TODO; update as needed)

- **Alina:** multi-ambulance model and experiments
- **Andzani:** realistic numbers with literature (Boston Marathon surge numbers)
- **Yusi:** uncertainty (skipped this round; section 6)
