"""B1 How many beds are needed? From existing runs only (plus F1 fraction 1.0 runs once they exist).

Outputs (followup_analysis/B1_beds_needed/):
  beds_by_run.csv       per run: usable pools, admitted, still blocked by capacity at the horizon,
                        and 'needed' = admitted + capacity-blocked at the horizon (a lower bound for that run)
  minimum_fraction.csv  smallest uniform availability fraction whose usable pools cover the initial-triage need
  legacy_by_hospital.csv beds actually used per hospital in the near-unconstrained legacy run (old capacity method)
  beds_needed.png
"""
import json
from decimal import Decimal, ROUND_FLOOR
import re
import sys

from common import FOLLOWUP, LEGACY_RUN, RUNS, compatibility, read_csv, read_json, run_dir, write_csv

OUT = FOLLOWUP / 'B1_beds_needed'
PATTERN = re.compile(r'^(frac\d{3}_N\d{2}_req00_P300|beds\d{3}_(uniform|r\d)_N49_req00_P300)_(normal|fair)$')


def run_row(key):
    run = run_dir(key)
    trauma, green_ok = compatibility(run)
    cap = read_csv(run / 'capacity_by_space.csv')
    summ = read_json(run / 'ed_experiment_summary.json')
    pool = lambda s, hs, col: sum(int(r[col]) for r in cap if r['space_type'] == s and r['hospital_id'] in hs)
    allh = {r['hospital_id'] for r in cap}
    blocked = {'MONITORED': 0, 'NON_MONITORED': 0}
    for r in read_csv(run / 'ed_unserved_patients.csv'):
        reasons = json.loads(r['no_dispatch_reasons_at_horizon'] or '[]')
        if any(x.endswith('_CAPACITY') for x in reasons):
            blocked[r['required_space_type_at_horizon']] += 1
    cfg = read_json(run / 'resolved_config.json')
    row = {
        'run_key': key, 'run_id': run.name, 'policy': cfg['hospital_assignment_policy'],
        'fraction': cfg['mci_availability_fraction'], 'ambulances': cfg['ambulance_count'],
        'mon_usable_available': pool('MONITORED', trauma, 'initial'),
        'mon_unusable_available': pool('MONITORED', allh - trauma, 'initial'),
        'nonmon_usable_available': pool('NON_MONITORED', green_ok, 'initial'),
        'mon_admitted': pool('MONITORED', allh, 'admitted'),
        'nonmon_admitted': pool('NON_MONITORED', allh, 'admitted'),
        'mon_blocked_at_horizon': blocked['MONITORED'],
        'nonmon_blocked_at_horizon': blocked['NON_MONITORED'],
        'delivered': summ['delivered'], 'expectant': summ['expectant'],
        'unserved': summ['unserved_or_in_transport'] if isinstance(summ['unserved_or_in_transport'], int)
        else sum(summ['unserved_or_in_transport'].values()) if isinstance(summ['unserved_or_in_transport'], dict) else '',
        'cleared': summ['incident_transport_clearance_complete'],
    }
    row['mon_needed_lower_bound'] = row['mon_admitted'] + row['mon_blocked_at_horizon']
    row['nonmon_needed_lower_bound'] = row['nonmon_admitted'] + row['nonmon_blocked_at_horizon']
    return row


def minimum_fraction():
    """Uniform fraction f: floor(spaces*f) per hospital and pool, summed over usable hospitals."""
    run = run_dir('frac029_N49_req00_P300_normal')
    trauma, green_ok = compatibility(run)
    hospitals = read_csv(run / 'scenario_snapshot/hospitals.csv')
    gen = read_json(run / 'scenario_snapshot/patient_generation.json') if (run / 'scenario_snapshot/patient_generation.json').exists() else {}
    patients = read_csv(run / 'patient_results.csv')
    need = {'MONITORED': sum(p['initial'] in ('RED', 'YELLOW') for p in patients),
            'NON_MONITORED': sum(p['initial'] == 'GREEN' for p in patients)}
    def usable(f, col, hs):
        return sum(int((Decimal(h[col]) * Decimal(str(f))).to_integral_value(rounding=ROUND_FLOOR))
                   for h in hospitals if h['hospital_id'] in hs)
    used = {}
    full = RUNS / 'frac100_N49_req00_P300_normal'
    if full.exists():  # F1: beds actually used when every published space is available (incident cleared)
        cap = read_csv(run_dir(full.name) / 'capacity_by_space.csv')
        used = {s: sum(int(r['admitted']) for r in cap if r['space_type'] == s) for s in need}
    rows = []
    for space, col, hs in (('MONITORED', 'ed_monitored_spaces', trauma), ('NON_MONITORED', 'ed_non_monitored_spaces', green_ok)):
        for basis, n in (('initial triage (21 RED + 75 YELLOW / 201 GREEN)', need[space]),
                         ('beds used at fraction 1.0, 49 ambulances, NORMAL (cleared)', used.get(space))):
            if n is None:
                continue
            f_min = next((i / 100 for i in range(1, 101) if usable(i / 100, col, hs) >= n), None)
            rows.append({'space_type': space, 'need_basis': basis, 'need': n,
                         'usable_published_spaces_at_fraction_1': usable(1, col, hs),
                         'usable_at_0.29': usable(0.29, col, hs), 'usable_at_0.60': usable(0.60, col, hs),
                         'minimum_uniform_fraction_covering_need': f_min})
    return rows


def legacy_rows():
    patients = read_csv(LEGACY_RUN / 'patient_results.csv')
    util = {r['hospital_id']: r for r in read_csv(LEGACY_RUN / 'hospital_utilization.csv')}
    rows = []
    for hid in sorted(util):
        mine = [p for p in patients if p['hospital'] == hid and p['status'] == 'DELIVERED']
        rows.append({'hospital_id': hid, 'hospital_name': util[hid]['hospital_name'],
                     'licensed_estimate_beds': util[hid]['initial'], 'beds_used': util[hid]['occupied'],
                     'delivered_initial_RED': sum(p['initial'] == 'RED' for p in mine),
                     'delivered_initial_YELLOW': sum(p['initial'] == 'YELLOW' for p in mine),
                     'delivered_initial_GREEN': sum(p['initial'] == 'GREEN' for p in mine)})
    return rows


def plot(rows, mins):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    e1 = sorted((r for r in rows if r['run_key'].startswith('frac') and r['policy'] == 'NORMAL' and r['ambulances'] in (49, '49')),
                key=lambda r: float(r['fraction']))
    need = {m['space_type']: m['need'] for m in mins if m['need_basis'].startswith('initial')}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharex=True)
    for ax, (space, title, avail) in zip(axes, (('mon', 'RED/YELLOW: monitored space at trauma-eligible services', 'mon_usable_available'),
                                                 ('nonmon', 'GREEN: non-monitored space', 'nonmon_usable_available'))):
        x = [float(r['fraction']) for r in e1]
        ax.plot(x, [r[avail] for r in e1], 'o-', color='#4c78a8', label='usable beds available')
        ax.plot(x, [r[f'{space}_admitted'] for r in e1], 's-', color='#54a24b', label='beds used (admitted)')
        ax.plot(x, [r[f'{space}_needed_lower_bound'] for r in e1], '^--', color='#e45756',
                label='used + still blocked at 24 h')
        ax.axhline(need['MONITORED' if space == 'mon' else 'NON_MONITORED'], color='grey', ls=':',
                   label='initial-triage need')
        ax.set_title(title, fontsize=10)
        ax.set_xlabel('availability fraction (49 ambulances, NORMAL)')
        ax.grid(alpha=.3)
    axes[0].set_ylabel('beds / patients')
    axes[1].legend(fontsize=8, loc='upper left')
    fig.suptitle('B1 How many beds are needed (300 patients)', fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / 'beds_needed.png', dpi=150)


def main():
    keys = sorted(p.name for p in RUNS.iterdir() if PATTERN.match(p.name))
    rows = [run_row(k) for k in keys]
    write_csv(OUT / 'beds_by_run.csv', rows)
    mins = minimum_fraction()
    write_csv(OUT / 'minimum_fraction.csv', mins)
    write_csv(OUT / 'legacy_by_hospital.csv', legacy_rows())
    plot(rows, mins)
    print(f'{len(rows)} runs -> {OUT}')


if __name__ == '__main__':
    sys.exit(main())
