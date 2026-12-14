"""Render the results tables of documents/experiment_results.md from the comparison CSVs.

Read-only over results/final_report_experiments/. From dynamic_mci:
    python -B -m reporting.final_report_summary RESULTS_ROOT OUTPUT_MD COMMIT
"""
import csv, sys, json
from pathlib import Path

root = Path(sys.argv[1]); out = Path(sys.argv[2]); commit = sys.argv[3]


def rows(p):
    with open(p, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def f(v, d=1):
    if v in (None, '', 'None'):
        return '–'
    try:
        x = float(v)
    except ValueError:
        return v
    return f'{x:.{d}f}' if d else f'{int(round(x))}'


def table(rs, cols, sort):
    head = '| ' + ' | '.join(c[0] for c in cols) + ' |'
    sep = '| ' + ' | '.join('---:' if i else '---' for i, _ in enumerate(cols)) + ' |'
    body = ['| ' + ' | '.join(fn(r) for _, fn in cols) + ' |' for r in sorted(rs, key=sort)]
    return [head, sep, *body]


C = lambda k, d=0: (lambda r: f(r.get(k), d))
common = [('Policy', lambda r: r['policy']),
          ('Delivered', C('delivered')), ('Expectant', C('expectant')),
          ('↳ deteriorated to BLACK', C('deteriorated_to_black')), ('Unserved', C('unserved')),
          ('Cleared', lambda r: 'yes' if r['incident_cleared'] == 'True' else 'no'),
          ('Last delivery (min)', C('last_delivery_min', 1)),
          ('Mean delivery RED / YELLOW / GREEN (min)', lambda r: ' / '.join(f(r.get(f'mean_delivery_min_{t}'), 1) for t in ('RED', 'YELLOW', 'GREEN'))),
          ('Mean wait at assignment R / Y / G (min)', lambda r: ' / '.join(f(r.get(f'mean_wait_at_assignment_min_{t}'), 1) for t in ('RED', 'YELLOW', 'GREEN'))),
          ('Hospitals used', C('hospitals_used')), ('Load CV', C('hospital_load_cv', 2)),
          ('Outbound travel (amb-min)', C('total_outbound_travel_min', 0)),
          ('Solves', C('gurobi_solves')), ('Solver time (s)', C('solver_runtime_total_s', 2)),
          ('Run time (s)', C('total_runtime_s', 0)), ('Audit', lambda r: f"{r['validation']} {r['checks_passed']}/{r['checks_total']}")]
spec = {
    'E1_capacity': ('E1. Hospital capacity (49 ambulances)', [('Capacity fraction', C('availability_fraction', 2)),
                    ('Monitored / non-monitored spaces', lambda r: f"{r['initial_monitored']} / {r['initial_non_monitored']}")],
                    lambda r: (float(r['availability_fraction']), r['policy'] == 'FAIR')),
    'E2_ambulances': ('E2. Ambulance count', [('Capacity fraction', C('availability_fraction', 2)), ('Ambulances', C('ambulances_selected'))],
                      lambda r: (float(r['availability_fraction']), int(r['ambulances_selected']), r['policy'] == 'FAIR')),
    'E2_timing': ('E2. Request time of hospital-staged and depot units (49 ambulances)', [('Capacity fraction', C('availability_fraction', 2)),
                  ('Request (min)', C('private_request_min'))],
                  lambda r: (float(r['availability_fraction']), int(r['private_request_min']), r['policy'] == 'FAIR')),
    'E4_robustness': ('E4. Robustness (capacity 0.29, 49 ambulances)', [('Variant', lambda r: (
        'GREEN hold off' if r['green_hold'] == 'False' else 'DELAYED observation' if r['optimizer_observation'] == 'DELAYED'
        else f"{r['patients_selected']} patients"))],
        lambda r: (r['green_hold'], r['optimizer_observation'], int(r['patients_selected']), r['policy'] == 'FAIR')),
    'E1c_bed_distribution': ('E1c. Uneven bed availability across hospitals (49 ambulances)', [
        ('Total beds ÷ need', lambda r: f"{float(r['bed_ratio']):g}"),
        ('Split', lambda r: 'uniform' if r['bed_draw'] == '0' else f"random {r['bed_draw']}"),
        ('Total beds', C('bed_total_available')), ('Capacity CV', C('hospital_capacity_cv', 2)),
        ('Usable RED/YELLOW (need 96) / GREEN (need 201)', lambda r: f"{r['usable_monitored_red_yellow']} / {r['usable_non_monitored_green']}")],
        lambda r: (float(r['bed_ratio']), int(r['bed_draw']), r['policy'] == 'FAIR')),
    'E6_fair_contrast': ('E6. FAIR-contrast scenario (70 urgent patients: 25 RED, 45 YELLOW)', [
        ('Capacity fraction', C('availability_fraction', 2)), ('Ambulances', C('ambulances_selected')),
        ('Delivered by initial R / Y', lambda r: f"{r['delivered_initial_RED']} / {r['delivered_initial_YELLOW']}"),
        ('Deliveries by hospital', lambda r: ', '.join(f'{k} {v}' for k, v in json.loads(r['hospital_loads']).items()))],
        lambda r: (-float(r['availability_fraction']), int(r['ambulances_selected']), r['policy'] == 'FAIR')),
    'E7_fair_uneven_beds': ('E7. FAIR vs NORMAL under very uneven trauma beds (70 urgent patients; 84 RED/YELLOW spaces in every profile)', [
        ('Bed split', lambda r: r['bed_split']),
        ('Spaces H001 / H002 / H006 / H003', lambda r: ' / '.join(str(json.loads(r['monitored_capacity_by_id'])[h]) for h in ('H001', 'H002', 'H006', 'H003'))),
        ('Ambulances', C('ambulances_selected')),
        ('Delivered by initial R / Y', lambda r: f"{r['delivered_initial_RED']} / {r['delivered_initial_YELLOW']}"),
        ('Deliveries by hospital', lambda r: ', '.join(f'{k} {v}' for k, v in json.loads(r['hospital_loads']).items()))],
        lambda r: (['even', 'near', 'twonear', 'far'].index(r['bed_split']), int(r['ambulances_selected']), r['policy'] == 'FAIR')),
    'E8_distance_edge': ('E8. Synthetic hospital distances (300 patients, capacity 0.29; hospital legs time-scaled)', [
        ('Distance profile', lambda r: r['distance_profile']), ('Ambulances', C('ambulances_selected')),
        ('Delivered by initial R / Y / G', lambda r: ' / '.join(f(r.get(f'delivered_initial_{t}'), 0) for t in ('RED', 'YELLOW', 'GREEN'))),
        ('Deliveries by hospital', lambda r: ', '.join(f'{k} {v}' for k, v in json.loads(r['hospital_loads']).items()))],
        lambda r: (['real', 'compressed', 'stretched', 'equal', 'inverted', 'trauma_far'].index(r['distance_profile']),
                   -int(r['ambulances_selected']), r['policy'] == 'FAIR')),
    'E9_single_triage': ('E9. Single-triage cohorts (60 patients, 12 ambulances; compatible beds = ratio x 60)', [
        ('Cohort', lambda r: r['run_key'].split('_')[0].replace('all', 'all ')),
        ('Beds ÷ need', lambda r: f"{int(r['run_key'].split('_')[1][4:]) / 100:g}"),
        ('Delivered by initial R / Y / G', lambda r: ' / '.join(f(r.get(f'delivered_initial_{t}'), 0) for t in ('RED', 'YELLOW', 'GREEN'))),
        ('Deliveries by hospital', lambda r: ', '.join(f'{k} {v}' for k, v in json.loads(r['hospital_loads']).items()))],
        lambda r: (['allred', 'allyellow', 'allgreen'].index(r['run_key'].split('_')[0]), r['run_key'].split('_')[1], r['policy'] == 'FAIR')),
    'E10_green_hold': ('E10. GREEN hold on vs off where it can bind (200 patients, all published beds)', [
        ('Cohort', lambda r: '200 GREEN' if r['setting_key'].startswith('go_') else '190 GREEN + 10 RED triaged last'),
        ('Ambulances', C('ambulances_selected')),
        ('GREEN hold', lambda r: 'on' if str(r['green_hold']) == 'True' else 'off'),
        ('Initial triage done (min)', C('initial_triage_completion_min', 2)),
        ('Delivered by initial R / G', lambda r: f"{f(r.get('delivered_initial_RED'), 0)} / {f(r.get('delivered_initial_GREEN'), 0)}")],
        lambda r: (r['setting_key'].startswith('glr_'), int(r['ambulances_selected']), str(r['green_hold']) != 'True', r['policy'] == 'FAIR')),
    'E5_deterioration': ('E5. Deterioration speed (all saved stage intervals × scale; ×1 = existing runs)', [
        ('Capacity fraction', C('availability_fraction', 2)), ('Ambulances', C('ambulances_selected')),
        ('Interval scale', lambda r: f"×{float(r.get('deterioration_scale') or 1):g}"),
        ('Delivered by initial R / Y / G', lambda r: ' / '.join(f(r.get(f'delivered_initial_{t}'), 0) for t in ('RED', 'YELLOW', 'GREEN'))),
        ('Transitions G→Y / Y→R / R→B', lambda r: f"{r['transitions_GREEN_to_YELLOW']} / {r['transitions_YELLOW_to_RED']} / {r['transitions_RED_to_BLACK']}")],
        lambda r: (float(r['availability_fraction']), -int(r['ambulances_selected']), float(r.get('deterioration_scale') or 1), r['policy'] == 'FAIR')),
}
lines = ['# Final-report experiment results', '',
         f'Generated from `dynamic_mci/results/final_report_experiments/` (code commit `{commit}`).',
         'Every configuration was run with NORMAL and with FAIR on the same patients, resources and saved',
         'seed-42 deterioration draws, over a 1,440-minute horizon. Routes were replayed from recorded Valhalla answers.', '',
         'Reading rules:',
         '- Expectant / BLACK is a modelled disposition, not death.',
         '- The last delivery time is a completed-incident makespan only when "Cleared" is yes.',
         '- Zero-gap OPTIMAL solves are optimal for each single dispatch, not for the whole incident.',
         '- "Mean delivery" is minutes from incident start to hospital arrival, grouped by initial triage.',
         '- "Mean wait at assignment" is minutes from readiness to dispatch, grouped by the triage the optimizer knew at assignment.',
         '- "Load CV" is the coefficient of variation of deliveries across all 14 hospitals (lower = more even).', '']
all_runs = {}
for key, (title, lead, sort) in spec.items():
    p = root / key / 'comparison.csv'
    if not p.exists():
        continue
    rs = rows(p)
    for r in rs:
        all_runs[r['run_key']] = r
    lines += [f'## {title}', '', *table(rs, lead + common, sort), '']
    pp = root / key / 'paired_differences.csv'
    if pp.exists():
        pr = rows(pp)
        lines += ['FAIR minus NORMAL:', '', *table(pr, [('Setting', lambda r: r['setting_key']),
                  ('Δ delivered', C('delivered_fair_minus_normal')), ('Δ expectant', C('expectant_fair_minus_normal')),
                  ('Δ last delivery (min)', C('last_delivery_min_fair_minus_normal', 1)),
                  ('Δ mean delivery RED / YELLOW / GREEN', lambda r: ' / '.join(f(r.get(f'mean_delivery_min_{t}_fair_minus_normal'), 1) for t in ('RED', 'YELLOW', 'GREEN'))),
                  ('Δ hospitals used', C('hospitals_used_fair_minus_normal')), ('Δ load CV', C('hospital_load_cv_fair_minus_normal', 3)),
                  ('Δ outbound travel', C('total_outbound_travel_min_fair_minus_normal', 1))], lambda r: r['setting_key']), '']
runs = list(all_runs.values())
if runs:
    lines += ['## Run-level checks', '',
              f"- Distinct runs: {len(runs)}; audits PASS: {sum(r['validation'] == 'PASS' for r in runs)}.",
              f"- Gurobi solves: {sum(int(r['gurobi_solves']) for r in runs)}, statuses: "
              f"{sorted({s for r in runs for s in json.loads(r['solver_status']).keys()})}; MIP gaps "
              f"{sorted({(r['mip_gap'], r['mip_gap_abs']) for r in runs})}.",
              f"- Total solver time {sum(float(r['solver_runtime_total_s']) for r in runs):.1f} s; total run time "
              f"{sum(float(r['total_runtime_s']) for r in runs) / 60:.1f} min; Gurobi {sorted({r['gurobi_version'] for r in runs})}.",
              f"- Routes: {sorted({(r['routes_successful'], r['routes_total']) for r in runs})} successful/total, mode "
              f"{sorted({r['routing_mode'] for r in runs})}.", '']
out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('wrote', out, len(runs), 'runs')
