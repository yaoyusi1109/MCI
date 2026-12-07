
"""
One-dispatch Gurobi MILP for Maryland MCI.

The simulator owns patient states, ambulances,
and hospital bed reservations.

Gurobi receives optimizer-known triage and
currently available hospital capacity.

Hierarchical objectives:
1. Highest observed triage priority
2. Longest waiting time
3. Shortest hospital travel time
4. Deterministic tie-breaking

This is a rolling single-dispatch optimizer,
not a full multi-trip scheduling model.
"""

from time import perf_counter
from pathlib import Path
import csv
import json
import math

import gurobipy as gp
from gurobipy import GRB


PRIORITY = {
    "RED": 3,
    "YELLOW": 2,
    "GREEN": 1,
}


def _explain(eligible, capacity, compatible, travel_minutes, t, chosen, chosen_h):
    """Why this patient and this hospital, in the order of the lexicographic objectives.

    Reporting only: it restates what the model optimised and never changes the decision.
    """
    def wait(p):
        return max(0.0, t - float(p.get("ready_min", 0)))

    def options(p):
        return [h for h, n in capacity.items()
                if n > 0 and (p["observed"], h) in compatible and h in travel_minutes]

    sel_rank, sel_wait = PRIORITY[chosen["observed"]], wait(chosen)
    patients = []
    for p in sorted(eligible, key=lambda p: (-PRIORITY[p["observed"]], -wait(p), p["id"])):
        if p["id"] == chosen["id"]:
            why = "chosen: highest observed triage" + (", then longest wait" if any(
                PRIORITY[q["observed"]] == sel_rank and q["id"] != p["id"] for q in eligible) else "")
        elif not options(p):
            why = "no compatible hospital has a free bed"
        elif PRIORITY[p["observed"]] < sel_rank:
            why = f"lower observed triage ({p['observed']} < {chosen['observed']})"
        elif wait(p) < sel_wait:
            why = f"same triage, waited less ({wait(p):.1f} vs {sel_wait:.1f} min)"
        else:
            why = "same triage and wait; fixed tie-break order"
        patients.append({"id": p["id"], "observed": p["observed"], "waiting_min": round(wait(p), 2),
                         "chosen": p["id"] == chosen["id"], "why": why})

    best = float(travel_minutes[chosen_h])
    hospitals = []
    for h in sorted(set(capacity) | set(travel_minutes)):
        beds, travel = capacity.get(h, 0), travel_minutes.get(h)
        if h == chosen_h:
            why = "chosen: fastest drive among compatible hospitals with a free bed"
        elif (chosen["observed"], h) not in compatible:
            why = f"cannot take {chosen['observed']} patients"
        elif beds <= 0:
            why = "no free bed"
        elif travel is None:
            why = "no route"
        else:
            why = f"{float(travel) - best:+.1f} min farther"
        hospitals.append({"id": h, "beds": beds, "travel_min": None if travel is None else round(float(travel), 2),
                          "chosen": h == chosen_h, "why": why})

    return {
        "rule": "1) highest observed triage, 2) longest wait since triage, "
                "3) shortest drive to a compatible hospital with a free bed",
        "patients": patients,
        "hospitals": hospitals,
    }


def choose_dispatch(
    patients,
    capacity,
    compatible,
    travel_minutes,
    ambulance_id,
    decision_time_min=0.0,
    *, config=None, last_hospital=None, report_dir=None,
):
    """
    Select one patient-hospital assignment.

    Does not modify patient states or bed capacity.

    Patient dictionaries must contain:
        id
        observed
        ready_min

    Returns:
        (decision, decision_log)
    """

    start = perf_counter()
    config = config or {}
    policy = str(config.get("hospital_assignment_policy", "NORMAL")).upper()
    if policy not in ("NORMAL", "FAIR"):
        raise ValueError("Invalid hospital assignment policy")
    gap = float(config.get("gurobi_mip_gap", 0.0001))
    gap_abs = float(config.get("gurobi_mip_gap_abs", 1e-10))
    if not all(math.isfinite(v) and v >= 0 for v in (gap, gap_abs)):
        raise ValueError("Invalid MIP gap")
    reporting = config.get("gurobi_reporting_enabled", True)
    report_dir = Path(report_dir) if reporting and report_dir is not None else None
    if report_dir is not None:
        report_dir.mkdir(parents=True, exist_ok=False)
    def write_summary(info):
        if report_dir is not None:
            (report_dir / "decision_summary.json").write_text(json.dumps(info, indent=2), encoding="utf-8")


    eligible = [
        p for p in patients
        if p["observed"] in PRIORITY
    ]

    choices = [
        (p, h)
        for p in eligible
        for h, count in capacity.items()
        if count > 0
        and (p["observed"], h) in compatible
        and h in travel_minutes
    ]

    original_count = len(choices)
    alternatives = {p["id"] for p, h in choices if h != last_hospital}
    if policy == "FAIR" and last_hospital is not None:
        choices = [(p,h) for p,h in choices if h != last_hospital or p["id"] not in alternatives]
    info = {
        "hospital_assignment_policy": policy,
        "last_hospital": last_hospital,
        "fair_pairs_excluded": original_count - len(choices),
        "mip_gap_configured": gap,
        "mip_gap_abs_configured": gap_abs,
        "decision_time_min": round(
            decision_time_min, 4
        ),
        "ambulance_id": ambulance_id,
        "optimizer": "GUROBI",
        "model": "single_dispatch_multiobjective_v2",
        "candidate_patients": len(eligible),
        "feasible_pairs": len(choices),
    }

    if not choices:
        info.update({
            **info,
            "optimizer_status": "NO_FEASIBLE_PAIR",
            "objective_value": None,
            "solve_time_ms": 0.0,
        })
        write_summary(info)
        return None, info

    with gp.Env(empty=True) as env:
        env.setParam("OutputFlag", int(reporting))
        if report_dir is not None:
            env.setParam("LogFile", str(report_dir / "gurobi.log"))
        env.start()

        with gp.Model(
            "mci_next_dispatch", env=env
        ) as model:

            model.setParam("MIPGap", gap)
            model.setParam("MIPGapAbs", gap_abs)
            if report_dir is not None:
                with (report_dir / "variable_mapping.csv").open("w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(["variable", "patient_id", "hospital_id"])
                    writer.writerows((f"assign[{i}]", p["id"], h) for i,(p,h) in enumerate(choices))
            x = model.addVars(
                len(choices),
                vtype=GRB.BINARY,
                name="assign",
            )

            model.addConstr(
                gp.quicksum(
                    x[i]
                    for i in range(len(choices))
                ) == 1,
                name="exactly_one_dispatch",
            )

            # Objective 1:
            # Highest optimizer-known triage priority.
            priority_expr = gp.quicksum(
                PRIORITY[p["observed"]] * x[i]
                for i, (p, h) in enumerate(choices)
            )

            # Objective 2:
            # Longest waiting time since readiness.
            waiting_expr = gp.quicksum(
                max(
                    0.0,
                    decision_time_min
                    - float(p.get("ready_min", 0))
                ) * x[i]
                for i, (p, h) in enumerate(choices)
            )

            # Objective 3:
            # Shortest compatible hospital travel.
            travel_expr = gp.quicksum(
                float(travel_minutes[h]) * x[i]
                for i, (p, h) in enumerate(choices)
            )

            # Objective 4:
            # Deterministic tie-breaking.
            tie_expr = gp.quicksum(
                i * x[i]
                for i in range(len(choices))
            )

            model.ModelSense = GRB.MAXIMIZE

            model.setObjectiveN(
                priority_expr,
                index=0,
                priority=3,
                name="triage_priority",
                abstol=0.0,
                reltol=0.0,
            )

            model.setObjectiveN(
                waiting_expr,
                index=1,
                priority=2,
                name="waiting_time",
                abstol=0.0,
                reltol=0.0,
            )

            model.setObjectiveN(
                -travel_expr,
                index=2,
                priority=1,
                name="travel_time",
                abstol=0.0,
                reltol=0.0,
            )

            model.setObjectiveN(
                -tie_expr,
                index=3,
                priority=0,
                name="deterministic_tiebreak",
                abstol=0.0,
                reltol=0.0,
            )

            if report_dir is not None:
                model.write(str(report_dir / "model.lp"))
            model.optimize()
            if report_dir is not None and model.SolCount:
                model.write(str(report_dir / "solution.sol"))

            status = (
                "OPTIMAL"
                if model.Status == GRB.OPTIMAL
                else str(model.Status)
            )

            info.update(
                optimizer_status=status,
                solve_time_ms=round(
                    (perf_counter() - start) * 1000,
                    3,
                ),
                objective_value=(
                    round(model.ObjVal, 6)
                    if model.SolCount
                    else None
                ),
            )

            info.update(solver_runtime_sec=model.Runtime, model_variables=model.NumVars,
                        model_constraints=model.NumConstrs, solution_count=model.SolCount)
            if model.SolCount:
                values = {}
                for i in range(model.NumObj):
                    model.Params.ObjNumber = i
                    values[model.ObjNName] = model.ObjNVal
                model.Params.ObjNumber = 0
                info["objective_values"] = values
            write_summary(info)
            if model.Status != GRB.OPTIMAL:
                raise RuntimeError(
                    f"Gurobi dispatch status: "
                    f"{model.Status}"
                )

            selected = next(
                i
                for i in range(len(choices))
                if x[i].X > 0.5
            )

            patient, hospital = choices[selected]

            info["selected_priority"] = (
                patient["observed"]
            )

            info["selected_waiting_min"] = round(
                max(
                    0.0,
                    decision_time_min
                    - float(
                        patient.get("ready_min", 0)
                    )
                ),
                4,
            )

            info.update(selected_patient_id=patient["id"], selected_hospital_id=hospital,
                        fair_repeat_exception=policy == "FAIR" and hospital == last_hospital)
            info["explanation"] = _explain(
                eligible, capacity, compatible, travel_minutes,
                decision_time_min, patient, hospital,
            )
            if policy == "FAIR":
                info["explanation"]["rule"] += "; consecutive hospital restriction applied per patient"
                for entry in info["explanation"]["hospitals"]:
                    if entry["id"] == last_hospital and patient["id"] in alternatives:
                        entry["why"] = "excluded by FAIR consecutive-assignment policy"

            write_summary(info)
            return {
                "patient_id": patient["id"],
                "hospital_id": hospital,
                "ambulance_id": ambulance_id,
            }, info
