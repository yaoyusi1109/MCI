Published MCI research outputs

Latest randomized 300-patient Dynamic NORMAL run:
published/dynamic_300_randomized_normal/integrated_20261208_005453_32ab921f/

300 patients; 12 ambulances, three fire units and 36 personnel. NORMAL policy.
Uniform patient-specific stage intervals, persisted with seed 42:
GREEN-to-YELLOW 180-1440, YELLOW-to-RED 90-180, RED-to-BLACK 30-60 exposure minutes.
Existing stabilization remains one available provider per assigned patient.
At the 1440-minute cutoff: 240 delivered, 59 expectant, one still waiting.
Last observed delivery: 1437 minutes. The incident is NOT complete, so this is
not a completed-incident makespan. Validation PASS; 240 optimal dispatch solves;
127/127 routes successful. See the outcome audit for 13 delivered true-BLACK cases.
Uniform ranges are synthetic assumptions, not clinically validated rates.

Earlier fixed-interval 300-patient Dynamic NORMAL run (preserved):
published/dynamic_300_stage_intervals_normal/integrated_20261208_003809_1d1d9c1a/

300 synthetic patients: 3 BLACK, 21 RED, 75 YELLOW, 201 GREEN.
12 ambulance/EMS units plus three fire units, 36 personnel, 14 hospitals.
Current-triage deterioration intervals: GREEN 360, YELLOW 180, RED 60 exposure
minutes. Stage exposure resets after transition; stabilization slows exposure.
108 delivered; 192 expectant; zero remaining; delivery makespan 616.5 minutes.
Validation PASS; 108 optimal dispatch solves; 127/127 routes successful.
These are synthetic assumptions, not clinically validated waiting-time limits.
The earlier run used the initial category's interval for subsequent stages;
its outcomes are not directly comparable to this current-category model.
Nine delivered patients reached modeled true BLACK; see MCI_Outcome_Audit.xlsx.

Earlier 1,000-patient NORMAL run (preserved):
published/gold_normal/integrated_20261208_000248_caa7dc25/

Open or download MCI_Dynamic_Results.xlsx for the simulation report.
Open MCI_Outcome_Audit.xlsx for the distinction between modeled BLACK states,
expectant dispositions and delivered patients. GitHub requires downloading Excel
workbooks; use its Download raw file control.

Earlier run: 1,000 synthetic patients, seed 42; 12 ambulance/EMS units plus one fire unit,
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
