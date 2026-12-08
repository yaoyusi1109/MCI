Approved 300-patient expanded NORMAL baseline (local review copy)

Run: integrated_20261208_023023_ab90e7ce
Open that subdirectory's baseline_report.txt for the complete readable report,
MCI_Baseline_Analysis.xlsx for all summary tables and the outcome transition
matrix, and MCI_Dynamic_Results.xlsx for the preserved integrated report.
baseline_validation.json records all 30 primary full-run checks passing.
Six supplemental reconciliations are recorded in baseline_analysis_manifest.json.
The previously stated count of 31 primary checks was a reporting error; a fresh
checkpoint audit reproduced all 30 checks and verified the supplemental evidence.
checkpoint_verification.json records the current software tests and checksums.
Individual
CSV tables, raw structured results, resolved inputs, actual triage, independent
triage preview, native model/solution/decision exports and external route products
are included. publication_manifest.json records source/published SHA-256 hashes.

Baseline: 300 existing patients; all 49 ambulances; three fire/EMS units;
110 personnel; 1,371 estimated allocatable hospital beds; NORMAL hospital
assignment and optimizer observation; GREEN hold; SEQUENTIAL_DISPATCH;
relative/absolute MIP gaps zero; native Gurobi reports; 1,440-minute cutoff;
saved patient-specific deterioration draws and seed 42. Operational assumptions,
both Gurobi formulations and the dashboard were not changed.

297 patients delivered; three initially BLACK/expectant; zero newly BLACK;
zero remaining unserved/in transport. Delivery makespan 514.5 minutes.
Actual triage and GREEN release: 26.25 minutes. Independent preview 12.234 minutes
was not supplied to the integrated scheduler. Urgent assignments began at 0.75.
MedStar command at zero; transfer to fire F002 at 4.5. Zero personnel overlaps,
zero pre-arrival tasks, complete transport crews, all ambulances returned.
297 reservations/admissions reconcile; zero outstanding reservations;
1,074 beds remain. All 297 Gurobi solves report OPTIMAL. All 149 external route
records succeed (148 Valhalla, one exact-zero CCP route).

The implemented model optimizes one dispatch at a time, using known triage
priority, waiting time, travel and deterministic tie-break objectives. The legacy
primary_objective config label is not an implemented makespan objective. Zero-gap
individual-dispatch optimality does not establish global incident optimality.
BLACK/expectant are not verified deaths and delivery does not establish survival.
True and EMS-observed final categories are reported separately.

The initially flagged crew-cycle audit was corrected to match a reused ambulance
to its subsequent return, excluding the preceding trip's same-timestamp return.
Original audit and explanation are retained in analysis_revisions/initial_cycle_audit;
the simulation schedule was unchanged. Additional failed-analysis files remain
in the original local run directory; publication contains the corrected report
plus the initial validation JSON and rationale, not a replacement simulation.

Workbook author metadata was removed and all three screened workbooks reopened
successfully. Raw Gurobi/console logs and credentials are excluded from this copy;
all original local reports and earlier experiments remain preserved. Simulation
IDs are synthetic, not real patient/personnel identities. Bundled analysis_code
contains the new driver/report logic and audit regression tests; the simulation
code is unchanged from checkpoint 16c7f9d.

The user approved inclusion of this reviewed copy in a checkpoint pushed only to
origin/brianna-dynamic-mci. Original per-run manifests retain their execution-time
and pre-approval provenance; they are preserved rather than rewritten.
