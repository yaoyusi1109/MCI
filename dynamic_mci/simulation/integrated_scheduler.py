"""Standalone Maryland MCI Stage 2B: shared personnel, care and transport clock.
Synthetic deterioration is NOT a clinical prognosis. Calls a one-dispatch Gurobi MILP.
Run from project root: python -m simulation.integrated_scheduler --scenario data/scenarios/camden_yards_dynamic --triage-results PATH
"""
import argparse
import csv
import json
import math
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from simulation.engine import (
    get_route,
    get_hospital_location,
    get_station_location,
    location,
    passes_near,
)
from simulation.gurobi_dispatch import choose_dispatch
from simulation.run_config import load_config, select_inventory, save_inputs
from simulation import road_events, route_replay
from simulation.route_precalculator import publish_routes
from simulation.patient_progression import advance_patient, read_patient_stage_intervals
from simulation.green_hold import evaluate_green_hold
from simulation.resource_response import initial_response
from reporting.personnel_audit import audit_personnel
from simulation.treatment_spaces import capacity_inputs, compatibility_rows, TreatmentSpaceBedLedger, feasible_assignments, receiving_destination

BASE = Path(__file__).resolve().parents[1]
STEP = 0.75
EPS = 1e-7
RANK = {'RED': 0, 'YELLOW': 1, 'GREEN': 2, 'BLACK': 3}


def rows(path):
    with Path(path).open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValueError(f'CSV has no header: {path}')
        return list(reader)


def flag(x):
    return str(x).strip().upper() in ('TRUE', 'YES', '1')


class HospitalBedLedger:
    """Initial allocatable beds are conserved across reservations and admissions."""

    def __init__(self, hospitals):
        self.initial = {}
        for h in hospitals:
            hid = h['hospital_id']
            if hid in self.initial:
                raise ValueError(f'Duplicate hospital ID: {hid}')
            n = int(h['available_beds'])
            if n < 0:
                raise ValueError(f'Negative initial beds at {hid}')
            self.initial[hid] = n
        self.reservations = {}  # patient_id -> hospital_id
        self.occupied = {}      # patient_id -> hospital_id
        self.timeline = []
        for hid in sorted(self.initial):
            self._record(0.0, hid, 'INITIAL', None)

    def counts(self, hid):
        if hid not in self.initial:
            raise ValueError(f'Unknown hospital: {hid}')
        reserved = sum(h == hid for h in self.reservations.values())
        occupied = sum(h == hid for h in self.occupied.values())
        return {'initial': self.initial[hid],
                'available': self.initial[hid] - reserved - occupied,
                'reserved': reserved, 'occupied': occupied}

    def available(self, hid):
        return self.counts(hid)['available']

    def snapshot(self):
        return {hid: self.counts(hid) for hid in sorted(self.initial)}

    def _record(self, t, hid, event, pid):
        self.timeline.append({'time_min': round(float(t), 4),
                              'hospital_id': hid, 'event': event,
                              'patient_id': pid, **self.counts(hid)})

    def reserve(self, pid, hid, t):
        if pid in self.reservations or pid in self.occupied:
            raise ValueError(f'Patient already allocated a bed: {pid}')
        if self.available(hid) < 1:
            raise ValueError(f'No allocatable beds at {hid}')
        self.reservations[pid] = hid
        self._record(t, hid, 'BED_RESERVED', pid)

    def occupy(self, pid, hid, t):
        if self.reservations.get(pid) != hid:
            raise ValueError(f'No matching reservation for {pid} at {hid}')
        del self.reservations[pid]
        self.occupied[pid] = hid
        self._record(t, hid, 'BED_OCCUPIED', pid)

    def cancel(self, pid, t):
        if pid not in self.reservations:
            raise ValueError(f'No active reservation for {pid}')
        hid = self.reservations.pop(pid)
        self._record(t, hid, 'BED_RESERVATION_CANCELLED', pid)

    def validate(self):
        issues = []
        if set(self.reservations) & set(self.occupied):
            issues.append('Patient both reserved and occupied')
        for row in self.timeline:
            if (min(row['available'], row['reserved'], row['occupied']) < 0 or
                row['available'] + row['reserved'] + row['occupied'] != row['initial']):
                issues.append(f"Capacity invariant violated: {row['hospital_id']} at {row['time_min']}")
        return issues


def point_along(coords, fraction):
    """Point at `fraction` of a polyline's length, and the index of the next vertex.

    Same distance metric as the dashboard's playback interpolation, so a re-route starts exactly
    where the animated ambulance is drawn.
    """
    d = [0.0]
    for (a_lat, a_lon), (b_lat, b_lon) in zip(coords, coords[1:]):
        dy = (b_lat - a_lat) * 111000
        dx = (b_lon - a_lon) * 111000 * math.cos(math.radians(b_lat))
        d.append(d[-1] + math.hypot(dx, dy))
    if d[-1] == 0:
        return list(coords[0]), 1
    target = max(0.0, min(1.0, fraction)) * d[-1]
    j = 1
    while j < len(d) - 1 and d[j] < target:
        j += 1
    part = (target - d[j - 1]) / max(1e-9, d[j] - d[j - 1])
    a, b = coords[j - 1], coords[j]
    return [a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part], j


def position_on(rec, t):
    """Where the ambulance on route record `rec` is at time t: (point, next vertex index, minutes in).

    Uses the per-vertex driving times when the route has them (slow streets, fast highways), else
    an even pace along the line. The dashboard's playback uses the same rule.
    """
    coords = rec['coordinates']
    start, finish = float(rec['start_min']), float(rec['end_min'])
    frac = max(0.0, min(1.0, (t - start) / max(1e-9, finish - start)))
    vm = rec.get('vertex_minutes')
    if not vm or len(vm) != len(coords) or vm[-1] <= 0:
        pos, j = point_along(coords, frac)
        return pos, j, None
    target = frac * vm[-1]
    j = 1
    while j < len(vm) - 1 and vm[j] < target:
        j += 1
    part = (target - vm[j - 1]) / max(1e-9, vm[j] - vm[j - 1])
    a, b = coords[j - 1], coords[j]
    return [a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part], j, target


def run(scenario, triage_file=None, horizon=240.0, save=True, timed_closures=None):
    """timed_closures: road closures that start during the run, each {id, road|label, at_min,
    exclude_locations}. At `at_min` the closure is added to routing; an ambulance whose remaining
    path crosses it re-routes from its current position, and later trips use updated travel times.
    The first response leg (station to scene) is fixed by the triage stage and is not re-routed.
    """
    scenario = Path(scenario).resolve()
    triage = json.loads(Path(triage_file).read_text(encoding='utf-8')) if triage_file else {}
    if triage and triage['scenario'] != scenario.name:
        raise ValueError('Triage result scenario or validation mismatch')
    if horizon <= 0:
        raise ValueError('Horizon must be positive')
    config = load_config(scenario)
    route_replay.configure(config)
    selected, inventory = select_inventory(scenario, config)
    if triage and triage.get('inventory_selection') != inventory:
        raise ValueError('Inventory differs from triage results; rerun rolling triage')
    patients = selected['patients.csv']
    dynamics = {x['patient_id']: x for x in selected['patient_dynamics.csv']}
    people = selected['ems_personnel.csv']
    units = {x['unit_id']: x for x in selected['response_units.csv']}
    stations = {x['station_id']: x for x in rows(scenario / 'stations.csv')}
    hospitals = rows(scenario / 'hospitals.csv')
    compatible = {(x['triage'].upper(), x['hospital_id']) for x in rows(scenario / 'hospital_compatibility.csv') if flag(x['compatible'])}
    space_capacity=capacity_inputs(hospitals,config)
    hospital_parents={h['hospital_id']:h.get('parent_hospital_id') or h['hospital_id'] for h in hospitals}
    hospital_by_id={h['hospital_id']:h for h in hospitals}
    if space_capacity is not None:
        expected={(r['triage'],r['hospital_id']) for r in compatibility_rows(hospitals) if r['compatible']}
        if compatible!=expected:raise ValueError('ED hospital compatibility must match the approved designation/service policy')
    incident = rows(scenario / 'incidents.csv')[0]
    if config.get('optimization_mode', 'SEQUENTIAL_DISPATCH') != 'SEQUENTIAL_DISPATCH':
        raise ValueError('Only SEQUENTIAL_DISPATCH is implemented in this checkpoint')
    last_hospital = None
    observation_policy = str(
        config.get("optimizer_observation_policy", "NORMAL")
    ).upper()
    release_min = float(
        config.get("optimizer_observation_release_min", 120)
    )
    if observation_policy not in ("NORMAL", "DELAYED"):
        raise ValueError("Invalid optimizer observation policy")

    pickup = location(incident['pickup_latitude'], incident['pickup_longitude'])
    selected_units=set(triage.get('units',units))
    if not selected_units<=set(units):raise ValueError('Response preview contains unselected units')
    responses={uid:initial_response(units[uid],stations[units[uid]['station_id']],pickup,
                                    config,get_route,get_station_location) for uid in sorted(selected_units)}
    # External decision information only; existing routing remains independent.
    out = None
    matrix_version = 0
    if save:
        run_id = 'integrated_' + datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S') + '_' + uuid4().hex[:8]
        out = BASE / 'outputs' / scenario.name / 'integrated_tests' / run_id
        out.mkdir(parents=True)
        save_inputs(scenario, out, config, selected, inventory)
        publish_routes(out / 'routing', stations, hospitals, pickup)
        if config.get("gurobi_reporting_enabled", True):
            (out / "gurobi").mkdir()
    # A preview's final commander and assessments are not executed actions.
    commander=None
    command_history=[]
    assessments={}
    triage_started={}
    # Fleet: every selected ambulance runs the same state machine; each has a two-person crew.
    ambulance_ids = sorted(u for u in selected_units if units[u]['unit_type'].upper() == 'AMBULANCE')
    if not ambulance_ids:
        raise ValueError('Stage 2B requires at least one selected ambulance')
    crews = {}
    for aid in ambulance_ids:
        crews[aid] = sorted(x['personnel_id'] for x in people if x['unit_id'] == aid)
        if len(crews[aid]) != 2:
            raise ValueError(f'{aid} requires exactly two assigned EMS crew members')
    staff = {}
    for x in people:
        if x['unit_id'] not in selected_units:
            continue
        wid = x['personnel_id']
        staff[wid] = {'unit': x['unit_id'], 'role': 'AVAILABLE',
                      'patient': None, 'triage': flag(x['triage_capable']), 'stabilize': flag(x['stabilization_capable']),
                      'command_eligible':flag(x['command_eligible']),
                      'arrival': responses[x['unit_id']]['arrival_min'], 'until': 0.0}
    state = {}
    for x in patients:
        pid = x['patient_id']
        d = dynamics[pid]
        threshold = float(d['minutes_per_deterioration'])
        mult = float(d['stabilization_multiplier'])
        if x['triage'].upper() != 'BLACK' and threshold <= 0:
            raise ValueError(f'Invalid threshold: {pid}')
        if not 0 < mult <= 1:
            raise ValueError(f'Invalid multiplier: {pid}')
        assessed = float('inf')
        state[pid] = {'id': pid, 'initial': x['triage'].upper(), 'true': x['triage'].upper(),
                      'ready': float(x.get('ready_min') or 0),
                      'stage_intervals': read_patient_stage_intervals(
                          d, config.get('deterioration_randomization'),
                          required=bool(config.get('deterioration_randomization')) and x['triage'].upper() != 'BLACK'),
                      'observed': None, 'optimizer_known': None, 'assessed': assessed, 'due': assessed + 15,
                      'exposure': 0.0, 'threshold': threshold, 'mult': mult,
                      'status': 'UNASSESSED', 'care_min': 0.0, 'reassessments': 0,
                      'transition_count': 0, 'arrival': None, 'hospital': None,
                      'disposition': 'PENDING', 'requires_transport': flag(x.get('requires_transport', 'TRUE'))}
    bed_ledger = HospitalBedLedger(hospitals) if space_capacity is None else TreatmentSpaceBedLedger(space_capacity)
    def optimizer_capacity():
        return ({hid:bed_ledger.available(hid) for hid in bed_ledger.initial}
                if space_capacity is None else bed_ledger.for_optimizer())
    events, routes, assignments, conflicts = [], [], [], []
    optimizer_decisions = []
    optimizer_patient_registry_history = []
    no_dispatch_checks=[]
    no_dispatch_observations={}
    green_hold_state={'active':False,'reason':'NOT_EVALUATED','activations':0,'releases':0}
    pending_triage=set(state)

    def build_optimizer_registry(time):
        registry = []

        for patient in sorted(
            state.values(), key=lambda p: p['id']
        ):
            assessed = (
                patient['observed'] is not None
                and patient['assessed'] <= time + EPS
            )

            known_triage = (
                patient['optimizer_known']
                if assessed else 'UNASSESSED'
            )

            status = patient['status']

            if not assessed:
                known_status = 'UNASSESSED'
            elif status in ('LOADING', 'IN_TRANSPORT'):
                known_status = 'COMMITTED'
            elif status == 'DELIVERED':
                known_status = 'DELIVERED'
            elif status == 'EXPECTANT':
                known_status = 'EXPECTANT'
            elif status == 'REASSESSING':
                known_status = 'ASSESSMENT_IN_PROGRESS'
            else:
                known_status = 'WAITING'

            registry.append({
                'patient_id': patient['id'],
                'known_triage': known_triage,
                'known_status': known_status,
                'assessment_complete_min': (
                    round(patient['assessed'], 4)
                    if assessed else None
                ),
                'dispatch_eligible': (
                    known_status == 'WAITING'
                    and known_triage in (
                        'RED', 'YELLOW', 'GREEN'
                    )
                    and patient['requires_transport']
                )
            })

        return registry
    def log(t, kind, **fields):
        events.append({'time_min': round(t, 4), 'event': kind, **fields})
    def green_hold_inputs(time):
        offered=[{'id':p['id'],'observed':p['optimizer_known'],'ready_min':p['assessed']}
                 for p in state.values() if p['status']=='WAITING' and p['requires_transport']
                 and p['observed'] in ('RED','YELLOW','GREEN')]
        # Count only released/known casualties, not future arrivals or assessments.
        untriaged=sum(p['observed'] is None and p['ready']<=time+EPS for p in state.values())
        eligible,info=evaluate_green_hold(offered,untriaged,
            optimizer_capacity(),compatible,
            {hid:legs[hid][0]['travel_minutes'] for hid in legs},config['green_hold_enabled'])
        changed=info['active']!=green_hold_state['active']
        if changed or (info['active'] and info['reason']!=green_hold_state['reason']):
            if changed:
                event='GREEN_HOLD_ACTIVATED' if info['active'] else 'GREEN_HOLD_RELEASED'
                green_hold_state['activations' if info['active'] else 'releases']+=1
            else:event='GREEN_HOLD_REASON_CHANGED'
            log(time,event,reason=info['reason'],known_untriaged_count=info['known_untriaged_count'],
                green_waiting_count=info['green_waiting_count'],urgent_waiting_count=info['urgent_waiting_count'],
                urgent_feasible_patient_count=info['urgent_feasible_patient_count'])
        green_hold_state.update(active=info['active'],reason=info['reason'])
        return eligible,info
    # Route matrix: no fabricated travel times. Valhalla must be available.
    legs = {}
    dests = {}
    for h in hospitals:
        hid = h['hospital_id']

        # Use ambulance entrance coordinates when available.
        # Fall back to hospital coordinates when blank.
        entrance_lat = str(
            h.get("ambulance_entrance_lat") or ""
        ).strip()

        entrance_lon = str(
            h.get("ambulance_entrance_lon") or ""
        ).strip()

        if entrance_lat and entrance_lon:
            dest = location(
                entrance_lat,
                entrance_lon
            )
        else:
            dest = location(
                h["latitude"],
                h["longitude"]
            )

        dests[hid] = dest
        try:legs[hid] = (get_route(pickup, dest, explain=True), get_route(dest, pickup, explain=True))
        except Exception as exc:
            if space_capacity is None:raise
            log(0,'HOSPITAL_ROUTE_UNAVAILABLE',hospital_id=hid,reason=type(exc).__name__)

    # Finite-state ambulance: ON_SCENE -> LOADING -> TO_HOSPITAL -> TURNOVER -> RETURN -> ON_SCENE.
    # `route` is the route record the ambulance is currently driving (for re-routing).
    fleet = {}
    for aid in ambulance_ids:
        # Initial response route: station to MCI, with the same station and dispatch
        # information as the rolling-triage engine.
        ambulance_unit = units[aid]
        station_id = ambulance_unit['station_id']
        if station_id not in stations:
            raise ValueError(f"Unknown station {station_id} for {aid}")
        initial_route = responses[aid]['route']
        dispatch_min = responses[aid]['dispatch_min']
        arrival_min = responses[aid]['arrival_min']
        if arrival_min < dispatch_min:
            raise ValueError("Ambulance arrival precedes dispatch")
        routes.append({'purpose': 'STATION_TO_MCI', 'ambulance_id': aid, **initial_route,
                       'start_min': dispatch_min, 'end_min': arrival_min})
        fleet[aid] = {'phase': 'BEFORE_ARRIVAL', 'until': arrival_min, 'patient': None, 'hospital': None,
                      'trip': 0, 'route': None}
    def update_command(time):
        nonlocal commander
        eligible=sorted((wid for wid,w in staff.items() if w['command_eligible']
                        and w['arrival']<=time+EPS and w['role'] in ('AVAILABLE','STABILIZING')),
                        key=lambda wid:(units[staff[wid]['unit']]['unit_type']=='AMBULANCE',staff[wid]['unit'],wid))
        if not eligible:return
        candidate=eligible[0]
        if commander is not None:
            if units[staff[commander]['unit']]['unit_type']!='AMBULANCE' or units[staff[candidate]['unit']]['unit_type']=='AMBULANCE':return
            previous=commander
            staff[previous].update(role='AVAILABLE',patient=None)
            log(time,'INCIDENT_COMMAND_TRANSFERRED',from_personnel_id=previous,to_personnel_id=candidate)
            log(time,'PERSONNEL_RELEASED_FROM_COMMAND',personnel_id=previous)
            action='TRANSFERRED'
        else:
            action='ESTABLISHED'
            log(time,'INCIDENT_COMMAND_ESTABLISHED',personnel_id=candidate,unit_id=staff[candidate]['unit'])
        commander=candidate
        staff[candidate].update(role='COMMAND',patient=None)
        command_history.append({'time_min':round(time,4),'personnel_id':candidate,
                                'unit_id':staff[candidate]['unit'],'action':action})
    def advance(p, start, end, stabilizing):
        advance_patient(p, start, end, stabilizing, log,
                        config.get('deterioration_minutes_by_triage'))
    def release_crew(aid, t):
        for wid in crews[aid]:
            staff[wid]['role'] = 'AVAILABLE'
            staff[wid]['patient'] = None
            log(t, 'CREW_RETURNED', personnel_id=wid, ambulance_id=aid)
    # These intervals now record executed tasks only, including initial triage.
    triage_minutes = float(triage.get('triage_duration_seconds', 45)) / 60
    if triage_minutes<=0:raise ValueError('Initial triage duration must be positive')
    staff_timeline=[]
    open_task = {}

    def track(t, end):
        for wid, w in staff.items():
            if w['arrival'] > t + EPS:
                continue
            phase=fleet[w['unit']]['phase'] if w['role']=='TRANSPORT_RESERVED' else w['role']
            rec = open_task.get(wid)
            if rec and (rec['role'], rec['patient_id'],rec['phase']) == (w['role'], w['patient'],phase) and abs(rec['end_min'] - t) < EPS:
                rec['end_min'] = end
            else:
                open_task[wid] = {'personnel_id': wid, 'unit_id': w['unit'], 'role': w['role'],
                                  'patient_id': w['patient'], 'phase':phase,'start_min': t, 'end_min': end}
                staff_timeline.append(open_task[wid])

    pending_closures = sorted((dict(c) for c in (timed_closures or [])), key=lambda c: float(c['at_min']))

    def apply_closure(c, t):
        """A road closes at time t: re-route a moving ambulance that would cross it, refresh legs."""
        name = road_events.label(c)
        nonlocal matrix_version
        road_events.add_closure(c)
        if out is not None:
            matrix_version += 1
            publish_routes(out / 'routing', stations, hospitals, pickup,
                           version=matrix_version, simulation_time_min=t,
                           reason='ROAD_CLOSED')
        log(t, 'ROAD_CLOSED', closure_id=c.get('id'), road=name)
        points = [(loc['lat'], loc['lon']) for loc in c['exclude_locations']]
        for aid in ambulance_ids:
            amb = fleet[aid]
            rec = amb['route']
            if amb['phase'] not in ('TO_HOSPITAL', 'RETURN') or rec is None:
                continue
            start, finish = float(rec['start_min']), float(rec['end_min'])
            if not start - EPS <= t < finish - EPS:
                continue
            coords = rec['coordinates']
            pos, j, minutes_in = position_on(rec, t)
            remaining = [pos] + [list(p) for p in coords[j:]]
            if not any(passes_near(remaining, p) for p in points):
                continue
            try:
                new = get_route(tuple(pos), tuple(coords[-1]), explain=True)
            except Exception as exc:  # e.g. the ambulance is on the closed edge itself
                log(t, 'REROUTE_FAILED', ambulance_id=aid, road=name, reason=str(exc)[:200])
                continue
            new_end = t + new['travel_minutes']
            delay = round(new_end - finish, 2)
            rec.update(end_min=t, coordinates=[list(p) for p in coords[:j]] + [pos], interrupted_by=name)
            if minutes_in is not None:
                rec['vertex_minutes'] = rec['vertex_minutes'][:j] + [round(minutes_in, 4)]
            keep = {k: rec[k] for k in ('purpose', 'ambulance_id', 'patient_id', 'hospital_id') if k in rec}
            amb['route'] = {**keep, **new, 'start_min': t, 'end_min': new_end,
                            'rerouted': True, 'reroute_reason': name, 'delay_min': delay}
            routes.append(amb['route'])
            amb['until'] = new_end
            log(t, 'AMBULANCE_REROUTED', ambulance_id=aid, road=name, delay_min=delay,
                patient_id=amb['patient'], hospital_id=amb['hospital'])
        changed = {}
        for hid, dest in dests.items():
            old = legs.get(hid)
            try:legs[hid] = (get_route(pickup, dest, explain=True), get_route(dest, pickup, explain=True))
            except Exception as exc:
                if space_capacity is None or old is not None:raise
                log(t,'HOSPITAL_ROUTE_UNAVAILABLE',hospital_id=hid,reason=type(exc).__name__)
                continue
            if old is None:
                log(t,'HOSPITAL_ROUTE_RESTORED',hospital_id=hid)
                continue
            d_to = legs[hid][0]['travel_minutes'] - old[0]['travel_minutes']
            d_back = legs[hid][1]['travel_minutes'] - old[1]['travel_minutes']
            if abs(d_to) > 0.01 or abs(d_back) > 0.01:
                changed[hid] = {'to_min': round(legs[hid][0]['travel_minutes'], 2),
                                'to_delta': round(d_to, 2), 'back_delta': round(d_back, 2)}
        if changed:
            # Event fields stay scalar: the Excel report writes one cell per field.
            summary_text = '; '.join(f"{h} to {v['to_min']} min ({v['to_delta']:+.2f}), back {v['back_delta']:+.2f}"
                                     for h, v in changed.items())
            log(t, 'TRAVEL_TIMES_UPDATED', road=name, hospitals=summary_text)

    t = 0.0
    while t < horizon - EPS:
        end = min(horizon, t + STEP)
        for uid,response in responses.items():
            if not response.get('dispatch_logged') and response['dispatch_min']<=t+EPS:
                log(response['dispatch_min'],'RESOURCE_DISPATCHED',unit_id=uid,
                    provider=response['provider'],resource_category=response['resource_category'],
                    request_min=response['request_min'],mobilization_delay_min=response['mobilization_delay_min'])
                response['dispatch_logged']=True
            if not response.get('arrival_logged') and response['arrival_min']<=t+EPS:
                log(t,'RESOURCE_AVAILABLE',unit_id=uid,physical_arrival_min=response['arrival_min'],
                    prepositioned=response['prepositioned'],provider=response['provider'],resource_category=response['resource_category'])
                response['arrival_logged']=True
        # Road closures that start now (user road blocks placed for a later minute).
        while pending_closures and float(pending_closures[0]['at_min']) <= t + EPS:
            apply_closure(pending_closures.pop(0), t)
        # Process all due task completions and ambulance transitions at the slot boundary.
        for wid, w in staff.items():
            if w['role']=='TRIAGING' and w['until']<=t+EPS:
                p=state[w['patient']]
                p.update(assessed=t,observed=p['true'],optimizer_known=p['true'],status='WAITING',due=t+15.0)
                assessments[p['id']]={'patient_id':p['id'],'personnel_id':wid,'triage':p['observed'],
                    'triage_start_min':triage_started[p['id']],'triage_complete_min':round(t,4)}
                log(t,'TRIAGE_COMPLETED',patient_id=p['id'],personnel_id=wid,observed_triage=p['observed'])
                log(t,'INITIAL_TRIAGE_VISIBLE',patient_id=p['id'],observed_triage=p['observed'])
                if p['observed']=='BLACK':p.update(status='EXPECTANT',disposition='EXPECTANT')
                w.update(role='AVAILABLE',patient=None)
            if w['role'] == 'REASSESSING' and w['until'] <= t + EPS:
                p = state[w['patient']]
                if p['status']!='REASSESSING':raise RuntimeError('Stale reassessment task')
                p['status']='WAITING'
                old = p['observed']
                p['observed'] = p['true']
                if observation_policy == "NORMAL" or t >= release_min:
                    p['optimizer_known'] = p['observed']
                p['reassessments'] += 1
                p['due'] = t + 15.0
                log(t, 'PATIENT_REASSESSED', patient_id=p['id'], personnel_id=wid, previous_observed_triage=old, observed_triage=p['observed'])
                w.update(role='AVAILABLE', patient=None)
                if p['observed'] == 'BLACK' and p['status'] == 'WAITING':
                    p.update(status='EXPECTANT', disposition='EXPECTANT')
                    log(t, 'EXPECTANT_DISPOSITION', patient_id=p['id'])
        for aid in ambulance_ids:
            amb = fleet[aid]
            if amb['phase'] == 'ON_SCENE' or amb['until'] > t + EPS:
                continue
            phase = amb['phase']
            pid, hid = amb['patient'], amb['hospital']
            if phase == 'BEFORE_ARRIVAL':
                amb['phase'] = 'ON_SCENE'
                log(t, 'AMBULANCE_ARRIVED', ambulance_id=aid)
            elif phase == 'LOADING':
                p = state[pid]
                p['status'] = 'IN_TRANSPORT'
                amb['phase'] = 'TO_HOSPITAL'
                amb['until'] = t + legs[hid][0]['travel_minutes']
                log(t, 'AMBULANCE_DEPARTED', ambulance_id=aid, patient_id=pid, hospital_id=hid)
                amb['route'] = {'purpose': 'MCI_TO_HOSPITAL', 'ambulance_id': aid, 'patient_id': pid, 'hospital_id': hid,
                                'start_min': t, 'end_min': amb['until'], **legs[hid][0]}
                routes.append(amb['route'])
            elif phase == 'TO_HOSPITAL':
                p = state[pid]
                bed_ledger.occupy(pid, hid, t)
                log(t, 'BED_OCCUPIED', patient_id=pid, hospital_id=hid)
                if space_capacity is not None:events[-1].update(space_type=p['space_type'],receiving_destination=p['receiving_destination'])
                p.update(status='DELIVERED', disposition='DELIVERED', arrival=t)
                assignments.append({'patient_id': pid, 'triage_at_assignment': p['observed'], 'hospital_id': hid, 'hospital_arrival_min': round(t, 4), 'ambulance_id': aid})
                if space_capacity is not None:assignments[-1].update(space_type=p['space_type'],receiving_destination=p['receiving_destination'],parent_hospital_id=hospital_parents[hid])
                log(t, 'PATIENT_DELIVERED', patient_id=pid, hospital_id=hid, ambulance_id=aid)
                amb['phase'] = 'TURNOVER'
                amb['route'] = None
                amb['until'] = t + float(config.get('hospital_turnover_minutes', 60))
            elif phase == 'TURNOVER':
                amb['phase'] = 'RETURN'
                amb['until'] = t + legs[hid][1]['travel_minutes']
                amb['route'] = {'purpose': 'HOSPITAL_TO_MCI', 'ambulance_id': aid, 'hospital_id': hid,
                                'start_min': t, 'end_min': amb['until'], **legs[hid][1]}
                routes.append(amb['route'])
                log(t, 'TURNOVER_COMPLETE', ambulance_id=aid)
            elif phase == 'RETURN':
                amb.update(phase='ON_SCENE', patient=None, hospital=None, route=None)
                release_crew(aid, t)
                log(t, 'AMBULANCE_RETURNED', ambulance_id=aid)
        update_command(t)
        # Release continuous stabilization before task reallocation.
        for w in staff.values():
            if w['role'] == 'STABILIZING':
                w.update(role='AVAILABLE', patient=None)
        # Reassess based on observed state, never hidden state.
        due = sorted((p for p in state.values() if p['status'] == 'WAITING' and p['due'] <= t + EPS), key=lambda p: (RANK[p['observed']], p['due'], p['id']))
        for p in due:
            free = sorted(wid for wid, w in staff.items() if w['role'] == 'AVAILABLE' and w['triage'] and w['arrival'] <= t + EPS)
            if not free:
                continue
            wid = free[0]
            staff[wid].update(role='REASSESSING', patient=p['id'], until=end)
            p['status']='REASSESSING'
            log(t, 'REASSESSMENT_STARTED', patient_id=p['id'], personnel_id=wid)
            p['due'] = float('inf')
        # Gurobi selects one patient/hospital at each ambulance availability event.
        if observation_policy == "DELAYED" and t >= release_min:
            for patient in state.values():
                if patient['observed'] is not None:
                    patient['optimizer_known'] = patient['observed']

        # Bed capacity comes only from the live ledger, never from hospitals.csv.
        # Evaluate each tick to release promptly even if every ambulance is busy.
        green_hold_inputs(t)
        # Each ambulance free at the CCP gets one Gurobi dispatch, in ambulance-id order; a patient or
        # bed taken by an earlier ambulance in the same step is no longer offered to the next one.
        for aid in ambulance_ids:
            if (fleet[aid]['phase'] != 'ON_SCENE' or commander is None
                or any(staff[wid]['role']!='AVAILABLE' or staff[wid]['arrival']>t+EPS for wid in crews[aid])):
                continue
            allowed_inputs,hold_info=green_hold_inputs(t)
            allowed_ids={p['id'] for p in allowed_inputs}
            candidates = [p for p in state.values()
                          if p['status'] == 'WAITING' and p['requires_transport']
                          and p['observed'] in ('RED', 'YELLOW', 'GREEN') and p['id'] in allowed_ids]

            if candidates:
                snapshot = optimizer_capacity()

                optimizer_inputs = [
                    {
                        'id': patient['id'],
                        'observed': patient['optimizer_known'],
                        'ready_min': patient['assessed']
                    }
                    for patient in candidates
                ]

                # Recompute from current communicated state and available typed
                # pools on EVERY availability check. Empty F would not construct
                # a MILP; avoid retaining duplicate 300-patient registries for it.
                if space_capacity is not None:
                    feasible,blocked=feasible_assignments(optimizer_inputs,snapshot,compatible,
                        {h:legs[h][0]['travel_minutes'] for h in legs})
                    if not feasible:
                        counts=Counter(reason for row in blocked for reason in row['reasons'])
                        check={'time_min':round(t,4),'ambulance_id':aid,'eligible_patient_count':len(optimizer_inputs),
                            'blocked_patient_count':len(blocked),'monitored_capacity_count':counts['MONITORED_CAPACITY'],
                            'non_monitored_capacity_count':counts['NON_MONITORED_CAPACITY'],
                            'designation_count':counts['HOSPITAL_DESIGNATION'],'route_count':counts['ROUTE_AVAILABILITY']}
                        no_dispatch_checks.append(check)
                        log(t,'NO_DISPATCH',reason='NO_FEASIBLE_PATIENT_HOSPITAL_SPACE',**{k:v for k,v in check.items() if k!='time_min'})
                        for row in blocked:
                            key=(row['patient_id'],row['optimizer_known_triage'],row['required_space_type'],tuple(row['reasons']))
                            if key not in no_dispatch_observations:
                                no_dispatch_observations[key]={**row,'first_seen_min':round(t,4),'last_seen_min':round(t,4),'observation_count':0}
                            record=no_dispatch_observations[key];record['last_seen_min']=round(t,4);record['observation_count']+=1
                        break

                patient_registry = build_optimizer_registry(t)

                registry_ids = {
                    p['patient_id']
                    for p in patient_registry
                }

                if registry_ids != set(state):
                    raise RuntimeError(
                        'Patient registry is incomplete'
                    )

                optimizer_patient_registry_history.append({
                    'decision_time_min': round(t, 4),
                    'patients': patient_registry
                })

                decision, decision_log = choose_dispatch(
                    optimizer_inputs, snapshot, compatible,
                    {hid: legs[hid][0]['travel_minutes'] for hid in legs},
                    aid, decision_time_min=t,
                    config={**{k:config[k] for k in ('hospital_assignment_policy','gurobi_mip_gap','gurobi_mip_gap_abs','gurobi_reporting_enabled')},
                            **{k:config[k] for k in ('dispatch_rule','dispatch_rule_seed') if k in config}},
                    last_hospital=last_hospital,
                    report_dir=(out / 'gurobi' / f'decision_{len(optimizer_decisions)+1:03d}') if out is not None else None,
                    **({'hospital_parent_ids':hospital_parents} if space_capacity is not None else {}))
                decision_log['available_beds_snapshot'] = snapshot.copy()
                decision_log['outbound_travel_snapshot']={h:legs[h][0]['travel_minutes'] for h in legs}
                if space_capacity is not None and decision is not None:
                    known=next(p['observed'] for p in optimizer_inputs if p['id']==decision['patient_id'])
                    decision['receiving_destination']=receiving_destination(hospital_by_id[decision['hospital_id']],known)
                    decision_log['receiving_destination']=decision['receiving_destination']
                if space_capacity is not None and out is not None and config.get('gurobi_reporting_enabled',True):
                    # Enrich this new run's native summary before large registry
                    # audit fields are added. Native solver logs remain untouched.
                    native_path=out/'gurobi'/f'decision_{len(optimizer_decisions)+1:03d}'/'decision_summary.json'
                    native_path.write_text(json.dumps(decision_log,indent=2),encoding='utf-8')
                decision_log.update(green_hold_enabled=config['green_hold_enabled'],
                                    green_hold_active=hold_info['active'],green_hold_reason=hold_info['reason'],
                                    known_untriaged_count=hold_info['known_untriaged_count'])
                decision_log['patient_registry'] = patient_registry
                decision_log['registry_patient_count'] = len(
                    patient_registry
                )
                decision_log['registry_unassessed_count'] = sum(
                    p['known_status'] == 'UNASSESSED'
                    for p in patient_registry
                )
                decision_log['observation_policy'] = observation_policy
                decision_log['optimizer_input_snapshot'] = {
                    p['id']: p['observed']
                    for p in optimizer_inputs
                }
                decision_log['ems_observed_snapshot'] = {
                    p['id']: p['observed']
                    for p in candidates
                }
                decision_log['true_triage_audit'] = {
                    p['id']: p['true']
                    for p in candidates
                }
                decision_log['reoptimization_reason'] = 'AMBULANCE_AVAILABLE'
                if decision is not None:
                    pid, hid = decision['patient_id'], decision['hospital_id']
                    p = state[pid]
                    # Commit the bed reservation BEFORE crew/ambulance mutation.
                    # A failed reservation cannot create a phantom assignment.
                    if space_capacity is None:bed_ledger.reserve(pid, hid, t)
                    else:
                        p['space_type']=decision['space_type']
                        p['receiving_destination']=decision['receiving_destination']
                        bed_ledger.reserve(pid,hid,t,decision['space_type'])
                    last_hospital = hospital_parents[hid] if space_capacity is not None else hid
                    log(t, 'BED_RESERVED', patient_id=pid, hospital_id=hid)
                    if space_capacity is not None:events[-1].update(space_type=decision['space_type'],receiving_destination=p['receiving_destination'])
                    for wid in crews[aid]:
                        w = staff[wid]
                        if w['role']!='AVAILABLE':raise RuntimeError('Cannot load an incomplete or busy crew')
                        w.update(role='TRANSPORT_RESERVED', patient=pid)
                        log(t, 'CREW_RESERVED', ambulance_id=aid,
                            personnel_id=wid, patient_id=pid)
                    p.update(status='LOADING', hospital=hid)
                    fleet[aid].update(phase='LOADING', patient=pid, hospital=hid,
                                      until=t + float(config.get('loading_minutes', 5)))
                    log(t, 'PATIENT_ASSIGNED', patient_id=pid, hospital_id=hid,
                        ambulance_id=aid,
                        observed_triage=p['observed'],
                        optimizer_known_triage=p['optimizer_known'],
                        optimizer='GUROBI')
                    if space_capacity is not None:
                        events[-1]['space_type']=decision['space_type']
                        events[-1]['receiving_destination']=p['receiving_destination']
                        decision_log['selected_space_type']=decision['space_type']
                        decision_log['receiving_destination']=p['receiving_destination']
                    decision_log.update(selected_patient_id=pid,
                                        selected_hospital_id=hid)
                optimizer_decisions.append(decision_log)
                if decision is None:
                    if space_capacity is not None:
                        log(t,'NO_DISPATCH',ambulance_id=aid,reason='NO_FEASIBLE_PATIENT_HOSPITAL_SPACE',
                            blocked_patient_count=len(decision_log.get('blocked_patients',[])))
                    break  # nothing feasible now; the next free ambulance would get the same answer
        # Assign only actual, arrived/free workers. Pending jobs are not tied to
        # a future departing crew; another worker can pick them up next boundary.
        ready=sorted((state[pid] for pid in pending_triage if state[pid]['ready']<=t+EPS),
                     key=lambda p:(p['ready'],p['id']))
        free=sorted(wid for wid,w in staff.items() if w['role']=='AVAILABLE' and w['triage'] and w['arrival']<=t+EPS)
        for wid,p in zip(free,ready):
            pending_triage.remove(p['id'])
            staff[wid].update(role='TRIAGING',patient=p['id'],until=t+triage_minutes)
            triage_started[p['id']]=round(t,4)
            log(t,'TRIAGE_STARTED',patient_id=p['id'],personnel_id=wid)
        # Allocate remaining personnel to stabilization.
        covered = set()
        for p in sorted((p for p in state.values() if p['status'] == 'WAITING'), key=lambda p: (RANK[p['observed']], p['id'])):
            free = sorted(wid for wid, w in staff.items() if w['role'] == 'AVAILABLE' and w['stabilize'] and w['arrival'] <= t + EPS)
            if free:
                wid = free[0]
                staff[wid].update(role='STABILIZING', patient=p['id'])
                covered.add(p['id'])
        # Check task exclusivity before advancing the state.
        assignments_by_worker = Counter(wid for wid, w in staff.items() if w['role'] in ('TRIAGING','COMMAND','REASSESSING', 'STABILIZING', 'TRANSPORT_RESERVED'))
        if any(n > 1 for n in assignments_by_worker.values()):
            conflicts.append(f'Duplicate worker task at {t}')
        for aid in ambulance_ids:
            if (fleet[aid]['phase'] in ('LOADING', 'TO_HOSPITAL', 'TURNOVER', 'RETURN')
                    and any(staff[wid]['role'] != 'TRANSPORT_RESERVED' for wid in crews[aid])):
                conflicts.append(f'Crew availability violation for {aid} at {t}')
        track(t, end)
        for p in state.values():
            advance(p, t, end, p['id'] in covered)
        t = end
    for p in state.values():
        if p['status'] == 'WAITING' and p['observed'] == 'BLACK':
            p.update(status='EXPECTANT', disposition='EXPECTANT')
    conflicts.extend(bed_ledger.validate())
    personnel_validation=audit_personnel({'staff_timeline':staff_timeline},
                                         {uid:r['arrival_min'] for uid,r in responses.items()})
    if personnel_validation['status']!='PASS':
        conflicts.append(f"Personnel feasibility: {personnel_validation['overlapping_task_pairs']} overlaps; {len(personnel_validation['tasks_before_arrival'])} pre-arrival tasks")
    triage_complete=len(assessments)==len(state)
    actual_triage={'scenario':scenario.name,'inventory_selection':inventory,
        'run_id':out.name+'_actual_triage' if out else 'UNSAVED_ACTUAL_TRIAGE',
        'mode':'AMBULANCE_PLUS_FIRE' if any(units[u]['unit_type']=='FIRE_EMS' for u in selected_units) else 'AMBULANCE_ONLY',
        'status':'COMPLETED' if triage_complete else 'PARTIAL','units':sorted(selected_units),
        'unit_arrivals_min':{uid:r['arrival_min'] for uid,r in responses.items()},
        'incident_commander':commander,'command_history':command_history,
        'command_transfers':sum(r['action']=='TRANSFERRED' for r in command_history),
        'patients_total':len(state),'patients_assessed':len(assessments),
        'triage_duration_seconds':triage_minutes*60,
        'triage_completion_min':max((a['triage_complete_min'] for a in assessments.values()),default=None) if triage_complete else None,
        'assessments':sorted(assessments.values(),key=lambda a:(a['triage_complete_min'],a['patient_id'])),
        'events':[e for e in events if e['event'].startswith(('TRIAGE_','INCIDENT_COMMAND','INITIAL_TRIAGE'))],
        'validation':{'status':personnel_validation['status'],'issues':[] if personnel_validation['status']=='PASS' else ['Personnel task conflict']},
        'execution_source':'SHARED_PERSONNEL_INTEGRATED_SCHEDULER'}
    actual_triage['routes']=[{'unit_id':uid,'purpose':'STATION_TO_MCI','start_min':r['dispatch_min'],
                              'end_min':r['arrival_min'],**r['route']} for uid,r in responses.items()]
    delivered = [p for p in state.values() if p['status'] == 'DELIVERED']
    remaining = [p for p in state.values() if p['requires_transport'] and p['status'] not in ('DELIVERED', 'EXPECTANT')]
    summary = {'scenario': scenario.name, 'mode': actual_triage['mode'], 'horizon_min': horizon,
               'patients_total': len(state), 'delivered': len(delivered),
               'expectant': sum(p['disposition'] == 'EXPECTANT' for p in state.values()),
               'deceased': 0, 'deceased_note': 'No explicit death process modeled',
               'still_awaiting_or_in_transport': len(remaining),
               'observed_makespan_min': round(max((p['arrival'] for p in delivered), default=0), 4),
               'completed_incident': not remaining and all(a['phase'] not in ('LOADING', 'TO_HOSPITAL') for a in fleet.values()),
               'ambulances': ', '.join(ambulance_ids),  # text: the Excel report writes one cell per field
               'transport_policy': 'Gurobi rolling single-dispatch MILP, one decision per free ambulance '
                                   'in ambulance-id order; not full-horizon optimal',
               'validation': {'status': 'PASS' if not conflicts else 'FAIL', 'issues': conflicts}}
    summary['optimizer_observation_policy'] = observation_policy
    routing=route_replay.info()
    summary['routing_mode']=routing['routing_mode']
    if routing['routing_mode']=='REPLAY':
        summary['route_replay_file']=Path(routing['route_replay_file']).name
        summary['route_replay_sha256']=routing['route_replay_sha256']
    summary['green_hold_enabled']=config['green_hold_enabled']
    summary['green_hold_activations']=green_hold_state['activations']
    summary['green_hold_releases']=green_hold_state['releases']
    summary['green_hold_active_at_horizon']=green_hold_state['active']
    summary['green_hold_final_reason']=green_hold_state['reason']
    summary['operational_policy_version']='sequential_shared_personnel_v1'
    summary['personnel_schedule_mode']='SHARED_ACTUAL_AVAILABILITY'
    summary['initial_triage_complete']=triage_complete
    summary['initial_triage_completion_min']=actual_triage['triage_completion_min']
    summary['personnel_validation_status']=personnel_validation['status']
    summary['optimizer_observation_release_min'] = release_min
    result = {'summary': summary, 'patients': [{k: p[k] for k in ('id', 'initial', 'true', 'observed', 'status', 'disposition', 'arrival', 'hospital', 'care_min', 'reassessments', 'transition_count')} for p in state.values()],
              'assignments': assignments, 'events': sorted(events, key=lambda x: x['time_min']), 'routes': routes,
              'optimizer_decisions': optimizer_decisions,
              'staff_timeline': [{**r, 'start_min': round(r['start_min'], 4), 'end_min': round(r['end_min'], 4)}
                                 for r in staff_timeline],
              'optimizer_patient_registry_history':
                  optimizer_patient_registry_history,
              'hospital_capacity_timeline': bed_ledger.timeline,
              'hospital_capacity_final': bed_ledger.snapshot(),
              'hospital_capacity_for_optimizer': optimizer_capacity()}
    if space_capacity is not None:
        result['hospital_capacity_by_space_timeline']=bed_ledger.space_timeline
        result['hospital_capacity_by_space_final']=bed_ledger.snapshot_by_space()
        for row in [*result['hospital_capacity_by_space_timeline'],*result['hospital_capacity_by_space_final']]:
            row['parent_hospital_id']=hospital_parents[row['hospital_id']]
        result['dispatch_blockages']=[{'time_min':d['decision_time_min'],'ambulance_id':d['ambulance_id'],
            **p,'reasons':';'.join(p['reasons'])} for d in optimizer_decisions for p in d.get('blocked_patients',[])]
        waiting=[{'id':p['id'],'observed':p['optimizer_known']} for p in state.values()
                 if p['status'] in ('WAITING','REASSESSING') and p['requires_transport']]
        result['unserved_capacity_reasons_at_horizon']=feasible_assignments(waiting,optimizer_capacity(),compatible,
            {h:leg[0]['travel_minutes'] for h,leg in legs.items()})[1]
        result['unserved_patients_at_horizon']=[{'patient_id':p['id'],'status':p['status'],
            'clinical_disposition':p['disposition'],'optimizer_known_triage':p['optimizer_known']}
            for p in state.values() if p['requires_transport'] and p['status'] not in ('DELIVERED','EXPECTANT')]
        for row in result['patients']:
            row['space_type']=state[row['id']].get('space_type')
            row['parent_hospital_id']=hospital_parents.get(row['hospital'])
            row['receiving_destination']=state[row['id']].get('receiving_destination')
        result['no_dispatch_checks']=no_dispatch_checks
        result['no_dispatch_observations']=list(no_dispatch_observations.values())
        result['no_dispatch_observation_semantics']='First/last observed checks and sample counts; not continuous blocked durations.'
        summary['capacity_method']=config['capacity_method']
    result.update(triage_results=actual_triage,command_history=command_history,
        personnel_validation=personnel_validation,
        resource_response_timeline=[{k:v for k,v in r.items() if k not in ('route','dispatch_logged','arrival_logged')}
                                    for r in responses.values()])
    utilization=[]
    for aid in ambulance_ids:
        intervals=[r for r in staff_timeline if r['personnel_id']==crews[aid][0] and r['role']=='TRANSPORT_RESERVED']
        busy=sum(r['end_min']-r['start_min'] for r in intervals)
        available=max(0,horizon-STEP*math.ceil(responses[aid]['arrival_min']/STEP-EPS))
        utilization.append({'ambulance_id':aid,'provider':units[aid].get('provider',''),
            'resource_category':units[aid].get('resource_category',''),'arrival_min':responses[aid]['arrival_min'],
            'on_scene_or_cycle_minutes':available,'transport_cycle_busy_minutes':round(busy,6),
            'transport_cycle_utilization':busy/available if available else 0,
            'deliveries':sum(a['ambulance_id']==aid for a in assignments),'final_phase':fleet[aid]['phase']})
    result['ambulance_utilization']=utilization
    result['ambulance_final_state']=fleet
    if save:
        (out/'triage_results.json').write_text(json.dumps(actual_triage,indent=2),encoding='utf-8')
        (out/'personnel_validation.json').write_text(json.dumps(personnel_validation,indent=2),encoding='utf-8')
        (out/'ambulance_utilization.json').write_text(json.dumps(utilization,indent=2),encoding='utf-8')
        if config.get('gurobi_reporting_enabled', True):
            fields = ['decision_time_min','ambulance_id','optimizer_status','selected_patient_id','selected_hospital_id','solve_time_ms','solver_runtime_sec','mip_gap_configured','mip_gap_abs_configured','hospital_assignment_policy','last_hospital','fair_pairs_excluded','fair_repeat_exception']
            if space_capacity is not None:fields.extend(['selected_space_type','selected_parent_hospital_id','objective_values'])
            with (out / 'gurobi' / 'gurobi_summary.csv').open('w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
                writer.writeheader()
                writer.writerows(({**d,'objective_values':json.dumps(d.get('objective_values'))} for d in optimizer_decisions)
                                 if space_capacity is not None else optimizer_decisions)
        (out / 'integrated_results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        from reporting.integrated_report import generate
        generate(out, result)
        print('Saved:', out)
    print('Validation:', summary['validation']['status'])
    print('Delivered:', summary['delivered'], '| Expectant:', summary['expectant'], '| Remaining:', summary['still_awaiting_or_in_transport'])
    print('Observed delivery makespan:', summary['observed_makespan_min'])
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scenario', default='data/scenarios/camden_yards_dynamic')
    ap.add_argument('--triage-results', help='Optional legacy preview; assessment and command times are not execution facts')
    ap.add_argument('--horizon', type=float, default=240)
    args = ap.parse_args()
    run(args.scenario, args.triage_results, args.horizon)


if __name__ == '__main__':
    main()
