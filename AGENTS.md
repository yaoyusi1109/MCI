# Project requirements

## Scope and research direction

This repository supports a dynamic mass casualty incident (MCI) simulation and optimization framework for a Johns Hopkins operations research project.

- Preserve `SEQUENTIAL_DISPATCH` as the primary dynamic optimization architecture and experimental baseline.
- `ROLLING_TIME_HORIZON` is deferred to future research. Do not implement it or create `gurobi_rolling_horizon.py` without a new explicit user instruction.
- The previously proposed rolling-horizon formulation and implementation plan were not approved for implementation.

## Working environment

- Repository root: `C:\Dev\MCI_Clean`; application directory: `dynamic_mci`.
- Development branch: `brianna-optimization-update`.
- Remote branch reference: `origin/brianna-dynamic-mci`.
- Validated Git checkpoint: `9520d2a`.
- Python executable: `C:\Dev\Maryland_MCI_Consolidated_Working_Package.venv\Scripts\python.exe`.
- Valhalla runs in Docker at `localhost:8002`.
- User-reported solver environment: Gurobi 13.0.3 with an active academic WLS license. Do not inspect license credentials to verify this.

## Existing architecture

- `dynamic_mci/simulation/triage_engine.py` implements rolling EMS/fire triage.
- `dynamic_mci/simulation/integrated_scheduler.py` owns the shared simulation clock, patient state, stabilization, reassessment, personnel tasks, ambulance phases, routing updates, dispatch execution and hospital bed ledger.
- `dynamic_mci/simulation/gurobi_dispatch.py` implements the sequential Gurobi MILP. Each solve selects one patient-hospital pair for one available ambulance. Available ambulances are processed in ambulance-ID order, with patients and beds committed before the next solve.
- Preserve the four hierarchical objectives and their order: highest optimizer-known triage priority, longest waiting time since readiness, shortest compatible hospital travel time, deterministic tie-breaking.
- Multiple ambulances have two-person crews. Preserve personnel exclusivity and incident-command continuity restrictions.
- The integrated scheduler advances on 0.75-minute boundaries. Preserve the existing loading, travel, turnover and return behavior.
- Hospital capacity comes from the live bed ledger. A reservation consumes capacity at assignment; admission changes reserved capacity to occupied capacity. Beds are not released by an existing discharge process.
- `dynamic_mci/optimization/optimizer/mci_ambulance_gurobi.py` is a separate existing static batch optimizer; it is not the primary dynamic dispatch formulation.

## Information and research assumptions

- Preserve the distinction between true patient state, EMS-observed state and optimizer-known state, including delayed observation behavior.
- Optimizer decisions must not access hidden patient states, hidden deterioration parameters or unobserved future events. Do not introduce information leakage through eligibility, forecasts or optimization triggers.
- True-state audit information may be recorded separately for research reporting; it must not become optimizer input.
- Deterioration and stabilization parameters are research simulation assumptions, not clinical prognoses. Preserve clinical simulation logic unless explicitly authorized to change it.
- BLACK triage and expectant disposition do not establish death. The existing model has no explicit death process; do not infer mortality or survival from these labels.
- Report delivery makespan together with delivered, expectant and remaining/in-transport counts and incident-completion status. Makespan over delivered patients alone does not establish successful completion or improved patient outcomes.
- For the paper: with zero relative and absolute MIP gaps and an optimal solver termination, optimality applies to each individual dispatch MILP, subject to numerical tolerances. It does not establish global incident-level optimality, optimal future ambulance scheduling or optimal clinical outcomes. Zero configured gaps alone do not prove an interrupted solve optimal.

## Hospital policies

- Support and preserve both `NORMAL` and `FAIR` assignment policies.
- FAIR prevents consecutive assignments to the same hospital across the entire fleet, including assignments at the same simulation time.
- The exception is patient-specific: repeating the last hospital is allowed only if no feasible alternative hospital exists for that patient under the current compatibility, route and available-bed checks.
- The last hospital is updated at committed assignment, not hospital arrival. A different ambulance does not reset FAIR history.
- Do not replace FAIR with hospital-load balancing, per-ambulance history or an objective penalty.

## Configuration and inventory

- `dynamic_mci/simulation/run_config.py` resolves configuration in this order: built-in defaults, `dynamic_mci/config/model_defaults.json`, scenario-specific `config.json`. Later values override earlier values.
- Preserve configurable relative and absolute Gurobi MIP gaps, both defaulting to zero in shared run configuration.
- Record resolved configuration and selected inventory for reproducibility. Do not assume global defaults are the effective scenario settings.
- Patient and ambulance limits select the first N CSV records, capped at available inventory; null selects all available records. Preserve associated patient-dynamics, response-unit and personnel filtering and integrity checks.
- Use existing gold CSV resource inventory for sensitivity experiments. Do not synthesize, duplicate or fabricate ambulances, stations, hospitals or personnel to reach a requested experiment size. Report requested, available and selected counts. Synthetic patients are now explicitly authorized as described below.
- Preserve source reference CSVs and original scenario inventory unless explicitly authorized. The latest user instruction authorizes updating Camden Yards Dynamic's hospital/station CSVs from the reference folder and setting NORMAL; its original four patients and historical outputs remain preserved.
- Unused planning-horizon/reoptimization controls have been removed from active defaults. Ignore their keys when replaying immutable historical snapshots; rolling-horizon optimization remains deferred.

## Routing and reporting

- `dynamic_mci/simulation/route_precalculator.py` publishes external Valhalla route information for station-to-MCI, MCI-to-hospital and hospital-to-MCI routes, with current and historical versions.
- Keep this external product independent of optimizer routing calls. Do not make the optimizer read the exported route files or substitute them for its current route calculations.
- Preserve dynamic route refresh after observed road changes, route version history, geometries, travel times and route success/error information.
- User-authorized exception (2026-12-08): `routing_mode: "REPLAY"` with `route_replay_file` answers `get_route` from `data/route_cache/camden_yards_valhalla_routes.json`, built by `experiments/build_route_cache.py` from published runs' recorded Valhalla routes. Replay refuses unrecorded pairs and any request while road closures are active, never falls back to live Valhalla, and labels routes `VALHALLA_REPLAY`. Default remains `VALHALLA`. Use it for runs without road closures on machines without Valhalla; report replayed routes as recorded, not freshly calculated.
- Preserve native Gurobi logs, mathematical model exports, solution exports, variable mappings, decision summaries and configured reporting controls.
- Preserve timestamped simulation outputs, scenario snapshots, patient and event reports, capacity histories, personnel timelines and Excel reports, including `dynamic_mci/reporting/integrated_report.py`.
- Record computational runtime and optimization performance without accessing or exposing license credentials. Distinguish solver runtime from total dispatch and simulation runtime, and report termination status and configured gaps with performance results.

## Validated regression benchmarks

Checkpoint `9520d2a`, Camden Yards Dynamic:

| Selected patients | Selected ambulances | Policy | Observed delivery makespan | Delivered | Expectant | Internal validation |
| ---: | ---: | --- | ---: | ---: | ---: | --- |
| 4 | 12 | NORMAL | 19.5 minutes | 3 | 1 | PASS |
| 4 | 12 | FAIR | 19.5 minutes | 3 | 1 | PASS |
| 4 | 2 | FAIR | 92.25 minutes | 3 | 1 | PASS |

The corresponding saved route products show 40/40 successful Valhalla routes. These results were confirmed by inspecting saved artifacts; that inspection was not a fresh execution of the experiments. Reproduce the selected counts and effective policy explicitly when rerunning; current defaults can differ from benchmark settings.

## Remaining priorities, in order

1. Validate the FAIR single-hospital exception, including fleet-wide history and patient-specific alternatives.
2. Validate first-N patient and ambulance inventory selection, capping and dependent-record consistency.
3. Audit scenario-specific configuration overrides and effective settings.
4. Validate dynamic Valhalla route information refresh and historical/current version consistency.
5. Improve expectant and BLACK outcome reporting while preserving clinical logic and avoiding unsupported mortality claims.
6. Prepare reproducible large-scale sensitivity experiments using existing gold CSV inventory, capped at actual availability.
7. Record computational runtime and optimization performance.

These priorities are a roadmap, not evidence that validation has already been completed. Preserve existing objective functions, clinical simulation logic, Gurobi reports and external route products throughout this work.

## Development restrictions

- Do not modify the dashboard, frontend or dashboard application behavior.
- Do not implement rolling-horizon optimization.
- Do not generate synthetic resource inventory. The user approved 1,000 synthetic patients with the proposed deterioration/stabilization assumptions and authorized the specific Dynamic resource/configuration updates described above.
- Do not access, expose, copy into artifacts or commit Gurobi license credentials.
- Do not push to `main` or `clean`.
- Do not commit or push any changes without explicit user approval.
- Keep changes scoped to the authorized task and run appropriate validation for code changes. Preserve the sequential regression baseline and identify any deviations explicitly.

## Current phase: preliminary publication and sensitivity preparation

- Publish the three validated benchmark runs locally under `dynamic_mci/results/preliminary_validation`. Preserve source outputs, actual requested/selected inventory counts and original run IDs. Exclude raw solver logs and credentials; screen other published artifacts and remove personal workbook metadata.
- Use `camden_yards_dynamic` as the corrected gold resource source: 12 ambulance/EMS units plus one fire unit, with 28 personnel total. The citywide variant's four additional fire/EMS units are not the requested inventory. Prepare a separate `camden_yards_gold` scenario with synthetic patients.
- The user approved 1,000 synthetic patients with configurable seed 42 and overall proportions BLACK 1%, RED 7%, YELLOW 25%, GREEN 67%. Preserve representative nested prefixes and matching patient-dynamics records. Approved stage thresholds are RED 30, YELLOW 45, GREEN 90 minutes; stabilization multiplier is 0.5. Initially BLACK uses threshold zero, multiplier 1.0, no automatic transport. These are synthetic, not clinically validated parameters.
- Use NORMAL for the requested full-resource run. Both Dynamic and Gold include all 99 reference station locations and 14 reference hospitals; 12 stations have assigned resources. Preserve existing station exits, hospital entrances and 999 available-bed placeholders. Licensed capacity is descriptive, not MCI availability. Back up the explicitly replaced Dynamic files locally and record reference hashes and transformations.
- The proposed sensitivity baseline is eight ambulances; 25%, 50%, 75%, 100%, 125%, 150% correspond to 2, 4, 6, 8, 10, 12 ambulances. Cap selection at existing inventory. Pair NORMAL/FAIR experiments on identical cohorts and resources and rerun triage when inventory changes.
- Automated experiments must use isolated configuration and scenario copies, without modifying global defaults or source scenarios. Preserve sequential objectives, clinical logic, routing products and native solver reporting.
- Record actual resource percentages, initial and final patient states, delivery and utilization metrics, computational performance, validation, run IDs and code provenance. Distinguish initially BLACK patients from patients who deteriorate to BLACK. Do not label modeled expectant outcomes as deaths.
- The corrected existing environment executable is `C:\Dev\Maryland_MCI_Consolidated_Working_Package\.venv\Scripts\python.exe`; the earlier path without the separator before `.venv` does not exist on this machine.
- A separate `camden_yards_gold_300_slower` variant selects the first 300 original Gold patients with the same resources and NORMAL policy. GREEN uses a user-requested 360-minute deterioration interval; YELLOW uses a stated 180-minute modeling assumption. RED remains 30 minutes; stabilization and all simulator logic are unchanged. Preserve the original 1,000-patient Gold experiment and distinguish prepared input from a completed run.
- The user authorized two additional fire trucks colocated with EMS stations for the 300-patient experiment. `camden_yards_gold_300_slower_3fire` reuses citywide F002 at S002 and F003 at S003, with their eight existing crew records. Total inventory: 12 ambulances, three fire units, 36 personnel. Preserve the one-fire variant for comparison. These are existing scenario-derived records, not verified operational rosters; do not invent additional resources. Personnel retain existing care scheduling behavior, including triage and reassessment as well as stabilization.
- Latest user correction: apply F002/F003 and their eight personnel to `camden_yards_dynamic` itself, in `response_units.csv` and `ems_personnel.csv`. Dynamic is the active scenario, not Citywide. Its updated EMS resource inventory is 12 ambulance units plus three fire units, 36 personnel, NORMAL policy. The replaced files are backed up locally and `fire_support_provenance.json` records the change. This resource-only update does not change Dynamic's patient inventory or represent a completed simulation run.
- Subsequent explicit user approval replaces the active Dynamic patient inventory with the first 300 Gold patients (3 BLACK, 21 RED, 75 YELLOW, 201 GREEN), with GREEN 360/YELLOW 180/RED 30-minute intervals. Keep NORMAL, all 12 ambulances, three fire units and 36 personnel. Original Dynamic patient files/configuration are backed up locally; `research_scenario_provenance.json` records the replacement. Historical four-patient outputs and the original Gold scenario remain unchanged. Do not treat current Dynamic inputs as the original regression inputs; reproduce historical benchmarks from their snapshots or checkpoint.
- Latest clarification supersedes RED 30 and the fixed-per-patient interpretation for active Dynamic: use `deterioration_minutes_by_triage = {"GREEN": 360, "YELLOW": 180, "RED": 60}`. Each transition resets exposure and the patient's current true category selects the next interval. Existing stabilization, assessment timing, observation separation and commitment behavior remain. The new map is opt-in; scenarios without it retain their legacy patient-specific thresholds and original results. These are user-specified synthetic assumptions, not clinically validated waiting-time limits.
- Latest randomization update for active Dynamic: sample and persist independent uniform stage intervals per non-BLACK patient with seed 42: GREEN-to-YELLOW 180–1440 minutes (3–24 hours), YELLOW-to-RED 90–180, RED-to-BLACK 30–60. Patient-specific CSV stage values override fixed category fallbacks; never redraw during simulation, reoptimization or resource selection. Use the same saved patient draws for paired policies and resource comparisons. Draws remain hidden simulator parameters. The requested staffing-ratio interpretation is still pending; existing stabilization remains one available provider per assigned patient. Do not apply full stabilization benefit to everyone. Parameter changes are not a completed rerun or a GitHub publication.
- The user subsequently authorized the randomized rerun and GitHub publication. Run `integrated_20261208_005453_32ab921f` uses the same 300 patients and resources, NORMAL, seed 42 and a 1440-minute horizon. Validation PASS; 240 delivered, 59 expectant, one waiting, last observed delivery 1437 minutes. The incident is incomplete at the cutoff; do not present this as completed-incident makespan. Publish separately under `outputs/published/dynamic_300_randomized_normal/`, preserving earlier runs and excluding raw solver logs.
- Independent follow-up audit found 337 overlapping personnel task pairs in that historical run despite its original internal PASS. Command handover synchronization and initial-triage/transport exclusivity were reproduced as expected failures; the subsequently approved shared scheduler must pass those invariants without expected-failure wrappers. Never equate text-merge compatibility or the historical PASS with operational feasibility.
- Latest authorized update: enable `green_hold_enabled` by default as an integrated eligibility gate. Hold GREEN transport while released/known casualties remain untriaged; continue feasible RED/YELLOW transport. If urgent patients lack compatible beds/routes, keep GREEN held until triage completes, then restore ordinary feasibility. Use optimizer-known categories, not hidden truth; exclude unreleased future casualties from the untriaged count. Log activation/release/reason changes and policy metadata. Do not change Gurobi objectives.
- Reference preparation is authoritative in `experiments/prepare_reference_data.py`; the old `data/reference/apply_real_baltimore_data.py` delegates to it and defaults to a single-scenario dry run. Preserve licensed capacities, scenario availability/trauma/geography, entrances/exits and extra columns; write field/source provenance. Never regenerate fleets/personnel or reset availability to 999. Immutable gold sources are read-only; actual application backs up scenario inputs and is idempotent. The separate 29% capacity replacement is approved below.
- Preserve every published run and its old configuration. New GREEN-hold, shared-scheduler or expanded-resource runs require fresh timestamp/UUID run IDs and resolved scenario snapshots. This update does not authorize committing, pushing or running the full sensitivity matrix.

## Approved resource expansion and shared scheduler (current authority)

This approval supersedes earlier resource-count, fixed-deterioration, placeholder-bed and pending-approval descriptions above; those descriptions document historical experiments.

- Active Dynamic inventory: 49 ambulances (12 municipal, 28 hospital-staged private, seven private depot, two MedStar ALS standby), three fire/EMS units and 110 personnel. No BLS van. Preserve existing records and the saved 300-patient cohort, seed and stage deterioration draws.
- Additional ambulance crews contain one ALS and one BLS clinician as an explicit synthetic staffing assumption, not a verified provider roster. Approved staging coordinates are approximate scenario locations; retain their provenance and confidence limitations. These specifically approved synthetic resource records are an exception to the general prohibition on invented inventory; no further additions are authorized.
- Baseline request time is minute zero. MedStar is physically at the CCP and available at zero without a route request. Hospital-staged private mobilization is 10 minutes; depot mobilization is 15 minutes. Initial arrival equals request plus mobilization plus exactly one travel leg. Timing maps and unit overrides are configurable and recorded.
- Hospital availability is floor(0.29 * mean(licensed_beds_fy2026, imap_license_capacity)), totaling 1,371 beds across 14 hospitals. Preserve both source columns, trauma, hospital coordinates and entrances. This is estimated allocatable simulation capacity, not measured real-time emergency department or trauma availability.
- `experiments/install_resource_expansion.py` installs the approved reviewed draft once after backing up all inputs; `resource_expansion_provenance.json` records backup, hashes, calculations, counts and assumptions. Reference preparation must preserve this availability on subsequent runs.
- The integrated scheduler is the authoritative personnel clock for initial triage, command, reassessment, stabilization and the full loading/transport/turnover/return cycle. Standalone triage is a preview; its assessment times cannot be imported as executed facts. Record actual initial assessments and command transfer. Require arrived, complete, free crews before loading. Pending assessments stay unassigned until actual providers are available, so departing crews cannot retain future tasks.
- Start command with an eligible MedStar clinician at zero; transfer chronologically to eligible arrived fire personnel. Release the outgoing commander before transport. Independent interval auditing must detect overlaps and pre-arrival activity; do not hide them with reporting changes. Urgent transport may proceed before initial triage completes. GREEN hold release uses actual executed initial-triage completion, excluding unreleased casualties as before.
- Ordinary first-N scaling preserves the two MedStar rows and counts them within N. Order: MedStar pair, municipal A001-A012, hospital H001-H014 with two units per site, depot 001-007. N below two requires an explicit composition change using `prepositioned_ambulance_count`. Report category/provider composition. Fixed-order quantity experiments, composition experiments and timing experiments answer different research questions.
- Both JSON and Python global defaults remain NORMAL with null/None patient and ambulance counts. Active Dynamic explicitly selects its existing 300 patients. FAIR remains optional. Do not change the Gurobi formulation, objectives, clinical progression, dashboard or hidden-state separation; no joint-batch or rolling-horizon implementation.
- Validation authorization is limited to unit/acceptance tests and a small isolated integrated scenario using existing patient rows and all resources. Convert the two expected failures to passing acceptance tests. Present personnel, command, GREEN hold, capacity, ambulance, routing and Gurobi-report results before the full 300-patient experiment. `experiments/validate_expansion.py` creates a unique 50-patient copy without rewriting patient CSVs.
- No large-scale experiments, full 300-patient run, commit, merge or push without further explicit approval. Preserve all published results and never overwrite an old run.
- Subsequent user approval authorizes one checkpoint commit of the validated expansion/policy changes and screened 50-patient acceptance publication under `dynamic_mci/results`, followed by a push only to `origin/brianna-dynamic-mci`. Do not merge into main or clean. After the checkpoint, provide copies of the existing batch optimizer, sequential dispatcher, integrated scheduler and engine for independent review; do not modify either formulation or run the full 300-patient experiment.
- After checkpoint `16c7f9d`, the user explicitly approved one full 300-patient baseline: all 49 ambulances, three fire/EMS units, 110 personnel, 1,371 estimated beds, NORMAL assignment/observation, GREEN hold, sequential dispatch, zero MIP gaps, native reports and 1,440-minute horizon. Preserve saved draws/seed 42 and all approved operational assumptions. Run a fresh independent triage preview plus actual integrated assessments; the preview must not govern execution. Validate and prepare screened publication under `dynamic_mci/results`, retaining all previous runs. This approval does not authorize committing, merging, pushing, a sensitivity matrix, patient generation or either formulation changing.
- Latest approval authorizes committing the reviewed implementation and screened 50-/300-patient results and pushing only to `origin/brianna-dynamic-mci`, preserving full run ID `integrated_20261208_023023_ab90e7ce`. Do not merge into main or clean or change either formulation. The saved full-run primary checklist contains 30 passing checks, correcting the earlier conversational count of 31; six separately recorded supplemental reconciliations also pass. The original 48 tests plus five reporting/publication tests (53 total) pass. Preserve recorded execution artifacts and document current checkpoint verification separately.

## Approved ED treatment-space revision (latest authority)

- Preserve checkpoint `dcb7479`, diagnostic run `integrated_20261208_023023_ab90e7ce`, all published reports/snapshots, 300 patients and saved deterioration draws, 49 ambulances, three fire/EMS units and 110 personnel. No dashboard changes.
- The user now authorizes changing the sequential dispatch feasible assignment set and capacity constraints from patient/hospital to patient/hospital/space, and extending the reservation ledger. This supersedes earlier blanket formulation freezes only for this approved scope. Do not change the four lexicographic objectives, implement rolling horizon/joint batch, or modify the separate static batch optimizer.
- Primary candidate source: original MHCC FY2025 Chartbook Table 13, PDF pages 24-25 (printed 19-20), explicitly dated June 1, 2024. Extract monitored/non-monitored counts for all 14 hospitals. Retain source URLs, hashes, dates, definitions, campus scope and licensed inpatient fields. Do not infer staffed/unoccupied/currently available capacity from published spaces; do not fabricate missing values.
- ED fields: `ed_monitored_spaces`, `ed_non_monitored_spaces`, `ed_total_treatment_spaces`, `available_monitored_beds`, `available_non_monitored_beds`, source/date/definition, `capacity_method`, `capacity_provenance`. Both preparation entry points must retain them. Default regeneration preserves approved values; explicit recalculation is review-only unless separately authorized.
- Preserve `LICENSED_INPATIENT_ESTIMATE` for the original capacity and compatibility snapshot. `ED_TREATMENT_SPACE_ESTIMATE` uses separately floored pools: floor(monitored*f), floor(non_monitored*f); their sum is a reporting total, never a third pool. Experimental fraction defaults to 0.29 in Python configuration and supports global/scenario/hospital overrides. No minimum-one adjustment or capacity inflation.
- Both hospital designation and space compatibility apply to optimizer-known triage. RED/YELLOW require monitored space at a Level II, Level I or dedicated PARC receiving service. GREEN uses only non-monitored general-ED space, including Level I/II general EDs; never dedicated Shock Trauma. Level III and non-trauma general EDs receive GREEN only under this conservative trauma-focused research assumption, not a universal START rule. BLACK receives no automatic transport; no GREEN monitored overflow.
- Verify adult trauma designations against MIEMSS; report discrepancies before changing existing labels. H001 combines UMMC and Shock Trauma. Its general ED and dedicated trauma service must be distinct for eligibility, without double-counting spaces or creating staging resources. MHCC UMMC 72 monitored/17 non-monitored (2024) and provider TRU 13 bays (document updated July 24, 2020) do not establish non-overlap. Keep installation blocked pending verified service scope and approval of representation; do not add the counts.
- A nonempty feasible set selects exactly one patient/hospital/space assignment per free ambulance, sequentially in the existing order. Feasible-variable filtering enforces designation, space, positive remaining capacity and route eligibility. An empty set yields a reasoned no-dispatch outcome without constructing an infeasible MILP. Preserve objective priorities, signs, tie-break order, configured MIP gaps and native reports.
- Separate non-reusable ledgers conserve initial = available + reserved + cumulative admitted per receiving service/space. Reserve at commitment; admit against the same reservation at arrival. No discharge, bed release, replenishment, treatment-duration or throughput process. FAIR alternatives must have the required space remaining and a feasible route; physical parent hospital identity governs history across receiving-service IDs.
- Preserve actual shared-clock triage, GREEN hold, NORMAL defaults, optional FAIR, personnel exclusivity, chronological command transfer, complete crews, loading/travel/60-minute turnover/return, stabilization, reassessment and information boundaries. Capacity blocking is an operational reason, not an expectant/BLACK classification.
- Prepare static capacity/compatibility max-flow assessments at 10%, 20%, 29%, 40%, 50%, 75%, 100% against initial 21 RED/75 YELLOW/201 GREEN/3 BLACK and prior realized 22 RED/100 YELLOW/175 GREEN (reference only). Shared pools cannot be summed independently by category. These are static audits, not new dispatch optimizers or simulation sensitivity experiments.
- Reports must add selected space, per-type initial/reserved/admitted/remaining capacity and saturation times, designation/type-capacity/route blockages and unserved patients, while preserving old reports. Keep retrospective true state separate from optimizer input.
- Source/data preparation, constraint implementation and deterministic unit tests are authorized now. Present source data, unresolved H001 scope/proposal, estimated pools, static feasibility, equation-to-code mappings, changed files and test results. No revised full experiment, FAIR/resource experiment, installation of unsupported values, commit, merge or push without new explicit approval. Tiny deterministic FAIR policy unit tests are authorized acceptance tests, not scenario experiments.

## Approved provisional H001 installation and FAIR publication (current authority)

This later explicit approval supersedes the pending H001 installation and experiment/publication restrictions above for this experiment only.

- Install the verified 14-hospital MHCC Table 13 inventories, with 29% availability rounded down separately by hospital and type. Published counts are 635 monitored/225 non-monitored; estimated initial pools are 176 monitored/58 non-monitored (234 total). Only 75 monitored spaces are at eligible trauma services; 58 non-monitored spaces are GREEN-compatible. Do not increase capacity or relax compatibility to guarantee transportation.
- H001 provisionally uses the published UMMC 72 monitored/17 non-monitored inventory as one combined physical limit, yielding 20/4 estimated available spaces. Scope overlap with dedicated Shock Trauma remains unresolved. Do not add the historical 13 resuscitation bays. `H001_TRU` and `H001_ED` are receiving destinations sharing the single physical H001 ledger, route and resource site. RED/YELLOW use TRU monitored space; GREEN uses general ED non-monitored space. No additional capacity, staging, ambulance or critical-care constraint is created.
- The user explicitly resolved the out-of-order NORMAL approval in favor of FAIR: execute and publish only the isolated FAIR experiment under `dynamic_mci/results/expanded_300_fair_ed_capacity`. Keep both global defaults and the active Dynamic scenario NORMAL. Do not execute the alternative NORMAL experiment or additional sensitivities.
- Preserve all 300 existing patients/draws, seed 42, 49 ambulances, three fire/EMS units, 110 personnel, GREEN hold, NORMAL observation, sequential dispatch, zero relative/absolute MIP gaps, unchanged four objectives, 1,440-minute horizon, 60-minute hospital turnover and approved mobilization/clinical/personnel assumptions. Fresh standalone triage is provenance only; actual integrated assessments govern GREEN hold and execution.
- FAIR history is fleet-wide across physical parent hospitals. A repeat is allowed only when the same patient has no other feasible hospital satisfying designation, required space, remaining capacity and route feasibility. Report restrictions, changed assignments, justified exceptions and outbound travel penalty relative to the same patient's nearest feasible pre-FAIR destination at that decision. This local comparison is not a counterfactual full NORMAL experiment.
- Validate before publication: patient/draw preservation, personnel exclusivity/arrival, complete crews, command chronology, actual triage and hold, both capacity ledgers, admissions/reservations, reuse, compatibility, solver statuses/gaps/objectives and Valhalla products. Capacity blockage is not clinical BLACK. If patients remain unserved, last delivery is not complete incident clearance.
- Preserve unique run IDs and previous results/checkpoint `dcb7479`. Publish complete screened Excel/CSV/JSON, model/solution/decision exports, route products, exact snapshots, configuration, provenance and validation evidence. Keep raw credential-bearing solver logs and raw public staff-contact source documents local; publish safe source counts, URLs and hashes. Verify workbooks and snapshot identity. Legacy reproduction uses the complete immutable legacy snapshot, including its compatibility matrix, not only a capacity-method toggle.
- The user authorizes committing the validated implementation and FAIR results with message `Implement acuity-specific ED bed capacity and validate revised 300-patient MCI experiment`, then a normal push only to `origin/brianna-dynamic-mci`. No force push or merge into main/clean. Do not proceed afterward with critical care, monitored overflow, FAIR/NORMAL repeats or resource sensitivities.
- Completed FAIR run `integrated_20261208_040408_0d09b73c`: 133 delivered (21 initial RED,54 YELLOW,58 GREEN),98 expectant (3 initially BLACK,95 newly BLACK),69 unserved; incident incomplete, last delivery264.75 minutes. Actual triage/GREEN release26.25; command MedStar0/fire4.5. All107 software tests and58 independent full-run checks pass; all133 solves OPTIMAL,149/149 external routes successful. FAIR affected49 assignments with23 justified repeats and263.63435 additional local outbound minutes. Preserve the distinction between this local travel metric and a full NORMAL counterfactual.
