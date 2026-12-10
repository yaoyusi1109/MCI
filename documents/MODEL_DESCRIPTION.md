# Dispatch Model: Current Formulation

*Describes the code on branch `clean` at commit `1e2c2b0` (2026-12-07): [gurobi_dispatch.py](dynamic_mci/simulation/gurobi_dispatch.py), called by [integrated_scheduler.py](dynamic_mci/simulation/integrated_scheduler.py), with hospital bed pools in [treatment_spaces.py](dynamic_mci/simulation/treatment_spaces.py) and the GREEN hold in [green_hold.py](dynamic_mci/simulation/green_hold.py). This is the model behind the dashboard's **dynamic** mode. Static mode uses a separate batch model in [engine.py](dynamic_mci/simulation/engine.py).*

The model answers one question each time an ambulance is free at the casualty collection point (CCP): **which waiting patient should this ambulance take, and to which hospital?** It is a small lexicographic mixed-integer program, solved again at every such decision.

Commit `1e2c2b0` changed hospital capacity. Each hospital now has two separate pools of emergency department (ED) treatment spaces instead of one pool of licensed beds: **monitored** spaces for RED and YELLOW patients and **non-monitored** spaces for GREEN patients. Section 3.1 gives the data. The objectives are unchanged.

---

## 1. When the model is solved

The simulation clock advances in steps of 0.75 min. At each step:

1. The simulator processes finished tasks (triage, reassessment), ambulance arrivals and returns, and road closures.
2. Every **free** ambulance, in ambulance-ID order, gets **one solve**. An ambulance is free when all of the following hold:
    - it is at the CCP;
    - an incident commander is in place;
    - both of its crew members have arrived and are available (not triaging, reassessing, in command or on a transport).
3. After each solve the simulator reserves a space of the required type at the chosen hospital and marks the patient as loading. The next free ambulance in the same step therefore sees one patient fewer and one space fewer.
4. If no feasible (patient, hospital, space) choice exists, nothing is dispatched and no model is built. In ED-space runs the scheduler logs a `NO_DISPATCH` event that counts the waiting patients by reason: no designated hospital, no space of the required type, or no route. GREEN patients held by the GREEN hold are not candidates, so they are not counted. The remaining free ambulances in that step would get the same answer, so they are skipped, and everything is tried again at the next step.

All solves in one step happen at the same clock time, one after another. The drive from the station to the CCP at the start of the incident is not a Gurobi decision; it is the initial response (Section 9).

Each solve concerns **one ambulance $a$ at one decision time $t$**. Both are fixed before the solve, so neither is an index of the model.

---

## 2. Sets

| Symbol | Definition |
|---|------|
| $H$ | Hospitals in the scenario (14 Baltimore hospitals) |
| $S$ | Space types: $\{\text{MON}, \text{NON}\}$ (monitored, non-monitored) |
| $P_t$ | **Candidate patients**: patients who have had initial triage, are waiting at the CCP (not loading, not in transport, not being reassessed), require transport, and whose optimizer-known triage $k_p$ is RED, YELLOW or GREEN. BLACK patients are never candidates |
| $F_t$ | **Feasible (patient, hospital, space) triples**, a subset of $P_t \times H \times S$ built from data before the solve (Section 5). Each patient needs exactly one space type, so in practice $F_t$ holds at most one triple per (patient, hospital) |

## 3. Parameters

All parameters are known at time $t$ and fixed during the solve.

| Symbol | Definition | Source in code |
|---|-----|-----|
| $k_p$ | Triage of patient $p$ as known to the optimizer. Equals the latest observed triage, except under the `DELAYED` observation policy, where reassessment results reach the optimizer only after `optimizer_observation_release_min` | `optimizer_known` |
| $\pi(k)$ | Priority score: $\pi(\text{RED}) = 3$, $\pi(\text{YELLOW}) = 2$, $\pi(\text{GREEN}) = 1$ | `PRIORITY` |
| $\sigma(k)$ | Space type a triage level needs: $\sigma(\text{RED}) = \sigma(\text{YELLOW}) = \text{MON}$, $\sigma(\text{GREEN}) = \text{NON}$. GREEN never uses monitored space | `REQUIRED_SPACE` |
| $r_p$ | Time the initial triage of $p$ was completed | `assessed` |
| $w_p$ | Waiting time so far: $w_p = \max(0,\ t - r_p)$ | `waiting_expr` |
| $\tau_h$ | Drive time from the CCP to the ambulance entrance of hospital $h$ (Valhalla). Recomputed when a road closes. Undefined if no route exists | `legs[h]` |
| $C_{hs}$ | Free spaces of type $s$ at $h$: initial − reserved − occupied, from the live ledger. Each pool is counted separately (Section 3.1) | `TreatmentSpaceBedLedger.for_optimizer` |
| $K_h$ | Triage levels hospital $h$ receives (designation rule, Section 3.1) | `hospital_compatibility.csv`, checked against `designation_allowed` |
| $U_t$ | Number of patients already at the scene (`ready_min` $\le t$) whose initial triage is not complete | `known_untriaged` |
| $h^{\text{last}}_t$ | Physical hospital of the most recent dispatch by any ambulance. Used only by the FAIR policy | `last_hospital` |
| $\text{ord}(p,h)$ | Position of the triple in the candidate list: patients in `patients.csv` order, then hospitals in `hospitals.csv` order | list index `i` |

### 3.1 Hospital capacity and designation

**Capacity.** Each hospital's published ED treatment spaces come from MHCC FY2025 Chartbook Table 13, dated June 1, 2024: 635 monitored and 225 non-monitored across the 14 hospitals. The simulation assumes a fraction $f = 0.29$ of them is available for the incident, rounded down separately for each type:

$$C_{h,\text{MON}}(0) = \lfloor f \cdot \text{monitored}_h \rfloor, \qquad C_{h,\text{NON}}(0) = \lfloor f \cdot \text{non-monitored}_h \rfloor$$

This gives 176 monitored and 58 non-monitored spaces (234 in total). The two pools are never added into one: a free monitored space cannot take a GREEN patient. These are estimates of allocatable simulation capacity, not measured real-time availability.

**Designation** (rule $K_h$):

| Triage | May go to | Space |
|---|---|---|
| RED, YELLOW | Level I or II trauma centers, or a dedicated PARC trauma service: Shock Trauma (H001), Johns Hopkins (H002), Sinai (H003), Bayview (H006) | Monitored |
| GREEN | Any general ED, including the four above (all 14 hospitals) | Non-monitored |
| BLACK | No automatic transport | — |

Only the 75 monitored spaces at the four trauma centers can be used (Shock Trauma 20, Johns Hopkins 15, Sinai 29, Bayview 11). The other 101 monitored spaces are at hospitals that receive GREEN only, so no patient uses them. At most $75 + 58 = 133$ patients can be delivered in the whole incident.

**Shock Trauma (H001).** H001 combines UMMC and R Adams Cowley Shock Trauma. RED and YELLOW are received by Shock Trauma; GREEN by the UMMC general ED. Both draw on one count of spaces: the published UMMC inventory of 72 monitored and 17 non-monitored, which gives 20 and 4. This representation is provisional; how far Shock Trauma's own resuscitation bays overlap the UMMC count is unresolved. For FAIR, both count as the same physical hospital.

The previous capacity model is still available as `capacity_method = LICENSED_INPATIENT_ESTIMATE`, the global default. It has one bed pool per hospital: 0.29 times the mean of the hospital's two licensed-bed figures (FY2026 licensed beds and IMAP license capacity), rounded down, for 1,371 beds in total. Under it, RED goes to trauma centers, YELLOW to any hospital and GREEN to non-trauma hospitals. Scenarios without the new setting, and runs published before `1e2c2b0`, use it.

---

## 4. Decision variable

$$x_{phs} \in \{0,1\} \qquad \text{for each } (p,h,s) \in F_t$$

$x_{phs} = 1$ if ambulance $a$ takes patient $p$ to hospital $h$, into a space of type $s$, at time $t$, and 0 otherwise. This is the model's **only** decision variable. There is no ambulance index (the ambulance is fixed by the solve) and no time index (the model decides only the current dispatch). Because $s = \sigma(k_p)$ is fixed by the patient's triage, the model still chooses a patient and a hospital.

---

## 5. The feasible set $F_t$

A triple $(p,h,s)$ is in $F_t$ only if it passes every check below. $F_t$ is **data, not a decision**: it is rebuilt from the current state before every solve, and Gurobi cannot change it.

| # | Check | Condition | Applied where |
|-|-------|-------|-------|
| 1 | Right space type | $s = \sigma(k_p)$ | `feasible_assignments` |
| 2 | Free space of that type | $C_{hs} \ge 1$ | `feasible_assignments` |
| 3 | Designation | $k_p \in K_h$ | `feasible_assignments` |
| 4 | Reachability | $\tau_h$ is defined | `feasible_assignments` |
| 5 | GREEN hold (setting `green_hold_enabled`, **on** by default) | $k_p \ne \text{GREEN}$, or $U_t = 0$ | `green_hold.py`, before the call |
| 6 | FAIR rotation (only if `hospital_assignment_policy` = `FAIR`; default is `NORMAL`) | $h \ne h^{\text{last}}_t$, unless $h^{\text{last}}_t$ is the only hospital that passes checks 1–5 for $p$ | `gurobi_dispatch.py` |

With the default settings (GREEN hold on, NORMAL policy):

$$F_t = \{(p,h,s) :\ p \in P_t,\ h \in H,\ s = \sigma(k_p),\ \ C_{hs} \ge 1,\ \ k_p \in K_h,\ \ \tau_h \text{ defined},\ \ (k_p \ne \text{GREEN or } U_t = 0)\}$$

**What the GREEN hold means.** While any patient at the scene is still untriaged, GREEN patients cannot be dispatched; RED and YELLOW patients are unaffected. If only GREEN patients are waiting, $F_t$ is empty and the ambulance stays at the CCP until triage is finished.

**Reachability.** If Valhalla cannot route to a hospital, that hospital is left out (event `HOSPITAL_ROUTE_UNAVAILABLE`) until a later route request succeeds (`HOSPITAL_ROUTE_RESTORED`). Under the licensed-bed model a failed route stops the run instead. Road closures make routes longer but rarely remove them, so this check has not excluded a hospital in the runs so far.

---

## 6. Objective

The objective is **lexicographic**, solved with Gurobi `setObjectiveN` with zero tolerances (`abstol = reltol = 0`) and a MIP gap of 0. Each level is optimized only among the solutions that are optimal for all levels above it.

| Level | Objective | Meaning | Name in code |
|-|------|------|----|
| 1 | $\displaystyle \max \sum_{(p,h,s)\in F_t} \pi(k_p)\, x_{phs}$ | Take the patient with the highest triage | `triage_priority` |
| 2 | $\displaystyle \max \sum_{(p,h,s)\in F_t} w_p\, x_{phs}$ | Among those, take the patient who has waited longest | `waiting_time` |
| 3 | $\displaystyle \min \sum_{(p,h,s)\in F_t} \tau_h\, x_{phs}$ | Send them to the closest hospital with a free space of the right type | `travel_time` |
| 4 | $\displaystyle \min \sum_{(p,h,s)\in F_t} \text{ord}(p,h)\, x_{phs}$ | If still tied, take the triple listed first | `deterministic_tiebreak` |

The code states every level as a maximization (levels 3 and 4 as $\max -\sum$), which is equivalent.

Level 1 ranks by triage **before** waiting: a newly triaged RED patient is served before a YELLOW patient who has waited an hour. Level 2 therefore orders patients only within the same triage level, which makes it first come, first served within each level. Level 4 is a reproducibility rule with no clinical meaning; the team kept it on 2026-12-07.

---

## 7. Constraints

Written out explicitly, with one constraint per rule. Define $x_{phs}$ for every $p \in P_t$, $h \in H$ and $s \in S$, and the following 0/1 **parameters** (data, not variables):

- $q_{ps} = 1$ if $s = \sigma(k_p)$ (the space type $p$ needs), else 0
- $g_{ph} = 1$ if $k_p \in K_h$ (hospital $h$ receives $p$'s triage), else 0
- $\rho_h = 1$ if $\tau_h$ is defined (a route exists), else 0
- $e_p = 0$ if the GREEN hold is on, $k_p = \text{GREEN}$ and $U_t > 0$; else 1
- $f_{ph} = 0$ if the policy is FAIR, $h = h^{\text{last}}_t$, and $p$ has another hospital passing checks 1–5; else 1

**(C1) Exactly one dispatch.** The ambulance takes exactly one (patient, hospital, space) triple.

$$\sum_{p\in P_t}\sum_{h\in H}\sum_{s\in S} x_{phs} = 1$$

**(C2) Space capacity, per type.** A hospital cannot receive more patients into a pool than the pool has free spaces.

$$\sum_{p\in P_t} x_{phs} \le C_{hs} \qquad \forall h \in H,\ s \in S$$

**(C3) Space type.** A patient can only take the space type their triage needs.

$$x_{phs} \le q_{ps} \qquad \forall p \in P_t,\ h \in H,\ s \in S$$

**(C4) Designation.** A patient can only go to a hospital that receives their triage level.

$$x_{phs} \le g_{ph} \qquad \forall p \in P_t,\ h \in H,\ s \in S$$

**(C5) Reachability.** A patient can only go to a hospital with a route from the CCP.

$$x_{phs} \le \rho_h \qquad \forall p \in P_t,\ h \in H,\ s \in S$$

**(C6) GREEN hold.** A GREEN patient cannot be dispatched while any patient at the scene is untriaged.

$$x_{phs} \le e_p \qquad \forall p \in P_t,\ h \in H,\ s \in S$$

**(C7) FAIR rotation** (FAIR policy only). A patient cannot go to the hospital that received the previous dispatch if another feasible hospital exists for them.

$$x_{phs} \le f_{ph} \qquad \forall p \in P_t,\ h \in H,\ s \in S$$

**(C8) Binary.**

$$x_{phs} \in \{0,1\} \qquad \forall p \in P_t,\ h \in H,\ s \in S$$

### The complete model

$$
\begin{aligned}
\operatorname{lex\,max}\ \ & \Big(\ \textstyle\sum \pi(k_p)\,x_{phs},\ \ \sum w_p\,x_{phs},\ \ -\sum \tau_h\,x_{phs},\ \ -\sum \text{ord}(p,h)\,x_{phs}\ \Big) \\
\text{s.t.}\ \ & \text{(C1)–(C8)}
\end{aligned}
$$

### How the code implements the constraints

The code creates $x_{phs}$ only for triples in $F_t$. It adds (C1), named `exactly_one_dispatch`, and one (C2) constraint per hospital and space type, named `capacity_<hospital>_<type>`. Constraints (C3)–(C7) are enforced by leaving triples out of $F_t$:

$$F_t = \{(p,h,s) : \phi_{phs} = 1\}, \qquad \phi_{phs} = \mathbb{1}[C_{hs} \ge 1]\cdot q_{ps}\cdot g_{ph}\cdot \rho_h\cdot e_p\cdot f_{ph}$$

The two forms give the same dispatch. (C1) lets only one $x_{phs}$ equal 1, so (C2) matters only when $C_{hs} = 0$, where it forces $x_{phs} = 0$; (C3)–(C7) force $x_{phs} = 0$ exactly for the triples with $\phi_{phs} = 0$. If $F_t$ is empty, (C1) cannot hold, so the scheduler checks for an empty $F_t$ before calling Gurobi and dispatches nothing (Section 1, step 4).

---

## 8. Example

Real drive times from the Camden Yards pickup point. At $t = 20$ min, two ambulances (A001, A002) are free, 4 patients at the scene are still untriaged ($U_t = 4$), and three patients wait for transport:

| Patient | $k_p$ | Needs | $w_p$ |
|---|---|---|---|
| P1 | RED | monitored | 2 min |
| P2 | YELLOW | monitored | 6 min |
| P3 | GREEN | non-monitored | 10 min |

| Hospital | Receives | $\tau_h$ | $C_{h,\text{MON}}$ | $C_{h,\text{NON}}$ |
|---|---|---|---|---|
| Shock Trauma / UMMC (H001) | RED, YELLOW, GREEN | 4.2 min | 1 | 4 |
| UMMC Midtown (H010) | GREEN | 7.6 min | 6 (unused) | 2 |
| Johns Hopkins (H002) | RED, YELLOW, GREEN | 12.1 min | 0 | 9 |

**Solve for A001.** P3 is excluded by the GREEN hold ($U_t > 0$). P1 and P2 need a monitored space at a trauma center: Johns Hopkins has none left, and Midtown does not receive RED or YELLOW. So

$$F_t = \{(\text{P1},\text{H001},\text{MON}),\ (\text{P2},\text{H001},\text{MON})\}.$$

Level 1 picks P1 (RED, $\pi = 3$) even though P2 and P3 have waited longer, so $x_{\text{P1},\text{H001},\text{MON}} = 1$. The simulator reserves Shock Trauma's last monitored space.

**Solve for A002** (same step). No trauma center has a free monitored space, so P2 has no feasible hospital, and P3 is still held. $F_t$ is empty: A002 stays at the CCP and the step logs `NO_DISPATCH`, counting P2 under monitored capacity. Under the previous licensed-bed model, P2 would have gone to Midtown.

When triage is complete, P3 goes to the nearest free non-monitored space: Shock Trauma / UMMC's general ED (4.2 min).

---

## 9. What the simulator does around the model

These rules shape the inputs and carry out the decisions; they are not part of the optimization model.

- **Spaces:** a space of the required type is reserved at dispatch and marked occupied on arrival. Spaces are never released: there is no discharge, treatment duration or replenishment. For each pool, initial = available + reserved + admitted at all times.
- **Patients with no space:** they keep waiting at the CCP and keep deteriorating, more slowly while being stabilized. Some reach BLACK and become expectant. Lack of capacity is an operational reason for not dispatching, not a triage category, and BLACK/expectant does not mean death.
- **Ambulance cycle:** loading (5 min) → drive $\tau_h$ → hospital turnover (60 min) → drive back → free at the CCP again.
- **Triage:** initial triage takes 45 s per patient, done by triage-capable staff on scene; patients are reassessed every 15 min. A patient being reassessed is not a candidate in that step.
- **Deterioration:** each patient's true triage worsens over time on per-patient intervals, more slowly while stabilization-capable staff attend them. Staff see the change only at reassessment. BLACK patients are expectant and never transported.
- **Resources:** each unit arrives after its request time, mobilization delay and Valhalla drive from its station. This initial response is not a Gurobi decision.
- **Road closures:** drive times are recomputed; an ambulance already on the road is re-routed to the same hospital.

## 10. Settings

| Setting | Default | Effect |
|---|---|------|
| `green_hold_enabled` | `true` | Check 5 / constraint (C6) |
| `hospital_assignment_policy` | `NORMAL` | `FAIR` adds check 6 / constraint (C7) |
| `optimizer_observation_policy` | `NORMAL` | `DELAYED` holds back reassessment results from $k_p$ |
| `capacity_method` | `LICENSED_INPATIENT_ESTIMATE` | `ED_TREATMENT_SPACE_ESTIMATE` uses the two space pools of Section 3.1. `camden_yards_dynamic` sets it |
| `mci_availability_fraction` | 0.29 | Fraction $f$ of published spaces available for the incident |
| `hospital_availability_fractions` | none | Per-hospital overrides of $f$ |
| `h001_capacity_representation` | none | Must be `PROVISIONAL_COMBINED_MHCC` to use the combined H001 inventory |
| `gurobi_mip_gap`, `gurobi_mip_gap_abs` | 0, 0 | Solver tolerances |
| `loading_minutes`, `hospital_turnover_minutes` | 5, 60 | Ambulance cycle (simulator only) |

Settings resolve in this order: built-in defaults, then `dynamic_mci/config/model_defaults.json`, then the scenario's `config.json`. The capacity values themselves are prepared into `hospitals.csv` by `experiments/prepare_reference_data.py`; changing $f$ requires preparing them again.

---

## 11. Properties and limitations

- **It is a priority rule written as a MILP.** Because exactly one triple is chosen, the optimum is the first triple of $F_t$ when ranked by $(-\pi,\ -w,\ \tau,\ \text{ord})$: the highest-triage, longest-waiting patient goes to the nearest hospital with a free space of the right type.
- **Solving one ambulance at a time loses nothing under NORMAL with the current designation rule.** All ambulances leave from the same CCP, so drive time depends only on the hospital. RED and YELLOW draw on the same monitored pools at the same four trauma centers, and only GREEN uses non-monitored pools. Serving patients in triage-then-wait order, each to the nearest free space of their type, therefore gives the same dispatches as solving all free ambulances of a step jointly with the same priorities (up to exact ties). This can fail in two cases:
    - two triage levels with different eligible hospitals compete for the last spaces of a pool, as YELLOW and GREEN could under the licensed-bed model;
    - the FAIR policy is used, because its rotation is defined over a sequence of dispatches.

  A replay of the 300-patient run under the licensed-bed model solved each multi-ambulance step jointly. All 85 such steps gave the same result as solving one ambulance at a time.
- **No look-ahead.** Apart from the GREEN hold, the model never keeps an ambulance back for a patient who has not been triaged yet.
- **Waiting is measured from initial triage, not from injury.**
- **Capacity now decides the outcome in `camden_yards_dynamic`.** With 300 patients (21 RED, 75 YELLOW, 201 GREEN, 3 BLACK at the start) and at most 133 usable spaces, at most 133 patients can be delivered. The 1,440-minute NORMAL run delivered 133, had 97 expectant (3 BLACK at initial triage, 94 after deteriorating while waiting) and left 70 waiting. The incident was therefore not complete.
    - RED and YELLOW spaces ran out at 120.75 min; GREEN spaces ran out at 228 min.
    - The last delivery, at 264.75 min, is not an incident makespan.

  Under the earlier licensed-bed model the same patients gave 297 delivered and 3 expectant. The other scenarios still use a placeholder of 999 beds per hospital.
