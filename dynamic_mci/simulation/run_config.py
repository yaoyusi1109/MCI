"""Shared configuration and deterministic inventory selection for dynamic runs."""
import csv
import json
import math
import shutil
from pathlib import Path
from simulation.patient_progression import validate_stage_intervals, validate_randomization
from simulation.resource_response import yes
from simulation.treatment_spaces import LEGACY,ED,fraction

BASE = Path(__file__).resolve().parents[1]
DEFAULTS = dict(optimization_mode='SEQUENTIAL_DISPATCH', gurobi_mip_gap=0.0,
                gurobi_mip_gap_abs=0.0, gurobi_reporting_enabled=True,
                hospital_assignment_policy='NORMAL', patient_count=None,
                ambulance_count=None, green_hold_enabled=True,prepositioned_ambulance_count=None,
                capacity_method=LEGACY,mci_availability_fraction=0.29,
                routing_mode='VALHALLA',route_replay_file=None)

# Ignore retired controls when replaying old input snapshots; never rewrite them.
RETIRED_SETTINGS=('planning_horizon_min','reoptimization_interval_min','reoptimize_on_state_change')


def read_rows(path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def load_config(scenario):
    config = DEFAULTS.copy()
    for path in (BASE / 'config/model_defaults.json', Path(scenario) / 'config.json'):
        if path.exists():
            config.update(json.loads(path.read_text(encoding='utf-8-sig')))
    for key in RETIRED_SETTINGS:
        config.pop(key,None)
    for key in ('patient_count', 'ambulance_count'):
        n = config[key]
        if n is not None and (type(n) is not int or n < 1):
            raise ValueError(f'{key} must be a positive integer or null')
    for key in ('gurobi_mip_gap', 'gurobi_mip_gap_abs'):
        n = config[key]
        if type(n) not in (int, float) or not math.isfinite(n) or n < 0:
            raise ValueError(f'Invalid {key}')
    if type(config['gurobi_reporting_enabled']) is not bool:
        raise ValueError('gurobi_reporting_enabled must be boolean')
    if type(config['green_hold_enabled']) is not bool:
        raise ValueError('green_hold_enabled must be boolean')
    n=config['prepositioned_ambulance_count']
    if n is not None and (type(n) is not int or n<0):
        raise ValueError('prepositioned_ambulance_count must be nonnegative or null')
    for key in ('resource_request_times_min','resource_mobilization_delays_min',
                'resource_request_overrides_min','mobilization_delay_overrides_min'):
        mapping=config.get(key,{})
        if not isinstance(mapping,dict) or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in mapping.values()):
            raise ValueError(f'Invalid {key}')
    if config['hospital_assignment_policy'] not in ('NORMAL', 'FAIR'):
        raise ValueError('Invalid hospital_assignment_policy')
    if config['capacity_method'] not in (LEGACY,ED):raise ValueError('Invalid capacity_method')
    fraction(config['mci_availability_fraction'])
    overrides=config.get('hospital_availability_fractions',{})
    if not isinstance(overrides,dict):raise ValueError('Invalid hospital_availability_fractions')
    for value in overrides.values():fraction(value)
    if config['routing_mode'] not in ('VALHALLA','REPLAY'):
        raise ValueError('routing_mode must be VALHALLA or REPLAY')
    if config['routing_mode']=='REPLAY' and not config.get('route_replay_file'):
        raise ValueError('REPLAY routing requires route_replay_file')
    if config['optimization_mode'] != 'SEQUENTIAL_DISPATCH':
        raise ValueError('Only SEQUENTIAL_DISPATCH is implemented in this checkpoint')
    # Optional rule-based baseline (simulation/gurobi_dispatch.py); absent means GUROBI.
    if config.get('dispatch_rule','GUROBI') not in ('GUROBI','FCFS','PRIORITY_RANDOM_HOSPITAL'):
        raise ValueError('dispatch_rule must be GUROBI, FCFS or PRIORITY_RANDOM_HOSPITAL')
    if 'dispatch_rule_seed' in config and type(config['dispatch_rule_seed']) is not int:
        raise ValueError('dispatch_rule_seed must be an integer')
    validate_stage_intervals(config.get('deterioration_minutes_by_triage'))
    validate_randomization(config.get('deterioration_randomization'))
    return config


def select_inventory(scenario, config):
    scenario = Path(scenario)
    patients = read_rows(scenario / 'patients.csv')
    ambulances = read_rows(scenario / 'ambulances.csv')
    units = read_rows(scenario / 'response_units.csv')
    people = read_rows(scenario / 'ems_personnel.csv')
    dynamics = read_rows(scenario / 'patient_dynamics.csv')
    for records, key in ((patients,'patient_id'), (ambulances,'ambulance_id'), (units,'unit_id'), (people,'personnel_id'), (dynamics,'patient_id')):
        ids = [r[key] for r in records]
        if len(ids) != len(set(ids)):
            raise ValueError(f'Duplicate {key}')
    p = patients[:config['patient_count']]
    event=[r for r in ambulances if yes(r.get('prepositioned',False))]
    others=[r for r in ambulances if not yes(r.get('prepositioned',False))]
    event_count=config.get('prepositioned_ambulance_count')
    if event_count is not None and event_count>len(event):
        raise ValueError('Requested event standby exceeds available inventory')
    retained=event if event_count is None else event[:event_count]
    n=config['ambulance_count']
    if n is not None and n<len(retained):
        raise ValueError('Requested ambulance count includes standby; explicitly reduce prepositioned_ambulance_count first')
    ordered=retained+others if event else ambulances
    a=ordered[:n]
    pids = {r['patient_id'] for r in p}
    aids = {r['ambulance_id'] for r in a}
    u = [r for r in units if r['unit_type'].upper() != 'AMBULANCE' or r['unit_id'] in aids]
    if {r['unit_id'] for r in u if r['unit_type'].upper() == 'AMBULANCE'} != aids:
        raise ValueError('Selected ambulance inventory does not match response_units.csv')
    uids = {r['unit_id'] for r in u}
    d = [r for r in dynamics if r['patient_id'] in pids]
    if {r['patient_id'] for r in d} != pids:
        raise ValueError('Missing selected patient dynamics')
    selected = {'patients.csv':p, 'ambulances.csv':a, 'response_units.csv':u,
                'ems_personnel.csv':[r for r in people if r['unit_id'] in uids], 'patient_dynamics.csv':d}
    meta = dict(patients_requested=config['patient_count'], patients_available=len(patients), patients_selected=len(p),
                ambulances_requested=config['ambulance_count'], ambulances_available=len(ambulances), ambulances_selected=len(a),
                patient_ids=[r['patient_id'] for r in p], ambulance_ids=[r['ambulance_id'] for r in a], selection_policy='FIRST_N')
    if event:
        from collections import Counter
        meta.update(selection_policy='FIRST_N_WITH_PREPOSITIONED_PREFIX',
            ambulances_eligible_after_composition_filter=len(ordered),
            prepositioned_ambulances_selected=sum(yes(r.get('prepositioned',False)) for r in a),
            ambulances_by_category=dict(Counter(r.get('resource_category','UNSPECIFIED') for r in a)),
            ambulances_by_provider=dict(Counter(r.get('provider','UNSPECIFIED') for r in a)))
    return selected, meta


def save_inputs(scenario, out, config, selected, meta):
    out = Path(out)
    snapshot = out / 'scenario_snapshot'
    shutil.copytree(scenario, snapshot)
    for name, records in selected.items():
        with (Path(scenario)/name).open(encoding='utf-8-sig', newline='') as f:
            fields = next(csv.reader(f))
        with (snapshot/name).open('w', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader(); writer.writerows(records)
    for name, value in [('resolved_config.json', config), ('inventory_selection.json', meta)]:
        (out/name).write_text(json.dumps(value, indent=2), encoding='utf-8')
    (snapshot/'config.json').write_text(json.dumps(config, indent=2), encoding='utf-8')
