# Optimization Models: Current State

*Snapshot of the code on branch `yusi`, 2026-12-04.*

The repo contains two Gurobi models. The first one drives the main dynamic simulation.

| # | Model | File | Used by | Status |
|-|-------|---------|--------|-----|
| 1 | One-dispatch lexicographic MILP | [dynamic_mci/simulation/gurobi_dispatch.py](dynamic_mci/simulation/gurobi_dispatch.py) | Dashboard, **dynamic** mode (via `integrated_scheduler.py`) | **Current main model** |
| 2 | Batch assignment / makespan MILP | [dynamic_mci/optimization/optimizer/mci_ambulance_gurobi.py](dynamic_mci/optimization/optimizer/mci_ambulance_gurobi.py) | Dashboard, **static** mode (via `engine.py`) | Active, secondary |

---

## 1. One-dispatch lexicographic MILP (dynamic mode, main model)

**When it is solved.** The simulation clock advances in 0.75-min steps. At each step, every ambulance that is free at the casualty collection point (CCP) gets one solve, in ambulance-ID order. An ambulance does not count as free if it is holding the incident commander. After each solve the simulator reserves the bed, so the next ambulance in the same step sees the reduced patient set and bed counts.

### Sets and parameters (one decision time $t$, one ambulance $a$)

| Symbol | Meaning |
|---|---------|
| $P_t$ | Patients who are WAITING, require transport, and have observed triage in {RED, YELLOW, GREEN} |
| $H$ | Hospitals |
| $k_p$ | Triage the optimizer knows for $p$. It equals the observed triage, except under the `DELAYED` observation policy, where updates are released only after `optimizer_observation_release_min` |
| $\pi(k)$ | Priority score: RED = 3, YELLOW = 2, GREEN = 1 |
| $r_p$ | Time the initial triage of $p$ became visible |
| $w_p$ | Wait so far: $\max(0,\ t - r_p)$ |
| $C_h$ | Free beds at $h$ in the live ledger: initial − reserved − occupied |
| $\tau_h$ | Valhalla drive time from the CCP to the ambulance entrance of $h$; recomputed when roads close |
| $K_h$ | Triage levels that $h$ accepts (`hospital_compatibility.csv`) |
| $F$ | Feasible (patient, hospital) pairs. **An index set computed from data before each solve, not a decision variable.** See *How $F$ is built* below |
| $\text{ord}(p,h)$ | Position of the pair in $F$: patients in `patients.csv` row order, then hospitals in `hospitals.csv` row order. Both files are sorted by ID in every current scenario |

### Decision variable

$x_{ph} \in \{0,1\}$ for each pair $(p,h) \in F$. It equals 1 if ambulance $a$ takes patient $p$ to hospital $h$, and 0 otherwise. This is the model's only decision variable.

### How $F$ is built

$F$ decides which variables $x_{ph}$ exist. The simulator builds it in Python before calling Gurobi (the list `choices` in [gurobi_dispatch.py](dynamic_mci/simulation/gurobi_dispatch.py)). A pair $(p,h)$ is included only if it passes all three checks:

| Check | Condition | Data source |
|---|---|---|
| Free bed | $C_h \ge 1$ | Live bed ledger |
| Compatibility | $k_p \in K_h$ | `hospital_compatibility.csv` |
| Reachability | A route from the CCP to $h$ exists, so $\tau_h$ is defined | Valhalla routes, recomputed after road closures |

$$F = \{(p,h) \in P_t \times H :\ C_h \ge 1,\ k_p \in K_h,\ \tau_h \text{ exists}\}$$

**$F$ is data, not a decision.** All three checks use only information known at time $t$, so $F$ is fixed before the solve, just like $C_h$ and $\tau_h$. Gurobi cannot change it. If it could, the solver could label a pair feasible just to improve the objective, for example sending a RED patient to a hospital with no free bed.

**$F$ is rebuilt before every solve.** Between two solves a bed may be reserved, a patient picked up or reassessed, or a road closed. Any of these changes $F$. Strictly it is $F_t$; the subscript is dropped for readability.

**Example (illustrative numbers).** Two patients are waiting: P1 is RED and has waited 4 min; P2 is GREEN and has waited 10 min. There are four hospitals:

| Hospital | Accepts | Free beds $C_h$ | Drive $\tau_h$ |
|---|---|---|---|
| H1 | RED, YELLOW, GREEN | 0 | 6 min |
| H2 | RED, YELLOW, GREEN | 2 | 9 min |
| H3 | YELLOW, GREEN | 3 | 5 min |
| H4 | RED, YELLOW, GREEN | 5 | no route (road closed) |

| | H1 | H2 | H3 | H4 |
|---|---|---|---|---|
| P1 (RED) | out: no bed | **in** | out: does not take RED | out: no route |
| P2 (GREEN) | out: no bed | **in** | **in** | out: no route |

So $F = \{(\text{P1},\text{H2}),\ (\text{P2},\text{H2}),\ (\text{P2},\text{H3})\}$, and Gurobi gets 3 variables instead of $2 \times 4 = 8$. Objective 1 then picks P1, because RED ($\pi=3$) outranks GREEN ($\pi=1$) even though P2 has waited longer. P1 has only one feasible hospital, so the solution is $x_{\text{P1},\text{H2}} = 1$.

### Objective

The objective is lexicographic, solved with Gurobi `setObjectiveN` and zero tolerance. Each level is optimized only among the solutions that are optimal for the levels above it.

1. $\max \sum_{(p,h)\in F} \pi(k_p)\, x_{ph}$ (highest triage)
2. $\max \sum_{(p,h)\in F} w_p\, x_{ph}$ (longest wait)
3. $\min \sum_{(p,h)\in F} \tau_h\, x_{ph}$ (shortest drive to the hospital)
4. $\min \sum_{(p,h)\in F} \text{ord}(p,h)\, x_{ph}$ (list-order tie-break: if pairs are still tied after levels 1–3, take the one listed first; named `deterministic_tiebreak` in the code. **TBD**, see *Known issues*)

### Constraints

The constraints can be written in two equivalent forms; both give the same dispatch. The code uses Form A. Form B is easier to read in a report because every rule appears as its own constraint.

#### Form A: set form (as in the code)

Variables exist only for pairs in $F$.

**(A1) Exactly one dispatch.** The ambulance takes exactly one (patient, hospital) pair.

$$\sum_{(p,h)\in F} x_{ph} = 1$$

**(A2) Binary.**

$$x_{ph}\in\{0,1\} \qquad \forall (p,h)\in F$$

Bed capacity, compatibility and reachability are not written as constraints, because a pair that breaks any of them has no variable. If $F$ is empty, the code skips the solve: nothing is dispatched and the ambulance keeps waiting.

#### Form B: explicit constraints

Define $x_{ph}$ for every $p \in P_t$ and $h \in H$, and add two 0/1 **parameters** (data, not variables):

- $g_{ph} = 1$ if hospital $h$ accepts patient $p$'s triage ($k_p \in K_h$), and 0 otherwise
- $\rho_h = 1$ if a route from the CCP to $h$ exists, and 0 otherwise

**(B1) Exactly one dispatch.** The ambulance takes exactly one (patient, hospital) pair.

$$\sum_{p\in P_t}\sum_{h\in H} x_{ph} = 1$$

**(B2) Bed capacity.** A hospital cannot receive more patients than it has free beds.

$$\sum_{p\in P_t} x_{ph} \le C_h \qquad \forall h \in H$$

**(B3) Compatibility.** A patient can only go to a hospital that accepts their triage level.

$$x_{ph} \le g_{ph} \qquad \forall p \in P_t,\ h \in H$$

**(B4) Reachability.** A patient can only go to a hospital that has a route from the CCP.

$$x_{ph} \le \rho_h \qquad \forall p \in P_t,\ h \in H$$

**(B5) Binary.**

$$x_{ph} \in \{0,1\} \qquad \forall p \in P_t,\ h \in H$$

**Why the two forms agree.** (B1) allows only one $x_{ph}$ to equal 1. So (B2) has an effect only when $C_h = 0$, and then it forces $x_{ph} = 0$ for every patient at $h$. That is exactly what leaving $h$ out of $F$ does. (B3) and (B4) force $x_{ph} = 0$ for the incompatible and unreachable pairs, which are the other pairs left out of $F$. Together, (B2)–(B4) say $x_{ph} \le \phi_{ph}$, where

$$\phi_{ph} = \mathbb{1}[C_h \ge 1]\cdot g_{ph}\cdot \rho_h \qquad\text{and}\qquad F = \{(p,h) : \phi_{ph} = 1\}.$$

So $\phi_{ph}$ is the 0/1 version of $F$: 1 for a feasible pair and 0 otherwise. Like $F$, it is a parameter computed from data.

Form B needs three small details:

- In objective 3, an unreachable hospital has no $\tau_h$. Any placeholder value works, because (B4) already forces those $x_{ph}$ to 0.
- $\text{ord}(p,h)$ is defined over all of $P_t \times H$, using the same patient-then-hospital order.
- If no pair is feasible, Form B is infeasible, since (B1) cannot hold. This is why the code checks for an empty $F$ before calling Gurobi.

### What the simulator does after a solve

These steps are not part of the model:

- One bed is reserved at $h$.
- The ambulance cycles LOADING (5 min) → TO_HOSPITAL ($\tau_h$) → TURNOVER (`hospital_turnover_minutes`, default 60) → RETURN → back at the CCP.
- Patients deteriorate and are reassessed on a separate clock (`patient_dynamics.py`, `triage_engine.py`). The optimizer only sees the results through $k_p$.

---

## 2. Batch assignment / makespan MILP (static mode)

**When it is solved.** The static engine re-solves each time its ambulance is back at the MCI. It keeps only the first assignment of each solution.

### Sets and parameters

| Symbol | Meaning |
|---|---------|
| $P$ | Patients who are WAITING, triaged RED, YELLOW or GREEN, and ready ($r_p \le t$) |
| $A$ | Ambulances with status `AVAILABLE_AT_MCI` |
| $H$ | Hospitals with `available_beds` > 0 |
| $C_h$ | Available beds; a bed is used once and not freed |
| $\tau_h$ | Drive time from the scene to $h$ |
| $L$ | Loading time (`loading_minutes`, default 5) |
| $K_h$ | Compatible triage levels |

### Decision variables

| Variable | Type | Meaning |
|--|---|------|
| $x_{pah}$ | Binary | Ambulance $a$ takes patient $p$ to hospital $h$ |
| $z_p$ | Binary | Patient $p$ is assigned |
| $M$ | Continuous ≥ 0 | Makespan: latest hospital arrival in the batch |

### Objective (lexicographic)

$$\max \sum_{p\in\text{RED}} z_p \ \succ\ \max \sum_{p\in\text{YELLOW}} z_p \ \succ\ \max \sum_{p\in\text{GREEN}} z_p \ \succ\ \min M$$

### Constraints

Numbered in the order the code adds them.

**(2.1) Each patient is assigned at most once.** $z_p$ equals 1 exactly when patient $p$ gets one (ambulance, hospital) assignment.

$$\sum_{a\in A}\sum_{h\in H} x_{pah} = z_p \qquad \forall p \in P$$

**(2.2) One patient per ambulance.**

$$\sum_{p\in P}\sum_{h\in H} x_{pah} \le 1 \qquad \forall a \in A$$

**(2.3) Bed capacity.** A hospital cannot receive more patients than it has available beds.

$$\sum_{p\in P}\sum_{a\in A} x_{pah} \le C_h \qquad \forall h \in H$$

**(2.4) Compatibility.** A patient cannot go to a hospital that does not accept their triage level.

$$x_{pah} = 0 \qquad \forall p \in P,\ a \in A,\ h \in H \text{ with } k_p \notin K_h$$

**(2.5) Reachability.** A patient cannot go to a hospital with no route from the scene.

$$x_{pah} = 0 \qquad \forall p \in P,\ a \in A,\ h \in H \text{ with no route to } h$$

**(2.6) Makespan definition.** $M$ is at least the hospital arrival time of every assignment that is made.

$$M \ge (t + L + \tau_h)\, x_{pah} \qquad \forall p \in P,\ a \in A,\ h \in H \text{ reachable}$$

**(2.7) Assignment variables are binary.**

$$x_{pah} \in \{0,1\} \qquad \forall p \in P,\ a \in A,\ h \in H$$

**(2.8) Assigned indicators are binary.**

$$z_p \in \{0,1\} \qquad \forall p \in P$$

**(2.9) Makespan is non-negative.**

$$M \ge 0$$

---

## Side-by-side

| | 1. Dynamic one-dispatch | 2. Static batch |
|---|----|----|
| Decision timing | Rolling: one solve each time an ambulance becomes free | Rolling: first assignment only |
| Trips modeled | Current trip only | Current trip only |
| Patients | Individual, triage changes over time | Individual |
| Triage handling | Objective level 1 | Objective levels 1–3 |
| Main time objective | Longest wait, then shortest drive | Makespan |
| Bed capacity | Live ledger, pre-filtered into $F$ | Constraint, beds not reused |
| Travel times | Valhalla, re-routed around closures | Valhalla |

## Known issues to keep in mind

- **Model 1 behaves like a sort.** With exactly one assignment per solve, the optimum is the first pair in $F$ ranked by $(-\pi, -w, \tau, \text{ord})$. The hospital choice always comes out as the nearest compatible hospital with a free bed. Assigning all free ambulances jointly in one batch would make it a real optimization problem.
- **Model 2 runs with one ambulance in practice.** The static engine marks only one ambulance (default `A001`) as `AVAILABLE_AT_MCI`, so $\lvert A\rvert = 1$ and the batch structure is not used.
- **The models use different objectives.** The report should state which one it presents. Per the team's decision, `dynamic_mci` is the reference implementation, which makes Model 1 the main model.
- **Waiting is measured from first triage, not from injury.** In Model 1, $w_p$ starts at $r_p$, the time the initial triage became visible.
- **Bed capacity does not bind for now.** Every scenario sets `available_beds` to a placeholder of 999 (no limit) until a dynamic bed model is added; see `TODO.md`. So in Model 1 the free-bed check $C_h \ge 1$ in $F$ and constraint (B2) never exclude anything, and in Model 2 constraint (2.3) never binds.
- **TBD: patient ties are broken by file order.** Suppose two patients have the same triage and exactly the same wait. Same triage means the same compatible hospitals and the same nearest one, so they also tie on drive time. Objective 4 then sends the patient listed first in `patients.csv`, which in every current scenario is the lower patient ID. That order has no clinical meaning. It has not decided any dispatch so far (0 of 170 dispatches across 73 saved runs), but the rule still has to be settled. Options:
  1. Keep it, and describe it as a reproducibility rule.
  2. Replace it with a seeded random order, so no patient is favored by ID.
  3. Add a clinically meaningful criterion before the file order.

  *Decision: TBD.*
