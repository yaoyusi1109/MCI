# Failure cases: understaffing, GREEN hold, delayed observation

Answers to the three failure-case questions. All runs are published under
`dynamic_mci/results/final_report_experiments/` and passed the run audit. Each row is one run on the saved
seed-42 patient draws (NORMAL assignment policy unless stated). Expectant/BLACK is a modelled disposition,
not death. "Last delivery" is a completed-incident time only when the incident cleared (no patient left
waiting).

## Answers at a glance

| Question | Test | Answer |
| --- | --- | --- |
| Severe understaffing: everyone triages, no delivery until all patients are assessed | 200 GREEN patients, GREEN hold on vs off, 2 / 6 / 12 / 24 / 49 ambulances | Costs patients only when severely understaffed: with 2 ambulances 23 vs 27 delivered and mean delivery 97 min later. With 6 or more ambulances, same deliveries and at most 14 min later. |
| GREEN hold when the few RED/YELLOW patients are found late | 190 GREEN + 10 RED triaged last, hold on vs off, 6 / 12 / 24 / 49 ambulances | Barely hurts overall (at most 1 fewer delivered) and can help (+8 with 12 ambulances). GREEN patients arrive 52–63 min later when ambulances are scarce; the late RED patients arrive about 70 min sooner. |
| Delayed observation | 300 patients, beds 0.60, 12 / 24 / 49 ambulances, release 120 or 240 min | Hurts very little: deliveries and expectant change by at most 1. A 120-min delay changes nothing; a 240-min delay makes truly-RED patients wait about 60 min longer at 12 ambulances without changing counts. |

## Data and model notes

Experiments used:

| Experiment | Patients | Beds | Ambulances | What varies | Runs |
| --- | --- | --- | --- | --- | ---: |
| E2 | 300, real mix | fraction 0.29 and 0.60 | 2 / 6 / 12 / 24 / 49 | ambulance count | 20 |
| E4 | 300, real mix | fraction 0.29 | 49 | GREEN hold off; DELAYED observation | 6 |
| E10 `green_only` | 200 GREEN | all published (1.0) | 6 / 12 / 24 / 49 | GREEN hold on/off | 16 |
| E10 `green_late_red` | 190 GREEN + 10 RED placed last | all published (1.0) | 6 / 12 / 24 / 49 | GREEN hold on/off | 16 |
| E13 | 200 GREEN (`green_only`) | all published (1.0) | 2 | GREEN hold on/off | 4 |
| E12 | 300, real mix | fraction 0.60 | 12 / 24 / 49 | observation NORMAL, DELAYED release 120 or 240 min | 12 new + 6 reused from E2 |

How the model works for these questions:
- Every ambulance brings a two-person crew. The three fire/EMS units and the MedStar standby crew are
  always present, so fewer ambulances also means fewer people for triage.
- Triage and transport share the same people: a crew that leaves with a patient stops triaging.
- RED and YELLOW patients may be transported before the whole scene is triaged.
- GREEN patients wait for the GREEN hold, which releases when every released casualty has had its
  actual initial assessment.
- DELAYED observation: the dispatcher keeps each patient's initial triage category until the release
  time (default 120 min). Changes found at reassessment, for example YELLOW becoming RED, reach the
  dispatcher only after that. The true state and the crews' observations are not affected.

---

## 1. Severe understaffing: everyone triages, no delivery until all patients are assessed

### 1a. How long triage takes as staff shrinks (E2, 300 patients, real mix)

| Ambulances | Triage of all patients done (min) | First urgent patient assigned (min) | Delivered | Expectant | Still waiting at 24 h | Cleared | Last delivery (min) |
| ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| **Fraction 0.29 (beds scarce)** | | | | | | | |
| 2 | 86.3 | 0.75 | 13 | 254 | 33 | no | 1418.3 |
| 6 | 81.8 | 0.75 | 61 | 206 | 33 | no | 1413.0 |
| 12 | 81.8 | 0.75 | 133 | 159 | 8 | no | 1268.3 |
| 24 | 27.0 | 0.75 | 133 | 119 | 48 | no | 615.0 |
| 49 | 26.3 | 0.75 | 133 | 97 | 70 | no | 264.8 |
| **Fraction 0.60 (more beds)** | | | | | | | |
| 2 | 86.3 | 0.75 | 13 | 254 | 33 | no | 1418.3 |
| 6 | 81.8 | 0.75 | 69 | 199 | 32 | no | 1437.8 |
| 12 | 81.8 | 0.75 | 155 | 113 | 32 | no | 1428.8 |
| 24 | 27.0 | 0.75 | 245 | 55 | 0 | yes | 1044.0 |
| 49 | 26.3 | 0.75 | 279 | 3 | 18 | no | 1417.5 |

- With 12 or fewer ambulances, assessing all 300 patients takes 82–86 min, against 26–27 min with 24 or more.
  Triage is slow here because crews leave with RED/YELLOW patients while triage is still going on.
- The model does not make urgent patients wait for triage to finish: the first RED patient is assigned
  at 0.75 min in every run.
- The damage from understaffing therefore comes from transport capacity, not from waiting for triage.
  With 2 ambulances only 13 of 300 are delivered, whatever the bed count.

### 1b. "No delivery until all patients are assessed" (E10 and E13 `green_only`)

In an all-GREEN cohort the GREEN hold is exactly this rule: no patient leaves until every patient has
been assessed.

| Ambulances | Rule | Triage done = first delivery allowed (min) | Delivered (of 200) | Expectant | Mean delivery (min) | Last delivery (min) | Cleared |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| **2** | no delivery until all assessed | 14.3 | 23 | 146 | 913.7 | 1376.3 | no |
| **2** | no such rule | 18.8 | 27 | 144 | 816.3 | 1426.5 | no |
| 6 | no delivery until all assessed | 12.0 | 108 | 64 | 700.3 | 1417.5 | no |
| 6 | no such rule | 18.8 | 108 | 63 | 686.4 | 1403.3 | no |
| 12 | no delivery until all assessed | 11.3 | 200 | 0 | 665.5 | 1393.5 | yes |
| 12 | no such rule | 18.8 | 200 | 0 | 663.7 | 1394.3 | yes |
| 24 | no delivery until all assessed | 10.5 | 200 | 0 | 349.4 | 735.0 | yes |
| 24 | no such rule | 18.8 | 200 | 0 | 345.6 | 740.3 | yes |
| 49 | no delivery until all assessed | 10.5 | 200 | 0 | 180.5 | 396.0 | yes |
| 49 | no such rule | 18.8 | 200 | 0 | 181.7 | 397.5 | yes |

Cost of the rule (rule minus no rule):

| Ambulances | Δ delivered | Δ expectant | Δ mean delivery (min) | FAIR policy: Δ delivered |
| ---: | ---: | ---: | ---: | ---: |
| 2 | −4 | +2 | +97.4 | −2 |
| 6 | 0 | +1 | +13.9 | −1 |
| 12 | 0 | 0 | +1.8 | 0 |
| 24 | 0 | 0 | +3.8 | 0 |
| 49 | 0 | 0 | −1.2 | 0 |

**Answer:**
- **Severe understaffing (2 ambulances) is the only case where the rule costs patients:** 4 fewer
  delivered (2 fewer under FAIR) and mean delivery 97 min later.
  - The rule delays the first departure by only 14 min.
  - The rest is a knock-on effect: each of the only two crews starts its cycle later, the pickup order
    changes, and more patients deteriorate while they wait.
  - This is a single run, so the size of the knock-on effect is not averaged over patient samples.
- **With 6 or more ambulances** the rule costs no patients and at most 14 min of mean delivery.
- **Triage finishes sooner under the rule:** 10.5–14 min with it against 18.8 min without, because no
  crew is pulled into transport before the scene is assessed.

---

## 2. GREEN hold when there are very few RED/YELLOW patients and they are found late

Edge case (E10 `green_late_red`): 190 GREEN patients and only 10 RED, all triaged last. All published beds.

| Ambulances | GREEN hold | Delivered (of 200) | Expectant | RED delivered (of 10) | Mean RED delivery (min) | Mean GREEN delivery (min) | Last delivery (min) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | on | 107 | 64 | 6 | 21.0 | 746.2 | 1421.3 |
| 6 | off | 108 | 63 | 2 | 91.1 | 694.3 | 1403.3 |
| 12 | on | 200 | 0 | 10 | 21.0 | 697.4 | 1385.3 |
| 12 | off | 192 | 8 | 2 | 91.1 | 634.8 | 1317.0 |
| 24 | on | 200 | 0 | 10 | 20.3 | 363.6 | 727.5 |
| 24 | off | 199 | 1 | 9 | 43.9 | 355.2 | 734.3 |
| 49 | on | 200 | 0 | 10 | 20.3 | 185.6 | 397.5 |
| 49 | off | 200 | 0 | 10 | 31.5 | 185.5 | 396.8 |

How much the hold hurts overall (hold on minus off):

| Ambulances | Δ delivered | Δ expectant | Δ RED delivered | Δ mean RED delivery (min) | Δ mean GREEN delivery (min) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | −1 | +1 | +4 | −70.1 | +51.9 |
| 12 | +8 | −8 | +8 | −70.1 | +62.7 |
| 24 | +1 | −1 | +1 | −23.7 | +8.4 |
| 49 | 0 | 0 | 0 | −11.3 | +0.1 |

FAIR shows the same pattern: with 12 ambulances, 200 delivered with the hold against 192 without, and
mean RED delivery 25.1 against 91.1 min.

Baseline check (E4: 300 patients, real mix, fraction 0.29, 49 ambulances): hold on and hold off give
identical results (133 delivered, 97 expectant, 70 waiting, last delivery 264.75 min) under both NORMAL
and FAIR, because beds run out before the hold matters.

**Answer:**
- **Overall, the hold barely hurts:** at most 1 fewer delivered (6 ambulances), and 8 more with 12
  ambulances.
- **What it costs:** GREEN delivery time, 52–63 min later on average when ambulances are scarce (6–12),
  and almost nothing with 24 or more.
- **What it buys:** the late-found RED patients are reached about 70 min sooner. With 12 ambulances that
  keeps 8 of the 10 from becoming expectant.
- **With plenty of ambulances (49)** the hold makes no difference.
- In this model GREEN patients take 3–24 h to deteriorate to YELLOW, so an hour's delay for GREEN changes
  no outcome. The hold would cost more only if GREEN patients deteriorated faster than that.

---

## 3. Delayed observation: how much does a delayed picture hurt planning and delivery?

### 3a. Where it can matter (E12: 300 patients, fraction 0.60, NORMAL policy)

| Ambulances | Observation | Delivered | Expectant | Still waiting at 24 h | YELLOW delivered | Mean wait at assignment, RED (min) | Turned BLACK (true) | Last delivery (min) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | NORMAL | 155 | 113 | 32 | 29 | 725.7 | 116 | 1428.8 |
| 12 | DELAYED, release 120 | 155 | 113 | 32 | 29 | 725.7 | 116 | 1428.8 |
| 12 | DELAYED, release 240 | 155 | 113 | 32 | 30 | 785.4 | 117 | 1428.8 |
| 24 | NORMAL | 245 | 55 | 0 | 51 | 143.9 | 55 | 1044.0 |
| 24 | DELAYED, release 120 | 245 | 55 | 0 | 51 | 143.9 | 55 | 1044.0 |
| 24 | DELAYED, release 240 | 246 | 54 | 0 | 49 | 100.8 | 53 | 1042.5 |
| 49 | NORMAL | 279 | 3 | 18 | 75 | 14.6 | 0 | 1417.5 |
| 49 | DELAYED, release 120 | 279 | 3 | 18 | 75 | 14.6 | 0 | 1417.5 |
| 49 | DELAYED, release 240 | 279 | 3 | 18 | 75 | 3.1 | 0 | 1417.5 |

FAIR policy, delivered for NORMAL / DELAYED 120 / DELAYED 240: 154 / 154 / 154 (12 ambulances),
247 / 247 / 246 (24) and 279 / 279 / 279 (49).

### 3b. How much information the delay actually hides

Category changes the crews observed at reassessment, by time (NORMAL-observation runs above):

| Ambulances | Before 120 min | 120–240 min | After 240 min |
| ---: | ---: | ---: | ---: |
| 12 | 11 (2 YELLOW→RED, 9 RED→BLACK) | 102 (62 YELLOW→RED, 35 RED→BLACK, 5 GREEN→YELLOW) | 427 |
| 24 | 1 (YELLOW→RED) | 84 (57 YELLOW→RED, 21 RED→BLACK, 6 GREEN→YELLOW) | 173 |
| 49 | 0 | 6 (2 YELLOW→RED, 4 GREEN→YELLOW) | 49 |

### 3c. Beds scarce (E4: 300 patients, fraction 0.29, 49 ambulances)

| Policy | Observation | Delivered | Expectant | Still waiting at 24 h | Last delivery (min) | Mean delivery RED / YELLOW / GREEN (min) |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| NORMAL | NORMAL | 133 | 97 | 70 | 264.75 | 31.7 / 88.9 / 210.5 |
| NORMAL | DELAYED, release 120 | 133 | 97 | 70 | 264.75 | 31.7 / 88.9 / 210.5 |
| FAIR | NORMAL | 133 | 98 | 69 | 264.75 | 32.1 / 89.9 / 210.3 |
| FAIR | DELAYED, release 120 | 133 | 98 | 69 | 264.75 | 32.1 / 89.9 / 210.3 |

**Answer:**
- **Delayed observation hurts very little in this model:** deliveries and expectant counts change by at
  most 1, even when the first 4 hours of updates are hidden.
- **Release at 120 min (the code default) changes nothing in any setting,** because almost nothing
  changes in the first 2 hours. Deterioration starts at initial assessment, and YELLOW takes 90–180 min to
  become RED.
- **Release at 240 min** hides about 60 YELLOW→RED changes when ambulances are scarce (12 or 24), and the
  dispatcher treats those patients as YELLOW.
  - With 12 ambulances, the patients who were really RED waited about 60 min longer before assignment
    (785 against 726 min), but delivered and expectant counts did not move.
  - With 24 ambulances the result was 1 patient better, which is within the noise of a single run.
- **Why so small:** the dispatcher only reorders patients it already knows about. A hidden YELLOW→RED
  patient is still near the top of the queue as a YELLOW and needs the same monitored beds, so who gets
  transported hardly changes.
- **When beds are scarce (3c)** delayed observation cannot matter: beds run out first, and with 49
  ambulances every urgent patient is moved within the first 2 hours.
- **Where it would hurt more (not tested):** faster deterioration than the assumed 30–60 min from RED to
  BLACK, or delays longer than 4 hours.
