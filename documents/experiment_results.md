# Final-report experiment results

Generated from `dynamic_mci/results/final_report_experiments/` (code commit `91d19b8` for E1–E4; E5 and E1c added in later commits).
Every configuration was run with NORMAL and with FAIR on the same patients, resources and saved
seed-42 deterioration draws, over a 1,440-minute horizon (E5 multiplies those saved draws by a fixed factor). Routes were replayed from recorded Valhalla answers.

Reading rules:
- Expectant / BLACK is a modelled disposition, not death.
- The last delivery time is a completed-incident makespan only when "Cleared" is yes.
- Zero-gap OPTIMAL solves are optimal for each single dispatch, not for the whole incident.
- "Mean delivery" is minutes from incident start to hospital arrival, grouped by initial triage.
- "Mean wait at assignment" is minutes from readiness to dispatch, grouped by the triage the optimizer knew at assignment.
- "Load CV" is the coefficient of variation of deliveries across all 14 hospitals (lower = more even).
- "Deteriorated to BLACK" counts true-state transitions. It can exceed new expectant dispositions when a patient's
  true state became BLACK but had not yet been observed by the horizon.

## Key findings

These findings are interpretation of the tables below. Each configuration is a single run on the
seed-42 draws, so small differences (a few patients, a few minutes) are within run-to-run noise
and should not be reported as effects.

1. **Hospital capacity is the binding constraint.**
   - With 49 ambulances, raising the availability fraction from 0.15 to 0.29, 0.45 and 0.60 raises
     deliveries from 68 to 133, 213 and 279, and lowers expectant patients from 153 to 97, 40 and 3.
   - No run with 49 ambulances clears the incident.
   - Every patient left unserved at minute 1,440, in every 300-patient run, was initially GREEN.
     Non-monitored space, the only space GREEN patients may use, runs out completely, while 101
     (at 0.29) to 226 (at 0.60) monitored spaces stay unused. All 101 at 0.29, and 215 of the 226
     at 0.60, are at hospitals that RED/YELLOW patients may not use under the trauma-designation
     rule.

2. **More ambulances move patients from "expectant" to "unserved" once beds bind.**
   - At 0.29, 12, 24 and 49 ambulances all deliver exactly 133 patients (every compatible bed).
   - Faster transport means fewer patients deteriorate (expectant 159, 119, 97), but the extra
     survivors wait for beds that do not exist (unserved 8, 48, 70).
   - The only cleared run is 0.60 with 24 ambulances (245 delivered, 55 expectant, 0 unserved,
     last delivery 1,044 min). It clears because more patients became expectant, not because
     care was better.
   - The "Cleared" flag and makespan must therefore always be read with the expectant and
     unserved counts.

3. **With 2 or 6 ambulances, crew time, not vehicles, is the bottleneck.**
   - Only 12–13 (N = 2) and 60–69 (N = 6) patients are delivered.
   - Ambulance crews also perform reassessments, and a crew must be free before it can load. With
     N = 2 the four crew members spend 3,945 person-minutes reassessing, and no patient is
     delivered between minute 14 and minute 803. This is existing shared-personnel behaviour.

4. **Requesting private units later delays urgent care.**
   - At 0.29, requesting hospital-staged and depot units 15 or 30 minutes later raises mean RED
     delivery time from 31.7 to 44.4 and 55.2 minutes (NORMAL), and expectant patients from 97 to
     100 and 102.
   - At 0.60 the delivered and expectant totals do not change, but RED delivery is again later
     (28.2 to 40.8 and 51.6 minutes).

5. **FAIR vs NORMAL: no measurable benefit here, and a small cost in urgent delivery time.**
   - When all compatible beds fill, both policies fill the same beds. Total outbound travel and
     hospital load spread are then identical; FAIR only changes which patient goes where and when.
   - Across all pairs, FAIR changes deliveries by −3 to +2 and expectant patients by −2 to +2.
   - FAIR makes mean RED delivery 0.4–12.2 minutes later in every pair except 0.15 capacity with
     49 ambulances (0.8 minutes earlier).
   - Load spread differs only in low-fleet runs; with N = 2, FAIR uses 2 hospitals instead of 1.

6. **GREEN hold and DELAYED observation have no effect in this scenario.** Both settings were
   verified active, so this is a real null result:
   - In every 0.29 / 49-ambulance run, the first GREEN dispatch is at minute 126. Urgent patients
     always come first, and the hold only applies before initial triage ends (minute 26.25).
   - No reassessment changed an observed triage before minute 120, when DELAYED releases updates,
     so there was nothing to delay.

7. **Cohort size: capacity caps deliveries at 133 whether there are 300 or 1,000 patients.**
   - With 1,000 patients: 133 delivered, 697 expectant, 170 unserved.
   - With 100 patients: 96 delivered, 1 expectant, 3 unserved (all GREEN, blocked by
     non-monitored capacity).

8. **Computation is not a limitation.**
   - 5,679 Gurobi solves, all OPTIMAL with zero relative and absolute MIP gaps; 37.2 s of solver
     time in total.
   - About 6.7 ms per solve on average (maximum 0.36 s); at most 8,566 variables and 29 constraints.
   - About 15 s per 300-patient run and 36 s per 1,000-patient run.
   - All 40 audits pass (59 checks each). All 149 route exports succeed in every run; routes are
     replayed, not freshly calculated.

9. **E5: the expectant/unserved split is driven by the deterioration assumption; deliveries at
   low capacity are not.** All saved stage intervals were multiplied by 0.5 (faster) or 2 (slower);
   ×1 is the existing runs. Same patients, same draws, deterioration logic unchanged.
   - At 0.29 / 49 ambulances, 133 patients are delivered at every scale (the same 21 RED, 54
     YELLOW, 58 GREEN), and mean RED delivery is unchanged. Only the 167 undelivered patients
     move: expectant / unserved is 167 / 0 (×0.5), 97 / 70 (×1), 40 / 127 (×2).
   - So the expectant counts in findings 1, 2 and 7 are a consequence of the assumed
     deterioration speed, not a robust model output. Report them as "not delivered", split into
     expectant and unserved, with the deterioration assumption stated. At ×0.5 the run is even
     flagged "cleared" with 167 expectant patients.
   - Slower deterioration can *reduce* deliveries. At 0.60 / 49 ambulances, deliveries fall from
     279 (×1) to 248 (×2), all among initially GREEN patients (183 to 152). At ×1, 53 GREEN
     patients worsen to YELLOW and then qualify for spare monitored space; at ×2 only 22 do, and
     the rest stay blocked behind exhausted non-monitored space. For the same reason, at ×2, 24
     ambulances deliver more than 49 (272 vs 248): slower transport lets more GREEN patients
     become YELLOW. Deterioration is acting as an unintended overflow route into monitored space,
     which strengthens the case for an explicit GREEN overflow rule (E3).
   - Robust across scales: capacity binds; RED patients are always delivered first at 49
     ambulances; FAIR vs NORMAL differs by at most 2 deliveries and 2 expectant patients, with
     FAIR's RED delivery 0.4–6.3 minutes later in every E5 pair.

10. **E1c: where beds are matters more than how many, and "total beds = total need" is not enough.**
    Total ED spaces were set to 0.75, 1.0 and 1.5 times the 297 patients needing transport, split
    across hospitals uniformly or at random (three random splits, same weights at every level).
    - With the same total, deliveries vary widely with the split: 115–168 at 0.75×, 152–201 at
      1.0×, 246–269 at 1.5× (uniform: 126, 169, 254).
    - Below about 1.5×, deliveries equal the *usable* capacity exactly in every run: the
      monitored spaces at the four RED/YELLOW hospitals plus all non-monitored spaces. Unevenness
      itself does not hurt or help; what matters is whether beds land in usable pools. Random
      split 2 makes the large Level II hospital H003 fully available, so it delivers the most;
      split 1 puts beds at hospitals RED/YELLOW patients may not use, so it delivers the least.
    - Even with total beds equal to need, only 152–201 of the 297 are usable, because 74% of
      published ED spaces are monitored and most are at hospitals RED/YELLOW patients may not use.
      GREEN patients need 201 non-monitored spaces, but even at 1.5× only 110–118 exist, so 28–39
      patients stay unserved and no run clears.
    - FAIR vs NORMAL: identical deliveries and travel in every pair (expectant ±1); FAIR's mean RED
      delivery is 0–4.9 minutes later. Uneven capacity does not create a benefit for FAIR, because
      FAIR cannot send patients to hospitals that are already full.
    - Patients follow the beds: when capacity is concentrated, delivery load is concentrated too
      (load CV up to 2.74) and travel per delivered patient rises (15.0 to 18.7 minutes at 0.75×).

11. **E6: FAIR and NORMAL do differ when beds are plentiful and ambulances are scarce.**
   A separate scenario, `camden_yards_fair_contrast` (`experiments/build_fair_contrast.py`): the
   first 25 RED and 45 YELLOW patients of the 1,000 cohort with their saved draws (no GREEN, no new
   patients), all published ED spaces (fraction 1.0), and 6, 12 or 24 ambulances.
   - Why it works: the nearest trauma-eligible hospital, H001 (4.2 min), then has 72 monitored
     spaces, enough for all 70 patients. NORMAL sends every patient there. FAIR must alternate, so
     half the trips go to H002 (12.1 min).
   - With 12 ambulances: NORMAL delivers 48 and 22 become expectant; FAIR delivers 43 and 27 become
     expectant. FAIR adds 144 ambulance-minutes of outbound travel (347 vs 203) and the last
     delivery is 29 minutes later. In exchange, load is split 22/21 instead of 48/0.
   - With 24 ambulances, totals nearly converge (69 vs 68), but FAIR's mean delivery is 4.1 minutes
     later for RED and 15.4 minutes later for YELLOW.
   - Control: the same cohort at fraction 0.29 (H001 has only 20 monitored spaces) gives identical
     totals (43 / 27) under both policies, because NORMAL is already forced to spread.
   - So FAIR's effect appears only when the nearest hospital has spare beds, and in this model it is
     a cost: the model has no hospital congestion or treatment-time penalty, so balancing load cannot
     improve patient outcomes here. "Cleared" is yes in every E6 run only because no patient was left
     waiting; read it with the expectant counts.

**Implication for E3 (policy improvement):** the largest lever is the GREEN capacity mismatch,
not the dispatch rule. Letting GREEN patients overflow into unused monitored spaces, or relaxing
the designation rule (E1b), would add capacity exactly where patients are blocked. Both are model
changes that need approval.

Data locations:
- Full per-run outputs (about 120 MB each, 4.3 GB in total) are local in
  `dynamic_mci/results/final_report_experiments/runs/`.
- Git tracks only the lightweight files of each run (summaries, CSV tables, configurations,
  manifests, scenario snapshots) plus the comparison tables. See `dynamic_mci/.gitignore`.

## E1. Hospital capacity (49 ambulances)

| Capacity fraction | Monitored / non-monitored spaces | Policy | Delivered | Expectant | ↳ deteriorated to BLACK | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Mean wait at assignment R / Y / G (min) | Hospitals used | Load CV | Outbound travel (amb-min) | Solves | Solver time (s) | Run time (s) | Audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.15 | 88 / 29 | NORMAL | 68 | 153 | 151 | 79 | no | 159.8 | 38.0 / 43.1 / 110.0 | 3.1 / 16.8 / 81.6 | 13 | 1.16 | 1018 | 68 | 0.35 | 15 | PASS 59/59 |
| 0.15 | 88 / 29 | FAIR | 68 | 153 | 152 | 79 | no | 158.2 | 37.2 / 44.0 / 110.3 | 3.1 / 16.8 / 81.9 | 13 | 1.16 | 1018 | 68 | 0.33 | 14 | PASS 59/59 |
| 0.29 | 176 / 58 | NORMAL | 133 | 97 | 97 | 70 | no | 264.8 | 31.7 / 88.9 / 210.5 | 3.1 / 55.0 / 180.0 | 13 | 1.13 | 2002 | 133 | 0.83 | 15 | PASS 59/59 |
| 0.29 | 176 / 58 | FAIR | 133 | 98 | 95 | 69 | no | 264.8 | 32.1 / 89.9 / 210.3 | 3.1 / 56.2 / 179.7 | 13 | 1.13 | 2002 | 133 | 0.80 | 15 | PASS 59/59 |
| 0.45 | 277 / 94 | NORMAL | 213 | 40 | 38 | 47 | no | 426.8 | 28.2 / 106.6 / 307.4 | 13.8 / 117.8 / 273.0 | 13 | 1.13 | 3185 | 213 | 1.34 | 15 | PASS 59/59 |
| 0.45 | 277 / 94 | FAIR | 213 | 40 | 38 | 47 | no | 440.2 | 32.1 / 107.2 / 309.7 | 14.5 / 117.9 / 277.0 | 13 | 1.13 | 3185 | 213 | 1.28 | 15 | PASS 59/59 |
| 0.60 | 375 / 130 | NORMAL | 279 | 3 | 0 | 18 | no | 1417.5 | 28.2 / 101.0 / 414.1 | 14.6 / 272.3 / 303.2 | 14 | 1.06 | 4143 | 279 | 1.63 | 14 | PASS 59/59 |
| 0.60 | 375 / 130 | FAIR | 279 | 3 | 0 | 18 | no | 1401.8 | 32.1 / 104.3 / 415.1 | 14.5 / 274.4 / 305.0 | 14 | 1.06 | 4143 | 279 | 1.58 | 14 | PASS 59/59 |

FAIR minus NORMAL:

| Setting | Δ delivered | Δ expectant | Δ last delivery (min) | Δ mean delivery RED / YELLOW / GREEN | Δ hospitals used | Δ load CV | Δ outbound travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| frac015_N49_req00_P300 | 0 | 0 | -1.5 | -0.8 / 0.9 / 0.3 | 0 | 0.000 | 0.0 |
| frac029_N49_req00_P300 | 0 | 1 | 0.0 | 0.4 / 1.0 / -0.2 | 0 | 0.000 | 0.0 |
| frac045_N49_req00_P300 | 0 | 0 | 13.5 | 3.9 / 0.7 / 2.3 | 0 | 0.000 | 0.0 |
| frac060_N49_req00_P300 | 0 | 0 | -15.8 | 3.9 / 3.3 / 1.0 | 0 | 0.000 | 0.0 |

## E1c. Uneven bed availability across hospitals (49 ambulances)

Total available ED spaces (both pools, all 14 hospitals) is set to 0.75, 1.0 or 1.5 times the
transport need (297 patients requiring transport). The split across hospitals is either uniform (one
availability fraction everywhere, the control) or one of three random splits: each hospital's fraction is proportional to a
lognormal(0, 1) weight, capped at 100% of its published spaces, scaled to hit the total. Random split k
uses the same hospital weights at every level. Published spaces are never exceeded. "Usable" counts
only the spaces the compatibility rules allow: monitored spaces at the four RED/YELLOW hospitals
(need 96 initial RED+YELLOW) and non-monitored spaces (need 201 initial GREEN).

| Total beds ÷ need | Split | Total beds | Capacity CV | Usable RED/YELLOW (need 96) / GREEN (need 201) | Policy | Delivered | Expectant | ↳ deteriorated to BLACK | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Mean wait at assignment R / Y / G (min) | Hospitals used | Load CV | Outbound travel (amb-min) | Solves | Solver time (s) | Run time (s) | Audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.75 | uniform | 223 | 0.47 | 71 / 55 | NORMAL | 126 | 104 | 102 | 70 | no | 264.0 | 32.1 / 84.9 / 200.1 | 3.1 / 51.6 / 169.9 | 13 | 1.13 | 1884 | 126 | 0.84 | 17 | PASS 59/59 |
| 0.75 | uniform | 223 | 0.47 | 71 / 55 | FAIR | 126 | 104 | 102 | 70 | no | 249.8 | 32.1 / 86.2 / 199.6 | 3.1 / 52.9 / 169.4 | 13 | 1.13 | 1884 | 126 | 0.80 | 17 | PASS 59/59 |
| 0.75 | random 1 | 223 | 0.83 | 63 / 52 | NORMAL | 115 | 113 | 111 | 72 | no | 237.8 | 31.3 / 74.5 / 179.7 | 3.1 / 43.0 / 147.7 | 11 | 1.08 | 1764 | 115 | 0.70 | 16 | PASS 59/59 |
| 0.75 | random 1 | 223 | 0.83 | 63 / 52 | FAIR | 115 | 113 | 111 | 72 | no | 237.8 | 32.4 / 77.1 / 180.6 | 3.1 / 46.2 / 148.6 | 11 | 1.08 | 1764 | 115 | 0.66 | 16 | PASS 59/59 |
| 0.75 | random 2 | 223 | 2.02 | 114 / 54 | NORMAL | 168 | 67 | 65 | 65 | no | 385.5 | 40.7 / 123.6 / 298.9 | 41.7 / 116.4 / 266.3 | 11 | 2.74 | 3136 | 168 | 1.06 | 17 | PASS 59/59 |
| 0.75 | random 2 | 223 | 2.02 | 114 / 54 | FAIR | 168 | 68 | 65 | 64 | no | 379.5 | 40.8 / 123.6 / 299.5 | 41.8 / 116.1 / 267.6 | 11 | 2.74 | 3136 | 168 | 0.92 | 16 | PASS 59/59 |
| 0.75 | random 3 | 223 | 1.09 | 84 / 55 | NORMAL | 139 | 95 | 92 | 66 | no | 309.0 | 33.9 / 101.1 / 235.5 | 16.8 / 62.4 / 203.3 | 9 | 1.52 | 2313 | 139 | 0.82 | 16 | PASS 59/59 |
| 0.75 | random 3 | 223 | 1.09 | 84 / 55 | FAIR | 139 | 95 | 92 | 66 | no | 309.0 | 34.1 / 101.2 / 236.4 | 16.9 / 62.5 / 204.2 | 9 | 1.52 | 2313 | 139 | 0.76 | 16 | PASS 59/59 |
| 1 | uniform | 296 | 0.48 | 95 / 74 | NORMAL | 169 | 69 | 66 | 62 | no | 358.5 | 29.4 / 108.7 / 267.8 | 21.6 / 69.3 / 236.7 | 13 | 1.14 | 2508 | 169 | 1.28 | 17 | PASS 59/59 |
| 1 | uniform | 296 | 0.48 | 95 / 74 | FAIR | 169 | 69 | 67 | 62 | no | 349.5 | 32.1 / 108.4 / 270.5 | 14.5 / 70.8 / 239.4 | 13 | 1.14 | 2508 | 169 | 1.22 | 17 | PASS 59/59 |
| 1 | random 1 | 297 | 0.83 | 83 / 69 | NORMAL | 152 | 85 | 82 | 63 | no | 315.0 | 28.6 / 93.9 / 238.9 | 3.1 / 59.6 / 205.4 | 12 | 1.08 | 2361 | 152 | 1.07 | 16 | PASS 59/59 |
| 1 | random 1 | 297 | 0.83 | 83 / 69 | FAIR | 152 | 85 | 82 | 63 | no | 328.5 | 32.1 / 94.8 / 238.8 | 3.1 / 61.7 / 205.3 | 12 | 1.08 | 2361 | 152 | 1.02 | 16 | PASS 59/59 |
| 1 | random 2 | 297 | 1.50 | 124 / 77 | NORMAL | 201 | 45 | 42 | 54 | no | 441.0 | 37.8 / 120.4 / 324.7 | 39.6 / 135.7 / 291.3 | 13 | 2.27 | 3692 | 201 | 1.26 | 16 | PASS 59/59 |
| 1 | random 2 | 297 | 1.50 | 124 / 77 | FAIR | 201 | 45 | 42 | 54 | no | 440.2 | 37.0 / 121.0 / 326.8 | 40.3 / 135.5 / 294.5 | 13 | 2.27 | 3692 | 201 | 1.22 | 16 | PASS 59/59 |
| 1 | random 3 | 297 | 1.01 | 119 / 75 | NORMAL | 194 | 48 | 45 | 58 | no | 422.2 | 29.0 / 112.0 / 301.7 | 31.3 / 119.4 / 264.9 | 13 | 1.52 | 3179 | 194 | 1.41 | 17 | PASS 59/59 |
| 1 | random 3 | 297 | 1.01 | 119 / 75 | FAIR | 194 | 48 | 45 | 58 | no | 423.8 | 33.9 / 111.3 / 303.7 | 17.3 / 120.0 / 268.3 | 13 | 1.52 | 3179 | 194 | 1.32 | 16 | PASS 59/59 |
| 1.5 | uniform | 444 | 0.46 | 141 / 113 | NORMAL | 254 | 11 | 8 | 35 | no | 956.2 | 28.2 / 103.5 / 365.1 | 14.6 / 204.3 / 289.4 | 14 | 1.12 | 3791 | 254 | 1.74 | 15 | PASS 59/59 |
| 1.5 | uniform | 444 | 0.46 | 141 / 113 | FAIR | 254 | 10 | 8 | 36 | no | 956.2 | 32.1 / 105.6 / 366.6 | 14.5 / 205.9 / 292.1 | 14 | 1.12 | 3791 | 254 | 1.68 | 15 | PASS 59/59 |
| 1.5 | random 1 | 446 | 0.74 | 136 / 110 | NORMAL | 246 | 15 | 13 | 39 | no | 864.0 | 28.2 / 100.1 / 342.8 | 14.6 / 173.4 / 281.3 | 12 | 1.09 | 3745 | 246 | 1.55 | 15 | PASS 59/59 |
| 1.5 | random 1 | 446 | 0.74 | 136 / 110 | FAIR | 246 | 16 | 13 | 38 | no | 864.0 | 32.1 / 104.0 / 344.5 | 14.5 / 176.2 / 284.3 | 12 | 1.09 | 3745 | 246 | 1.45 | 15 | PASS 59/59 |
| 1.5 | random 2 | 446 | 0.92 | 151 / 118 | NORMAL | 269 | 3 | 0 | 28 | no | 1116.8 | 30.9 / 112.1 / 414.6 | 26.5 / 254.8 / 323.2 | 14 | 1.67 | 4628 | 269 | 2.12 | 15 | PASS 59/59 |
| 1.5 | random 2 | 446 | 0.92 | 151 / 118 | FAIR | 269 | 3 | 0 | 28 | no | 1116.8 | 32.1 / 112.4 / 416.5 | 21.6 / 252.6 / 325.8 | 14 | 1.67 | 4628 | 269 | 1.66 | 15 | PASS 59/59 |
| 1.5 | random 3 | 446 | 1.00 | 188 / 113 | NORMAL | 269 | 3 | 0 | 28 | no | 1401.8 | 28.2 / 102.5 / 434.9 | 15.2 / 309.9 / 294.9 | 13 | 1.40 | 4251 | 270 | 1.65 | 15 | PASS 59/59 |
| 1.5 | random 3 | 446 | 1.00 | 188 / 113 | FAIR | 269 | 3 | 0 | 28 | no | 1401.8 | 33.9 / 106.8 / 435.4 | 17.3 / 314.4 / 296.4 | 13 | 1.40 | 4251 | 270 | 1.52 | 15 | PASS 59/59 |

FAIR minus NORMAL:

| Setting | Δ delivered | Δ expectant | Δ last delivery (min) | Δ mean delivery RED / YELLOW / GREEN | Δ hospitals used | Δ load CV | Δ outbound travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| beds075_r1_N49_req00_P300 | 0 | 0 | 0.0 | 1.0 / 2.6 / 0.9 | 0 | 0.000 | 0.0 |
| beds075_r2_N49_req00_P300 | 0 | 1 | -6.0 | 0.1 / 0.0 / 0.6 | 0 | 0.000 | -0.0 |
| beds075_r3_N49_req00_P300 | 0 | 0 | 0.0 | 0.2 / 0.1 / 0.9 | 0 | 0.000 | -0.0 |
| beds075_uniform_N49_req00_P300 | 0 | 0 | -14.2 | 0.0 / 1.3 / -0.5 | 0 | 0.000 | 0.0 |
| beds100_r1_N49_req00_P300 | 0 | 0 | 13.5 | 3.5 / 0.9 / -0.1 | 0 | 0.000 | 0.0 |
| beds100_r2_N49_req00_P300 | 0 | 0 | -0.8 | -0.8 / 0.6 / 2.1 | 0 | 0.000 | -0.0 |
| beds100_r3_N49_req00_P300 | 0 | 0 | 1.5 | 4.9 / -0.8 / 2.0 | 0 | 0.000 | 0.0 |
| beds100_uniform_N49_req00_P300 | 0 | 0 | -9.0 | 2.7 / -0.3 / 2.7 | 0 | 0.000 | 0.0 |
| beds150_r1_N49_req00_P300 | 0 | 1 | 0.0 | 3.9 / 3.9 / 1.8 | 0 | 0.000 | 0.0 |
| beds150_r2_N49_req00_P300 | 0 | 0 | 0.0 | 1.2 / 0.2 / 1.9 | 0 | 0.000 | 0.0 |
| beds150_r3_N49_req00_P300 | 0 | 0 | 0.0 | 5.7 / 4.4 / 0.5 | 0 | 0.000 | -0.0 |
| beds150_uniform_N49_req00_P300 | 0 | -1 | 0.0 | 3.9 / 2.1 / 1.5 | 0 | 0.000 | 0.0 |

## E2. Ambulance count

| Capacity fraction | Ambulances | Policy | Delivered | Expectant | ↳ deteriorated to BLACK | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Mean wait at assignment R / Y / G (min) | Hospitals used | Load CV | Outbound travel (amb-min) | Solves | Solver time (s) | Run time (s) | Audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.29 | 2 | NORMAL | 13 | 254 | 252 | 33 | no | 1418.2 | 14.2 / 10.5 / 1159.9 | 1048.0 / 0.0 / – | 1 | 3.61 | 55 | 13 | 0.34 | 6 | PASS 59/59 |
| 0.29 | 2 | FAIR | 12 | 254 | 252 | 34 | no | 1424.2 | 22.5 / 10.5 / 1159.5 | 1035.8 / 0.0 / – | 2 | 2.45 | 98 | 12 | 0.04 | 5 | PASS 59/59 |
| 0.29 | 6 | NORMAL | 61 | 206 | 207 | 33 | no | 1413.0 | 40.8 / 123.6 / 938.6 | 833.9 / 0.2 / – | 4 | 1.63 | 787 | 63 | 0.33 | 7 | PASS 59/59 |
| 0.29 | 6 | FAIR | 60 | 207 | 206 | 33 | no | 1415.2 | 53.0 / 130.4 / 947.6 | 840.7 / 0.2 / – | 4 | 1.63 | 768 | 62 | 0.31 | 7 | PASS 59/59 |
| 0.29 | 12 | NORMAL | 133 | 159 | 162 | 8 | no | 1268.2 | 55.2 / 179.6 / 826.4 | 341.3 / 158.9 / 961.2 | 13 | 1.13 | 2002 | 133 | 0.74 | 10 | PASS 59/59 |
| 0.29 | 12 | FAIR | 133 | 160 | 159 | 7 | no | 1289.2 | 58.4 / 173.9 / 838.9 | 369.9 / 151.1 / 984.3 | 13 | 1.13 | 2002 | 133 | 0.72 | 9 | PASS 59/59 |
| 0.29 | 24 | NORMAL | 133 | 119 | 119 | 48 | no | 615.0 | 58.1 / 150.4 / 435.6 | 105.7 / 142.3 / 436.1 | 13 | 1.13 | 2002 | 133 | 0.88 | 12 | PASS 59/59 |
| 0.29 | 24 | FAIR | 133 | 119 | 123 | 48 | no | 612.8 | 60.9 / 162.8 / 444.8 | 115.9 / 137.2 / 439.0 | 13 | 1.13 | 2002 | 133 | 0.84 | 12 | PASS 59/59 |
| 0.29 | 49 | NORMAL | 133 | 97 | 97 | 70 | no | 264.8 | 31.7 / 88.9 / 210.5 | 3.1 / 55.0 / 180.0 | 13 | 1.13 | 2002 | 133 | 0.83 | 15 | PASS 59/59 |
| 0.29 | 49 | FAIR | 133 | 98 | 95 | 69 | no | 264.8 | 32.1 / 89.9 / 210.3 | 3.1 / 56.2 / 179.7 | 13 | 1.13 | 2002 | 133 | 0.80 | 15 | PASS 59/59 |
| 0.60 | 2 | NORMAL | 13 | 254 | 252 | 33 | no | 1418.2 | 14.2 / 10.5 / 1159.9 | 1048.0 / 0.0 / – | 1 | 3.61 | 55 | 13 | 0.05 | 5 | PASS 59/59 |
| 0.60 | 2 | FAIR | 12 | 254 | 252 | 34 | no | 1424.2 | 22.5 / 10.5 / 1159.5 | 1035.8 / 0.0 / – | 2 | 2.45 | 98 | 12 | 0.04 | 5 | PASS 59/59 |
| 0.60 | 6 | NORMAL | 69 | 199 | 197 | 32 | no | 1437.8 | 40.8 / 123.6 / 951.7 | 867.6 / 0.2 / – | 2 | 2.53 | 533 | 72 | 0.37 | 7 | PASS 59/59 |
| 0.60 | 6 | FAIR | 66 | 201 | 201 | 33 | no | 1431.8 | 53.0 / 130.4 / 977.5 | 868.3 / 0.2 / – | 2 | 2.45 | 544 | 67 | 0.34 | 7 | PASS 59/59 |
| 0.60 | 12 | NORMAL | 155 | 113 | 116 | 32 | no | 1428.8 | 55.2 / 186.8 / 904.5 | 725.7 / 368.2 / – | 4 | 1.68 | 2138 | 159 | 0.98 | 10 | PASS 59/59 |
| 0.60 | 12 | FAIR | 154 | 114 | 112 | 32 | no | 1431.0 | 58.4 / 173.5 / 891.5 | 734.9 / 415.7 / – | 4 | 1.67 | 2080 | 156 | 0.90 | 10 | PASS 59/59 |
| 0.60 | 24 | NORMAL | 245 | 55 | 55 | 0 | yes | 1044.0 | 54.5 / 160.6 / 672.6 | 143.9 / 384.8 / 825.8 | 9 | 1.29 | 3201 | 245 | 1.97 | 15 | PASS 59/59 |
| 0.60 | 24 | FAIR | 247 | 53 | 54 | 0 | yes | 1040.2 | 60.9 / 161.1 / 668.9 | 120.7 / 391.6 / 824.9 | 9 | 1.30 | 3239 | 247 | 1.56 | 15 | PASS 59/59 |
| 0.60 | 49 | NORMAL | 279 | 3 | 0 | 18 | no | 1417.5 | 28.2 / 101.0 / 414.1 | 14.6 / 272.3 / 303.2 | 14 | 1.06 | 4143 | 279 | 1.63 | 14 | PASS 59/59 |
| 0.60 | 49 | FAIR | 279 | 3 | 0 | 18 | no | 1401.8 | 32.1 / 104.3 / 415.1 | 14.5 / 274.4 / 305.0 | 14 | 1.06 | 4143 | 279 | 1.58 | 14 | PASS 59/59 |

FAIR minus NORMAL:

| Setting | Δ delivered | Δ expectant | Δ last delivery (min) | Δ mean delivery RED / YELLOW / GREEN | Δ hospitals used | Δ load CV | Δ outbound travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| frac029_N02_req00_P300 | -1 | 0 | 6.0 | 8.2 / 0.0 / -0.4 | 1 | -1.156 | 43.1 |
| frac029_N06_req00_P300 | -1 | 1 | 2.2 | 12.2 / 6.8 / 9.0 | 0 | 0.003 | -19.2 |
| frac029_N12_req00_P300 | 0 | 1 | 21.0 | 3.1 / -5.7 / 12.5 | 0 | 0.000 | 0.0 |
| frac029_N24_req00_P300 | 0 | 0 | -2.2 | 2.8 / 12.4 / 9.1 | 0 | 0.000 | 0.0 |
| frac029_N49_req00_P300 | 0 | 1 | 0.0 | 0.4 / 1.0 / -0.2 | 0 | 0.000 | 0.0 |
| frac060_N02_req00_P300 | -1 | 0 | 6.0 | 8.2 / 0.0 / -0.4 | 1 | -1.156 | 43.1 |
| frac060_N06_req00_P300 | -3 | 2 | -6.0 | 12.2 / 6.8 / 25.8 | 0 | -0.084 | 10.4 |
| frac060_N12_req00_P300 | -1 | 1 | 2.2 | 3.1 / -13.3 / -13.0 | 0 | -0.004 | -57.5 |
| frac060_N24_req00_P300 | 2 | -2 | -3.8 | 6.3 / 0.4 / -3.6 | 0 | 0.007 | 38.3 |
| frac060_N49_req00_P300 | 0 | 0 | -15.8 | 3.9 / 3.3 / 1.0 | 0 | 0.000 | 0.0 |

## E2. Request time of hospital-staged and depot units (49 ambulances)

| Capacity fraction | Request (min) | Policy | Delivered | Expectant | ↳ deteriorated to BLACK | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Mean wait at assignment R / Y / G (min) | Hospitals used | Load CV | Outbound travel (amb-min) | Solves | Solver time (s) | Run time (s) | Audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.29 | 0 | NORMAL | 133 | 97 | 97 | 70 | no | 264.8 | 31.7 / 88.9 / 210.5 | 3.1 / 55.0 / 180.0 | 13 | 1.13 | 2002 | 133 | 0.83 | 15 | PASS 59/59 |
| 0.29 | 0 | FAIR | 133 | 98 | 95 | 69 | no | 264.8 | 32.1 / 89.9 / 210.3 | 3.1 / 56.2 / 179.7 | 13 | 1.13 | 2002 | 133 | 0.80 | 15 | PASS 59/59 |
| 0.29 | 15 | NORMAL | 133 | 100 | 98 | 67 | no | 280.5 | 44.4 / 97.9 / 221.2 | 35.2 / 57.8 / 190.7 | 13 | 1.13 | 2002 | 133 | 0.97 | 16 | PASS 59/59 |
| 0.29 | 15 | FAIR | 133 | 100 | 97 | 67 | no | 278.2 | 44.8 / 99.1 / 221.7 | 21.8 / 63.9 / 191.2 | 13 | 1.13 | 2002 | 133 | 0.91 | 16 | PASS 59/59 |
| 0.29 | 30 | NORMAL | 133 | 102 | 101 | 65 | no | 294.8 | 55.2 / 107.0 / 232.3 | 53.8 / 60.7 / 201.8 | 13 | 1.13 | 2002 | 133 | 0.96 | 16 | PASS 59/59 |
| 0.29 | 30 | FAIR | 133 | 101 | 99 | 66 | no | 293.2 | 55.6 / 108.0 / 232.9 | 39.7 / 70.1 / 202.4 | 13 | 1.13 | 2002 | 133 | 0.91 | 16 | PASS 59/59 |
| 0.60 | 0 | NORMAL | 279 | 3 | 0 | 18 | no | 1417.5 | 28.2 / 101.0 / 414.1 | 14.6 / 272.3 / 303.2 | 14 | 1.06 | 4143 | 279 | 1.63 | 14 | PASS 59/59 |
| 0.60 | 0 | FAIR | 279 | 3 | 0 | 18 | no | 1401.8 | 32.1 / 104.3 / 415.1 | 14.5 / 274.4 / 305.0 | 14 | 1.06 | 4143 | 279 | 1.58 | 14 | PASS 59/59 |
| 0.60 | 15 | NORMAL | 279 | 3 | 0 | 18 | no | 1408.5 | 40.8 / 110.1 / 419.5 | 22.9 / 276.1 / 310.2 | 14 | 1.06 | 4143 | 279 | 1.76 | 15 | PASS 59/59 |
| 0.60 | 15 | FAIR | 279 | 3 | 0 | 18 | no | 1408.5 | 44.8 / 113.5 / 422.4 | 32.2 / 282.0 / 315.2 | 14 | 1.06 | 4143 | 279 | 1.65 | 15 | PASS 59/59 |
| 0.60 | 30 | NORMAL | 280 | 3 | 1 | 17 | no | 1416.8 | 51.6 / 119.4 / 426.8 | 36.0 / 273.4 / 327.7 | 14 | 1.06 | 4162 | 280 | 2.14 | 16 | PASS 59/59 |
| 0.60 | 30 | FAIR | 280 | 3 | 1 | 17 | no | 1401.0 | 55.6 / 122.7 / 428.8 | 52.7 / 283.5 / 330.8 | 14 | 1.06 | 4162 | 280 | 1.69 | 15 | PASS 59/59 |

FAIR minus NORMAL:

| Setting | Δ delivered | Δ expectant | Δ last delivery (min) | Δ mean delivery RED / YELLOW / GREEN | Δ hospitals used | Δ load CV | Δ outbound travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| frac029_N49_req00_P300 | 0 | 1 | 0.0 | 0.4 / 1.0 / -0.2 | 0 | 0.000 | 0.0 |
| frac029_N49_req15_P300 | 0 | 0 | -2.2 | 0.4 / 1.2 / 0.5 | 0 | 0.000 | 0.0 |
| frac029_N49_req30_P300 | 0 | -1 | -1.5 | 0.4 / 1.0 / 0.7 | 0 | 0.000 | 0.0 |
| frac060_N49_req00_P300 | 0 | 0 | -15.8 | 3.9 / 3.3 / 1.0 | 0 | 0.000 | 0.0 |
| frac060_N49_req15_P300 | 0 | 0 | 0.0 | 3.9 / 3.4 / 2.9 | 0 | 0.000 | 0.0 |
| frac060_N49_req30_P300 | 0 | 0 | -15.8 | 3.9 / 3.3 / 2.0 | 0 | 0.000 | 0.0 |

## E4. Robustness (capacity 0.29, 49 ambulances)

| Variant | Policy | Delivered | Expectant | ↳ deteriorated to BLACK | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Mean wait at assignment R / Y / G (min) | Hospitals used | Load CV | Outbound travel (amb-min) | Solves | Solver time (s) | Run time (s) | Audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GREEN hold off | NORMAL | 133 | 97 | 97 | 70 | no | 264.8 | 31.7 / 88.9 / 210.5 | 3.1 / 55.0 / 180.0 | 13 | 1.13 | 2002 | 133 | 0.99 | 15 | PASS 59/59 |
| GREEN hold off | FAIR | 133 | 98 | 95 | 69 | no | 264.8 | 32.1 / 89.9 / 210.3 | 3.1 / 56.2 / 179.7 | 13 | 1.13 | 2002 | 133 | 1.02 | 17 | PASS 59/59 |
| DELAYED observation | NORMAL | 133 | 97 | 97 | 70 | no | 264.8 | 31.7 / 88.9 / 210.5 | 3.1 / 55.0 / 180.0 | 13 | 1.13 | 2002 | 133 | 0.90 | 15 | PASS 59/59 |
| DELAYED observation | FAIR | 133 | 98 | 95 | 69 | no | 264.8 | 32.1 / 89.9 / 210.3 | 3.1 / 56.2 / 179.7 | 13 | 1.13 | 2002 | 133 | 0.85 | 15 | PASS 59/59 |
| 100 patients | NORMAL | 96 | 1 | 0 | 3 | no | 1373.2 | 18.5 / 32.0 / 189.7 | 0.8 / 196.5 / 74.8 | 13 | 1.07 | 1305 | 96 | 0.31 | 4 | PASS 59/59 |
| 100 patients | FAIR | 96 | 1 | 0 | 3 | no | 1373.2 | 22.1 / 32.5 / 190.4 | 0.8 / 196.5 / 75.9 | 13 | 1.04 | 1318 | 96 | 0.29 | 4 | PASS 59/59 |
| 300 patients | NORMAL | 133 | 97 | 97 | 70 | no | 264.8 | 31.7 / 88.9 / 210.5 | 3.1 / 55.0 / 180.0 | 13 | 1.13 | 2002 | 133 | 0.83 | 15 | PASS 59/59 |
| 300 patients | FAIR | 133 | 98 | 95 | 69 | no | 264.8 | 32.1 / 89.9 / 210.3 | 3.1 / 56.2 / 179.7 | 13 | 1.13 | 2002 | 133 | 0.80 | 15 | PASS 59/59 |
| 1000 patients | NORMAL | 133 | 697 | 699 | 170 | no | 375.0 | 61.6 / 132.8 / 290.8 | 57.6 / 1.5 / 260.2 | 13 | 1.13 | 2002 | 133 | 1.60 | 36 | PASS 59/59 |
| 1000 patients | FAIR | 133 | 697 | 696 | 170 | no | 372.0 | 72.7 / 131.5 / 289.3 | 52.5 / 1.5 / 258.7 | 13 | 1.13 | 2002 | 133 | 1.66 | 37 | PASS 59/59 |

FAIR minus NORMAL:

| Setting | Δ delivered | Δ expectant | Δ last delivery (min) | Δ mean delivery RED / YELLOW / GREEN | Δ hospitals used | Δ load CV | Δ outbound travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| frac029_N49_req00_P100 | 0 | 0 | 0.0 | 3.5 / 0.5 / 0.7 | 0 | -0.023 | 13.5 |
| frac029_N49_req00_P1000 | 0 | 0 | -3.0 | 11.0 / -1.3 / -1.5 | 0 | 0.000 | 0.0 |
| frac029_N49_req00_P300 | 0 | 1 | 0.0 | 0.4 / 1.0 / -0.2 | 0 | 0.000 | 0.0 |
| frac029_N49_req00_P300_delayed | 0 | 1 | 0.0 | 0.4 / 1.0 / -0.2 | 0 | 0.000 | 0.0 |
| frac029_N49_req00_P300_greenhold_off | 0 | 1 | 0.0 | 0.4 / 1.0 / -0.2 | 0 | 0.000 | 0.0 |

## E5. Deterioration speed (all saved stage intervals × scale; ×1 = existing runs)

| Capacity fraction | Ambulances | Interval scale | Delivered by initial R / Y / G | Transitions G→Y / Y→R / R→B | Policy | Delivered | Expectant | ↳ deteriorated to BLACK | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Mean wait at assignment R / Y / G (min) | Hospitals used | Load CV | Outbound travel (amb-min) | Solves | Solver time (s) | Run time (s) | Audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.29 | 49 | ×0.5 | 21 / 54 / 58 | 144 / 192 / 166 | NORMAL | 133 | 167 | 166 | 0 | yes | 265.5 | 31.7 / 88.9 / 210.6 | 46.8 / 26.7 / 179.5 | 13 | 1.13 | 2002 | 133 | 0.80 | 12 | PASS 59/59 |
| 0.29 | 49 | ×0.5 | 21 / 54 / 58 | 145 / 195 / 165 | FAIR | 133 | 167 | 165 | 0 | yes | 264.8 | 32.1 / 89.9 / 209.8 | 49.2 / 20.9 / 178.9 | 13 | 1.13 | 2002 | 133 | 0.77 | 13 | PASS 59/59 |
| 0.29 | 49 | ×1 | 21 / 54 / 58 | 94 / 104 / 97 | NORMAL | 133 | 97 | 97 | 70 | no | 264.8 | 31.7 / 88.9 / 210.5 | 3.1 / 55.0 / 180.0 | 13 | 1.13 | 2002 | 133 | 0.83 | 15 | PASS 59/59 |
| 0.29 | 49 | ×1 | 21 / 54 / 58 | 93 / 106 / 95 | FAIR | 133 | 98 | 95 | 69 | no | 264.8 | 32.1 / 89.9 / 210.3 | 3.1 / 56.2 / 179.7 | 13 | 1.13 | 2002 | 133 | 0.80 | 15 | PASS 59/59 |
| 0.29 | 49 | ×2 | 21 / 54 / 58 | 45 / 49 / 37 | NORMAL | 133 | 40 | 37 | 127 | no | 266.2 | 31.7 / 88.9 / 210.5 | 3.1 / 55.0 / 180.0 | 13 | 1.13 | 2002 | 133 | 0.89 | 18 | PASS 59/59 |
| 0.29 | 49 | ×2 | 21 / 54 / 58 | 45 / 49 / 39 | FAIR | 133 | 40 | 39 | 127 | no | 264.8 | 32.1 / 89.9 / 210.3 | 3.1 / 56.2 / 179.9 | 13 | 1.13 | 2002 | 133 | 0.86 | 18 | PASS 59/59 |
| 0.60 | 49 | ×0.5 | 21 / 70 / 162 | 109 / 90 / 44 | NORMAL | 253 | 47 | 44 | 0 | yes | 503.2 | 28.2 / 94.4 / 339.1 | 64.0 / 158.0 / 372.3 | 9 | 1.32 | 3354 | 253 | 1.77 | 22 | PASS 59/59 |
| 0.60 | 49 | ×0.5 | 21 / 68 / 164 | 108 / 90 / 45 | FAIR | 253 | 47 | 45 | 0 | yes | 507.0 | 32.1 / 95.8 / 338.9 | 64.3 / 161.1 / 375.5 | 10 | 1.29 | 3373 | 253 | 1.74 | 23 | PASS 59/59 |
| 0.60 | 49 | ×1 | 21 / 75 / 183 | 53 / 2 / 0 | NORMAL | 279 | 3 | 0 | 18 | no | 1417.5 | 28.2 / 101.0 / 414.1 | 14.6 / 272.3 / 303.2 | 14 | 1.06 | 4143 | 279 | 1.63 | 14 | PASS 59/59 |
| 0.60 | 49 | ×1 | 21 / 75 / 183 | 53 / 3 / 0 | FAIR | 279 | 3 | 0 | 18 | no | 1401.8 | 32.1 / 104.3 / 415.1 | 14.5 / 274.4 / 305.0 | 14 | 1.06 | 4143 | 279 | 1.58 | 14 | PASS 59/59 |
| 0.60 | 49 | ×2 | 21 / 75 / 152 | 22 / 0 / 0 | NORMAL | 248 | 3 | 0 | 49 | no | 1415.2 | 28.2 / 101.0 / 379.5 | 3.1 / 226.3 / 272.2 | 14 | 0.98 | 3548 | 248 | 1.63 | 15 | PASS 59/59 |
| 0.60 | 49 | ×2 | 21 / 75 / 152 | 22 / 0 / 0 | FAIR | 248 | 3 | 0 | 49 | no | 1415.2 | 32.1 / 104.3 / 380.8 | 3.1 / 229.4 / 273.7 | 14 | 0.98 | 3548 | 248 | 1.85 | 16 | PASS 59/59 |
| 0.60 | 24 | ×0.5 | 11 / 29 / 135 | 188 / 214 / 131 | NORMAL | 175 | 125 | 131 | 0 | yes | 735.0 | 22.6 / 76.2 / 436.5 | 323.2 / 203.0 / 658.3 | 6 | 1.64 | 2238 | 175 | 1.18 | 12 | PASS 59/59 |
| 0.60 | 24 | ×0.5 | 11 / 29 / 136 | 191 / 224 / 127 | FAIR | 176 | 124 | 127 | 0 | yes | 736.5 | 26.3 / 86.4 / 444.4 | 317.0 / 216.0 / 668.1 | 6 | 1.60 | 2253 | 176 | 1.16 | 13 | PASS 59/59 |
| 0.60 | 24 | ×1 | 21 / 51 / 173 | 116 / 90 / 55 | NORMAL | 245 | 55 | 55 | 0 | yes | 1044.0 | 54.5 / 160.6 / 672.6 | 143.9 / 384.8 / 825.8 | 9 | 1.29 | 3201 | 245 | 1.97 | 15 | PASS 59/59 |
| 0.60 | 24 | ×1 | 21 / 46 / 180 | 116 / 79 / 54 | FAIR | 247 | 53 | 54 | 0 | yes | 1040.2 | 60.9 / 161.1 / 668.9 | 120.7 / 391.6 / 824.9 | 9 | 1.30 | 3239 | 247 | 1.56 | 15 | PASS 59/59 |
| 0.60 | 24 | ×2 | 21 / 75 / 176 | 46 / 21 / 0 | NORMAL | 272 | 3 | 0 | 25 | no | 1171.5 | 54.5 / 219.1 / 778.7 | 147.5 / 394.5 / 762.7 | 14 | 1.03 | 4008 | 272 | 1.88 | 16 | PASS 59/59 |
| 0.60 | 24 | ×2 | 21 / 75 / 176 | 46 / 24 / 0 | FAIR | 272 | 3 | 0 | 25 | no | 1200.8 | 60.9 / 229.9 / 793.0 | 155.0 / 405.2 / 786.4 | 14 | 1.03 | 4008 | 272 | 1.84 | 16 | PASS 59/59 |

FAIR minus NORMAL:

| Setting | Δ delivered | Δ expectant | Δ last delivery (min) | Δ mean delivery RED / YELLOW / GREEN | Δ hospitals used | Δ load CV | Δ outbound travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| frac029_N49_req00_P300 | 0 | 1 | 0.0 | 0.4 / 1.0 / -0.2 | 0 | 0.000 | 0.0 |
| frac029_N49_req00_P300_det050 | 0 | 0 | -0.8 | 0.4 / 1.0 / -0.8 | 0 | 0.000 | 0.0 |
| frac029_N49_req00_P300_det200 | 0 | 0 | -1.5 | 0.4 / 1.0 / -0.1 | 0 | 0.000 | 0.0 |
| frac060_N24_req00_P300 | 2 | -2 | -3.8 | 6.3 / 0.4 / -3.6 | 0 | 0.007 | 38.3 |
| frac060_N24_req00_P300_det050 | 1 | -1 | 1.5 | 3.8 / 10.3 / 8.0 | 0 | -0.040 | 15.1 |
| frac060_N24_req00_P300_det200 | 0 | 0 | 29.2 | 6.3 / 10.8 / 14.4 | 0 | 0.000 | -0.0 |
| frac060_N49_req00_P300 | 0 | 0 | -15.8 | 3.9 / 3.3 / 1.0 | 0 | 0.000 | 0.0 |
| frac060_N49_req00_P300_det050 | 0 | 0 | 3.8 | 3.9 / 1.5 / -0.3 | 1 | -0.036 | 19.1 |
| frac060_N49_req00_P300_det200 | 0 | 0 | 0.0 | 3.9 / 3.3 / 1.2 | 0 | 0.000 | 0.0 |

## E6. FAIR-contrast scenario (70 urgent patients: 25 RED, 45 YELLOW)

| Capacity fraction | Ambulances | Delivered by initial R / Y | Deliveries by hospital | Policy | Delivered | Expectant | ↳ deteriorated to BLACK | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Mean wait at assignment R / Y / G (min) | Hospitals used | Load CV | Outbound travel (amb-min) | Solves | Solver time (s) | Run time (s) | Audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.00 | 6 | 10 / 14 | H001 24 | NORMAL | 24 | 46 | 47 | 0 | yes | 239.2 | 58.8 / 173.3 / – | 120.5 / 4.1 / – | 1 | 3.61 | 102 | 24 | 0.03 | 2 | PASS 59/59 |
| 1.00 | 6 | 9 / 13 | H001 11, H002 11 | FAIR | 22 | 48 | 48 | 0 | yes | 278.2 | 63.0 / 177.1 / – | 122.4 / 4.1 / – | 2 | 2.45 | 180 | 22 | 0.03 | 2 | PASS 59/59 |
| 1.00 | 12 | 19 / 29 | H001 48 | NORMAL | 48 | 22 | 23 | 0 | yes | 244.5 | 51.7 / 178.7 / – | 119.2 / 53.0 / – | 1 | 3.61 | 203 | 48 | 0.08 | 3 | PASS 59/59 |
| 1.00 | 12 | 17 / 26 | H001 22, H002 21 | FAIR | 43 | 27 | 27 | 0 | yes | 273.8 | 52.8 / 180.8 / – | 117.1 / 67.5 / – | 2 | 2.45 | 347 | 43 | 0.07 | 3 | PASS 59/59 |
| 1.00 | 24 | 24 / 45 | H001 69 | NORMAL | 69 | 1 | 1 | 0 | yes | 182.2 | 29.2 / 127.3 / – | 53.9 / 99.5 / – | 1 | 3.61 | 292 | 69 | 0.12 | 5 | PASS 59/59 |
| 1.00 | 24 | 24 / 44 | H001 34, H002 34 | FAIR | 68 | 2 | 2 | 0 | yes | 210.8 | 33.4 / 142.7 / – | 66.2 / 106.1 / – | 2 | 2.45 | 556 | 68 | 0.12 | 5 | PASS 59/59 |
| 0.29 | 12 | 19 / 24 | H001 20, H002 15, H006 8 | NORMAL | 43 | 27 | 27 | 0 | yes | 269.2 | 52.1 / 182.7 / – | 110.1 / 53.0 / – | 3 | 2.05 | 408 | 43 | 0.08 | 2 | PASS 59/59 |
| 0.29 | 12 | 17 / 26 | H001 20, H002 15, H003 2, H006 6 | FAIR | 43 | 27 | 27 | 0 | yes | 285.0 | 52.8 / 183.2 / – | 117.1 / 67.5 / – | 4 | 2.01 | 411 | 43 | 0.08 | 3 | PASS 59/59 |

FAIR minus NORMAL:

| Setting | Δ delivered | Δ expectant | Δ last delivery (min) | Δ mean delivery RED / YELLOW / GREEN | Δ hospitals used | Δ load CV | Δ outbound travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fc_frac029_N12_req00_P70 | 0 | 0 | 15.8 | 0.6 / 0.5 / – | 1 | -0.045 | 2.9 |
| fc_frac100_N06_req00_P70 | -2 | 2 | 39.0 | 4.2 / 3.8 / – | 1 | -1.156 | 78.2 |
| fc_frac100_N12_req00_P70 | -5 | 5 | 29.2 | 1.1 / 2.1 / – | 1 | -1.155 | 144.3 |
| fc_frac100_N24_req00_P70 | -1 | 1 | 28.5 | 4.1 / 15.4 / – | 1 | -1.156 | 263.7 |

## Run-level checks

- Distinct runs: 84; audits PASS: 84.
- Gurobi solves: 13074, statuses: ['OPTIMAL']; MIP gaps [('0.0', '0.0')].
- Total solver time 83.9 s; total run time 18.7 min; Gurobi ['14.0.0'].
- Routes: [('149', '149')] successful/total, mode ['REPLAY'].

