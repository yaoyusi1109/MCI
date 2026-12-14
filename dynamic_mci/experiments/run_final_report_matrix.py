"""Final-report experiment matrix: NORMAL/FAIR pairs over capacity, fleet, timing and robustness.

Every run:
1. copies camden_yards_dynamic to an isolated scenario under outputs/final_report_controls/;
2. recomputes ED capacity for its availability fraction (experiments.hospital_capacity.calculate);
3. writes its resolved configuration (routing_mode REPLAY, so no live Valhalla is needed);
4. records a preflight with input hashes, code hashes and the audit expectations for this run;
5. runs a fresh independent triage preview, then the integrated simulation (run_scenario.execute);
6. runs the independent ED audit (reporting.ed_experiment_audit) with this run's expectations;
7. publishes a screened copy (reporting.publish_results) under the chosen results root.

The source scenario, global defaults and the Gurobi formulation are never modified.
Existing outputs are never overwritten: every run gets a fresh run ID.

From dynamic_mci:
    python -B -m experiments.run_final_report_matrix --list
    python -B -m experiments.run_final_report_matrix --run all
    python -B -m experiments.run_final_report_matrix --run 'E1_*' --results-root PATH
"""
import argparse
import contextlib
from datetime import datetime, timezone
import fnmatch
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
import traceback
from uuid import uuid4

from experiments.run_scenario import BASE, execute, hashes
from experiments.hospital_capacity import calculate
from simulation.run_config import load_config, select_inventory, read_rows
from simulation.treatment_spaces import capacity_inputs

SOURCE = BASE / 'data/scenarios/camden_yards_dynamic'
SOURCE_1000 = BASE / 'data/scenarios/camden_yards_dynamic_1000'  # experiments/build_cohort_1000.py
SOURCE_FAIR_CONTRAST = BASE / 'data/scenarios/camden_yards_fair_contrast'  # experiments/build_fair_contrast.py
# experiments/build_green_hold_cohorts.py; value: (source folder, run-key prefix)
GREEN_HOLD_COHORTS = {'green_only': (BASE / 'data/scenarios/camden_yards_green_only', 'go_'),
                      'green_late_red': (BASE / 'data/scenarios/camden_yards_green_late_red', 'glr_')}
SOURCE_DISTANCE_EDGE = BASE / 'data/scenarios/simulate_camden_yards_distance_edge'  # experiments/build_distance_edge.py


def source_for(setting):
    """The 300-patient active scenario, or its separate 1,000-patient extension."""
    if setting.get('cohort') == 'fair_contrast':
        return SOURCE_FAIR_CONTRAST
    if setting.get('cohort') in GREEN_HOLD_COHORTS:
        return GREEN_HOLD_COHORTS[setting['cohort']][0]
    if setting.get('cohort') == 'triage_mix':
        return BASE / f"data/scenarios/simulate_camden_yards_triage_mix/{setting['mix']}_P{setting['patients']}_r{setting['replicate']}"
    if setting.get('cohort') in SINGLE_TRIAGE:
        return BASE / f"data/scenarios/simulate_camden_yards_{setting['cohort']}"
    if setting.get('distance') is not None:
        return SOURCE_DISTANCE_EDGE
    return SOURCE if setting['patients'] <= 300 else SOURCE_1000
ROUTE_CACHE = 'data/route_cache/camden_yards_valhalla_routes.json'


def route_file(setting):
    """E8 replays a synthetic, time-scaled copy of the recorded cache; every other run the cache."""
    if setting.get('distance') is not None:
        return f"data/route_cache/simulate_distance_edge/{setting['distance']}.json"
    return ROUTE_CACHE
DEFAULT_RESULTS = BASE / 'results/final_report_experiments'
CONTROLS = BASE / 'outputs/final_report_controls'
POLICIES = ('NORMAL', 'FAIR')
BASELINE = {'fraction': 0.29, 'ambulances': 49, 'request_min': 0, 'green_hold': True,
            'observation': 'NORMAL', 'patients': 300, 'deterioration_scale': 1.0}
STAGE_COLUMNS = ('minutes_per_deterioration', 'green_to_yellow_minutes', 'yellow_to_red_minutes',
                 'red_to_black_minutes')
DRAW_FILES = ('patients.csv', 'patient_dynamics.csv', 'patient_generation.json',
              'deterioration_randomization.json')


# E1c: heterogeneous per-hospital availability. Total available ED spaces (both pools, all 14
# hospitals) is set to a ratio of the transport need (patients requiring transport); the split
# across hospitals is either uniform (one fraction everywhere) or random. Random draw k uses the
# same hospital weights at every ratio, so levels are paired. Never above published spaces.
BED_SIGMA = 1.0  # lognormal spread of hospital weights


def bed_weights(hospital_ids, draw):
    import random
    rng = random.Random(f'E1c-bed-draw-{draw}')
    return {h: 1.0 if draw == 0 else rng.lognormvariate(0.0, BED_SIGMA) for h in hospital_ids}


def bed_fractions(hospitals, target, draw):
    """Per-hospital fractions (4 decimals, capped at 1) whose floored totals are closest to target."""
    from decimal import Decimal, ROUND_FLOOR
    from simulation.treatment_spaces import estimate
    weights = bed_weights([h['hospital_id'] for h in hospitals], draw)

    def build(c):
        out = {}
        for h in hospitals:
            f = min(Decimal(1), (Decimal(repr(c * weights[h['hospital_id']]))).quantize(Decimal('0.0001'), rounding=ROUND_FLOOR))
            out[h['hospital_id']] = f
        total = sum(estimate(h['ed_monitored_spaces'], out[h['hospital_id']])
                    + estimate(h['ed_non_monitored_spaces'], out[h['hospital_id']]) for h in hospitals)
        return out, total
    lo, hi = 0.0, 1.0 / min(weights.values())
    for _ in range(80):
        mid = (lo + hi) / 2
        if build(mid)[1] < target:
            lo = mid
        else:
            hi = mid
    best = min((build(lo), build(hi)), key=lambda x: (abs(x[1] - target), x[1]))
    return {h: str(f) for h, f in best[0].items()}, best[1]


# E7: very uneven monitored (RED/YELLOW) space among the four trauma-eligible services, urgent-only
# cohort. Every profile holds 84 spaces (1.2 x the 70 patients) so total beds never bind; only
# where they sit changes. Drive times from the MCI: H001 4.2, H002 12.1, H006 17.7, H003 19.2 min.
# Other hospitals keep the setting's fraction (they cannot take RED/YELLOW).
BED_SPLITS = {
    'even': {'H001': 21, 'H002': 21, 'H006': 21, 'H003': 21},
    'near': {'H001': 72, 'H002': 4, 'H006': 4, 'H003': 4},    # nearest holds 86%
    'twonear': {'H001': 40, 'H002': 40, 'H006': 2, 'H003': 2},  # two closest split it
    'far': {'H001': 4, 'H002': 4, 'H006': 4, 'H003': 72},     # farthest holds 86%
}


def split_fractions(hospitals, counts, column='ed_monitored_spaces'):
    """Smallest 4-decimal fraction per hospital whose floored pool (column) equals the count."""
    from decimal import Decimal, ROUND_CEILING
    from simulation.treatment_spaces import estimate
    spaces = {h['hospital_id']: h[column] for h in hospitals}
    out = {}
    for hid, n in counts.items():
        f = min(Decimal(1), (Decimal(n) / Decimal(spaces[hid])).quantize(Decimal('0.0001'), rounding=ROUND_CEILING))
        assert estimate(spaces[hid], f) == n, (hid, n, f)
        out[hid] = str(f)
    return out


# E9: single-triage cohorts (experiments/build_simulate_single_triage.py), 60 patients, 12 ambulances.
# The compatible pool (monitored spaces at RED/YELLOW-eligible services, or non-monitored spaces at
# GREEN-eligible EDs) is set to pool_ratio x 60, split across eligible hospitals in proportion to
# their published spaces (largest remainder). Below 1: beds bind; above 1: ambulances bind.
SINGLE_TRIAGE = {'all_red': 'RED', 'all_yellow': 'YELLOW', 'all_green': 'GREEN'}
E14_SETTINGS = [dict(fraction=f, ambulances=n) for f in (0.29, 0.60) for n in (12, 49)] + [
    dict(cohort='fair_contrast', patients=70, fraction=1.0, ambulances=12, bed_split='near'),
    dict(cohort='green_late_red', patients=200, fraction=1.0, ambulances=12)]


def pool_counts(hospitals, triage, target):
    from simulation.treatment_spaces import designation_allowed
    column = 'ed_non_monitored_spaces' if triage == 'GREEN' else 'ed_monitored_spaces'
    eligible = {h['hospital_id']: int(h[column]) for h in hospitals
                if designation_allowed(triage, h) and int(h[column]) > 0}
    total = sum(eligible.values())
    assert target <= total, (triage, target, total)
    raw = {h: target * n / total for h, n in eligible.items()}
    counts = {h: int(v) for h, v in raw.items()}
    for h in sorted(raw, key=lambda h: (-(raw[h] - counts[h]), h))[:target - sum(counts.values())]:
        counts[h] += 1
    assert sum(counts.values()) == target
    return counts, column


def setting_key(s):
    if s.get('cohort') == 'triage_mix':
        lead = f"mix{s['mix']}_r{s['replicate']}"
    elif s.get('pool_ratio') is not None:
        lead = f"{s['cohort'].replace('_', '')}_pool{int(round(s['pool_ratio'] * 100)):03d}"
    elif s.get('bed_split') is not None:
        lead = f"split{s['bed_split']}"
    elif s.get('bed_ratio') is not None:
        draw = 'uniform' if s['bed_draw'] == 0 else f"r{s['bed_draw']}"
        lead = f"beds{int(round(s['bed_ratio'] * 100)):03d}_{draw}"
    else:
        lead = f"frac{int(round(s['fraction'] * 100)):03d}"
    if s.get('cohort') == 'fair_contrast':
        lead = 'fc_' + lead
    elif s.get('cohort') in GREEN_HOLD_COHORTS:
        lead = GREEN_HOLD_COHORTS[s['cohort']][1] + lead
    if s.get('distance') is not None:
        lead = f"dist{s['distance'].replace('_', '')}_" + lead
    parts = [lead, f"N{s['ambulances']:02d}",
             f"req{s['request_min']:02d}", f"P{s['patients']}"]
    if not s['green_hold']:
        parts.append('greenhold_off')
    if s['observation'] != 'NORMAL':
        parts.append(s['observation'].lower())
    if s.get('rule') is not None:  # E14 rule baseline (no optimizer)
        parts.append({'FCFS': 'rule_fcfs', 'PRIORITY_RANDOM_HOSPITAL': 'rule_randhosp'}[s['rule']]
                     + (f"_s{s['rule_seed']}" if s.get('rule_seed') is not None else ''))
    if s.get('release_min') not in (None, 120):  # E12: DELAYED release time other than the code default
        parts.append(f"rel{int(s['release_min'])}")
    scale = s.get('deterioration_scale', 1.0)  # runs before E5 have no scale: x1
    if scale != 1.0:
        parts.append(f"det{int(round(scale * 100)):03d}")
    return '_'.join(parts)


def matrix():
    """Settings per experiment. A setting shared by experiments is run once and reused."""
    def s(**changes):
        return {**BASELINE, **changes}
    experiments = {
        'E1_capacity': [s(fraction=f) for f in (0.15, 0.29, 0.45, 0.60)],
        'E2_ambulances': [s(fraction=f, ambulances=n) for f in (0.29, 0.60) for n in (2, 6, 12, 24, 49)],
        'E2_timing': [s(fraction=f, request_min=r) for f in (0.29, 0.60) for r in (0, 15, 30)],
        'E4_robustness': [s(), s(green_hold=False), s(observation='DELAYED'), s(patients=100), s(patients=1000)],
        # x1 rows are the existing runs; only x0.5 and x2 are new.
        # Draw 0 is the uniform split with the same total; draws 1-3 are random splits.
        'E1c_bed_distribution': [s(bed_ratio=r, bed_draw=d) for r in (0.75, 1.0, 1.5) for d in (0, 1, 2, 3)],
        # Urgent-only 70-patient cohort (25 RED, 45 YELLOW). Beds ample at 1.0, so ambulance time
        # binds and FAIR's alternation costs travel; 0.29 is the bed-limited control.
        'E6_fair_contrast': [s(cohort='fair_contrast', patients=70, fraction=f, ambulances=n)
                             for f, n in ((1.0, 6), (1.0, 12), (1.0, 24), (0.29, 12))],
        'E7_fair_uneven_beds': [s(cohort='fair_contrast', patients=70, fraction=1.0, ambulances=n, bed_split=b)
                                for b in BED_SPLITS for n in (6, 12, 24)],
        # E8: synthetic hospital travel times on the active scenario (experiments/build_distance_edge.py).
        'E8_distance_edge': [s(distance=d, ambulances=n)
                             for d in ('real', 'compressed', 'stretched', 'equal', 'inverted', 'trauma_far')
                             for n in (49, 12)],
        'E9_single_triage': [s(cohort=c, patients=60, fraction=1.0, ambulances=12, pool_ratio=r)
                             for c in SINGLE_TRIAGE for r in (0.5, 1.0, 2.0)],
        # GREEN hold on vs off where it can bind: 200 GREEN only (cost), or 190 GREEN with the
        # 10 RED patients triaged last (intended benefit). All published beds, so beds never bind.
        'E10_green_hold': [s(cohort=c, patients=200, fraction=1.0, ambulances=n, green_hold=h)
                           for c in GREEN_HOLD_COHORTS for n in (6, 12, 24, 49) for h in (True, False)],
        # E11: only the RED/YELLOW/GREEN mix changes (experiments/build_simulate_triage_mix.py). Same
        # beds everywhere (fraction 0.075 = 30 usable spaces), 12 ambulances; N = 15/30/60 is half, equal
        # to and double the usable beds; 5 replicate patient samples per cell (common random numbers).
        'E11_triage_mix': [s(cohort='triage_mix', mix=m, patients=n, replicate=k, fraction=0.075, ambulances=12)
                           for m in ('red', 'yellow', 'green', 'real', 'thirds') for n in (15, 30, 60)
                           for k in range(1, 6)],
        # E12: DELAYED observation where it can matter (beds 0.60, fewer ambulances); release at 120
        # (code default) or 240 min. NORMAL-observation rows reuse the E2 runs.
        'E12_delayed_observation': [s(fraction=0.60, ambulances=n, observation=o, release_min=r)
                                    for n in (12, 24, 49)
                                    for o, r in (('NORMAL', None), ('DELAYED', 120), ('DELAYED', 240))],
        # E13: severe understaffing with the 'no delivery until all assessed' rule: E10's 200-GREEN cohort
        # (the GREEN hold then holds every patient) at 2 ambulances, hold on vs off.
        'E13_understaff_hold': [s(cohort='green_only', patients=200, fraction=1.0, ambulances=2, green_hold=h)
                                for h in (True, False)],
        # E14: rule baselines without the optimizer, NORMAL only. FCFS ignores triage; random-hospital
        # keeps the patient priority but ignores distance (3 seeds). Reference rows (no rule) reuse the
        # existing optimizer runs of E2, E7 and E10.
        'E14_rule_baselines': [s(rule=r, rule_seed=k, **b) for b in E14_SETTINGS
                               for r, k in (('FCFS', None), ('PRIORITY_RANDOM_HOSPITAL', 1),
                                            ('PRIORITY_RANDOM_HOSPITAL', 2), ('PRIORITY_RANDOM_HOSPITAL', 3))]
                              + [s(**b) for b in E14_SETTINGS],
        'E5_deterioration': [s(fraction=f, ambulances=n, deterioration_scale=d)
                             for f, n in ((0.29, 49), (0.60, 49), (0.60, 24)) for d in (0.5, 1.0, 2.0)],
        # F1 (follow-up): the 300-patient cohort at every published ED space (fraction 1.0). Configuration
        # only; the highest capacity reachable without the bed-extension code. See followup_analysis/TODO.md.
        'F1_full_capacity': [s(fraction=1.0, ambulances=n) for n in (12, 24, 49)],
    }
    runs = {}
    for name, settings in experiments.items():
        for setting in settings:
            for policy in (('NORMAL',) if setting.get('rule') else POLICIES):
                key = f'{setting_key(setting)}_{policy.lower()}'
                runs.setdefault(key, {'key': key, 'policy': policy, 'setting': setting, 'experiments': []})
                runs[key]['experiments'].append(name)
    return experiments, runs


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def gurobi_version():
    try:
        import gurobipy
        return '.'.join(map(str, gurobipy.gurobi.version()))
    except Exception as exc:  # recorded, never fatal for preparation
        return f'unavailable: {type(exc).__name__}'


def prepare(spec, batch):
    setting, policy = spec['setting'], spec['policy']
    control = CONTROLS / batch / spec['key']
    isolated = control / 'inputs' / f"frx_{spec['key']}"
    control.mkdir(parents=True, exist_ok=False)
    source = source_for(setting)
    source_hashes = hashes(source)
    shutil.copytree(source, isolated)
    base = load_config(source)
    effective = {**base,
                 'hospital_assignment_policy': policy,
                 'patient_count': setting['patients'],
                 'ambulance_count': setting['ambulances'],
                 'mci_availability_fraction': setting['fraction'],
                 'green_hold_enabled': setting['green_hold'],
                 'optimizer_observation_policy': setting['observation'],
                 'resource_request_times_min': {**base['resource_request_times_min'],
                                                'HOSPITAL_STAGED_PRIVATE': setting['request_min'],
                                                'PRIVATE_DEPOT': setting['request_min']},
                 'optimization_mode': 'SEQUENTIAL_DISPATCH', 'gurobi_mip_gap': 0.0, 'gurobi_mip_gap_abs': 0.0,
                 'gurobi_reporting_enabled': True, 'simulation_horizon_min': 1440,
                 'routing_mode': 'REPLAY', 'route_replay_file': route_file(setting)}
    if setting.get('rule') is not None:
        effective['dispatch_rule'] = setting['rule']
        if setting.get('rule_seed') is not None:
            effective['dispatch_rule_seed'] = setting['rule_seed']
    if setting.get('release_min') is not None:
        effective['optimizer_observation_release_min'] = float(setting['release_min'])
    scale = setting.get('deterioration_scale', 1.0)
    if scale != 1.0:
        # E5: every saved stage interval (and its bounds/fallbacks) times the same factor. The
        # draws are not resampled, so runs stay paired with the x1 runs; the progression logic
        # is unchanged. 0.5 and 2 are exact in binary floating point.
        rand = base['deterioration_randomization']
        effective['deterioration_randomization'] = {**rand, 'distributions': {
            t: {**d, 'min_minutes': d['min_minutes'] * scale, 'max_minutes': d['max_minutes'] * scale}
            for t, d in rand['distributions'].items()}}
        effective['deterioration_minutes_by_triage'] = {
            t: v * scale for t, v in base['deterioration_minutes_by_triage'].items()}
        dynamics = read_rows(isolated / 'patient_dynamics.csv')
        for row in dynamics:
            for column in STAGE_COLUMNS:
                if row.get(column) not in (None, ''):
                    row[column] = repr(float(row[column]) * scale)
        with (isolated / 'patient_dynamics.csv').open('w', encoding='utf-8', newline='') as f:
            import csv
            writer = csv.DictWriter(f, fieldnames=list(dynamics[0]), extrasaction='raise')
            writer.writeheader()
            writer.writerows(dynamics)
    hospitals = read_rows(isolated / 'hospitals.csv')
    bed_profile = None
    if setting.get('bed_ratio') is not None:
        transport_need = sum(str(p.get('requires_transport', 'TRUE')).upper() in ('TRUE', '1', 'YES')
                             for p in read_rows(isolated / 'patients.csv')[:setting['patients']])
        target = round(setting['bed_ratio'] * transport_need)
        fractions, achieved = bed_fractions(hospitals, target, setting['bed_draw'])
        effective['hospital_availability_fractions'] = fractions
        bed_profile = {'bed_ratio': setting['bed_ratio'], 'bed_draw': setting['bed_draw'],
                       'split': 'UNIFORM' if setting['bed_draw'] == 0 else 'RANDOM_LOGNORMAL',
                       'lognormal_sigma': None if setting['bed_draw'] == 0 else BED_SIGMA,
                       'weight_seed': f"E1c-bed-draw-{setting['bed_draw']}",
                       'transport_need': transport_need, 'target_total_spaces': target,
                       'achieved_total_spaces': achieved, 'hospital_availability_fractions': fractions,
                       'note': 'Total covers both pools at all 14 hospitals; compatibility rules decide how much is usable.'}
    if setting.get('bed_split') is not None:
        counts = BED_SPLITS[setting['bed_split']]
        fractions = split_fractions(hospitals, counts)
        effective['hospital_availability_fractions'] = fractions
        bed_profile = {'bed_split': setting['bed_split'], 'monitored_spaces_by_trauma_service': counts,
                       'total_trauma_monitored': sum(counts.values()), 'hospital_availability_fractions': fractions,
                       'note': 'E7: only the four RED/YELLOW-eligible services are set; the fraction also '
                               'floors their non-monitored pool, which this urgent-only cohort never uses.'}
    if setting.get('pool_ratio') is not None:
        triage = SINGLE_TRIAGE[setting['cohort']]
        target = round(setting['pool_ratio'] * setting['patients'])
        counts, column = pool_counts(hospitals, triage, target)
        fractions = split_fractions(hospitals, counts, column)
        effective['hospital_availability_fractions'] = fractions
        bed_profile = {'cohort_triage': triage, 'pool_ratio': setting['pool_ratio'], 'pool_column': column,
                       'target_compatible_spaces': target, 'compatible_spaces_by_hospital': counts,
                       'hospital_availability_fractions': fractions,
                       'note': 'E9: compatible pool only; each fraction also floors the other pool, which '
                               'this single-triage cohort never uses. Ineligible hospitals keep the setting fraction.'}
    # Recompute both ED pools for this fraction; the code rejects a mismatch at run time.
    rows, issues = calculate(hospitals, effective)
    fields = list(hospitals[0])
    with (isolated / 'hospitals.csv').open('w', encoding='utf-8', newline='') as f:
        import csv
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='raise')
        writer.writeheader()
        writer.writerows(rows)
    (isolated / 'config.json').write_text(json.dumps(effective, indent=2) + '\n', encoding='utf-8')
    resolved = load_config(isolated)
    assert resolved == effective, 'Resolved configuration differs from the intended settings'
    capacity = capacity_inputs(read_rows(isolated / 'hospitals.csv'), resolved)
    selected, inventory = select_inventory(isolated, resolved)
    for name in DRAW_FILES:
        if scale != 1.0 and name == 'patient_dynamics.csv':
            continue  # scaled copy; the audit checks it equals the source times the scale
        assert sha(isolated / name) == source_hashes[name], name
    units = selected['response_units.csv']
    expectations = {
        'hospital_assignment_policy': policy,
        'optimizer_observation_policy': setting['observation'],
        'green_hold_enabled': setting['green_hold'],
        'simulation_horizon_min': 1440,
        'deterioration_scale': scale,
        'urgent_triaged_last': setting.get('cohort') == 'green_late_red',
        'hospital_availability_fractions': effective.get('hospital_availability_fractions', {}),
        'mci_availability_fraction': str(setting['fraction']),
        'patients': len(selected['patients.csv']),
        'ambulances': len(selected['ambulances.csv']),
        'personnel': len(selected['ems_personnel.csv']),
        'fire_ems_units': sum(u['unit_type'] == 'FIRE_EMS' for u in units),
        'transport_required': sum(str(p.get('requires_transport', 'TRUE')).upper() in ('TRUE', '1', 'YES')
                                  for p in selected['patients.csv']),
        'prepositioned_ambulances': sum(str(a.get('prepositioned', '')).upper() == 'TRUE'
                                        for a in selected['ambulances.csv']),
        'route_exports': len(read_rows(isolated / 'stations.csv')) + 2 * len(rows),
    }
    record = {
        'status': 'PREFLIGHT_PASS', 'matrix_batch': batch, 'run_key': spec['key'],
        'experiments': spec['experiments'], 'setting': setting, 'policy': policy,
        'scenario': isolated.name,
        'source_scenario_relative_to_application': source.relative_to(BASE).as_posix(),
        'experiment_scenario_relative_to_application': isolated.relative_to(BASE).as_posix(),
        'source_scenario_sha256': source_hashes, 'experiment_input_sha256': hashes(isolated),
        'resolved_config': resolved, 'inventory_selection': inventory,
        'audit_expectations': expectations, 'bed_profile': bed_profile,
        'initial_capacity_by_space': {h: c for h, c in capacity.items()},
        'capacity_preparation_issues': issues,
        'routing': {'routing_mode': 'REPLAY', 'route_replay_file': route_file(setting),
                    'route_replay_sha256': sha(BASE / route_file(setting)),
                    'note': ('Synthetic distance profile: recorded Valhalla routes with hospital legs time-scaled '
                             '(experiments/build_distance_edge.py); no live Valhalla call.')
                            if setting.get('distance') is not None else
                            'Routes replayed from recorded Valhalla answers; no live Valhalla call.'},
        'gurobi_version': gurobi_version(),
        'parent_checkpoint': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=BASE, text=True).strip(),
        'working_tree_has_uncommitted_changes': bool(subprocess.check_output(
            ['git', 'status', '--porcelain', '--', 'simulation', 'experiments', 'reporting', 'data'],
            cwd=BASE, text=True).strip()),
        'simulation_code_sha256': {p.name: sha(p) for p in sorted((BASE / 'simulation').glob('*.py'))},
        'created_at_utc': datetime.now(timezone.utc).isoformat()}
    path = control / 'run_preflight.json'
    path.write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
    return path


def execute_run(preflight_path):
    preflight_path = Path(preflight_path).resolve()
    record = json.loads(preflight_path.read_text())
    scenario = BASE / record['experiment_scenario_relative_to_application']
    assert hashes(scenario) == record['experiment_input_sha256']
    assert load_config(scenario) == record['resolved_config']
    assert all(sha(BASE / 'simulation' / n) == v for n, v in record['simulation_code_sha256'].items())
    started = time.perf_counter()
    console = preflight_path.parent / 'execution.log'
    with console.open('x', encoding='utf-8') as stream, contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
        from simulation.triage_engine import run_triage
        t0 = time.perf_counter()
        preview = run_triage(scenario_dir=scenario, include_fire=True, save=True)
        preview_seconds = time.perf_counter() - t0
        assert preview['validation']['status'] == 'PASS'
        out = execute(scenario.name, horizon=1440, scenario_path=scenario)
    assert hashes(scenario) == record['experiment_input_sha256']
    shutil.copy2(preflight_path, out / 'run_preflight.json')
    stages = {'preview_run_id': preview['run_id'], 'preview_completion_min': preview['triage_completion_min'],
              'preview_runtime_seconds': preview_seconds,
              'total_fresh_stages_runtime_seconds': time.perf_counter() - started,
              'integrated_run_id': out.name, 'preview_supplied_to_integrated_scheduler': False,
              'initial_triage_execution': 'Shared actual personnel clock, never independent preview times.'}
    (out / 'stage_execution.json').write_text(json.dumps(stages, indent=2) + '\n', encoding='utf-8')
    (out / 'triage_preview').mkdir()
    preview_dir = BASE / 'outputs' / scenario.name / 'triage_tests' / preview['run_id']
    for name in ('triage_results.json', 'resolved_config.json', 'inventory_selection.json'):
        shutil.copy2(preview_dir / name, out / 'triage_preview' / name)
    return out


def run_one(spec, batch, results_root, publish=True):
    from reporting.ed_experiment_audit import create as audit
    from reporting.publish_results import publish_runs
    status = {'key': spec['key'], 'policy': spec['policy'], 'setting': spec['setting'],
              'experiments': spec['experiments'], 'started_at_utc': datetime.now(timezone.utc).isoformat()}
    try:
        preflight = prepare(spec, batch)
        out = execute_run(preflight)
        status.update(run_id=out.name, raw_output=out.relative_to(BASE).as_posix())
        summary = audit(out)
        status.update(validation=summary['validation_status'], delivered=summary['delivered'],
                      expectant=summary['expectant'], unserved=summary['unserved_or_in_transport'],
                      last_delivery_min=summary['observed_last_delivery_min'])
        if publish:
            destination = Path(results_root) / 'runs' / spec['key']
            publish_runs([(out, None)], destination)
            status['published'] = (destination / out.name).as_posix()
        status['status'] = 'DONE'
    except Exception as exc:
        status.update(status='FAILED', error=f'{type(exc).__name__}: {exc}',
                      traceback=traceback.format_exc(limit=6))
    status['finished_at_utc'] = datetime.now(timezone.utc).isoformat()
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--list', action='store_true', help='print the matrix and exit')
    parser.add_argument('--run', nargs='+', metavar='KEY_GLOB', help="run keys or globs, or 'all'")
    parser.add_argument('--results-root', type=Path, default=DEFAULT_RESULTS)
    parser.add_argument('--no-publish', action='store_true')
    args = parser.parse_args()
    experiments, runs = matrix()
    if args.list or not args.run:
        for key, spec in runs.items():
            print(key, ','.join(spec['experiments']))
        print(f'{len(runs)} runs; experiments:', {k: len(v) * 2 for k, v in experiments.items()})
        return
    chosen = [spec for key, spec in runs.items()
              if 'all' in args.run or any(fnmatch.fnmatch(key, g) for g in args.run)]
    if not chosen:
        raise SystemExit('No run matches')
    batch = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S') + '_' + uuid4().hex[:8]
    log = CONTROLS / batch / 'matrix_status.jsonl'
    log.parent.mkdir(parents=True, exist_ok=False)
    for i, spec in enumerate(chosen, 1):
        status = run_one(spec, batch, args.results_root, publish=not args.no_publish)
        with log.open('a', encoding='utf-8') as f:
            f.write(json.dumps(status) + '\n')
        print(f"[{i}/{len(chosen)}] {spec['key']}: {status['status']}"
              + (f" {status.get('validation')} delivered={status.get('delivered')} "
                 f"expectant={status.get('expectant')} unserved={status.get('unserved')}"
                 if status['status'] == 'DONE' else f" {status['error']}"), flush=True)
    print('status log:', log.relative_to(BASE).as_posix())


if __name__ == '__main__':
    main()
