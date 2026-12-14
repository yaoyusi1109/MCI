"""B1 Cost of incident command today: how much personnel time command takes, and how long an
ambulance clinician holds it before fire personnel take over. Bounds what a non-EMS commander
(e.g. police; skipped TODO) could gain.

Outputs (followup_analysis/B1_command_cost/):
  command_by_run.csv     per run: command person-minutes and share, ambulance-clinician command minutes,
                         transfer minute, final commander unit
  activity_share_E2.csv  share of personnel time by activity, E2 fleet sizes at capacity 0.29 (NORMAL)
  personnel_time_by_activity.png
"""
from common import FOLLOWUP, RUNS, comparisons, read_csv, read_json, run_dir, write_csv

OUT = FOLLOWUP / 'B1_command_cost'


def main():
    exp_of = {}
    for r in comparisons():
        exp_of.setdefault(r['run_key'], r['experiment'])
    rows, shares = [], []
    for d in sorted(p for p in RUNS.iterdir() if p.is_dir()):
        run = run_dir(d.name)
        act = {r['activity']: r for r in read_csv(run / 'ed_personnel_activity_utilization.csv')}
        cmd = read_json(run / 'ed_experiment_summary.json')['incident_command_timeline']
        transfer = next((c['time_min'] for c in cmd if c['action'] == 'TRANSFERRED'), None)
        total = sum(float(r['person_minutes']) for r in act.values())
        rows.append({'run_key': d.name, 'experiment': exp_of.get(d.name, ''), 'run_id': run.name,
                     'command_person_min': float(act.get('COMMAND', {}).get('person_minutes', 0)),
                     'recorded_person_min': round(total, 2),
                     'command_share': round(float(act.get('COMMAND', {}).get('person_minutes', 0)) / total, 4) if total else '',
                     'first_commander_unit': cmd[0]['unit_id'] if cmd else '',
                     'transfer_to_fire_min': transfer,
                     'ambulance_clinician_command_min': transfer if transfer is not None else 1440.0,
                     'final_commander_unit': cmd[-1]['unit_id'] if cmd else ''})
        if d.name.startswith('frac029_N') and d.name.endswith('req00_P300_normal'):
            for a, r in act.items():
                shares.append({'run_key': d.name, 'ambulances': int(d.name[9:11]), 'activity': a,
                               'person_minutes': float(r['person_minutes']),
                               'share': float(r['fraction_of_recorded_post_arrival_time'])})
    write_csv(OUT / 'command_by_run.csv', rows)
    write_csv(OUT / 'activity_share_E2.csv', shares)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fleets = sorted({s['ambulances'] for s in shares})
    acts = ['COMMAND', 'TRIAGING', 'REASSESSING', 'STABILIZING', 'LOADING', 'TO_HOSPITAL', 'TURNOVER', 'RETURN', 'AVAILABLE']
    colors = ['#e45756', '#f58518', '#eeca3b', '#b279a2', '#54a24b', '#4c78a8', '#72b7b2', '#9d755d', '#d0d0d0']
    fig, ax = plt.subplots(figsize=(8, 4.2))
    bottom = [0.0] * len(fleets)
    for a, c in zip(acts, colors):
        v = [next((s['share'] for s in shares if s['ambulances'] == n and s['activity'] == a), 0.0) for n in fleets]
        ax.bar([str(n) for n in fleets], v, bottom=bottom, color=c, label=a.lower())
        bottom = [b + x for b, x in zip(bottom, v)]
    ax.set_xlabel('ambulances (capacity 0.29, NORMAL)')
    ax.set_ylabel('share of recorded personnel time')
    ax.set_title('B1 Where personnel time goes; command is the red sliver at the bottom', fontsize=10)
    ax.legend(fontsize=7, bbox_to_anchor=(1.01, 1), loc='upper left')
    fig.tight_layout()
    fig.savefig(OUT / 'personnel_time_by_activity.png', dpi=150)
    print(f'{len(rows)} runs -> {OUT}')


if __name__ == '__main__':
    main()
