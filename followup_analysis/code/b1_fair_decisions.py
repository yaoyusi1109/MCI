"""B1 Where FAIR changed decisions, and what it cost. Existing comparison tables only.

Outputs (followup_analysis/B1_fair_decisions/):
  fair_by_setting.csv     one row per FAIR/NORMAL pair: FAIR-affected assignments, justified repeats,
                          extra outbound minutes (local, same patient, same decision time) and the
                          paired FAIR-minus-NORMAL outcome differences
  fair_by_experiment.csv  totals per experiment
  fair_decisions.png
"""
from collections import defaultdict

from common import FOLLOWUP, comparisons, write_csv

OUT = FOLLOWUP / 'B1_fair_decisions'
num = lambda v: float(v) if v not in ('', None) else 0.0


def main():
    rows = comparisons()
    seen, pairs = set(), []
    by_setting = defaultdict(dict)
    for r in rows:
        by_setting[(r['experiment'], r['setting_key'])][r['policy']] = r
    for (exp, key), p in sorted(by_setting.items()):
        if 'FAIR' not in p or 'NORMAL' not in p:
            continue
        # A setting shared by several experiments is listed under each; 'first_listing' marks one copy.
        f, n = p['FAIR'], p['NORMAL']
        pairs.append({
            'experiment': exp, 'setting_key': key, 'first_listing': key not in seen,
            'fair_assignments_affected': int(num(f['fair_assignments_affected'])),
            'fair_justified_repeats': int(num(f['fair_consecutive_exceptions'])),
            'fair_extra_outbound_min': round(num(f['fair_additional_outbound_travel_min']), 2),
            'delta_delivered': int(num(f['delivered']) - num(n['delivered'])),
            'delta_expectant': int(num(f['expectant']) - num(n['expectant'])),
            'delta_mean_delivery_RED_min': round(num(f['mean_delivery_min_RED']) - num(n['mean_delivery_min_RED']), 2),
            'delta_total_outbound_min': round(num(f['total_outbound_travel_min']) - num(n['total_outbound_travel_min']), 2),
        })
        seen.add(key)
    write_csv(OUT / 'fair_by_setting.csv', pairs)
    agg = defaultdict(lambda: defaultdict(float))
    for r in pairs:
        a = agg[r['experiment']]
        a['pairs'] += 1
        for k in ('fair_assignments_affected', 'fair_justified_repeats', 'fair_extra_outbound_min', 'delta_delivered', 'delta_expectant'):
            a[k] += r[k]
        a['pairs_with_fewer_deliveries'] += r['delta_delivered'] < 0
        a['pairs_with_more_deliveries'] += r['delta_delivered'] > 0
    exp_rows = [{'experiment': e, **{k: round(v, 2) for k, v in a.items()}} for e, a in agg.items()]
    write_csv(OUT / 'fair_by_experiment.csv', exp_rows)

    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    pairs_all, pairs = pairs, [r for r in pairs if r['first_listing']]
    x = [r['fair_assignments_affected'] for r in pairs]
    y = [r['delta_delivered'] for r in pairs]
    exps = sorted({r['experiment'] for r in pairs})
    cmap = plt.get_cmap('tab20')
    for i, e in enumerate(exps):
        sel = [k for k, r in enumerate(pairs) if r['experiment'] == e]
        ax.scatter([x[k] for k in sel], [y[k] for k in sel], s=28, color=cmap(i % 20), label=e)
    ax.axhline(0, color='grey', lw=.8)
    ax.set_xlabel('assignments FAIR changed (per run)')
    ax.set_ylabel('FAIR minus NORMAL: delivered')
    ax.set_title('B1 FAIR: how often it changes a decision, and the effect on deliveries', fontsize=10)
    ax.legend(fontsize=7, ncol=2)
    ax.grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(OUT / 'fair_decisions.png', dpi=150)
    print(f'{len(pairs)} unique pairs, {len(pairs_all)} listings -> {OUT}')


if __name__ == '__main__':
    main()
