"""B1 Ambulances busy over time (E2 fleet-size and timing runs). Reads the local event logs
(integrated_results.json, git-ignored), so it runs only on the machine that holds the full outputs.

Busy = from PATIENT_ASSIGNED (crew loading starts) to AMBULANCE_RETURNED (after the 60-min turnover
and the drive back). Arrived = after AMBULANCE_ARRIVED at the scene.

Outputs (followup_analysis/B1_ambulance_utilization/):
  busy_timeseries.csv   run_key, minute (15-min grid), arrived, busy
  busy_summary.csv      per run: peak busy, minute of first peak, busy-minutes, minutes when every
                        arrived ambulance was busy, last assignment minute
  ambulances_busy.png
"""
import re

from common import FOLLOWUP, RUNS, read_json, run_dir, write_csv

OUT = FOLLOWUP / 'B1_ambulance_utilization'
PATTERN = re.compile(r'^frac0(29|60)_N\d{2}_req(00|15|30)_P300_(normal|fair)$')
STEP, HORIZON = 0.75, 1440.0


def intervals(run):
    ev = read_json(run / 'integrated_results.json')['events']
    arrived, open_, busy = {}, {}, []
    for e in ev:
        a = e.get('ambulance_id')
        if e['event'] == 'AMBULANCE_ARRIVED':
            arrived.setdefault(a, e['time_min'])
        elif e['event'] == 'PATIENT_ASSIGNED':
            open_[a] = e['time_min']
        elif e['event'] == 'AMBULANCE_RETURNED' and a in open_:
            busy.append((open_.pop(a), e['time_min']))
    busy += [(t, HORIZON) for t in open_.values()]
    return arrived, busy


def main():
    keys = sorted(p.name for p in RUNS.iterdir() if PATTERN.match(p.name))
    series, summary = [], []
    for key in keys:
        run = run_dir(key)
        arrived, busy = intervals(run)
        grid = [i * STEP for i in range(int(HORIZON / STEP) + 1)]
        b = [sum(s <= t < e for s, e in busy) for t in grid]
        a = [sum(t0 <= t for t0 in arrived.values()) for t in grid]
        peak = max(b)
        summary.append({'run_key': key, 'run_id': run.name, 'ambulances': len(arrived), 'trips': len(busy),
                        'peak_busy': peak, 'first_peak_min': grid[b.index(peak)],
                        'busy_ambulance_minutes': round(sum(b) * STEP, 1),
                        'minutes_all_arrived_busy': round(sum(STEP for x, y in zip(b, a) if y and x >= y), 1),
                        'last_assignment_min': max((s for s, _ in busy), default='')})
        series += [{'run_key': key, 'minute': t, 'arrived': y, 'busy': x}
                   for t, x, y in zip(grid, b, a) if abs(t / 15 - round(t / 15)) < 1e-9]
    write_csv(OUT / 'busy_timeseries.csv', series)
    write_csv(OUT / 'busy_summary.csv', summary)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), sharey=True)
    for ax, frac in zip(axes, ('029', '060')):
        for n, c in (('12', '#f58518'), ('24', '#54a24b'), ('49', '#4c78a8')):
            k = f'frac{frac}_N{n}_req00_P300_normal'
            pts = [r for r in series if r['run_key'] == k]
            ax.step([r['minute'] for r in pts], [r['busy'] for r in pts], where='post', color=c, label=f'{n} ambulances')
            ax.axhline(int(n), color=c, ls=':', lw=.8)
        ax.set_title(f'capacity fraction 0.{frac[1:]} (NORMAL)', fontsize=10)
        ax.set_xlabel('minutes since incident start')
        ax.set_xlim(0, 720)
        ax.grid(alpha=.3)
    axes[0].set_ylabel('ambulances busy (loading → return)')
    axes[0].legend(fontsize=8)
    fig.suptitle('B1 Ambulances busy over time (dotted = fleet size); first 12 hours', fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / 'ambulances_busy.png', dpi=150)
    print(f'{len(keys)} runs -> {OUT}')


if __name__ == '__main__':
    main()
