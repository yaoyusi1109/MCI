"""Dashboard-only patient board: replays each patient's simulated deterioration for display.

A saved integrated run records when each patient was triaged, stabilised, dispatched and
delivered, and when its true triage changed. This module replays the simulator's own
deterioration function (simulation.patient_progression.advance_patient) over the same
0.75-minute steps, using those recorded times and the run's saved patient parameters,
so the dashboard can draw a condition bar that drops as time passes.

The output is display and reporting only. It uses hidden true-state parameters, so it must
never be passed to the optimizer. A replay check compares the replayed stage changes and care
minutes with the ones the simulator logged; the dashboard shows that check.

Condition scale (not a clinical measure): the bar runs from 100 at the start of GREEN, through
67 at the start of YELLOW and 33 at the start of RED, to 0 when the patient reaches BLACK.
Within a stage it falls in proportion to the exposure accumulated toward that stage's interval.
BLACK means expectant in this model; it does not mean death.
"""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

from simulation.integrated_scheduler import STEP
from simulation.patient_progression import advance_patient, read_patient_stage_intervals

STAGES = ('GREEN', 'YELLOW', 'RED', 'BLACK')
FROZEN = ('DELIVERED', 'IN_TRANSPORT', 'EXPECTANT', 'LOADING')
EPS = 1e-7


def _rows(path):
    with Path(path).open(newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def _condition(p):
    """Condition on the 0-100 scale for a replayed patient state."""
    idx = STAGES.index(p['true'])
    if idx == 3:
        return 0.0
    threshold = p['stage_intervals'].get(p['true'], p['fallback'][p['true']] if p['fallback'] else p['threshold'])
    frac = min(1.0, p['exposure'] / threshold) if threshold > 0 else 1.0
    return 100.0 * (1.0 - (idx + frac) / 3.0)


def _compress(points):
    """Drop interior points that lie on the straight line through their neighbours."""
    if len(points) <= 2:
        return points
    out = [points[0]]
    for i in range(1, len(points) - 1):
        (t0, h0), (t1, h1), (t2, h2) = out[-1], points[i], points[i + 1]
        if t2 - t0 < EPS:
            continue
        expected = h0 + (h2 - h0) * (t1 - t0) / (t2 - t0)
        if abs(expected - h1) > 1e-3:
            out.append(points[i])
    out.append(points[-1])
    return out


STATUS_EVENTS = {'TRIAGE_COMPLETED': 'WAITING', 'PATIENT_ASSIGNED': 'LOADING', 'AMBULANCE_DEPARTED': 'IN_TRANSPORT',
                 'PATIENT_DELIVERED': 'DELIVERED', 'EXPECTANT_DISPOSITION': 'EXPECTANT'}
BOARD_FIELDS = {'TRIAGE_STARTED': 'triage_start', 'TRIAGE_COMPLETED': 'triage_done', 'AMBULANCE_DEPARTED': 'departed',
                'PATIENT_DELIVERED': 'delivered', 'EXPECTANT_DISPOSITION': 'expectant'}


def _read_events(events, board):
    """Fill each patient's board entry from the run's events; return status changes by step."""
    at_step = defaultdict(list)
    for e in events:
        pid = e.get('patient_id')
        if pid not in board:
            continue
        t, kind, b = float(e['time_min']), e['event'], board[pid]
        if kind in BOARD_FIELDS:
            b[BOARD_FIELDS[kind]] = t
        if kind in ('TRIAGE_COMPLETED', 'PATIENT_REASSESSED'):
            b['tags'].append([t, e.get('observed_triage')])
        if kind == 'PATIENT_ASSIGNED':
            b.update(assigned=t, ambulance=e.get('ambulance_id'), hospital=e.get('hospital_id'))
        if kind in STATUS_EVENTS:
            at_step[round(t / STEP)].append((kind, pid, e))
    return at_step


def _stabilised_steps(staff_timeline, board):
    """Steps in which a provider stabilised each patient, and merged intervals for display."""
    covered, spans = defaultdict(set), defaultdict(list)
    for task in staff_timeline:
        pid = task.get('patient_id')
        if task.get('role') != 'STABILIZING' or pid not in board:
            continue
        covered[pid].update(range(round(task['start_min'] / STEP), round(task['end_min'] / STEP)))
        spans[pid].append([task['start_min'], task['end_min']])
    for pid, items in spans.items():
        merged = []
        for a, b in sorted(items):
            if merged and a <= merged[-1][1] + EPS:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        board[pid]['stab'] = merged
    return covered


def _apply_status(p, kind, e, t, board):
    p['status'] = STATUS_EVENTS[kind]
    if kind == 'TRIAGE_COMPLETED':
        p.update(assessed=t, observed=e.get('observed_triage'))
        board[p['id']]['health'].append([t, _condition(p)])  # exposure starts at assessment
        if p['observed'] == 'BLACK':
            p['status'] = 'EXPECTANT'


def _replay_check(state, raw, replayed):
    """Compare the replay with the stage changes and care minutes the simulator recorded."""
    logged = sorted((e['patient_id'], round(float(e['time_min']), 4), e.get('from_triage'), e.get('to_triage'))
                    for e in raw.get('events') or []
                    if e.get('event') == 'PATIENT_STATE_CHANGED' and e.get('patient_id') in state)
    care = {rec['id']: float(rec.get('care_min') or 0) for rec in raw.get('patients') or []}
    care_mismatch = [pid for pid, p in state.items() if abs(p['care_min'] - care.get(pid, 0.0)) > 1e-3]
    check = {'logged_stage_changes': len(logged), 'replayed_stage_changes': len(replayed),
             'stage_changes_match': sorted(replayed) == logged,
             'care_minutes_match': not care_mismatch, 'care_minutes_mismatched': len(care_mismatch)}
    check['status'] = 'PASS' if check['stage_changes_match'] and check['care_minutes_match'] else 'MISMATCH'
    return check


def patient_board(run_dir, raw, horizon):
    """Per-patient timeline for the dashboard's casualty board, plus a replay check."""
    run_dir = Path(run_dir)
    horizon = float((raw.get('summary') or {}).get('horizon_min') or horizon)  # the run's own horizon wins
    snapshot = run_dir / 'scenario_snapshot'
    config = json.loads((run_dir / 'resolved_config.json').read_text())
    dynamics = {r['patient_id']: r for r in _rows(snapshot / 'patient_dynamics.csv')}
    ready = {r['patient_id']: float(r.get('ready_min') or 0) for r in _rows(snapshot / 'patients.csv')}
    fallback = config.get('deterioration_minutes_by_triage')

    state, board = {}, {}
    for rec in raw.get('patients') or []:
        pid, d = rec['id'], dynamics[rec['id']]
        state[pid] = {'id': pid, 'true': rec['initial'], 'status': 'UNASSESSED', 'assessed': math.inf,
                      'exposure': 0.0, 'threshold': float(d['minutes_per_deterioration']),
                      'mult': float(d['stabilization_multiplier']), 'care_min': 0.0,
                      'transition_count': 0, 'observed': None, 'fallback': fallback,
                      'stage_intervals': read_patient_stage_intervals(d)}
        board[pid] = {'id': pid, 'initial': rec['initial'], 'ready': ready.get(pid, 0.0),
                      'tags': [], 'stab': [], 'health': [[0.0, _condition(state[pid])]],
                      'stages': [[0.0, rec['initial']]],
                      'space': rec.get('space_type')}  # bed type reserved (ED capacity runs); else None
    at_step = _read_events(raw.get('events') or [], board)
    covered = _stabilised_steps(raw.get('staff_timeline') or [], board)

    replayed = []

    def log(t, kind, **fields):
        if kind == 'PATIENT_STATE_CHANGED':
            pid = fields['patient_id']
            replayed.append((pid, round(t, 4), fields['from_triage'], fields['to_triage']))
            board[pid]['health'].append([t, _condition(state[pid])])
            board[pid]['stages'].append([round(t, 3), fields['to_triage']])

    # Same order as the scheduler: boundary status changes first, then advance every patient one step.
    t, k = 0.0, 0
    while t < horizon - EPS:
        end = min(horizon, t + STEP)
        for kind, pid, e in at_step.get(k, ()):
            _apply_status(state[pid], kind, e, t, board)
        for p in state.values():
            if p['true'] == 'BLACK' or p['status'] in FROZEN or p['assessed'] > end:
                continue
            advance_patient(p, t, end, k in covered[p['id']], log, fallback)
            board[p['id']]['health'].append([end, _condition(p)])
        t, k = end, k + 1

    out = []
    for pid in sorted(board):
        b = board[pid]
        pts = sorted(b['health'], key=lambda x: x[0])
        b['health'] = [[round(t, 3), round(h, 2)] for t, h in _compress(pts)]
        b['true_final'] = state[pid]['true']
        out.append(b)
    return {'patients': out, 'replay_check': _replay_check(state, raw, replayed), 'step_min': STEP,
            'scale': 'condition 100 = start of GREEN, 67 = start of YELLOW, 33 = start of RED, 0 = BLACK (expectant)'}


# ---------------- hospital capacity and incident outcome (display only) ----------------
# Which bed type each triage level needs in an ED treatment-space run (simulation/treatment_spaces.py).
REQUIRED_SPACE = {'RED': 'MONITORED', 'YELLOW': 'MONITORED', 'GREEN': 'NON_MONITORED'}
ANY_BED = 'ANY'  # licensed-inpatient runs have one bed pool per hospital


def _flag(value):
    return str(value).strip().upper() in ('1', 'TRUE', 'YES', 'Y')


def _flat_pools(raw):
    """One pool per hospital (licensed-inpatient runs), with the minute it ran out, from the bed ledger."""
    full_at = {}
    for row in raw.get('hospital_capacity_timeline') or []:
        if row.get('available') == 0:
            full_at.setdefault(row['hospital_id'], float(row['time_min']))
    return [{'hospital_id': h, 'space': ANY_BED, 'initial': c.get('initial'), 'reserved': c.get('reserved'),
             'occupied': c.get('occupied'), 'available': c.get('available'), 'full_at': full_at.get(h)}
            for h, c in (raw.get('hospital_capacity_final') or {}).items()]


def _typed_pools(rows):
    return [{'hospital_id': r['hospital_id'], 'space': r['space_type'], 'initial': r['initial'],
             'reserved': r['reserved'], 'occupied': r['occupied'], 'available': r['available'],
             'full_at': r.get('saturation_time_min')} for r in rows]


def _no_bed_from(pools, accepts):
    """Per triage level: the minute every bed it may use was taken (None if some stayed free).

    Beds are never released in this model, so from that minute on no patient with that tag can be
    dispatched. Route failures are not included; the run logs those separately.
    """
    out = {}
    for tri in ('RED', 'YELLOW', 'GREEN'):
        usable = [p for p in pools if p['initial'] and tri in p['accepts']]
        if not usable:
            out[tri] = 0.0
        elif all(p['full_at'] is not None for p in usable):
            out[tri] = max(p['full_at'] for p in usable)
        else:
            out[tri] = None
    return out


def capacity_view(run_dir, raw):
    """Hospital bed pools, who may use them, when they ran out, and how the incident ended."""
    snapshot = Path(run_dir) / 'scenario_snapshot'
    config = json.loads((Path(run_dir) / 'resolved_config.json').read_text())
    hospitals = {h['hospital_id']: h for h in _rows(snapshot / 'hospitals.csv')}
    accepts = defaultdict(list)
    for r in _rows(snapshot / 'hospital_compatibility.csv'):
        if _flag(r['compatible']):
            accepts[r['hospital_id']].append(r['triage'].upper())
    by_space = raw.get('hospital_capacity_by_space_final')
    pools = _typed_pools(by_space) if by_space else _flat_pools(raw)
    for p in pools:
        p['accepts'] = [t for t in accepts[p['hospital_id']]
                        if t in REQUIRED_SPACE and (p['space'] == ANY_BED or REQUIRED_SPACE[t] == p['space'])]
    summary = raw.get('summary') or {}
    patients = raw.get('patients') or []
    status = defaultdict(int)
    for p in patients:
        status[p.get('status')] += 1
    return {
        'method': config.get('capacity_method') or 'LICENSED_INPATIENT_ESTIMATE',
        'typed': bool(by_space),
        'fraction': config.get('mci_availability_fraction'),
        'pools': pools,
        'services': {h: r.get('receiving_service_type') or None for h, r in hospitals.items()},
        'no_bed_from': _no_bed_from(pools, accepts),
        'outcome': {
            'patients': len(patients),
            'delivered': status['DELIVERED'],
            'expectant': status['EXPECTANT'],
            'expectant_at_triage': sum(p.get('status') == 'EXPECTANT' and p.get('initial') == 'BLACK' for p in patients),
            'in_transport': status['LOADING'] + status['IN_TRANSPORT'],
            'waiting': sum(n for s, n in status.items() if s not in ('DELIVERED', 'EXPECTANT', 'LOADING', 'IN_TRANSPORT')),
            'complete': summary.get('completed_incident'),
            'last_delivery_min': summary.get('observed_makespan_min'),
            'horizon_min': summary.get('horizon_min'),
        },
    }
