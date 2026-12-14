"""B2 (F1) Fraction 1.0: the 300-patient cohort at every published ED space, next to 0.29 and 0.60,
and the near-unconstrained legacy run. Reads the comparison tables.

Outputs (followup_analysis/B2_full_capacity/):
  full_capacity_outcomes.csv  fraction x ambulances x policy: delivered/expectant/unserved, cleared,
                              last delivery, mean RED/YELLOW/GREEN delivery, beds used by pool
  full_capacity_outcomes.png
"""
from common import FOLLOWUP, LEGACY_RUN, comparisons, read_json, write_csv

OUT = FOLLOWUP / 'B2_full_capacity'
COLS = ['run_key', 'availability_fraction', 'ambulances_requested', 'policy', 'delivered', 'expectant', 'unserved',
        'incident_cleared', 'last_delivery_min', 'mean_delivery_min_RED', 'mean_delivery_min_YELLOW',
        'mean_delivery_min_GREEN', 'initial_monitored', 'admitted_monitored', 'initial_non_monitored',
        'admitted_non_monitored', 'total_outbound_travel_min', 'validation']


def main():
    seen, rows = set(), []
    for r in comparisons():
        if (r['run_key'] in seen or r['patients_requested'] != '300' or r['private_request_min'] != '0'
                or r['availability_fraction'] not in ('0.29', '0.6', '1.0') or r['ambulances_requested'] not in ('12', '24', '49')
                or r['bed_ratio'] or r['bed_split'] or r['distance_profile'] or r['deterioration_scale'] not in ('', '1.0')
                or r['green_hold'] != 'True' or r['optimizer_observation'] != 'NORMAL' or r.get('dispatch_rule') not in (None, '', 'GUROBI')):
            continue
        seen.add(r['run_key'])
        rows.append({c: r[c] for c in COLS})
    rows.sort(key=lambda r: (float(r['availability_fraction']), int(r['ambulances_requested']), r['policy']))
    legacy = read_json(LEGACY_RUN / 'baseline_summary.json')
    rows.append({'run_key': 'legacy integrated_20261208_023023_ab90e7ce (old method: 1,371 inpatient beds, no space types)',
                 'availability_fraction': 'legacy', 'ambulances_requested': 49, 'policy': 'NORMAL', 'delivered': 297,
                 'expectant': 3, 'unserved': 0, 'incident_cleared': legacy.get('completed_incident'),
                 'last_delivery_min': legacy.get('observed_delivery_makespan_min')})
    write_csv(OUT / 'full_capacity_outcomes.csv', rows, COLS)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
    for ax, n in zip(axes, ('12', '24', '49')):
        labels, d, e, u = [], [], [], []
        for f in ('0.29', '0.6', '1.0'):
            for p in ('NORMAL', 'FAIR'):
                r = next((x for x in rows if x['availability_fraction'] == f and x['ambulances_requested'] == n and x['policy'] == p), None)
                if r:
                    labels.append(f"{f}\n{p[0]}")
                    d.append(int(r['delivered'])); e.append(int(r['expectant'])); u.append(int(r['unserved']))
        ax.bar(labels, d, color='#54a24b', label='delivered')
        ax.bar(labels, e, bottom=d, color='#9d755d', label='expectant (modeled, not death)')
        ax.bar(labels, u, bottom=[a + b for a, b in zip(d, e)], color='#bab0ac', label='unserved at 24 h')
        ax.set_title(f'{n} ambulances', fontsize=10)
        ax.set_xlabel('availability fraction / policy (N = NORMAL, F = FAIR)', fontsize=8)
    axes[0].set_ylabel('patients (300)')
    axes[2].legend(fontsize=8, loc='lower right')
    fig.suptitle('B2 Fraction 1.0 (all published ED spaces) vs 0.29 and 0.60', fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / 'full_capacity_outcomes.png', dpi=150)
    print(f'{len(rows)} rows -> {OUT}')


if __name__ == '__main__':
    main()
