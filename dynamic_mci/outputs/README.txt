Published MCI research outputs

Latest 1,000-patient NORMAL run:
published/gold_normal/integrated_20261208_000248_caa7dc25/

Open or download MCI_Dynamic_Results.xlsx for the simulation report.
Open MCI_Outcome_Audit.xlsx for the distinction between modeled BLACK states,
expectant dispositions and delivered patients. GitHub requires downloading Excel
workbooks; use its Download raw file control.

Run: 1,000 synthetic patients, seed 42; 12 ambulance/EMS units plus one fire unit,
28 personnel, 14 hospitals and 99 reference station locations (12 active stations).
NORMAL policy, sequential Gurobi dispatch, zero configured relative/absolute gaps.
72 delivered; 928 expectant; zero remaining; delivery makespan 402.75 minutes.
Internal validation PASS; 72 optimal dispatch solves; 127/127 routes successful.

The original run ID is preserved in the directory and manifests. Input snapshots,
synthetic-generation assumptions, triage results, route exports, native mathematical
models, solutions, decision summaries and runtime information are included.
Raw Gurobi logs and console logs remain local and are not included here.
publication_manifest.json records the reviewed artifact list and checksums.

BLACK and expectant do not establish death. Delivery does not establish survival.
36 delivered patients reached modeled true BLACK; see the outcome audit.
Zero solver gaps establish individual dispatch optimality, not incident optimality.

The original local run is under outputs/camden_yards_gold/integrated_tests/.
Local raw runs remain ignored by Git. Historical reviewed benchmark publications
are under ../results/preliminary_validation/.
