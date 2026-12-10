# Validated 300-patient FAIR experiment with acuity-specific ED capacity

Run ID: `integrated_20261208_040408_0d09b73c`.
The user's final clarification selects FAIR instead of the preceding NORMAL
approval. This is the only revised full experiment executed. Global defaults
and active Dynamic remain NORMAL; FAIR applies to this isolated run only.

## Results and validation

| Outcome | Count |
| --- | ---: |
| Existing patients accounted for | 300 |
| Delivered | 133 |
| Clinical expectant | 98 |
| Initially BLACK | 3 |
| Newly deteriorated to BLACK | 95 |
| Remaining unserved | 69 |
| In transport at horizon | 0 |

The incident was **not fully cleared**. Last delivery at264.75 minutes is an
observed delivery makespan, not a complete incident-clearance time. Final status
is133 DELIVERED,98 EXPECTANT,65 WAITING and4 REASSESSING. BLACK/expectant is a
modeled disposition and does not establish death; delivery does not establish
survival. Capacity shortage never assigns clinical BLACK.

| Initial category | Initial | Delivered | Expectant | Unserved | Mean / median / max delivery, min |
| --- | ---: | ---: | ---: | ---: | --- |
| RED | 21 | 21 | 0 | 0 | 32.11 /31.50 /46.50 |
| YELLOW | 75 | 54 | 21 | 0 | 89.93 /105.75 /144.75 |
| GREEN | 201 | 58 | 74 | 69 | 210.28 /220.50 /264.75 |
| BLACK | 3 | 0 | 3 | 0 | Not applicable |

Assignment-known categories delivered:21 RED,54 YELLOW,58 GREEN.
Final true categories:32 RED,62 YELLOW,108 GREEN,98 BLACK. Final EMS-observed
categories:31 RED,62 YELLOW,109 GREEN,98 BLACK. Unserved true categories are
10 RED,9 YELLOW,50 GREEN; observed categories10 RED,8 YELLOW,51 GREEN.
Transitions:93 GREEN-to-YELLOW,106 YELLOW-to-RED,95 RED-to-BLACK. The full
initial/final/disposition transition matrix is in the analysis workbook and CSV.

All107 software acceptance tests passed (zero failures, errors, skips or expected
failures), and all58 independent full-run checks passed. Original personnel and
command regressions pass without expected-failure wrappers. Personnel have zero
overlaps or pre-arrival tasks; complete crews, reuse/60-minute turnover, loading,
compatibility, reservation/admission conservation, zero gaps, source/draw identity
and all native decisions were checked. See `software_test_evidence.json` and
`ed_experiment_validation.json` for exact test/check names and provenance. The
original104-test evidence is preserved; final107-test evidence is under
`analysis_revisions/publication_screening_fix/software_test_evidence.json`.
The additional tests verify source URLs containing a public home-path segment are accepted
while actual user-home paths remain rejected, and a failed ED audit blocks
publication. No source values or simulation outcomes changed during publication.

MedStar established command at minute0; fire took command chronologically at4.5.
Actual integrated initial triage completed at26.25, releasing GREEN hold then.
First urgent assignment was0.75; transports were not delayed until triage ended.
The fresh independent triage preview completed at12.234 but was never supplied
as executed assessment times. See `stage_execution.json` and `triage_preview`.

## Capacity, sources and assumptions

MHCC FY2025 Chartbook Table13 is dated June1,2024 (PDF pages24-25 /printed19-20).
Source counts total635 monitored plus225 non-monitored. Initial estimates use
`floor(source_spaces * 0.29)` separately for each hospital and type, yielding
176 monitored plus58 non-monitored, total234. The29% fraction is an experimental
assumption, not measured occupancy, staffed availability or real-time ED capacity.
Licensed inpatient source columns, trauma labels, coordinates, ambulance entrances
and provenance remain preserved. Non-treatment spaces and extra pediatric counts
are excluded. No critical-care capacity constraints are modeled.

H001 provisionally uses the published UMMC72 monitored/17 non-monitored inventory
as the **combined physical limit**, yielding20/4. Whether the original table
includes dedicated Shock Trauma spaces remains unresolved. The historical13 TRU
bays are **not added**. Known RED/YELLOW use destination H001_TRU; known GREEN
uses H001_ED. These destination labels share H001's single two-pool ledger and
existing route; they do not create extra capacity or ambulance staging resources.

RED/YELLOW require monitored space at LevelII-or-higher trauma services. GREEN
uses only non-monitored general-ED space, including LevelI/II hospitals, and cannot
use dedicated Shock Trauma. BLACK has no automatic transport. These are conservative
trauma-focused research assumptions, not universal START referral requirements.
No monitored overflow for GREEN, bed reuse, replenishment, discharge, treatment
duration, throughput estimate or capacity inflation is introduced.

Only75 monitored spaces are designation-compatible. All75 and all58 non-monitored
spaces were admitted, with zero outstanding reservations. The remaining101
monitored spaces are at hospitals incompatible with RED/YELLOW under this policy.
Each type conserves initial = remaining + reserved + cumulative admitted.
The aggregate available_beds field is reporting only, never a third capacity pool.
Hospital-by-type utilization and first zero-availability timestamps are in
`ed_hospital_space_utilization.csv`. Initially zero pools are explicitly labeled;
minute0 unavailability is not an observed real-world saturation event.

The static max-flow analysis in `source_provenance` covers10/20/29/40/50/75/100%
availability for initial21R/75Y/201G and previous-reference22R/100Y/175G.
At29%, both frozen mixes admit at most133; initial shortfalls are21 monitored
and143 non-monitored. This is a structural capacity bound, not a forecast under
deterioration or a new simulation optimizer. Previous realized counts are only a
reference. The legacy1,371 inpatient estimate remains reproducible using its full
immutable original snapshot, including the old compatibility matrix, at checkpoint
`dcb7479`; do not reproduce it by toggling the capacity method alone.

See `source_provenance/mhcc_table13_ed_capacity.csv` for all14 original source
counts/crosswalks, `trauma_designation_audit.csv` for MIEMSS verification, and
`original_source_verification.json` for original URLs/hashes. That verification
JSON intentionally retains its historical pre-approval status; the current scope
is this approved provisional representation. Raw provider/source documents with
public staff contact details remain local and unmodified; safe provenance and
MHCC table-page renderings are retained in the repository reference directory.

## Mathematical constraints and FAIR

Each available ambulance solves the existing sequential binary problem over
feasible patient/hospital/space triples x[p,h,s]. Hospital designation, required
space, positive remaining capacity and routes filter the variable set F.
For nonempty F, sum_F x=1 and sum_p x[p,h,s]<=B[h,s,t]. Existing personnel,
command, patient eligibility and GREEN gates remain in force. For empty F, record
no-dispatch reasons without an unnecessary infeasible model. No hidden true
patient state or unobserved event enters the optimizer.

The unchanged lexicographic objectives maximize known triage priority, maximize
waiting time, minimize outbound hospital travel, then apply deterministic tie
breaking. All133 models terminated OPTIMAL with configured relative/absolute
MIP gaps0.0; cumulative solver runtime1.301 seconds. Zero-gap optimality applies
to each dispatch problem, not global incident-level optimality. See the reference
`MATHEMATICAL_MAPPING.txt` for equations and code mappings.

FAIR uses fleet-wide committed physical-hospital history. An alternative must be
feasible for the same patient, including designation, required space, remaining
capacity and route. Consecutive repeats are permitted only without an alternative.
FAIR affected49 assignments/destinations;119 assignments had candidate restrictions;
23 consecutive repeats were justified. Additional outbound travel was263.63435
ambulance-minutes versus each selected patient's nearest feasible pre-FAIR
destination at that decision. This is a local comparison, not a full NORMAL
counterfactual or an estimated causal change in outcomes. Equal-time destination
changes are counted independently of travel penalty. See `ed_fair_decisions.csv`.

There were113 distinct patients ever observed blocked by monitored capacity and
141 by non-monitored capacity; reason counts may overlap. At the horizon18
observed urgent and51 observed GREEN patients had no compatible capacity.
No designation-only or route-only blockage occurred; designation constraints
still excluded the101 unused monitored spaces. Compact empty-set evidence
records1,592 checks and327 coalesced patient/reason records. First/last observation
times and counts are sampled evidence, not continuous blocked durations.

## Resources, runtime and reproduction

Inventory remains49 ambulances (2 MedStar standby,12 municipal,28 hospital-staged
private,7 depot),3 fire/EMS units,110 personnel. No BLS van. All300 existing
patients and persisted deterioration draws/seed42 are unchanged. Mobilization,
stabilization, reassessment, loading, NORMAL observation and1,440-minute horizon
are unchanged. No dashboard, batch optimizer or clinical progression change.
Ambulance delivered trips by category: standby6,municipal36,hospital-staged81,
depot10. Detailed ambulance/personnel activity utilization is in the CSVs/workbook.

Integrated execution took35.594 seconds; both fresh stages took38.944 seconds.
All149/149 external Valhalla routes succeeded; exports remain independent of
optimizer routing calls. Native model/solution/mapping/decision exports are included
for every solve. Raw Gurobi logs remain local and unread because they may contain
license credentials; they are excluded from GitHub. Other original reports remain
preserved. Workbook publication strips only author metadata and verifies XML.

Run from dynamic_mci with the project's configured Python environment:

```
python -B -m experiments.validate_ed_revision NEW_EVIDENCE_DIRECTORY
python -B -m experiments.prepare_ed_policy_review --approved-h001
python -B -m experiments.run_ed_capacity_experiment --prepare-only
python -B -m experiments.run_ed_capacity_experiment --execute NEW_PREFLIGHT_JSON
python -B -m reporting.ed_experiment_audit NEW_RUN_DIRECTORY
python -B -m reporting.publish_results --run NEW_RUN_DIRECTORY --destination NEW_RESULTS_DIRECTORY
```

The preparation command backs up inputs, preserves NORMAL active/default and
freezes isolated FAIR inputs; inspect its printed inventory and resolved config
before execution. These are reproduction instructions, not authorization for a
further experiment. Existing result directories reject overwrite. Exact hospital
and ambulance snapshot bytes match the experiment; snapshot config equals the
resolved config semantically and may differ in JSON serialization. Checksums in
the publication manifest cover the screened copies. Run preflight records the
pre-install backup, exact input hashes and unchanged simulation code. Git parent
was dcb7479 with the reviewed implementation uncommitted at execution; this
publication's checkpoint contains that implementation and all prior results.
No NORMAL, resource sensitivity, critical-care or overflow experiment followed.
