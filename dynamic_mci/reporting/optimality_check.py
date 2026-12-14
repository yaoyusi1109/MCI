"""How close is the sequential dispatch to optimal? Read-only checks on published runs.

Two separate questions, never mixed:

1. Decision level. Each dispatch MILP is supposed to return the lexicographic optimum of its own
   problem (highest observed triage, then longest wait, then shortest drive to a compatible
   hospital with a free space). For every recorded decision this script re-derives that optimum
   from the decision's own candidate lists (patients with observed triage and waits; hospitals
   with free spaces and drive minutes), independently of the solver, and checks:
   - solver status OPTIMAL with configured gaps 0/0;
   - the chosen patient has the highest observed triage, then the longest wait, among unblocked
     candidates;
   - under NORMAL, the chosen hospital's drive equals the shortest drive among compatible hospitals
     with a free space (the explanation rounds drive minutes to 0.01, so the tolerance is 0.006).
     Under FAIR the rule deliberately excludes the last hospital; the extra minutes are reported.

2. Incident level. The sequential rule is greedy over time, so per-decision optimality does not
   imply the best incident outcome. Without solving a joint scheduling model (not implemented,
   per project rules) the script compares each run with bounds that NO schedule can beat:
   - Delivery upper bound UB = min(patients needing transport, compatible spaces). Deterioration
     to BLACK can make the true maximum lower, so delivered < UB is not by itself proof of a loss.
   - Makespan lower bound for the run's own number of deliveries D, the larger of:
     a) slot bound: ambulance i reaches the scene at a_i; its k-th delivery cannot be earlier than
        a_i + L + o_min + (k-1)(L + o_min + T + r_min), with loading L, turnover T and the shortest
        outbound/return drive o_min/r_min to any compatible hospital with space. The D-th smallest
        slot time bounds the D-th delivery of any schedule (beds and patient readiness relaxed);
     b) work bound: total fleet time sum_i max(0, M - a_i) must cover D(L) plus the D cheapest
        compatible spaces' outbound drives, plus turnover and return for all but at most one
        trip per ambulance.
   - Mean delivery time lower bound: the mean of the D smallest slot times.
   - GREEN-only cohorts: no GREEN may be committed before the GREEN hold releases (actual triage
     completion), so every ambulance's first slot starts no earlier than that release.
   - RED/YELLOW cohorts only: a deterioration-aware delivery upper bound. A patient can still be
     committed to transport (commitment freezes deterioration exposure) only before it turns
     BLACK. Even with stabilization the whole time (exposure x multiplier), that is at most
     triage completion + (remaining stage intervals) / multiplier, using the saved hidden draws.
     These hidden draws are read here for the after-the-fact audit only, never by the optimizer.
     Commitments happen when a free ambulance is on scene: ambulance i at a_i, then every
     L + o_min + T + r_min. The maximum matching of these commitment slots to patients with a
     later deadline (earliest-deadline greedy, optimal for this structure), capped by compatible
     spaces, bounds the deliveries of ANY dispatch schedule given the executed triage times.
   Gap = actual - bound. A gap near zero proves the run optimal for that metric (up to the
   0.75-minute clock). A positive gap is an upper limit on what a better schedule could gain;
   part of it is always clock rounding, crew/triage availability and the relaxed bed limits.

From dynamic_mci:
    python -B -m reporting.optimality_check [--results-root PATH] [--experiment E9_single_triage]
"""
import argparse
import csv
import json
from pathlib import Path
import statistics

from experiments.run_final_report_matrix import BASE, DEFAULT_RESULTS, matrix, setting_key
from simulation.treatment_spaces import designation_allowed

RANK = {'RED': 3, 'YELLOW': 2, 'GREEN': 1}
TOL_DRIVE = 0.006
TOL = 1e-6


def load(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def drives(route_file):
    data = load(BASE / route_file)
    out = {e['destination_id']: float(e['travel_minutes']) for e in data['routes'] if e['route_type'] == 'MCI_TO_HOSPITAL'}
    back = {e['origin_id'][len('S_HOSP_'):]: float(e['travel_minutes']) for e in data['routes']
            if e['route_type'] == 'STATION_TO_MCI' and e['origin_id'].startswith('S_HOSP_')}
    return out, back


def decision_checks(results, snapshot, policy):
    """Independent re-derivation of every recorded decision's lexicographic optimum."""
    rows = []
    for d in results['optimizer_decisions']:
        if not d.get('selected_patient_id'):
            continue
        ex = d.get('explanation') or {}
        blocked = {b['patient_id'] if isinstance(b, dict) else b for b in d.get('blocked_patients') or []}
        pats = [p for p in ex.get('patients', []) if p['id'] not in blocked and p.get('observed') in RANK]
        best_rank = max(RANK[p['observed']] for p in pats)
        top = [p for p in pats if RANK[p['observed']] == best_rank]
        chosen = next(p for p in pats if p['id'] == d['selected_patient_id'])
        patient_ok = (RANK[chosen['observed']] == best_rank
                      and float(chosen['waiting_min']) >= max(float(p['waiting_min']) for p in top) - TOL)
        tri = d['selected_priority']
        feasible = [h for h in ex.get('hospitals', [])
                    if h['id'] in snapshot and designation_allowed(tri, snapshot[h['id']])
                    and int(h.get('beds') or 0) > 0 and h.get('travel_min') is not None]
        nearest = min(float(h['travel_min']) for h in feasible) if feasible else None
        selected = float(d['selected_outbound_travel_min'])
        drive_ok = nearest is not None and abs(selected - nearest) <= TOL_DRIVE
        rows.append({
            'time_min': d['decision_time_min'], 'ambulance_id': d['ambulance_id'], 'patient_id': d['selected_patient_id'],
            'hospital_id': d['selected_hospital_id'], 'status': d['optimizer_status'],
            'gaps_zero': d.get('mip_gap_configured') == 0 and d.get('mip_gap_abs_configured') == 0,
            'patient_rule_ok': patient_ok, 'nearest_compatible_drive_min': nearest, 'selected_drive_min': selected,
            'drive_rule_ok': drive_ok if policy == 'NORMAL' else None,
            'fair_extra_drive_min': (selected - nearest if selected - nearest > TOL_DRIVE else 0.0) if nearest is not None else None})
    return rows


def bounds(arrivals, D, L, T, o, r, caps):
    """Slot and work lower bounds for D deliveries (see module docstring)."""
    usable = [h for h, c in caps.items() if c > 0 and h in o and h in r]
    if D == 0 or not usable:
        return None, None, None
    o_min, r_min = min(o[h] for h in usable), min(r[h] for h in usable)
    first, cycle = L + o_min, L + o_min + T + r_min
    slots = sorted(a + first + k * cycle for a in arrivals for k in range(D))[:D]
    slot_makespan, slot_mean = slots[-1], statistics.fmean(slots)
    beds = sorted(o[h] for h in usable for _ in range(caps[h]))[:D]
    used = min(len(arrivals), D)
    work = D * L + sum(beds) + (D - used) * (T + r_min)
    lo, hi = min(arrivals), max(arrivals) + work + 1
    for _ in range(100):  # smallest M with sum max(0, M - a_i) >= work
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if sum(max(0.0, mid - a) for a in arrivals) >= work else (mid, hi)
    return max(slot_makespan, hi), slot_mean, {'slot_makespan': slot_makespan, 'work_makespan': hi,
                                               'o_min': o_min, 'r_min': r_min}


def deadline_bound(run_dir, tri, arrivals, L, T, o_min, r_min, horizon, spaces):
    dyn = {d['patient_id']: d for d in read_csv(run_dir / 'scenario_snapshot' / 'patient_dynamics.csv')}
    triage = load(run_dir / 'triage_results.json')
    done = {a['patient_id']: float(a['triage_complete_min']) for a in triage['assessments']}
    stages = ('red_to_black_minutes',) if tri == 'RED' else ('yellow_to_red_minutes', 'red_to_black_minutes')
    deadlines = sorted(done[p] + sum(float(dyn[p][c]) for c in stages) / float(dyn[p]['stabilization_multiplier'])
                       for p in done if p in dyn)
    cycle = L + o_min + T + r_min
    slots = sorted(a + k * cycle for a in arrivals for k in range(int(horizon // cycle) + 2) if a + k * cycle <= horizon)
    import bisect
    free, matched = list(deadlines), 0
    for t in slots:  # earliest slot first, give it the earliest still-open deadline
        i = bisect.bisect_left(free, t)
        if i < len(free):
            free.pop(i)
            matched += 1
    return min(matched, spaces), deadlines


def check_run(run_dir):
    pre = load(run_dir / 'run_preflight.json')
    res = load(run_dir / 'integrated_results.json')
    cfg = load(run_dir / 'resolved_config.json')
    summary = load(run_dir / 'ed_experiment_summary.json')
    snapshot = {h['hospital_id']: h for h in read_csv(run_dir / 'scenario_snapshot' / 'hospitals.csv')}
    policy = pre['policy']
    triages = sorted({p['triage'] for p in read_csv(run_dir / 'scenario_snapshot' / 'patients.csv')})
    tri = triages[0] if len(triages) == 1 else None
    dec = decision_checks(res, snapshot, policy)
    o, r = drives(pre['routing']['route_replay_file'])
    space = 'NON_MONITORED' if tri == 'GREEN' else 'MONITORED'
    caps = {}
    for c in res['hospital_capacity_by_space_final']:
        h = snapshot.get(c['hospital_id'])
        if tri and c['space_type'] == space and h and designation_allowed(tri, h):
            caps[c['parent_hospital_id']] = caps.get(c['parent_hospital_id'], 0) + int(c['initial'])
    arrivals = [float(u['arrival_min']) for u in res['resource_response_timeline'] if u['unit_type'] == 'AMBULANCE']
    delivered = [float(a['hospital_arrival_min']) for a in res['assignments'] if a.get('hospital_arrival_min') is not None]
    D = len(delivered)
    need = pre['audit_expectations']['transport_required']
    L, T = float(cfg['loading_minutes']), float(cfg['hospital_turnover_minutes'])
    # GREEN hold (a policy rule, kept): GREEN-only cohorts cannot commit before the hold releases.
    release = (summary.get('green_hold_release_times_min') or [None])[0]
    starts = [max(a, float(release)) for a in arrivals] if tri == 'GREEN' and release is not None else arrivals
    lb_make, lb_mean, parts = bounds(starts, D, L, T, o, r, caps)
    det_ub = None
    if tri in ('RED', 'YELLOW') and parts:
        det_ub, _ = deadline_bound(run_dir, tri, arrivals, L, T, parts['o_min'], parts['r_min'],
                                   float(cfg['simulation_horizon_min']), sum(caps.values()))
    last = max(delivered) if delivered else None
    mean = statistics.fmean(delivered) if delivered else None
    row = {
        'run_key': pre['run_key'], 'setting_key': setting_key(pre['setting']), 'policy': policy,
        'cohort_triage': tri, 'pool_ratio': pre['setting'].get('pool_ratio'), 'ambulances': len(arrivals),
        'patients_needing_transport': need, 'compatible_spaces': sum(caps.values()),
        'delivery_upper_bound': min(need, sum(caps.values())), 'delivered': D,
        'expectant': summary['expectant'], 'unserved': summary['unserved_or_in_transport'],
        'green_hold_release_min': release,
        'delivered_equals_upper_bound': D == min(need, sum(caps.values())),
        'deterioration_delivery_upper_bound': det_ub,
        'delivered_equals_deterioration_bound': (D == det_ub) if det_ub is not None else None,
        'decisions': len(dec), 'decisions_optimal_status': sum(x['status'] == 'OPTIMAL' and x['gaps_zero'] for x in dec),
        'decisions_patient_rule_ok': sum(x['patient_rule_ok'] for x in dec),
        'decisions_drive_rule_ok': sum(bool(x['drive_rule_ok']) for x in dec) if policy == 'NORMAL' else None,
        'fair_extra_drive_min_total': round(sum(x['fair_extra_drive_min'] or 0 for x in dec), 3),
        'last_delivery_min': last, 'makespan_lower_bound_min': round(lb_make, 3) if lb_make is not None else None,
        'makespan_gap_min': round(last - lb_make, 3) if lb_make is not None else None,
        'makespan_gap_pct': round(100 * (last - lb_make) / lb_make, 1) if lb_make else None,
        'mean_delivery_min': round(mean, 3) if mean is not None else None,
        'mean_delivery_lower_bound_min': round(lb_mean, 3) if lb_mean is not None else None,
        'mean_delivery_gap_min': round(mean - lb_mean, 3) if lb_mean is not None else None,
        'bound_parts': json.dumps({k: round(v, 3) for k, v in (parts or {}).items()}),
        'hospitals_used': json.dumps(dict(sorted({h: sum(a['hospital_id'] == h for a in res['assignments'])
                                                   for h in {a['hospital_id'] for a in res['assignments']}}.items())))}
    return row, dec


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--results-root', type=Path, default=DEFAULT_RESULTS)
    parser.add_argument('--experiment', default='E9_single_triage')
    args = parser.parse_args()
    experiments, _ = matrix()
    out = args.results_root / args.experiment
    out.mkdir(parents=True, exist_ok=True)
    rows, decisions = [], []
    for s in experiments[args.experiment]:
        for p in ('normal', 'fair'):
            dirs = sorted((args.results_root / 'runs' / f'{setting_key(s)}_{p}').glob('integrated_*'))
            if not dirs:
                continue
            row, dec = check_run(dirs[-1])
            row['run_id'] = dirs[-1].name
            rows.append(row)
            decisions += [{'run_key': row['run_key'], **x} for x in dec]
    for name, data in (('optimality_check.csv', rows), ('optimality_decisions.csv', decisions)):
        with (out / name).open('w', encoding='utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for x in data for k in x)))
            w.writeheader()
            w.writerows(data)
    print(f'{len(rows)} runs, {len(decisions)} decisions -> {out}')


if __name__ == '__main__':
    main()
