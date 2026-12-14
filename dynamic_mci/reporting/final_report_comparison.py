"""Side-by-side NORMAL/FAIR comparison tables for the final-report experiment matrix.

Reads published runs under <results-root>/runs/<run_key>/<run_id>/ (read-only) and writes, per
experiment, <results-root>/<experiment>/comparison.csv, paired_differences.csv and
comparison.xlsx, plus <results-root>/README.md as an index. No simulation is run.

Metric definitions (documented in documents/experiment_plan.md, section 6):
- Delivery makespan is the observed last delivery; it is always reported with delivered,
  expectant and unserved counts and whether the incident cleared.
- Hospital load spread uses deliveries per hospital across all 14 hospitals: hospitals used,
  max and min deliveries, and the coefficient of variation (population standard deviation / mean).
- Expectant/BLACK is a modeled disposition, not death.

From dynamic_mci:
    python -B -m reporting.final_report_comparison [--results-root PATH]
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import statistics

from experiments.run_final_report_matrix import DEFAULT_RESULTS, matrix, setting_key

TRIAGE = ('RED', 'YELLOW', 'GREEN')
PAIRED = ('delivered', 'expectant', 'unserved', 'last_delivery_min', 'mean_delivery_min_RED',
          'mean_delivery_min_YELLOW', 'mean_delivery_min_GREEN', 'mean_wait_at_assignment_min_RED',
          'mean_wait_at_assignment_min_YELLOW', 'mean_wait_at_assignment_min_GREEN',
          'hospitals_used', 'hospital_load_cv', 'total_outbound_travel_min')


def load_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def stat(values, fn):
    return fn(values) if values else None


def metrics(run_dir):
    s = load_json(run_dir / 'ed_experiment_summary.json')
    v = load_json(run_dir / 'ed_experiment_validation.json')
    r = load_json(run_dir / 'integrated_results.json')
    pre = load_json(run_dir / 'run_preflight.json')
    stages = load_json(run_dir / 'stage_execution.json')
    manifest = load_json(run_dir / 'run_manifest.json')
    config = load_json(run_dir / 'resolved_config.json')
    inventory = load_json(run_dir / 'inventory_selection.json')
    patients = read_csv(run_dir / 'patient_results.csv')
    setting = pre['setting']
    row = {'run_key': pre['run_key'], 'setting_key': setting_key(setting), 'policy': pre['policy'],
           'availability_fraction': setting['fraction'], 'ambulances_requested': setting['ambulances'],
           'private_request_min': setting['request_min'], 'patients_requested': setting['patients'],
           'green_hold': setting['green_hold'], 'optimizer_observation': setting['observation'],
           'deterioration_scale': setting.get('deterioration_scale', 1.0),
           'bed_ratio': setting.get('bed_ratio'), 'bed_draw': setting.get('bed_draw'), 'bed_split': setting.get('bed_split'),
           'distance_profile': setting.get('distance')}
    if config.get('dispatch_rule'):  # E14 rule baselines only, so earlier tables keep their columns
        row.update(dispatch_rule=config['dispatch_rule'], dispatch_rule_seed=setting.get('rule_seed'))
    # Usable vs total initial capacity, and how unevenly it is spread (E1c).
    from simulation.treatment_spaces import designation_allowed
    snap = {h['hospital_id']: h for h in read_csv(run_dir / 'scenario_snapshot' / 'hospitals.csv')}
    profile = pre.get('bed_profile') or {}
    row['bed_target_total'] = profile.get('target_total_spaces')
    row['bed_total_available'] = sum(int(h['available_monitored_beds']) + int(h['available_non_monitored_beds']) for h in snap.values())
    row['transport_need'] = pre['audit_expectations']['transport_required']
    row['usable_monitored_red_yellow'] = sum(int(h['available_monitored_beds']) for h in snap.values() if designation_allowed('RED', h))
    row['usable_non_monitored_green'] = sum(int(h['available_non_monitored_beds']) for h in snap.values() if designation_allowed('GREEN', h))
    caps = [int(h['available_monitored_beds']) + int(h['available_non_monitored_beds']) for h in snap.values()]
    row['hospital_capacity_cv'] = statistics.pstdev(caps) / statistics.fmean(caps) if sum(caps) else None
    row['hospital_capacity_by_id'] = json.dumps({k: int(h['available_monitored_beds']) + int(h['available_non_monitored_beds']) for k, h in sorted(snap.items())})
    row['monitored_capacity_by_id'] = json.dumps({k: int(h['available_monitored_beds']) for k, h in sorted(snap.items())})
    # A. Patient outcomes
    row.update(delivered=s['delivered'], expectant=s['expectant'], initially_black=s['initially_black'],
               deteriorated_to_black=s['newly_deteriorated_to_black'], unserved=s['unserved_or_in_transport'])
    for t in TRIAGE:
        row[f'delivered_initial_{t}'] = s['delivered_by_initial_triage'].get(t, 0)
        row[f'delivered_known_at_assignment_{t}'] = s['delivered_by_optimizer_known_triage_at_assignment'].get(t, 0)
        row[f'unserved_initial_{t}'] = s['unserved_by_initial_triage'].get(t, 0)
        row[f'unserved_final_true_{t}'] = s['unserved_by_final_true_triage'].get(t, 0)
        row[f'unserved_final_observed_{t}'] = s['unserved_by_final_observed_triage'].get(t, 0)
    for status in ('DELIVERED', 'EXPECTANT', 'WAITING', 'REASSESSING', 'LOADING', 'TO_HOSPITAL'):
        row[f'final_status_{status}'] = s['final_status_counts'].get(status, 0)
    for move in ('GREEN->YELLOW', 'YELLOW->RED', 'RED->BLACK'):
        row[f'transitions_{move.replace("->", "_to_")}'] = s['deterioration_transitions'].get(move, 0)
    # B. Time span
    row.update(last_delivery_min=s['observed_last_delivery_min'],
               incident_cleared=s['incident_transport_clearance_complete'],
               first_urgent_assignment_min=s['first_urgent_assignment_min'],
               initial_triage_completion_min=s['actual_initial_triage_completion_min'],
               green_hold_release_min=(s['green_hold_release_times_min'] or [None])[0])
    stats = {x['initial_triage']: x for x in read_csv(run_dir / 'ed_delivery_statistics.csv')}
    for t in TRIAGE:
        x = stats.get(t, {})
        for k in ('mean', 'median', 'maximum'):
            value = x.get(f'{k}_delivery_min')
            row[f'{k}_delivery_min_{t}'] = float(value) if value not in (None, '') else None
    waits = defaultdict(list)
    decisions = [d for d in r['optimizer_decisions'] if d.get('selected_patient_id')]
    for d in decisions:
        waits[d.get('selected_priority')].append(float(d.get('selected_waiting_min', 0)))
    for t in TRIAGE:
        row[f'mean_wait_at_assignment_min_{t}'] = stat(waits[t], statistics.fmean)
        row[f'max_wait_at_assignment_min_{t}'] = stat(waits[t], max)
    # C. Capacity and hospital load
    cap = s['hospital_capacity_by_space']
    for space in ('MONITORED', 'NON_MONITORED'):
        group = [c for c in cap if c['space_type'] == space]
        row[f'initial_{space.lower()}'] = sum(c['initial'] for c in group)
        row[f'admitted_{space.lower()}'] = sum(c['occupied'] for c in group)
        row[f'remaining_{space.lower()}'] = sum(c['available'] for c in group)
        times = [c['saturation_time_min'] for c in group if c.get('saturation_time_min') is not None and c['initial'] > 0]
        row[f'first_saturation_min_{space.lower()}'] = min(times) if times else None
    row['patients_ever_blocked_monitored'] = s['blocked_patient_counts'].get('MONITORED_CAPACITY', 0)
    row['patients_ever_blocked_non_monitored'] = s['blocked_patient_counts'].get('NON_MONITORED_CAPACITY', 0)
    row['patients_capacity_blocked_at_horizon'] = s['patients_capacity_blocked_at_horizon']
    per_hospital = Counter(p['hospital'] for p in patients if p['status'] == 'DELIVERED')
    loads = [per_hospital.get(h, 0) for h in sorted({c['hospital_id'] for c in cap})]
    mean = statistics.fmean(loads) if loads else 0
    row.update(hospitals_used=sum(n > 0 for n in loads), hospital_load_max=max(loads, default=0),
               hospital_load_min=min(loads, default=0),
               hospital_load_cv=(statistics.pstdev(loads) / mean) if mean else None,
               hospital_loads=json.dumps(dict(sorted(per_hospital.items()))))
    # D. Policy effect
    fair = s['fair']
    row.update(total_outbound_travel_min=fair['actual_outbound_travel_min'],
               nearest_feasible_outbound_travel_min=fair['nearest_same_patient_outbound_travel_min'],
               fair_assignments_affected=fair['assignments_affected_by_fair'],
               fair_consecutive_exceptions=fair['consecutive_assignment_exceptions'],
               fair_additional_outbound_travel_min=fair['additional_outbound_travel_min'])
    # E. Resources
    util = s['ambulance_category_utilization']
    minutes = sum(u['transport_cycle_minutes'] for u in util)
    fleet = sum(u['post_arrival_fleet_minutes'] for u in util)
    row['ambulance_transport_cycle_utilization'] = minutes / fleet if fleet else None
    for u in util:
        row[f'trips_{u["resource_category"]}'] = u['delivered_trips']
    activity = {a['activity']: a['person_minutes'] for a in s['personnel_activity_utilization']}
    total = sum(activity.values())
    row['personnel_active_fraction'] = (total - activity.get('AVAILABLE', 0)) / total if total else None
    row.update(patients_selected=inventory['patients_selected'], ambulances_selected=inventory['ambulances_selected'],
               ambulances_available=inventory['ambulances_available'],
               personnel_selected=pre['audit_expectations']['personnel'],
               fire_ems_units=pre['audit_expectations']['fire_ems_units'])
    # F. Computation
    solves = [d for d in r['optimizer_decisions'] if 'solver_runtime_sec' in d]
    runtimes = [float(d['solver_runtime_sec']) for d in solves]
    row.update(gurobi_solves=len(solves), solver_status=json.dumps(s['solver_status_counts']),
               solver_runtime_total_s=sum(runtimes), solver_runtime_mean_s=stat(runtimes, statistics.fmean),
               solver_runtime_max_s=stat(runtimes, max),
               model_variables_mean=stat([d['model_variables'] for d in solves], statistics.fmean),
               model_variables_max=stat([d['model_variables'] for d in solves], max),
               model_constraints_mean=stat([d['model_constraints'] for d in solves], statistics.fmean),
               model_constraints_max=stat([d['model_constraints'] for d in solves], max),
               simulation_runtime_s=manifest['runtime_seconds']['integrated_simulation'],
               preview_runtime_s=stages['preview_runtime_seconds'],
               total_runtime_s=stages['total_fresh_stages_runtime_seconds'],
               mip_gap=config['gurobi_mip_gap'], mip_gap_abs=config['gurobi_mip_gap_abs'])
    # G. Validity and provenance
    row.update(validation=s['validation_status'], checks_passed=sum(v['checks'].values()), checks_total=len(v['checks']),
               routes_successful=s['route_exports']['successful'], routes_total=s['route_exports']['total'],
               routing_mode=config.get('routing_mode'), run_id=run_dir.name,
               code_commit=pre['parent_checkpoint'], gurobi_version=pre['gurobi_version'],
               seed=config.get('random_seed'),
               config_sha256=hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:16])
    return row


def write_csv(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_xlsx(path, sheets):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    wb.remove(wb.active)
    for title, rows in sheets.items():
        ws = wb.create_sheet(title[:31])
        fields = list(dict.fromkeys(k for row in rows for k in row))
        ws.append(fields or ['No records'])
        for row in rows:
            ws.append([row.get(k) for k in fields])
        ws.freeze_panes = 'B2'
        for cell in ws[1]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='17365D')
    wb.save(path)


def build(results_root):
    root = Path(results_root)
    experiments, runs = matrix()
    found = {}
    for key in runs:
        dirs = sorted((root / 'runs' / key).glob('integrated_*'))  # x1 E5 rows reuse existing runs
        if dirs:
            found[key] = metrics(dirs[-1])  # latest run ID for this setting
    index = ['# Final-report experiment matrix', '',
             'NORMAL and FAIR on the same 300 saved patients, resources and seed-42 draws; routes replayed from',
             'recorded Valhalla answers. Expectant/BLACK is a modeled disposition, not death. Makespan is the',
             'observed last delivery and is read together with the delivered, expectant and unserved counts.', '',
             '| Experiment | Runs found | Runs planned |', '| --- | ---: | ---: |']
    for name, settings in experiments.items():
        keys = [f'{setting_key(s)}_{p.lower()}' for s in settings
                for p in (('NORMAL',) if s.get('rule') else ('NORMAL', 'FAIR'))]  # rule baselines: NORMAL only
        rows = [found[k] for k in keys if k in found]
        if any(s.get('rule') for s in settings):  # label the optimizer reference rows in E14
            rows = [{**r, 'dispatch_rule': r.get('dispatch_rule', 'GUROBI'),
                     'dispatch_rule_seed': r.get('dispatch_rule_seed')} for r in rows]
        index.append(f'| [{name}]({name}/comparison.csv) | {len(rows)} | {len(keys)} |')
        if not rows:
            continue
        out = root / name
        out.mkdir(parents=True, exist_ok=True)
        paired = []
        for s in settings:
            k = setting_key(s)
            a, b = found.get(f'{k}_normal'), found.get(f'{k}_fair')
            if a and b:
                paired.append({'setting_key': k, **{f'{m}_normal': a.get(m) for m in PAIRED},
                               **{f'{m}_fair': b.get(m) for m in PAIRED},
                               **{f'{m}_fair_minus_normal': (b[m] - a[m]) if isinstance(a.get(m), (int, float))
                                  and isinstance(b.get(m), (int, float)) and not isinstance(a.get(m), bool) else None
                                  for m in PAIRED}})
        write_csv(out / 'comparison.csv', rows)
        if paired:
            write_csv(out / 'paired_differences.csv', paired)
        write_xlsx(out / 'comparison.xlsx', {'Comparison': rows, 'Paired FAIR-NORMAL': paired})
    index += ['', 'Each run folder under `runs/<run_key>/<run_id>/` keeps the full published output',
              '(event log, time-span tables, capacity and personnel tables, native Gurobi model/solution',
              'exports, routes, validation and workbooks). Raw Gurobi logs stay local.']
    (root / 'README.md').write_text('\n'.join(index) + '\n', encoding='utf-8')
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--results-root', type=Path, default=DEFAULT_RESULTS)
    args = parser.parse_args()
    found = build(args.results_root)
    print(f'{len(found)} runs tabulated under {args.results_root}')


if __name__ == '__main__':
    main()
