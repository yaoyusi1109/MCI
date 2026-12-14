"""E11 triage-mix summary: average each (mix, size, policy) cell over its 5 replicate samples.

Reads <results-root>/E11_triage_mix/comparison.csv (written by reporting.final_report_comparison)
and writes aggregate.csv and aggregate.md next to it. Each cell reports the mean over replicates and
a 95% confidence half-width (t distribution, n - 1 degrees of freedom). "vs real" columns are paired
within replicate: the same replicate's 'real'-mix run is subtracted before averaging.

From dynamic_mci: python -B -m reporting.triage_mix_summary [--results-root PATH]
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import statistics

from experiments.run_final_report_matrix import DEFAULT_RESULTS

T95 = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571, 8: 2.365, 10: 2.262}
MIXES = ('red', 'yellow', 'green', 'real', 'thirds')
LABEL = {'red': 'all RED', 'yellow': 'all YELLOW', 'green': 'all GREEN', 'real': 'real 7:25:67', 'thirds': 'thirds'}
BEDS = 30


def num(v):
    return None if v in (None, '', 'None') else float(v)


def per_run(r):
    n = int(r['patients_selected'])
    delivered = {t: int(float(r[f'delivered_initial_{t}'])) for t in ('RED', 'YELLOW', 'GREEN')}
    means = {t: num(r[f'mean_delivery_min_{t}']) for t in ('RED', 'YELLOW', 'GREEN')}
    weighted = [(means[t], delivered[t]) for t in means if means[t] is not None and delivered[t]]
    return {'delivered_pct': 100 * float(r['delivered']) / n, 'expectant_pct': 100 * float(r['expectant']) / n,
            'unserved_pct': 100 * float(r['unserved']) / n, 'cleared_pct': 100.0 * (r['incident_cleared'] == 'True'),
            'beds_used_pct': 100 * float(r['delivered']) / BEDS,
            'mean_delivery_min': (sum(m * k for m, k in weighted) / sum(k for _, k in weighted)) if weighted else None,
            'last_delivery_min': num(r['last_delivery_min'])}


def stat(values):
    v = [x for x in values if x is not None]
    if not v:
        return None, None, 0
    m = statistics.fmean(v)
    h = T95.get(len(v), 1.96) * statistics.stdev(v) / len(v) ** 0.5 if len(v) > 1 else None
    return m, h, len(v)


def fmt(m, h, d=1):
    if m is None:
        return '–'
    return f'{m:.{d}f}' + (f' ± {h:.{d}f}' if h is not None else '')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--results-root', type=Path, default=DEFAULT_RESULTS)
    args = parser.parse_args()
    out = args.results_root / 'E11_triage_mix'
    with open(out / 'comparison.csv', encoding='utf-8-sig', newline='') as f:
        runs = list(csv.DictReader(f))
    cells = defaultdict(dict)  # (mix, N, policy) -> replicate -> metrics
    for r in runs:
        lead = r['run_key'].split('_')
        mix, rep = lead[0][3:], int(lead[1][1:])
        n = int(r['patients_selected'])
        cells[(mix, n, r['policy'])][rep] = per_run(r)
    metrics = list(next(iter(next(iter(cells.values())).values())))
    rows = []
    for (mix, n, policy), reps in sorted(cells.items(), key=lambda kv: (kv[0][1], MIXES.index(kv[0][0]), kv[0][2])):
        row = {'mix': mix, 'patients': n, 'patients_per_usable_bed': n / BEDS, 'policy': policy, 'replicates': len(reps)}
        base = cells.get(('real', n, policy), {})
        other = cells.get((mix, n, 'FAIR' if policy == 'NORMAL' else 'NORMAL'), {})
        for k in metrics:
            m, h, _ = stat([x[k] for x in reps.values()])
            row[f'{k}_mean'], row[f'{k}_ci95'] = m, h
            m, h, _ = stat([reps[i][k] - base[i][k] for i in reps if i in base
                            and reps[i][k] is not None and base[i][k] is not None])
            row[f'{k}_vs_real_mean'], row[f'{k}_vs_real_ci95'] = m, h
            if policy == 'FAIR':
                m, h, _ = stat([reps[i][k] - other[i][k] for i in reps if i in other
                                and reps[i][k] is not None and other[i][k] is not None])
                row[f'{k}_fair_minus_normal_mean'], row[f'{k}_fair_minus_normal_ci95'] = m, h
        rows.append(row)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with (out / 'aggregate.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    md = ['# E11. Triage mix only (same 30 usable beds, 12 ambulances; mean ± 95% CI over 5 patient samples)', '',
          'Usable beds: 19 monitored (RED/YELLOW) + 11 non-monitored (GREEN). N = 15 / 30 / 60 patients is half,',
          'equal to and double the usable beds. Percentages are of the N patients. "vs real" is paired within replicate.', '']
    for policy in ('NORMAL', 'FAIR'):
        md += [f'## {policy}', '', '| N | Mix | Delivered % | Expectant % | Unserved % | Cleared % | Mean delivery (min) | Last delivery (min) | Delivered % vs real |',
               '| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for r in rows:
            if r['policy'] != policy:
                continue
            md.append(f"| {r['patients']} | {LABEL[r['mix']]} | {fmt(r['delivered_pct_mean'], r['delivered_pct_ci95'])} | "
                      f"{fmt(r['expectant_pct_mean'], r['expectant_pct_ci95'])} | {fmt(r['unserved_pct_mean'], r['unserved_pct_ci95'])} | "
                      f"{fmt(r['cleared_pct_mean'], None, 0)} | {fmt(r['mean_delivery_min_mean'], r['mean_delivery_min_ci95'])} | "
                      f"{fmt(r['last_delivery_min_mean'], r['last_delivery_min_ci95'])} | "
                      f"{fmt(r['delivered_pct_vs_real_mean'], r['delivered_pct_vs_real_ci95']) if r['mix'] != 'real' else '—'} |")
        md.append('')
    md += ['## FAIR minus NORMAL (paired within replicate)', '', '| N | Mix | Δ delivered % | Δ expectant % | Δ mean delivery (min) |',
           '| ---: | --- | ---: | ---: | ---: |']
    for r in rows:
        if r['policy'] == 'FAIR':
            md.append(f"| {r['patients']} | {LABEL[r['mix']]} | {fmt(r['delivered_pct_fair_minus_normal_mean'], r['delivered_pct_fair_minus_normal_ci95'])} | "
                      f"{fmt(r['expectant_pct_fair_minus_normal_mean'], r['expectant_pct_fair_minus_normal_ci95'])} | "
                      f"{fmt(r['mean_delivery_min_fair_minus_normal_mean'], r['mean_delivery_min_fair_minus_normal_ci95'])} |")
    (out / 'aggregate.md').write_text('\n'.join(md) + '\n', encoding='utf-8')
    print(f'{len(runs)} runs, {len(rows)} cells -> {out}')


if __name__ == '__main__':
    main()
