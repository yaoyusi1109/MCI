# Expanded 300-patient FAIR experiment: acuity-specific ED capacity

[Open the validated run and full methodology](integrated_20261208_040408_0d09b73c/README.md).

Run `integrated_20261208_040408_0d09b73c` preserves the existing 300 patients,
49 ambulances, three fire/EMS units, 110 personnel and saved deterioration draws.
FAIR applies only to this experiment; NORMAL remains the global default.

| Result | Value |
| --- | ---: |
| Delivered | 133 |
| Clinical expectant | 98 (3 initially BLACK; 95 newly BLACK) |
| Remaining unserved | 69 |
| Last observed delivery | 264.75 minutes |
| Incident fully cleared | No |
| FAIR affected assignments | 49 |
| Justified consecutive-hospital exceptions | 23 |
| Additional local outbound travel | 263.63435 ambulance-minutes |
| Software tests / independent run checks | 107 / 58, all PASS |

Estimated capacity is 176 monitored +58 non-monitored spaces. Under the approved
designation rules, only75 monitored and58 non-monitored spaces are compatible;
all133 were admitted. The remaining101 monitored spaces are at non-trauma sites.
H001 provisionally shares one published72/17 physical inventory across general ED
and dedicated trauma destinations. No historical13-bay addition, monitored
overflow, critical-care constraint or bed reuse is included. The assumed29%
availability is not measured real-time occupancy or staffed capacity.

- [Analysis workbook](integrated_20261208_040408_0d09b73c/MCI_ED_Experiment_Analysis.xlsx)
- [Complete simulation workbook](integrated_20261208_040408_0d09b73c/MCI_Dynamic_Results.xlsx)
- [58-check validation evidence](integrated_20261208_040408_0d09b73c/ed_experiment_validation.json)
- [Final 107-test evidence](integrated_20261208_040408_0d09b73c/analysis_revisions/publication_screening_fix/software_test_evidence.json)
- [Exact scenario snapshot](integrated_20261208_040408_0d09b73c/scenario_snapshot)
- [Source provenance and static feasibility](integrated_20261208_040408_0d09b73c/source_provenance)
- [FAIR decision details](integrated_20261208_040408_0d09b73c/ed_fair_decisions.csv)
- [Hospital utilization and saturation by space type](integrated_20261208_040408_0d09b73c/ed_hospital_space_utilization.csv)

All prior experiments remain unchanged. Native mathematical models, solutions,
mappings, solver summaries and external Valhalla exports are included. Raw solver
logs and source documents containing public staff contacts remain local and are
excluded from publication. Both Excel workbooks were verified to open. Additional
travel is a same-patient decision-time comparison, not a paired NORMAL experiment.
Zero MIP gaps and OPTIMAL status apply to individual dispatches, not global
incident optimality. BLACK/expectant does not establish death.
