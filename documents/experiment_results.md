# Final-report experiment results

Generated from `dynamic_mci/results/final_report_experiments/` (code commit `91d19b8` for E1–E4; E5, E1c and E6–E14 added in later commits; E14 rule runs use NORMAL only).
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

12. **E7: a very uneven bed split makes FAIR and NORMAL diverge most when the nearest hospital holds
   the beds, and makes them identical when the farthest one does.** Same 70-patient urgent cohort as
   E6; 84 RED/YELLOW spaces in every profile (1.2× need), split across the four trauma-eligible
   services.
   - `near` (72/4/4/4): the largest gap. NORMAL sends everyone to H001. FAIR must alternate, so it
     uses the 12 small far beds first and only then repeats H001 under the no-alternative exception.
     At 12 ambulances FAIR delivers 42 vs 48 (6 more expectant) and adds 120 ambulance-minutes of
     outbound travel; at 24 ambulances 68 vs 69 with RED delivery 5.8 min and YELLOW 10.2 min later.
   - `twonear` (40/40/2/2): FAIR alternates H001/H002; 43 vs 48 at 12 ambulances.
   - `even` (21 each): smaller gap (0 to −2 delivered, last delivery 10–31 min later), because
     NORMAL already spreads once H001's 21 spaces are gone.
   - `far` (4/4/4/72): identical deliveries, hospital loads and travel at every fleet size. The
     near beds are gone after 12 patients; then H003 is the only hospital with room, the exception
     applies on every decision and FAIR becomes NORMAL.
   - FAIR never delivers more than NORMAL in any E7 run. The model has no hospital-side congestion
     (no ED intake rate, handoff queue or treatment time), so concentrating patients costs nothing
     and FAIR's spreading can only add travel. Showing a FAIR benefit would need such a hospital-side
     limit, which is a model change requiring approval.

13. **E8: hospital distance changes timing a lot but, with beds scarce (fraction 0.29), changes
   deliveries only when trips get very long.** New scenario `simulate_camden_yards_distance_edge`
   (the active 300-patient scenario, unchanged) replays synthetic copies of the recorded routes in
   which every hospital leg is time-scaled (`data/route_cache/simulate_distance_edge/`).
   - 49 ambulances: every profile except `stretched` delivers the same 133 (the bed limit); only the
     clock moves. Last delivery: compressed 159, equal 247, real 265, inverted 288, trauma_far 615,
     stretched 781 min. Expectant grows with distance (95 compressed → 119 stretched) because
     waiting patients deteriorate while ambulances are away.
   - 12 ambulances: compressed cuts expectant from 159 to 142; stretched and trauma_far fall to
     68 delivered (194 expectant) because 12 ambulances doing 2-4-hour round trips cannot reach
     the beds before the 1,440-minute horizon. Those two profiles give identical results: once
     only urgent patients are moved, only the trauma services matter and both profiles stretch
     exactly those.
   - `equal` (all 15 min): travel never breaks a tie, the deterministic tie-break decides, and FAIR
     equals NORMAL at 49 ambulances. `inverted` (H001 farthest): 3 fewer delivered at 12
     ambulances and about 23 min later last delivery at 49; NORMAL simply follows the new nearest.
   - FAIR minus NORMAL stays within −3 to 0 delivered in every profile; FAIR never delivers more.
   - Edge cases handled without error: drives shorter than the 0.75-min clock step (compressed),
     185-min drives (stretched), exact ties (equal). All 24 runs PASS.

14. **E9: is the sequential dispatch actually optimizing? Yes for every single decision; for the
   whole incident it is provably optimal or within a few patients/minutes in most cases, not all.**
   Three new 60-patient single-triage scenarios (`simulate_camden_yards_all_red/_yellow/_green`),
   12 ambulances, compatible beds at 0.5×, 1× and 2× need. `reporting/optimality_check.py` compares
   each run with bounds no schedule can beat.
   - Decision level: all 3,633 E8/E9 decisions are OPTIMAL at zero gap and equal the lexicographic
     optimum re-derived independently from the decision's own candidates.
   - Beds below need (0.5×): YELLOW delivers 30 of a 30-bed bound, so the count is provably optimal.
     RED delivers 21 of 30 beds, but the deterioration bound is 24: 12 ambulances can commit at most
     about 24 RED patients before they turn BLACK, so at most 3 more were reachable by any schedule.
   - Beds equal to or above need (1×, 2×) — the case where beds do not bind:
     - RED: 22 delivered vs a deterioration bound of 24; at 2× the makespan is 93.0 min vs a 91.0-min
       bound and the mean delivery 50.0 vs 48.2 min, i.e. within the 0.75-min clock and crew
       availability. Every patient went to the nearest hospital (H001), which is the optimal trip.
     - GREEN: all 60 delivered (provably optimal count). Makespan 385 min at 2× vs a 339-min bound
       (≤ 13% gap), 442 at 1× vs 371; the bound assumes every trip uses the nearest hospital, which
       its limited beds do not allow, so the true optimum lies between the two numbers.
     - YELLOW: 42 (1×) and 48 (2×) of 60 delivered; the loose bound (60) cannot show whether more
       was possible. Here the greedy order matters most: at 1× the near beds fill first and later
       trips go to H003 (19 min), so 6 fewer patients are reached than at 2×. A tighter answer needs
       an exact incident-level model (an offline benchmark), which is not implemented and needs
       approval.
   - All-GREEN at 0.5× is not a clean "below capacity" case: 17 GREEN patients waited long enough
     to deteriorate to YELLOW and then took monitored spaces, so 47 were delivered against 30 GREEN
     beds; 13 were still waiting at the horizon.
   - FAIR costs 2 RED and up to 5 YELLOW deliveries where beds are ample (1× or 2×), at most 1 where
     beds bind (0.5×), and nothing for GREEN; it delivers more than NORMAL only once (+1 YELLOW at 1×).

15. **E10: the GREEN hold is cheap when there is nothing urgent, and decisive when RED patients
   are found late.** The hold could not bind in the main scenario (finding 6), so two 200-patient
   cohorts with all published beds test it directly.
   - All-GREEN cohort: mean GREEN delivery changes by at most 4 minutes (N = 12: 665.5 on vs 663.7
     off; N = 49: 180.5 vs 181.7), and delivered/expectant counts are identical or within 1. The
     cost is small because holding crews on scene makes initial triage finish sooner (10.5–12.0 min
     with the hold vs 18.75 without): at minute 9, 27 people are triaging with the hold and only 11
     without, because 16 crew members have already left with GREEN patients.
   - 190 GREEN + 10 RED triaged last: with 12 ambulances, hold on delivers all 10 RED (mean
     delivery 21 min); hold off sends all 12 ambulances away with GREEN patients before the RED
     are found, the first RED dispatch is at minute 81, and 8 of 10 RED become expectant. With 24
     ambulances: 0 vs 1 RED expectant, RED mean delivery 20 vs 44 min. With 49 ambulances: all RED
     delivered either way, 20 vs 32 min. With 6 ambulances: 4 vs 8 RED expectant.
   - So the hold's value depends on the fleet being small relative to the GREEN load early on and
     on urgent patients being discovered late. It never made RED outcomes worse in these runs.
     Expectant is a modeled disposition, not death.

16. **E11: with the same beds, the triage mix alone decides how many patients are delivered, and the
   best mix is the one that matches the bed types.** Only the RED/YELLOW/GREEN proportion changes:
   same 30 usable beds (19 monitored for RED/YELLOW, 11 non-monitored for GREEN; fraction 0.075),
   same 12 ambulances, N = 15 / 30 / 60 (half, equal, double the beds), each cell averaged over 5
   patient samples (common random numbers). Scenarios: `simulate_camden_yards_triage_mix/`.
   - Half the beds (N = 15): every mix with urgent patients is fully delivered; all GREEN delivers
     only 84% ± 13% because 15 GREEN patients share 11 GREEN beds and the rest must first deteriorate
     to YELLOW (hours) to use the empty monitored beds.
   - Beds equal to patients (N = 30): thirds 96.7%, real mix (7:25:67) 86.0% ± 3.5%, all GREEN 66.7%,
     all RED and all YELLOW 63.3%. Equal totals are not enough: a single-triage cohort can only use
     its own bed type, and the real mix has twice as many GREEN patients as GREEN beds.
   - Double (N = 60): every mix with both types fills all 30 beds (50%); all RED/YELLOW stop at the
     19 monitored beds (31.7%). The mix then decides who is left: thirds leaves 41% expectant, the
     real mix 19% expectant and 31% still waiting, all GREEN 46% still waiting.
   - All RED and all YELLOW give identical results at every N, with no spread across samples: with
     patients all ready at minute 0 the outcome is set by bed count and ambulance timing, not by the
     individual deterioration draws.
   - FAIR equals NORMAL in deliveries in every cell (beds bind); mean delivery differs by ≤ 1.2 min.

17. **E14: compared with two simple rules, triage priority is worth the most; choosing the nearest
   hospital matters only when ambulances or travel are tight.** No optimizer runs in these
   baselines; every other part of the simulation (triage, GREEN hold, crews, beds, routes) is the
   same. R1 (first come, first served) ignores triage. R3 keeps the optimizer's patient order but
   sends each patient to a random feasible hospital (3 seeds).
   - R1 delivers only 3–5 of 21 initially RED patients where the optimizer delivers 12–21. Its
     totals can look the same (133 at capacity 0.29), but it delivers a less urgent set of patients.
     Its largest losses are 60 fewer delivered at capacity 0.60 with 49 ambulances (219 vs 279; 57
     expectant vs 3) and 45 more expectant in the late-RED cohort (all 10 RED among them).
   - R3 loses 21–25 deliveries in the late-RED cohort because its long trips use about 900 more
     ambulance-minutes, and 5–7 in the 70-urgent near-beds case. Where beds bind (capacity 0.29) it
     is within 1 of the optimizer.
   - At capacity 0.60 with 49 ambulances R3 delivers 281 against the optimizer's 279 (2 more
     GREEN), in all 3 seeds. Choosing the nearest hospital for one patient at a time is optimal for
     each dispatch, not for the whole incident.
   - R1's mean RED delivery times look faster only because it delivers few RED patients, and those
     were triaged first. Compare counts, not these means. Expectant is a modeled disposition, not death.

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

## E7. FAIR vs NORMAL under very uneven trauma beds (70 urgent patients; 84 RED/YELLOW spaces in every profile)

Same urgent-only cohort as E6 (25 RED, 45 YELLOW). Only the monitored spaces at the four
RED/YELLOW-eligible services change; each profile totals 84 (1.2× the 70 patients), so total beds
never bind and only *where* they sit differs. Drive times from the MCI: H001 4.2, H002 12.1, H006
17.7, H003 19.2 min. Profiles: `even` 21/21/21/21; `near` 72/4/4/4 (nearest holds 86%); `twonear`
40/40/2/2; `far` 4/4/4/72 (farthest holds 86%). Run keys `fc_split<profile>_N<n>_req00_P70_<policy>`.

| Bed split | Spaces H001 / H002 / H006 / H003 | Ambulances | Delivered by initial R / Y | Deliveries by hospital | Policy | Delivered | Expectant | ↳ deteriorated to BLACK | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Mean wait at assignment R / Y / G (min) | Hospitals used | Load CV | Outbound travel (amb-min) | Solves | Solver time (s) | Run time (s) | Audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| even | 21 / 21 / 21 / 21 | 6 | 10 / 14 | H001 21, H002 3 | NORMAL | 24 | 46 | 47 | 0 | yes | 247.5 | 58.8 / 175.1 / – | 120.5 / 4.1 / – | 2 | 3.15 | 125 | 24 | 0.04 | 3 | PASS 59/59 |
| even | 21 / 21 / 21 / 21 | 6 | 9 / 13 | H001 11, H002 11 | FAIR | 22 | 48 | 48 | 0 | yes | 278.2 | 63.0 / 177.1 / – | 122.4 / 4.1 / – | 2 | 2.45 | 180 | 22 | 0.03 | 1 | PASS 59/59 |
| even | 21 / 21 / 21 / 21 | 12 | 19 / 24 | H001 21, H002 21, H006 1 | NORMAL | 43 | 27 | 27 | 0 | yes | 269.2 | 51.7 / 180.6 / – | 109.8 / 53.0 / – | 3 | 2.38 | 361 | 43 | 0.07 | 2 | PASS 59/59 |
| even | 21 / 21 / 21 / 21 | 12 | 17 / 26 | H001 21, H002 21, H006 1 | FAIR | 43 | 27 | 27 | 0 | yes | 283.5 | 52.8 / 181.4 / – | 117.1 / 67.5 / – | 3 | 2.38 | 361 | 43 | 0.07 | 2 | PASS 59/59 |
| even | 21 / 21 / 21 / 21 | 24 | 24 / 44 | H001 21, H002 21, H003 5, H006 21 | NORMAL | 68 | 2 | 2 | 0 | yes | 222.0 | 31.0 / 146.6 / – | 71.7 / 95.5 / – | 4 | 1.76 | 811 | 68 | 0.11 | 4 | PASS 59/59 |
| even | 21 / 21 / 21 / 21 | 24 | 24 / 44 | H001 21, H002 21, H003 13, H006 13 | FAIR | 68 | 2 | 2 | 0 | yes | 232.5 | 33.4 / 149.8 / – | 72.6 / 101.1 / – | 4 | 1.64 | 823 | 68 | 0.11 | 5 | PASS 59/59 |
| near | 72 / 4 / 4 / 4 | 6 | 10 / 14 | H001 24 | NORMAL | 24 | 46 | 47 | 0 | yes | 239.2 | 58.8 / 173.3 / – | 120.5 / 4.1 / – | 1 | 3.61 | 102 | 24 | 0.04 | 1 | PASS 59/59 |
| near | 72 / 4 / 4 / 4 | 6 | 9 / 13 | H001 11, H002 4, H003 3, H006 4 | FAIR | 22 | 48 | 49 | 0 | yes | 294.0 | 63.6 / 182.3 / – | 123.9 / 4.1 / – | 4 | 1.92 | 223 | 22 | 0.03 | 1 | PASS 59/59 |
| near | 72 / 4 / 4 / 4 | 12 | 19 / 29 | H001 48 | NORMAL | 48 | 22 | 23 | 0 | yes | 244.5 | 51.7 / 178.7 / – | 119.2 / 53.0 / – | 1 | 3.61 | 203 | 48 | 0.08 | 3 | PASS 59/59 |
| near | 72 / 4 / 4 / 4 | 12 | 17 / 25 | H001 30, H002 4, H003 4, H006 4 | FAIR | 42 | 28 | 30 | 0 | yes | 260.2 | 54.4 / 177.7 / – | 114.8 / 69.1 / – | 4 | 2.55 | 323 | 42 | 0.06 | 2 | PASS 59/59 |
| near | 72 / 4 / 4 / 4 | 24 | 24 / 45 | H001 69 | NORMAL | 69 | 1 | 1 | 0 | yes | 182.2 | 29.2 / 127.3 / – | 53.9 / 99.5 / – | 1 | 3.61 | 292 | 69 | 0.12 | 4 | PASS 59/59 |
| near | 72 / 4 / 4 / 4 | 24 | 24 / 44 | H001 56, H002 4, H003 4, H006 4 | FAIR | 68 | 2 | 2 | 0 | yes | 195.0 | 35.0 / 137.5 / – | 62.5 / 109.1 / – | 4 | 2.94 | 433 | 68 | 0.10 | 4 | PASS 59/59 |
| twonear | 40 / 40 / 2 / 2 | 6 | 10 / 14 | H001 24 | NORMAL | 24 | 46 | 47 | 0 | yes | 239.2 | 58.8 / 173.3 / – | 120.5 / 4.1 / – | 1 | 3.61 | 102 | 24 | 0.04 | 2 | PASS 59/59 |
| twonear | 40 / 40 / 2 / 2 | 6 | 9 / 13 | H001 11, H002 11 | FAIR | 22 | 48 | 48 | 0 | yes | 278.2 | 63.0 / 177.1 / – | 122.4 / 4.1 / – | 2 | 2.45 | 180 | 22 | 0.03 | 1 | PASS 59/59 |
| twonear | 40 / 40 / 2 / 2 | 12 | 19 / 29 | H001 40, H002 8 | NORMAL | 48 | 22 | 23 | 0 | yes | 252.8 | 51.7 / 181.0 / – | 119.2 / 53.0 / – | 2 | 3.02 | 266 | 48 | 0.09 | 3 | PASS 59/59 |
| twonear | 40 / 40 / 2 / 2 | 12 | 17 / 26 | H001 22, H002 21 | FAIR | 43 | 27 | 27 | 0 | yes | 273.8 | 52.8 / 180.8 / – | 117.1 / 67.5 / – | 2 | 2.45 | 347 | 43 | 0.07 | 2 | PASS 59/59 |
| twonear | 40 / 40 / 2 / 2 | 24 | 24 / 45 | H001 40, H002 29 | NORMAL | 69 | 1 | 1 | 0 | yes | 207.8 | 29.2 / 134.5 / – | 57.7 / 99.3 / – | 2 | 2.49 | 521 | 69 | 0.12 | 4 | PASS 59/59 |
| twonear | 40 / 40 / 2 / 2 | 24 | 24 / 44 | H001 34, H002 34 | FAIR | 68 | 2 | 2 | 0 | yes | 210.8 | 33.4 / 142.7 / – | 66.2 / 106.1 / – | 2 | 2.45 | 556 | 68 | 0.11 | 4 | PASS 59/59 |
| far | 4 / 4 / 4 / 72 | 6 | 9 / 10 | H001 4, H002 4, H003 7, H006 4 | NORMAL | 19 | 51 | 51 | 0 | yes | 295.5 | 65.2 / 168.8 / – | 105.9 / 4.1 / – | 4 | 1.66 | 270 | 19 | 0.03 | 1 | PASS 59/59 |
| far | 4 / 4 / 4 / 72 | 6 | 9 / 10 | H001 4, H002 4, H003 7, H006 4 | FAIR | 19 | 51 | 51 | 0 | yes | 273.8 | 66.8 / 169.3 / – | 106.9 / 4.1 / – | 4 | 1.66 | 270 | 19 | 0.03 | 1 | PASS 59/59 |
| far | 4 / 4 / 4 / 72 | 12 | 16 / 21 | H001 4, H002 4, H003 25, H006 4 | NORMAL | 37 | 33 | 34 | 0 | yes | 311.2 | 57.5 / 182.7 / – | 106.0 / 75.6 / – | 4 | 2.43 | 615 | 37 | 0.05 | 2 | PASS 59/59 |
| far | 4 / 4 / 4 / 72 | 12 | 16 / 21 | H001 4, H002 4, H003 25, H006 4 | FAIR | 37 | 33 | 33 | 0 | yes | 301.5 | 56.9 / 184.0 / – | 106.5 / 64.5 / – | 4 | 2.43 | 615 | 37 | 0.05 | 2 | PASS 59/59 |
| far | 4 / 4 / 4 / 72 | 24 | 24 / 44 | H001 4, H002 4, H003 56, H006 4 | NORMAL | 68 | 2 | 3 | 0 | yes | 258.8 | 41.6 / 176.2 / – | 101.6 / 85.2 / – | 4 | 2.94 | 1209 | 68 | 0.10 | 4 | PASS 59/59 |
| far | 4 / 4 / 4 / 72 | 24 | 24 / 44 | H001 4, H002 4, H003 56, H006 4 | FAIR | 68 | 2 | 3 | 0 | yes | 258.8 | 41.3 / 176.4 / – | 101.8 / 84.4 / – | 4 | 2.94 | 1209 | 68 | 0.10 | 4 | PASS 59/59 |

FAIR minus NORMAL:

| Setting | Δ delivered | Δ expectant | Δ last delivery (min) | Δ mean delivery RED / YELLOW / GREEN | Δ hospitals used | Δ load CV | Δ outbound travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| fc_spliteven_N06_req00_P70 | -2 | 2 | 30.8 | 4.2 / 2.0 / – | 0 | -0.703 | 54.6 |
| fc_spliteven_N12_req00_P70 | 0 | 0 | 14.2 | 1.1 / 0.8 / – | 0 | 0.000 | 0.0 |
| fc_spliteven_N24_req00_P70 | 0 | 0 | 10.5 | 2.4 / 3.3 / – | 0 | -0.114 | 11.5 |
| fc_splitfar_N06_req00_P70 | 0 | 0 | -21.8 | 1.6 / 0.5 / – | 0 | 0.000 | 0.0 |
| fc_splitfar_N12_req00_P70 | 0 | 0 | -9.8 | -0.6 / 1.3 / – | 0 | 0.000 | 0.0 |
| fc_splitfar_N24_req00_P70 | 0 | 0 | 0.0 | -0.3 / 0.1 / – | 0 | 0.000 | 0.0 |
| fc_splitnear_N06_req00_P70 | -2 | 2 | 54.8 | 4.8 / 9.0 / – | 3 | -1.686 | 121.8 |
| fc_splitnear_N12_req00_P70 | -6 | 6 | 15.8 | 2.7 / -1.0 / – | 3 | -1.051 | 119.8 |
| fc_splitnear_N24_req00_P70 | -1 | 1 | 12.8 | 5.8 / 10.2 / – | 3 | -0.666 | 141.0 |
| fc_splittwonear_N06_req00_P70 | -2 | 2 | 39.0 | 4.2 / 3.8 / – | 1 | -1.156 | 78.2 |
| fc_splittwonear_N12_req00_P70 | -5 | 5 | 21.0 | 1.1 / -0.2 / – | 0 | -0.568 | 81.3 |
| fc_splittwonear_N24_req00_P70 | -1 | 1 | 3.0 | 4.1 / 8.2 / – | 0 | -0.036 | 35.2 |

## E8. Synthetic hospital distances (300 patients, capacity 0.29; hospital legs time-scaled)

| Distance profile | Ambulances | Delivered by initial R / Y / G | Deliveries by hospital | Policy | Delivered | Expectant | ↳ deteriorated to BLACK | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Mean wait at assignment R / Y / G (min) | Hospitals used | Load CV | Outbound travel (amb-min) | Solves | Solver time (s) | Run time (s) | Audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| real | 49 | 21 / 54 / 58 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | NORMAL | 133 | 97 | 97 | 70 | no | 264.8 | 31.7 / 88.9 / 210.5 | 3.1 / 55.0 / 180.0 | 13 | 1.13 | 2002 | 133 | 0.82 | 15 | PASS 59/59 |
| real | 49 | 21 / 54 / 58 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | FAIR | 133 | 98 | 95 | 69 | no | 264.8 | 32.1 / 89.9 / 210.3 | 3.1 / 56.2 / 179.7 | 13 | 1.13 | 2002 | 133 | 1.14 | 15 | PASS 59/59 |
| real | 12 | 12 / 25 / 96 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | NORMAL | 133 | 159 | 162 | 8 | no | 1268.2 | 55.2 / 179.6 / 826.4 | 341.3 / 158.9 / 961.2 | 13 | 1.13 | 2002 | 133 | 0.72 | 10 | PASS 59/59 |
| real | 12 | 10 / 25 / 98 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | FAIR | 133 | 160 | 159 | 7 | no | 1289.2 | 58.4 / 173.9 / 838.9 | 369.9 / 151.1 / 984.3 | 13 | 1.13 | 2002 | 133 | 0.69 | 10 | PASS 59/59 |
| compressed | 49 | 21 / 54 / 58 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | NORMAL | 133 | 95 | 94 | 72 | no | 159.0 | 48.9 / 45.4 / 139.9 | 26.0 / 26.1 / 124.8 | 13 | 1.13 | 200 | 133 | 0.71 | 17 | PASS 59/59 |
| compressed | 49 | 21 / 54 / 58 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | FAIR | 133 | 95 | 94 | 72 | no | 159.0 | 49.2 / 45.3 / 139.8 | 26.3 / 26.0 / 124.7 | 13 | 1.13 | 200 | 133 | 0.68 | 16 | PASS 59/59 |
| compressed | 12 | 13 / 29 / 91 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | NORMAL | 133 | 142 | 144 | 25 | no | 981.8 | 50.9 / 179.2 / 669.9 | 257.4 / 234.2 / 769.1 | 13 | 1.13 | 200 | 133 | 0.80 | 10 | PASS 59/59 |
| compressed | 12 | 13 / 29 / 91 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | FAIR | 133 | 142 | 146 | 25 | no | 975.0 | 51.7 / 180.9 / 671.6 | 260.9 / 214.4 / 771.9 | 13 | 1.13 | 200 | 133 | 0.78 | 10 | PASS 59/59 |
| stretched | 49 | 20 / 47 / 66 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | NORMAL | 133 | 119 | 117 | 48 | no | 780.8 | 96.9 / 222.2 / 546.7 | 99.0 / 125.3 / 447.8 | 13 | 1.13 | 12013 | 133 | 0.94 | 13 | PASS 59/59 |
| stretched | 49 | 20 / 53 / 60 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | FAIR | 133 | 119 | 116 | 48 | no | 750.0 | 101.6 / 247.6 / 562.6 | 123.1 / 76.1 / 452.4 | 13 | 1.13 | 12013 | 133 | 0.92 | 13 | PASS 59/59 |
| stretched | 12 | 6 / 22 / 40 | H001 20, H002 15, H003 22, H006 11 | NORMAL | 68 | 194 | 193 | 38 | no | 1436.2 | 39.0 / 183.5 / 956.3 | 607.8 / 1.4 / – | 4 | 1.65 | 5527 | 70 | 0.74 | 8 | PASS 59/59 |
| stretched | 12 | 6 / 16 / 43 | H001 20, H002 15, H003 19, H006 11 | FAIR | 65 | 194 | 195 | 41 | no | 1436.2 | 62.6 / 201.4 / 873.1 | 667.4 / 1.4 / – | 4 | 1.63 | 5642 | 71 | 0.39 | 7 | PASS 59/59 |
| equal | 49 | 21 / 54 / 58 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | NORMAL | 133 | 98 | 95 | 69 | no | 246.8 | 40.4 / 93.9 / 208.9 | 8.7 / 60.5 / 180.8 | 13 | 1.13 | 1995 | 133 | 0.80 | 15 | PASS 59/59 |
| equal | 49 | 21 / 54 / 58 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | FAIR | 133 | 98 | 95 | 69 | no | 246.8 | 40.4 / 94.1 / 209.2 | 8.7 / 60.7 / 181.1 | 13 | 1.13 | 1995 | 133 | 0.77 | 15 | PASS 59/59 |
| equal | 12 | 10 / 24 / 99 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | NORMAL | 133 | 159 | 158 | 8 | no | 1261.5 | 65.7 / 183.8 / 826.3 | 371.6 / 179.1 / 967.4 | 13 | 1.13 | 1995 | 133 | 0.77 | 10 | PASS 59/59 |
| equal | 12 | 10 / 24 / 99 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | FAIR | 133 | 160 | 160 | 7 | no | 1272.0 | 66.6 / 189.0 / 834.4 | 370.1 / 189.2 / 976.7 | 13 | 1.13 | 1995 | 133 | 0.71 | 10 | PASS 59/59 |
| inverted | 49 | 21 / 54 / 58 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | NORMAL | 133 | 101 | 98 | 66 | no | 288.0 | 36.4 / 103.5 / 230.8 | 7.3 / 60.7 / 198.5 | 13 | 1.13 | 2634 | 133 | 0.90 | 16 | PASS 59/59 |
| inverted | 49 | 21 / 54 / 58 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | FAIR | 133 | 101 | 98 | 66 | no | 288.8 | 39.9 / 104.2 / 233.5 | 11.9 / 61.8 / 201.3 | 13 | 1.13 | 2634 | 133 | 0.89 | 16 | PASS 59/59 |
| inverted | 12 | 10 / 25 / 95 | H001 21, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | NORMAL | 130 | 164 | 165 | 6 | no | 1319.2 | 62.9 / 184.9 / 882.2 | 391.2 / 171.6 / 1031.5 | 13 | 1.13 | 2541 | 130 | 0.70 | 9 | PASS 59/59 |
| inverted | 12 | 10 / 23 / 95 | H001 20, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 1, H011 6, H012 3, H013 4, H014 2 | FAIR | 128 | 168 | 166 | 4 | no | 1331.2 | 67.0 / 187.6 / 882.5 | 402.6 / 159.2 / 1042.1 | 13 | 1.15 | 2481 | 128 | 0.65 | 9 | PASS 59/59 |
| trauma_far | 49 | 21 / 54 / 58 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | NORMAL | 133 | 110 | 108 | 57 | no | 615.0 | 73.4 / 215.6 / 448.7 | 85.4 / 65.3 / 387.5 | 13 | 1.13 | 8838 | 133 | 1.19 | 14 | PASS 59/59 |
| trauma_far | 49 | 21 / 54 / 58 | H001 24, H002 24, H003 37, H004 4, H005 2, H006 15, H007 6, H009 4, H010 2, H011 6, H012 3, H013 4, H014 2 | FAIR | 133 | 111 | 108 | 56 | no | 619.5 | 75.7 / 217.1 / 451.5 | 91.8 / 51.9 / 390.2 | 13 | 1.13 | 8838 | 133 | 0.84 | 14 | PASS 59/59 |
| trauma_far | 12 | 6 / 22 / 40 | H001 20, H002 15, H003 22, H006 11 | NORMAL | 68 | 194 | 193 | 38 | no | 1436.2 | 39.0 / 183.5 / 956.3 | 607.8 / 1.4 / – | 4 | 1.65 | 5527 | 70 | 0.44 | 8 | PASS 59/59 |
| trauma_far | 12 | 6 / 16 / 43 | H001 20, H002 15, H003 19, H006 11 | FAIR | 65 | 194 | 195 | 41 | no | 1436.2 | 62.6 / 201.4 / 873.1 | 667.4 / 1.4 / – | 4 | 1.63 | 5642 | 71 | 0.38 | 7 | PASS 59/59 |

FAIR minus NORMAL:

| Setting | Δ delivered | Δ expectant | Δ last delivery (min) | Δ mean delivery RED / YELLOW / GREEN | Δ hospitals used | Δ load CV | Δ outbound travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| distcompressed_frac029_N12_req00_P300 | 0 | 0 | -6.8 | 0.8 / 1.6 / 1.7 | 0 | 0.000 | 0.0 |
| distcompressed_frac029_N49_req00_P300 | 0 | 0 | 0.0 | 0.3 / -0.1 / -0.1 | 0 | 0.000 | 0.0 |
| distequal_frac029_N12_req00_P300 | 0 | 1 | 10.5 | 0.9 / 5.2 / 8.2 | 0 | 0.000 | 0.0 |
| distequal_frac029_N49_req00_P300 | 0 | 0 | 0.0 | 0.0 / 0.2 / 0.2 | 0 | 0.000 | 0.0 |
| distinverted_frac029_N12_req00_P300 | -2 | 4 | 12.0 | 4.2 / 2.7 / 0.2 | 0 | 0.015 | -60.5 |
| distinverted_frac029_N49_req00_P300 | 0 | 0 | 0.8 | 3.4 / 0.7 / 2.8 | 0 | 0.000 | 0.0 |
| distreal_frac029_N12_req00_P300 | 0 | 1 | 21.0 | 3.1 / -5.7 / 12.5 | 0 | 0.000 | 0.0 |
| distreal_frac029_N49_req00_P300 | 0 | 1 | 0.0 | 0.4 / 1.0 / -0.2 | 0 | 0.000 | 0.0 |
| diststretched_frac029_N12_req00_P300 | -3 | 0 | 0.0 | 23.6 / 17.9 / -83.2 | 0 | -0.017 | 115.0 |
| diststretched_frac029_N49_req00_P300 | 0 | 0 | -30.8 | 4.7 / 25.4 / 16.0 | 0 | 0.000 | 0.0 |
| disttraumafar_frac029_N12_req00_P300 | -3 | 0 | 0.0 | 23.6 / 17.9 / -83.2 | 0 | -0.017 | 115.0 |
| disttraumafar_frac029_N49_req00_P300 | 0 | 1 | 4.5 | 2.2 / 1.4 / 2.8 | 0 | 0.000 | 0.0 |

## E9. Single-triage cohorts (60 patients, 12 ambulances; compatible beds = ratio x 60)

| Cohort | Beds ÷ need | Delivered by initial R / Y / G | Deliveries by hospital | Policy | Delivered | Expectant | ↳ deteriorated to BLACK | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Mean wait at assignment R / Y / G (min) | Hospitals used | Load CV | Outbound travel (amb-min) | Solves | Solver time (s) | Run time (s) | Audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| all red | 0.5 | 21 / 0 / 0 | H001 8, H002 6, H003 2, H006 5 | NORMAL | 21 | 39 | 40 | 0 | yes | 126.0 | 55.9 / – / – | 34.5 / – / – | 4 | 1.76 | 233 | 21 | 0.03 | 2 | PASS 59/59 |
| all red | 0.5 | 20 / 0 / 0 | H001 8, H002 6, H003 2, H006 4 | FAIR | 20 | 40 | 41 | 0 | yes | 120.0 | 54.3 / – / – | 33.5 / – / – | 4 | 1.79 | 216 | 20 | 0.03 | 2 | PASS 59/59 |
| all red | 1 | 22 / 0 / 0 | H001 16, H002 6 | NORMAL | 22 | 38 | 40 | 0 | yes | 101.2 | 52.3 / – / – | 35.6 / – / – | 2 | 2.73 | 140 | 22 | 0.03 | 2 | PASS 59/59 |
| all red | 1 | 20 / 0 / 0 | H001 10, H002 10 | FAIR | 20 | 40 | 41 | 0 | yes | 114.0 | 51.8 / – / – | 33.5 / – / – | 2 | 2.45 | 163 | 20 | 0.03 | 2 | PASS 59/59 |
| all red | 2 | 22 / 0 / 0 | H001 22 | NORMAL | 22 | 38 | 40 | 0 | yes | 93.0 | 50.0 / – / – | 35.6 / – / – | 1 | 3.61 | 93 | 22 | 0.03 | 2 | PASS 59/59 |
| all red | 2 | 20 / 0 / 0 | H001 10, H002 10 | FAIR | 20 | 40 | 41 | 0 | yes | 114.0 | 51.8 / – / – | 33.5 / – / – | 2 | 2.45 | 163 | 20 | 0.03 | 2 | PASS 59/59 |
| all yellow | 0.5 | 0 / 30 / 0 | H001 8, H002 6, H003 11, H006 5 | NORMAL | 30 | 30 | 30 | 0 | yes | 207.0 | – / 91.9 / – | 157.2 / 40.1 / – | 4 | 1.68 | 406 | 30 | 0.04 | 2 | PASS 59/59 |
| all yellow | 0.5 | 0 / 30 / 0 | H001 8, H002 6, H003 11, H006 5 | FAIR | 30 | 30 | 30 | 0 | yes | 212.2 | – / 92.6 / – | 155.4 / 41.5 / – | 4 | 1.68 | 406 | 30 | 0.04 | 2 | PASS 59/59 |
| all yellow | 1 | 0 / 42 / 0 | H001 16, H002 12, H003 5, H006 9 | NORMAL | 42 | 18 | 18 | 0 | yes | 294.8 | – / 125.3 / – | 187.1 / 39.1 / – | 4 | 1.74 | 468 | 42 | 0.06 | 2 | PASS 59/59 |
| all yellow | 1 | 0 / 43 / 0 | H001 16, H002 12, H003 6, H006 9 | FAIR | 43 | 17 | 18 | 0 | yes | 294.8 | – / 132.6 / – | 187.9 / 41.5 / – | 4 | 1.71 | 488 | 43 | 0.06 | 2 | PASS 59/59 |
| all yellow | 2 | 0 / 48 / 0 | H001 32, H002 16 | NORMAL | 48 | 12 | 12 | 0 | yes | 266.2 | – / 131.5 / – | 186.5 / 39.1 / – | 2 | 2.60 | 329 | 48 | 0.08 | 3 | PASS 59/59 |
| all yellow | 2 | 0 / 43 / 0 | H001 22, H002 21 | FAIR | 43 | 17 | 18 | 0 | yes | 270.0 | – / 128.6 / – | 186.3 / 41.5 / – | 2 | 2.45 | 347 | 43 | 0.06 | 2 | PASS 59/59 |
| all green | 0.5 | 0 / 0 / 47 | H001 10, H002 13, H003 4, H004 2, H005 1, H006 3, H007 3, H009 2, H010 1, H011 3, H012 2, H013 2, H014 1 | NORMAL | 47 | 0 | 0 | 13 | no | 1432.5 | – / – / 380.1 | – / 913.1 / 73.9 | 13 | 1.05 | 696 | 49 | 0.09 | 3 | PASS 59/59 |
| all green | 0.5 | 0 / 0 / 47 | H001 10, H002 13, H003 4, H004 2, H005 1, H006 3, H007 3, H009 2, H010 1, H011 3, H012 2, H013 2, H014 1 | FAIR | 47 | 0 | 0 | 13 | no | 1416.8 | – / – / 379.2 | – / 909.8 / 74.1 | 13 | 1.05 | 697 | 49 | 0.10 | 3 | PASS 59/59 |
| all green | 1 | 0 / 0 / 60 | H001 6, H002 9, H003 8, H004 4, H005 2, H006 4, H007 6, H008 1, H009 4, H010 2, H011 6, H012 3, H013 4, H014 1 | NORMAL | 60 | 0 | 0 | 0 | yes | 441.8 | – / – / 208.2 | – / 354.8 / 177.9 | 14 | 0.55 | 992 | 60 | 0.15 | 3 | PASS 59/59 |
| all green | 1 | 0 / 0 / 60 | H001 6, H002 9, H003 8, H004 4, H005 2, H006 4, H007 6, H008 1, H009 4, H010 2, H011 5, H012 3, H013 4, H014 2 | FAIR | 60 | 0 | 0 | 0 | yes | 445.5 | – / – / 209.1 | – / 354.8 / 178.8 | 14 | 0.52 | 995 | 60 | 0.15 | 3 | PASS 59/59 |
| all green | 2 | 0 / 0 / 60 | H001 9, H002 18, H004 9, H005 4, H007 8, H009 8, H010 4 | NORMAL | 60 | 0 | 0 | 0 | yes | 384.8 | – / – / 188.7 | – / – / 167.3 | 7 | 1.23 | 636 | 60 | 0.18 | 3 | PASS 59/59 |
| all green | 2 | 0 / 0 / 60 | H001 9, H002 17, H004 9, H005 4, H007 9, H009 8, H010 4 | FAIR | 60 | 0 | 0 | 0 | yes | 384.8 | – / – / 189.8 | – / – / 168.3 | 7 | 1.20 | 641 | 60 | 0.17 | 3 | PASS 59/59 |

FAIR minus NORMAL:

| Setting | Δ delivered | Δ expectant | Δ last delivery (min) | Δ mean delivery RED / YELLOW / GREEN | Δ hospitals used | Δ load CV | Δ outbound travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| allgreen_pool050_N12_req00_P60 | 0 | 0 | -15.8 | – / – / -0.9 | 0 | 0.000 | 1.4 |
| allgreen_pool100_N12_req00_P60 | 0 | 0 | 3.8 | – / – / 0.9 | 0 | -0.029 | 2.2 |
| allgreen_pool200_N12_req00_P60 | 0 | 0 | 0.0 | – / – / 1.1 | 0 | -0.029 | 5.0 |
| allred_pool050_N12_req00_P60 | -1 | 1 | -6.0 | -1.5 / – / – | 0 | 0.030 | -17.7 |
| allred_pool100_N12_req00_P60 | -2 | 2 | 12.8 | -0.5 / – / – | 0 | -0.279 | 23.1 |
| allred_pool200_N12_req00_P60 | -2 | 2 | 21.0 | 1.7 / – / – | 1 | -1.156 | 70.3 |
| allyellow_pool050_N12_req00_P60 | 0 | 0 | 5.2 | – / 0.7 / – | 0 | 0.000 | 0.0 |
| allyellow_pool100_N12_req00_P60 | 1 | -1 | 0.0 | – / 7.3 / – | 0 | -0.029 | 19.2 |
| allyellow_pool200_N12_req00_P60 | -5 | 5 | 3.8 | – / -2.9 / – | 0 | -0.153 | 18.2 |

### E9 optimality check (`reporting/optimality_check.py`)

Every number below is a bound that no dispatch schedule can beat, computed from the run's own executed
triage times, ambulance arrivals, loading 5 min, turnover 60 min and the shortest drive to a compatible
hospital with space. The deterioration bound reads the saved hidden draws for this audit only.

| Run | Need | Compatible beds | Delivery bound (beds) | Delivery bound (deterioration) | Delivered | Last delivery | Makespan bound | Mean delivery | Mean bound |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| allred_pool050_N12_req00_P60_normal | 60 | 30 | 30 | 24 | 21 | 126.0 | 91.0 | 55.9 | 46.2 |
| allred_pool050_N12_req00_P60_fair | 60 | 30 | 30 | 24 | 20 | 120.0 | 90.3 | 54.3 | 44.0 |
| allred_pool100_N12_req00_P60_normal | 60 | 60 | 60 | 24 | 22 | 101.2 | 91.0 | 52.3 | 48.2 |
| allred_pool100_N12_req00_P60_fair | 60 | 60 | 60 | 24 | 20 | 114.0 | 90.3 | 51.8 | 44.0 |
| allred_pool200_N12_req00_P60_normal | 60 | 120 | 60 | 24 | 22 | 93.0 | 91.0 | 50.0 | 48.2 |
| allred_pool200_N12_req00_P60_fair | 60 | 120 | 60 | 24 | 20 | 114.0 | 90.3 | 51.8 | 44.0 |
| allyellow_pool050_N12_req00_P60_normal | 60 | 30 | 30 | 30 | 30 | 207.0 | 161.2 | 91.9 | 73.1 |
| allyellow_pool050_N12_req00_P60_fair | 60 | 30 | 30 | 30 | 30 | 212.2 | 161.2 | 92.6 | 73.1 |
| allyellow_pool100_N12_req00_P60_normal | 60 | 60 | 60 | 60 | 42 | 294.8 | 233.8 | 125.3 | 108.5 |
| allyellow_pool100_N12_req00_P60_fair | 60 | 60 | 60 | 60 | 43 | 294.8 | 234.5 | 132.6 | 111.4 |
| allyellow_pool200_N12_req00_P60_normal | 60 | 120 | 60 | 60 | 48 | 266.2 | 243.8 | 131.5 | 124.4 |
| allyellow_pool200_N12_req00_P60_fair | 60 | 120 | 60 | 60 | 43 | 270.0 | 234.5 | 128.6 | 111.4 |
| allgreen_pool050_N12_req00_P60_normal | 60 | 30 | 30 | – | 47 | 1432.5 | 254.9 | 380.1 | 123.7 |
| allgreen_pool050_N12_req00_P60_fair | 60 | 30 | 30 | – | 47 | 1416.8 | 254.9 | 379.2 | 123.7 |
| allgreen_pool100_N12_req00_P60_normal | 60 | 60 | 60 | – | 60 | 441.8 | 371.2 | 208.2 | 162.3 |
| allgreen_pool100_N12_req00_P60_fair | 60 | 60 | 60 | – | 60 | 445.5 | 371.2 | 209.1 | 162.3 |
| allgreen_pool200_N12_req00_P60_normal | 60 | 120 | 60 | – | 60 | 384.8 | 339.3 | 188.7 | 162.3 |
| allgreen_pool200_N12_req00_P60_fair | 60 | 120 | 60 | – | 60 | 384.8 | 339.3 | 189.8 | 162.3 |

Decision level: 699/699 E9 decisions and 2,934/2,934 E8 decisions were OPTIMAL at zero gaps and match the
lexicographic optimum re-derived independently from each decision's candidate lists (patient rule in all
runs; nearest compatible hospital with space in every NORMAL decision). Per-decision tables:
`E9_single_triage/optimality_decisions.csv`, `E8_distance_edge/optimality_decisions.csv`.


## E10. GREEN hold on vs off where it can bind (200 patients, all published beds)

Two cohorts built by `experiments/build_green_hold_cohorts.py` from the saved 1,000-patient cohort
(existing rows and draws only), with all published beds (fraction 1.0; 225 non-monitored spaces),
so beds never bind:
- `camden_yards_green_only` (keys `go_*`): the first 200 GREEN patients. Measures the hold's cost.
- `camden_yards_green_late_red` (keys `glr_*`): the first 190 GREEN plus the 10 highest-ID RED
  patients. Initial triage runs in patient-ID order, so these RED patients are triaged last.
  Measures the benefit the hold is meant to provide.

Audit note: the standard check `urgent_transports_before_initial_triage_complete` assumes some
urgent patient is triaged early. In the late-RED cohort that is false by design, so for these runs
only it is replaced by `urgent_triaged_last_and_committed_after_own_triage` (RED initial triage
completes after every GREEN one, and no RED is committed before its own triage). The first
late-RED batch, audited under the old check, is kept in
`outputs/final_report_controls/superseded_e10_first_audit/`.

| Cohort | Ambulances | GREEN hold | Initial triage done (min) | Delivered by initial R / G | Policy | Delivered | Expectant | ↳ deteriorated to BLACK | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Mean wait at assignment R / Y / G (min) | Hospitals used | Load CV | Outbound travel (amb-min) | Solves | Solver time (s) | Run time (s) | Audit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 200 GREEN | 6 | on | 12.00 | 0 / 108 | NORMAL | 108 | 64 | 66 | 28 | no | 1417.5 | – / – / 700.3 | 886.4 / 370.0 / 91.5 | 3 | 2.98 | 602 | 108 | 0.62 | 8 | PASS 59/59 |
| 200 GREEN | 6 | on | 12.00 | 0 / 102 | FAIR | 102 | 71 | 71 | 27 | no | 1433.2 | – / – / 710.3 | 908.2 / 364.0 / 94.2 | 4 | 2.22 | 798 | 103 | 0.58 | 7 | PASS 59/59 |
| 200 GREEN | 6 | off | 18.75 | 0 / 108 | NORMAL | 108 | 63 | 66 | 29 | no | 1403.2 | – / – / 686.4 | 872.6 / 398.0 / 77.9 | 3 | 2.98 | 602 | 108 | 0.59 | 7 | PASS 59/59 |
| 200 GREEN | 6 | off | 18.75 | 0 / 103 | FAIR | 103 | 70 | 72 | 27 | no | 1434.8 | – / – / 710.9 | 901.8 / 290.9 / 86.1 | 4 | 2.23 | 798 | 103 | 0.56 | 6 | PASS 59/59 |
| 200 GREEN | 12 | on | 11.25 | 0 / 200 | NORMAL | 200 | 0 | 0 | 0 | yes | 1393.5 | – / – / 665.5 | – / 655.5 / 627.3 | 5 | 1.95 | 1607 | 200 | 1.02 | 9 | PASS 59/59 |
| 200 GREEN | 12 | on | 11.25 | 0 / 200 | FAIR | 200 | 0 | 0 | 0 | yes | 1407.8 | – / – / 690.5 | 601.8 / 698.1 / 634.4 | 7 | 1.76 | 1709 | 200 | 1.06 | 9 | PASS 59/59 |
| 200 GREEN | 12 | off | 18.75 | 0 / 200 | NORMAL | 200 | 0 | 0 | 0 | yes | 1394.2 | – / – / 663.7 | 448.9 / 669.5 / 604.5 | 5 | 1.95 | 1607 | 200 | 0.97 | 8 | PASS 59/59 |
| 200 GREEN | 12 | off | 18.75 | 0 / 200 | FAIR | 200 | 0 | 0 | 0 | yes | 1403.2 | – / – / 687.3 | 565.4 / 689.2 / 631.3 | 7 | 1.80 | 1685 | 200 | 0.96 | 8 | PASS 59/59 |
| 200 GREEN | 24 | on | 10.50 | 0 / 200 | NORMAL | 200 | 0 | 0 | 0 | yes | 735.0 | – / – / 349.4 | – / 354.3 / 317.7 | 9 | 1.08 | 2275 | 200 | 0.98 | 11 | PASS 59/59 |
| 200 GREEN | 24 | on | 10.50 | 0 / 200 | FAIR | 200 | 0 | 0 | 0 | yes | 760.5 | – / – / 355.7 | – / 365.2 / 322.1 | 10 | 1.00 | 2416 | 200 | 0.94 | 11 | PASS 59/59 |
| 200 GREEN | 24 | off | 18.75 | 0 / 200 | NORMAL | 200 | 0 | 0 | 0 | yes | 740.2 | – / – / 345.6 | – / 352.2 / 308.9 | 9 | 1.07 | 2290 | 200 | 0.90 | 10 | PASS 59/59 |
| 200 GREEN | 24 | off | 18.75 | 0 / 200 | FAIR | 200 | 0 | 0 | 0 | yes | 756.8 | – / – / 354.7 | – / 358.5 / 317.6 | 10 | 0.97 | 2485 | 200 | 0.88 | 10 | PASS 59/59 |
| 200 GREEN | 49 | on | 10.50 | 0 / 200 | NORMAL | 200 | 0 | 0 | 0 | yes | 396.0 | – / – / 180.5 | – / 273.0 / 146.4 | 11 | 0.75 | 2839 | 200 | 0.98 | 17 | PASS 59/59 |
| 200 GREEN | 49 | on | 10.50 | 0 / 200 | FAIR | 200 | 0 | 0 | 0 | yes | 396.0 | – / – / 181.5 | – / 270.6 / 148.0 | 12 | 0.74 | 2884 | 200 | 0.97 | 17 | PASS 59/59 |
| 200 GREEN | 49 | off | 18.75 | 0 / 200 | NORMAL | 200 | 0 | 0 | 0 | yes | 397.5 | – / – / 181.7 | – / 271.5 / 144.2 | 11 | 0.74 | 2861 | 200 | 1.25 | 17 | PASS 59/59 |
| 200 GREEN | 49 | off | 18.75 | 0 / 200 | FAIR | 200 | 0 | 0 | 0 | yes | 403.5 | – / – / 183.1 | – / 255.6 / 146.7 | 12 | 0.72 | 2902 | 200 | 0.85 | 17 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 6 | on | 12.00 | 6 / 101 | NORMAL | 107 | 64 | 68 | 29 | no | 1421.2 | 21.0 / – / 746.2 | 846.3 / 383.9 / 136.2 | 2 | 2.85 | 642 | 107 | 0.64 | 8 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 6 | on | 12.00 | 6 / 95 | FAIR | 101 | 71 | 72 | 28 | no | 1428.8 | 25.1 / – / 773.1 | 837.7 / 363.7 / 145.4 | 3 | 2.32 | 799 | 101 | 0.58 | 8 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 6 | off | 18.75 | 2 / 106 | NORMAL | 108 | 63 | 65 | 29 | no | 1403.2 | 91.1 / – / 694.3 | 878.1 / 407.5 / 87.0 | 2 | 2.99 | 607 | 108 | 0.68 | 7 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 6 | off | 18.75 | 2 / 101 | FAIR | 103 | 69 | 70 | 28 | no | 1434.8 | 91.1 / – / 722.7 | 888.2 / 364.4 / 86.9 | 4 | 2.23 | 798 | 103 | 0.61 | 7 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 12 | on | 11.25 | 10 / 190 | NORMAL | 200 | 0 | 0 | 0 | yes | 1385.2 | 21.0 / – / 697.4 | 0.0 / 666.3 / 688.5 | 5 | 1.95 | 1607 | 200 | 1.19 | 10 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 12 | on | 11.25 | 10 / 190 | FAIR | 200 | 0 | 0 | 0 | yes | 1407.0 | 25.1 / – / 731.8 | 50.7 / 680.1 / 761.2 | 7 | 1.79 | 1701 | 200 | 1.18 | 10 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 12 | off | 18.75 | 2 / 190 | NORMAL | 192 | 8 | 8 | 0 | yes | 1317.0 | 91.1 / – / 634.8 | 63.0 / 633.4 / 585.0 | 6 | 1.91 | 1512 | 192 | 1.02 | 8 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 12 | off | 18.75 | 2 / 190 | FAIR | 192 | 8 | 8 | 0 | yes | 1344.8 | 91.1 / – / 659.0 | 63.0 / 664.8 / 595.3 | 7 | 1.78 | 1610 | 192 | 0.97 | 8 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 24 | on | 10.50 | 10 / 190 | NORMAL | 200 | 0 | 0 | 0 | yes | 727.5 | 20.2 / – / 363.6 | 0.0 / 370.0 / 332.9 | 9 | 1.09 | 2245 | 200 | 1.07 | 11 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 24 | on | 10.50 | 10 / 190 | FAIR | 200 | 0 | 0 | 0 | yes | 761.2 | 24.4 / – / 373.4 | 0.0 / 386.1 / 340.4 | 10 | 1.05 | 2381 | 200 | 1.01 | 11 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 24 | off | 18.75 | 9 / 190 | NORMAL | 199 | 1 | 1 | 0 | yes | 734.2 | 43.9 / – / 355.2 | 15.8 / 368.5 / 319.2 | 9 | 1.08 | 2256 | 199 | 0.95 | 11 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 24 | off | 18.75 | 9 / 190 | FAIR | 199 | 1 | 1 | 0 | yes | 751.5 | 48.7 / – / 366.2 | 15.9 / 365.1 / 331.7 | 10 | 1.03 | 2407 | 199 | 0.90 | 11 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 49 | on | 10.50 | 10 / 190 | NORMAL | 200 | 0 | 0 | 0 | yes | 397.5 | 20.2 / – / 185.6 | 0.0 / 254.6 / 155.8 | 11 | 0.79 | 2750 | 200 | 1.03 | 18 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 49 | on | 10.50 | 10 / 190 | FAIR | 200 | 0 | 0 | 0 | yes | 406.5 | 24.4 / – / 188.2 | 0.0 / 258.8 / 158.4 | 12 | 0.80 | 2794 | 200 | 1.04 | 18 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 49 | off | 18.75 | 10 / 190 | NORMAL | 200 | 0 | 0 | 0 | yes | 396.8 | 31.5 / – / 185.5 | 3.3 / 250.3 / 152.1 | 11 | 0.79 | 2750 | 200 | 0.97 | 18 | PASS 59/59 |
| 190 GREEN + 10 RED triaged last | 49 | off | 18.75 | 10 / 190 | FAIR | 200 | 0 | 0 | 0 | yes | 399.8 | 35.6 / – / 188.4 | 3.3 / 253.1 / 154.9 | 12 | 0.80 | 2792 | 200 | 0.92 | 18 | PASS 59/59 |

FAIR minus NORMAL:

| Setting | Δ delivered | Δ expectant | Δ last delivery (min) | Δ mean delivery RED / YELLOW / GREEN | Δ hospitals used | Δ load CV | Δ outbound travel |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| glr_frac100_N06_req00_P200 | -6 | 7 | 7.5 | 4.1 / – / 26.9 | 1 | -0.531 | 157.2 |
| glr_frac100_N06_req00_P200_greenhold_off | -5 | 6 | 31.5 | 0.0 / – / 28.4 | 2 | -0.762 | 191.2 |
| glr_frac100_N12_req00_P200 | 0 | 0 | 21.8 | 4.1 / – / 34.3 | 2 | -0.155 | 93.3 |
| glr_frac100_N12_req00_P200_greenhold_off | 0 | 0 | 27.8 | 0.0 / – / 24.2 | 1 | -0.131 | 98.6 |
| glr_frac100_N24_req00_P200 | 0 | 0 | 33.8 | 4.1 / – / 9.8 | 1 | -0.044 | 135.9 |
| glr_frac100_N24_req00_P200_greenhold_off | 0 | 0 | 17.2 | 4.8 / – / 11.0 | 1 | -0.045 | 150.8 |
| glr_frac100_N49_req00_P200 | 0 | 0 | 9.0 | 4.1 / – / 2.6 | 1 | 0.015 | 43.7 |
| glr_frac100_N49_req00_P200_greenhold_off | 0 | 0 | 3.0 | 4.1 / – / 2.9 | 1 | 0.016 | 41.6 |
| go_frac100_N06_req00_P200 | -6 | 7 | 15.8 | – / – / 10.0 | 1 | -0.759 | 195.7 |
| go_frac100_N06_req00_P200_greenhold_off | -5 | 7 | 31.5 | – / – / 24.5 | 1 | -0.754 | 195.7 |
| go_frac100_N12_req00_P200 | 0 | 0 | 14.2 | – / – / 25.0 | 2 | -0.188 | 101.9 |
| go_frac100_N12_req00_P200_greenhold_off | 0 | 0 | 9.0 | – / – / 23.7 | 2 | -0.147 | 77.2 |
| go_frac100_N24_req00_P200 | 0 | 0 | 25.5 | – / – / 6.3 | 1 | -0.071 | 140.6 |
| go_frac100_N24_req00_P200_greenhold_off | 0 | 0 | 16.5 | – / – / 9.1 | 1 | -0.092 | 195.2 |
| go_frac100_N49_req00_P200 | 0 | 0 | 0.0 | – / – / 1.0 | 1 | -0.009 | 44.5 |
| go_frac100_N49_req00_P200_greenhold_off | 0 | 0 | 6.0 | – / – / 1.4 | 1 | -0.017 | 40.9 |

## E11. Triage mix only (same 30 usable beds, 12 ambulances; mean ± 95% CI over 5 patient samples)

Usable beds: 19 monitored (RED/YELLOW) + 11 non-monitored (GREEN). N = 15 / 30 / 60 patients is half,
equal to and double the usable beds. Percentages are of the N patients. "vs real" is paired within replicate.

### NORMAL

| N | Mix | Delivered % | Expectant % | Unserved % | Cleared % | Mean delivery (min) | Last delivery (min) | Delivered % vs real |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15 | all RED | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100 | 38.8 ± 0.0 | 102.8 ± 0.0 | 0.0 ± 0.0 |
| 15 | all YELLOW | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100 | 38.8 ± 0.0 | 102.8 ± 0.0 | 0.0 ± 0.0 |
| 15 | all GREEN | 84.0 ± 12.6 | 0.0 ± 0.0 | 16.0 ± 12.6 | 20 | 130.6 ± 95.2 | 920.7 ± 651.5 | -16.0 ± 12.6 |
| 15 | real 7:25:67 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100 | 38.0 ± 0.1 | 109.7 ± 0.4 | — |
| 15 | thirds | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100 | 35.8 ± 0.0 | 96.0 ± 0.0 | 0.0 ± 0.0 |
| 30 | all RED | 63.3 ± 0.0 | 36.7 ± 0.0 | 0.0 ± 0.0 | 100 | 54.5 ± 0.0 | 123.8 ± 0.0 | -22.7 ± 3.5 |
| 30 | all YELLOW | 63.3 ± 0.0 | 36.7 ± 0.0 | 0.0 ± 0.0 | 100 | 54.5 ± 0.0 | 123.8 ± 0.0 | -22.7 ± 3.5 |
| 30 | all GREEN | 66.7 ± 4.1 | 0.0 ± 0.0 | 33.3 ± 4.1 | 0 | 378.0 ± 64.2 | 1279.0 ± 119.7 | -19.3 ± 4.5 |
| 30 | real 7:25:67 | 86.0 ± 3.5 | 0.0 ± 0.0 | 14.0 ± 3.5 | 0 | 204.9 ± 50.8 | 1247.4 ± 152.3 | — |
| 30 | thirds | 96.7 ± 0.0 | 3.3 ± 0.0 | 0.0 ± 0.0 | 100 | 92.1 ± 0.1 | 214.2 ± 0.5 | 10.7 ± 3.5 |
| 60 | all RED | 31.7 ± 0.0 | 68.3 ± 0.0 | 0.0 ± 0.0 | 100 | 54.5 ± 0.0 | 123.8 ± 0.0 | -18.3 ± 0.0 |
| 60 | all YELLOW | 31.7 ± 0.0 | 68.3 ± 0.0 | 0.0 ± 0.0 | 100 | 54.5 ± 0.0 | 123.8 ± 0.0 | -18.3 ± 0.0 |
| 60 | all GREEN | 50.0 ± 0.0 | 4.3 ± 5.8 | 45.7 ± 5.8 | 0 | 377.2 ± 42.0 | 985.2 ± 61.5 | 0.0 ± 0.0 |
| 60 | real 7:25:67 | 50.0 ± 0.0 | 19.3 ± 5.2 | 30.7 ± 5.2 | 0 | 97.2 ± 0.4 | 219.0 ± 0.0 | — |
| 60 | thirds | 50.0 ± 0.0 | 41.3 ± 2.7 | 8.7 ± 2.7 | 0 | 96.8 ± 0.1 | 218.7 ± 0.5 | 0.0 ± 0.0 |

### FAIR

| N | Mix | Delivered % | Expectant % | Unserved % | Cleared % | Mean delivery (min) | Last delivery (min) | Delivered % vs real |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 15 | all RED | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100 | 38.9 ± 0.0 | 104.2 ± 0.0 | 0.0 ± 0.0 |
| 15 | all YELLOW | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100 | 38.9 ± 0.0 | 104.2 ± 0.0 | 0.0 ± 0.0 |
| 15 | all GREEN | 84.0 ± 12.6 | 0.0 ± 0.0 | 16.0 ± 12.6 | 20 | 130.9 ± 95.7 | 924.0 ± 655.3 | -16.0 ± 12.6 |
| 15 | real 7:25:67 | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100 | 39.2 ± 0.1 | 109.7 ± 0.4 | — |
| 15 | thirds | 100.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100 | 36.2 ± 0.0 | 102.0 ± 0.0 | 0.0 ± 0.0 |
| 30 | all RED | 63.3 ± 0.0 | 36.7 ± 0.0 | 0.0 ± 0.0 | 100 | 54.6 ± 0.0 | 120.8 ± 0.0 | -22.7 ± 3.5 |
| 30 | all YELLOW | 63.3 ± 0.0 | 36.7 ± 0.0 | 0.0 ± 0.0 | 100 | 54.6 ± 0.0 | 120.8 ± 0.0 | -22.7 ± 3.5 |
| 30 | all GREEN | 67.3 ± 3.5 | 0.0 ± 0.0 | 32.7 ± 3.5 | 0 | 388.7 ± 69.5 | 1281.9 ± 131.1 | -18.7 ± 3.7 |
| 30 | real 7:25:67 | 86.0 ± 3.5 | 0.0 ± 0.0 | 14.0 ± 3.5 | 0 | 205.2 ± 50.7 | 1247.4 ± 152.3 | — |
| 30 | thirds | 96.7 ± 0.0 | 3.3 ± 0.0 | 0.0 ± 0.0 | 100 | 92.1 ± 0.1 | 214.2 ± 0.5 | 10.7 ± 3.5 |
| 60 | all RED | 31.7 ± 0.0 | 68.3 ± 0.0 | 0.0 ± 0.0 | 100 | 54.6 ± 0.0 | 120.8 ± 0.0 | -18.3 ± 0.0 |
| 60 | all YELLOW | 31.7 ± 0.0 | 68.3 ± 0.0 | 0.0 ± 0.0 | 100 | 54.6 ± 0.0 | 120.8 ± 0.0 | -18.3 ± 0.0 |
| 60 | all GREEN | 50.0 ± 0.0 | 4.3 ± 5.8 | 45.7 ± 5.8 | 0 | 377.1 ± 42.2 | 982.6 ± 66.5 | 0.0 ± 0.0 |
| 60 | real 7:25:67 | 50.0 ± 0.0 | 19.3 ± 5.2 | 30.7 ± 5.2 | 0 | 97.7 ± 0.7 | 223.9 ± 3.9 | — |
| 60 | thirds | 50.0 ± 0.0 | 41.3 ± 2.7 | 8.7 ± 2.7 | 0 | 97.1 ± 0.3 | 222.0 ± 0.0 | 0.0 ± 0.0 |

### FAIR minus NORMAL (paired within replicate)

| N | Mix | Δ delivered % | Δ expectant % | Δ mean delivery (min) |
| ---: | --- | ---: | ---: | ---: |
| 15 | all RED | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.1 ± 0.0 |
| 15 | all YELLOW | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.1 ± 0.0 |
| 15 | all GREEN | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.3 ± 0.6 |
| 15 | real 7:25:67 | 0.0 ± 0.0 | 0.0 ± 0.0 | 1.2 ± 0.0 |
| 15 | thirds | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.4 ± 0.0 |
| 30 | all RED | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.1 ± 0.0 |
| 30 | all YELLOW | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.1 ± 0.0 |
| 30 | all GREEN | 0.7 ± 1.9 | 0.0 ± 0.0 | 10.8 ± 29.5 |
| 30 | real 7:25:67 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.3 ± 0.3 |
| 30 | thirds | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.0 ± 0.1 |
| 60 | all RED | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.1 ± 0.0 |
| 60 | all YELLOW | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.1 ± 0.0 |
| 60 | all GREEN | 0.0 ± 0.0 | 0.0 ± 0.0 | -0.1 ± 0.5 |
| 60 | real 7:25:67 | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.6 ± 0.4 |
| 60 | thirds | 0.0 ± 0.0 | 0.0 ± 0.0 | 0.3 ± 0.3 |

Per-run rows: `E11_triage_mix/comparison.csv`; cell means and CIs: `E11_triage_mix/aggregate.csv`.

## E14. Rule baselines without the optimizer (NORMAL policy)

Two dispatch rules replace only the Gurobi choice (`dispatch_rule` in the run configuration;
default `GUROBI`). Each free ambulance still takes one patient–hospital choice from the same
feasible set (designation, bed type, remaining beds, route, FAIR filter), in the same ambulance order.
- **R1 `FCFS`**: the patient waiting longest, regardless of triage; then that patient's nearest feasible hospital.
- **R3 `PRIORITY_RANDOM_HOSPITAL`**: the optimizer's patient order (triage priority, then longest
  wait); then a random feasible hospital, drawn reproducibly from the seed, ambulance, time and patient.
  Seeds 1, 2 and 3.

The optimizer rows reuse the existing E2, E7 and E10 runs (NORMAL; the FAIR rows are in the CSV).
Rule runs make no Gurobi solves; their audit replaces "all solves OPTIMAL" with
`rule_baseline_decisions_only`. Settings: capacity 0.29 and 0.60 × 12 and 49 ambulances (300 patients);
the E7 70-urgent "near" bed split (fraction 1.0, 12 ambulances); and the E10 cohort of 190 GREEN +
10 RED triaged last (fraction 1.0, 12 ambulances, GREEN hold on). Figure: `documents/figures/rule_baselines.png`.

| Setting | Method | Delivered | Delivered by initial R / Y / G | Expectant | Unserved | Cleared | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) | Outbound travel (amb-min) | Solves | Audit |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Capacity 0.29, 12 amb. | Optimizer | 133 | 12 / 25 / 96 | 159 | 8 | no | 1268.2 | 55.2 / 179.6 / 826.4 | 2002 | 133 | PASS 59/59 |
| Capacity 0.29, 12 amb. | R1 FCFS | 133 | 3 / 10 / 120 | 135 | 32 | no | 1207.5 | 17.5 / 24.1 / 625.8 | 2002 | 0 | PASS 59/59 |
| Capacity 0.29, 12 amb. | R3 seed 1 | 132 | 10 / 23 / 99 | 162 | 6 | no | 1293.0 | 66.5 / 186.8 / 834.9 | 1974 | 0 | PASS 59/59 |
| Capacity 0.29, 12 amb. | R3 seed 2 | 132 | 10 / 22 / 100 | 163 | 5 | no | 1289.2 | 69.0 / 181.7 / 847.7 | 1974 | 0 | PASS 59/59 |
| Capacity 0.29, 12 amb. | R3 seed 3 | 132 | 10 / 21 / 101 | 163 | 5 | no | 1314.0 | 71.2 / 187.6 / 853.8 | 1990 | 0 | PASS 59/59 |
| Capacity 0.29, 49 amb. | Optimizer | 133 | 21 / 54 / 58 | 97 | 70 | no | 264.8 | 31.7 / 88.9 / 210.5 | 2002 | 133 | PASS 59/59 |
| Capacity 0.29, 49 amb. | R1 FCFS | 133 | 5 / 58 / 70 | 95 | 72 | no | 318.0 | 22.6 / 147.1 / 129.6 | 2002 | 0 | PASS 59/59 |
| Capacity 0.29, 49 amb. | R3 seed 1 | 133 | 21 / 54 / 58 | 98 | 69 | no | 270.0 | 34.5 / 92.4 / 213.6 | 2002 | 0 | PASS 59/59 |
| Capacity 0.29, 49 amb. | R3 seed 2 | 133 | 21 / 54 / 58 | 97 | 70 | no | 282.8 | 38.0 / 93.0 / 216.6 | 2002 | 0 | PASS 59/59 |
| Capacity 0.29, 49 amb. | R3 seed 3 | 133 | 21 / 54 / 58 | 98 | 69 | no | 264.0 | 38.5 / 92.7 / 213.6 | 2002 | 0 | PASS 59/59 |
| Capacity 0.6, 12 amb. | Optimizer | 155 | 12 / 29 / 114 | 113 | 32 | no | 1428.8 | 55.2 / 186.8 / 904.5 | 2138 | 159 | PASS 59/59 |
| Capacity 0.6, 12 amb. | R1 FCFS | 157 | 3 / 10 / 144 | 143 | 0 | yes | 1244.2 | 17.5 / 24.1 / 663.2 | 1847 | 0 | PASS 59/59 |
| Capacity 0.6, 12 amb. | R3 seed 1 | 155 | 10 / 23 / 122 | 115 | 30 | no | 1437.8 | 66.5 / 186.8 / 932.3 | 2099 | 0 | PASS 59/59 |
| Capacity 0.6, 12 amb. | R3 seed 2 | 153 | 10 / 22 / 121 | 116 | 31 | no | 1432.5 | 69.0 / 181.7 / 926.6 | 2080 | 0 | PASS 59/59 |
| Capacity 0.6, 12 amb. | R3 seed 3 | 151 | 10 / 21 / 120 | 119 | 30 | no | 1438.5 | 71.2 / 187.6 / 944.7 | 2123 | 0 | PASS 59/59 |
| Capacity 0.6, 49 amb. | Optimizer | 279 | 21 / 75 / 183 | 3 | 18 | no | 1417.5 | 28.2 / 101.0 / 414.1 | 4143 | 279 | PASS 59/59 |
| Capacity 0.6, 49 amb. | R1 FCFS | 219 | 5 / 37 / 177 | 57 | 24 | no | 1414.5 | 21.0 / 108.2 / 314.4 | 3008 | 0 | PASS 59/59 |
| Capacity 0.6, 49 amb. | R3 seed 1 | 281 | 21 / 75 / 185 | 3 | 16 | no | 1386.0 | 34.5 / 112.5 / 426.3 | 4181 | 0 | PASS 59/59 |
| Capacity 0.6, 49 amb. | R3 seed 2 | 281 | 21 / 75 / 185 | 3 | 16 | no | 1386.0 | 38.0 / 115.0 / 432.6 | 4200 | 0 | PASS 59/59 |
| Capacity 0.6, 49 amb. | R3 seed 3 | 281 | 21 / 75 / 185 | 3 | 16 | no | 1370.2 | 38.5 / 115.7 / 427.1 | 4200 | 0 | PASS 59/59 |
| 70 urgent, near beds, 12 amb. | Optimizer | 48 | 19 / 29 / 0 | 22 | 0 | yes | 244.5 | 51.7 / 178.7 / – | 203 | 48 | PASS 59/59 |
| 70 urgent, near beds, 12 amb. | R1 FCFS | 45 | 4 / 41 / 0 | 25 | 0 | yes | 240.0 | 36.6 / 127.9 / – | 190 | 0 | PASS 59/59 |
| 70 urgent, near beds, 12 amb. | R3 seed 1 | 43 | 14 / 29 / 0 | 27 | 0 | yes | 267.0 | 48.3 / 175.8 / – | 327 | 0 | PASS 59/59 |
| 70 urgent, near beds, 12 amb. | R3 seed 2 | 41 | 14 / 27 / 0 | 29 | 0 | yes | 261.0 | 49.1 / 169.2 / – | 319 | 0 | PASS 59/59 |
| 70 urgent, near beds, 12 amb. | R3 seed 3 | 42 | 15 / 27 / 0 | 28 | 0 | yes | 260.2 | 53.0 / 174.8 / – | 323 | 0 | PASS 59/59 |
| 190 GREEN + 10 RED last, 12 amb. | Optimizer | 200 | 10 / 0 / 190 | 0 | 0 | yes | 1385.2 | 21.0 / – / 697.4 | 1607 | 200 | PASS 59/59 |
| 190 GREEN + 10 RED last, 12 amb. | R1 FCFS | 155 | 0 / 0 / 155 | 45 | 0 | yes | 1111.5 | – / – / 537.9 | 1589 | 0 | PASS 59/59 |
| 190 GREEN + 10 RED last, 12 amb. | R3 seed 1 | 178 | 10 / 0 / 168 | 1 | 21 | no | 1436.2 | 28.0 / – / 772.0 | 2531 | 0 | PASS 59/59 |
| 190 GREEN + 10 RED last, 12 amb. | R3 seed 2 | 179 | 10 / 0 / 169 | 1 | 20 | no | 1438.5 | 28.7 / – / 764.4 | 2511 | 0 | PASS 59/59 |
| 190 GREEN + 10 RED last, 12 amb. | R3 seed 3 | 175 | 10 / 0 / 165 | 0 | 25 | no | 1409.2 | 33.1 / – / 747.6 | 2561 | 0 | PASS 59/59 |

Per-run rows: `E14_rule_baselines/comparison.csv`.

## Run-level checks

- Distinct runs: 372; audits PASS: 372 (24 of them are E14 rule runs with no Gurobi solves).
- Gurobi solves: 29359, statuses: ['OPTIMAL']; MIP gaps [('0.0', '0.0')].
- Total solver time 157.5 s; total run time 41.7 min; Gurobi ['14.0.0'].
- Routes: [('149', '149')] successful/total, mode ['REPLAY'].
