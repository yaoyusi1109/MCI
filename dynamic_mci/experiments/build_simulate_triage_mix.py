"""Build simulate_camden_yards_triage_mix/<mix>_P<N>_r<k>: cohorts that differ only in triage mix (E11).

Experiment question: with everything else held fixed, how does the RED/YELLOW/GREEN proportion
change the outcome, when the number of patients is below, equal to or above the total usable beds?

Held fixed in every run (set by the matrix, experiments/run_final_report_matrix.py, E11):
- the same hospital beds: availability fraction 0.075 at every hospital, i.e. 30 usable spaces
  (19 monitored at RED/YELLOW-eligible trauma services + 11 non-monitored at GREEN-eligible EDs);
- the same 12 ambulances, personnel, stations, routes, timing, deterioration rules, GREEN hold,
  1,440-minute horizon; NORMAL and FAIR on identical inputs.
Varied:
- mix: red (100% RED), yellow, green, real (the cohort's 7:25:67 RED:YELLOW:GREEN, BLACK excluded),
  thirds (equal);
- size N = 15 / 30 / 60 patients (half / equal / double the 30 usable beds).
Averaged over: 5 replicate patient samples per cell. Replicate k shuffles each triage pool of the
1,000-patient Gold cohort once (seed 'E10-triage-mix-r<k>'); every mix and size takes the first
patients of each shuffled pool it needs (common random numbers), so mixes within a replicate share
patients and differences come from the mix, not from which patients were drawn. Counts per triage
use largest remainder. Patient rows and saved stage draws are copied verbatim, in cohort order.
No new patients or draws; the 1,000-patient source is not modified.

From dynamic_mci: python -B -m experiments.build_simulate_triage_mix
"""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import random
import shutil

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'data/scenarios/camden_yards_dynamic_1000'
ROOT = BASE / 'data/scenarios/simulate_camden_yards_triage_mix'
TRIAGES = ('RED', 'YELLOW', 'GREEN')
MIXES = {'red': (1, 0, 0), 'yellow': (0, 1, 0), 'green': (0, 0, 1), 'real': (7, 25, 67), 'thirds': (1, 1, 1)}
SIZES = (15, 30, 60)
REPLICATES = 5
DROP = ('cohort_1000_provenance.json',)


def rows(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def write(path, records, fields):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def counts(mix, n):
    w = MIXES[mix]
    raw = [n * x / sum(w) for x in w]
    c = [int(v) for v in raw]
    for i in sorted(range(3), key=lambda i: (-(raw[i] - c[i]), i))[:n - sum(c)]:
        c[i] += 1
    return dict(zip(TRIAGES, c))


def folder(mix, n, rep):
    return ROOT / f'{mix}_P{n}_r{rep}'


def build():
    patients, dynamics = rows(SOURCE / 'patients.csv'), rows(SOURCE / 'patient_dynamics.csv')
    order = {p['patient_id']: i for i, p in enumerate(patients)}
    dyn = {d['patient_id']: d for d in dynamics}
    pools = {t: [p for p in patients if p['triage'] == t] for t in TRIAGES}
    config = json.loads((SOURCE / 'config.json').read_text(encoding='utf-8'))
    generation = json.loads((SOURCE / 'patient_generation.json').read_text(encoding='utf-8'))
    if ROOT.exists():
        raise FileExistsError(f'{ROOT.name} already exists; it is never overwritten')
    ROOT.mkdir(parents=True)
    index = []
    for rep in range(1, REPLICATES + 1):
        rng = random.Random(f'E10-triage-mix-r{rep}')
        shuffled = {t: rng.sample(pools[t], len(pools[t])) for t in TRIAGES}
        for mix in MIXES:
            for n in SIZES:
                c = counts(mix, n)
                assert all(c[t] <= len(pools[t]) for t in TRIAGES), (mix, n, c)
                chosen = sorted((p for t in TRIAGES for p in shuffled[t][:c[t]]), key=lambda p: order[p['patient_id']])
                target = folder(mix, n, rep)
                shutil.copytree(SOURCE, target, ignore=shutil.ignore_patterns(*DROP))
                write(target / 'patients.csv', chosen, list(patients[0]))
                write(target / 'patient_dynamics.csv', [dyn[p['patient_id']] for p in chosen], list(dynamics[0]))
                (target / 'config.json').write_text(json.dumps({**config, 'patient_count': n,
                                                                'hospital_assignment_policy': 'NORMAL'}, indent=2) + '\n', encoding='utf-8')
                (target / 'patient_generation.json').write_text(json.dumps({**generation, 'patient_count': n,
                    'source_cohort_selection': f'E10 mix {mix}, N {n}, replicate {rep}: {c}; common shuffled pools '
                                               f'(seed E10-triage-mix-r{rep}); rows and draws copied verbatim.'}, indent=2) + '\n', encoding='utf-8')
                index.append({'folder': target.name, 'mix': mix, 'patients': n, 'replicate': rep, 'counts': c,
                              'patient_ids': [p['patient_id'] for p in chosen],
                              'patients_sha256': sha(target / 'patients.csv'),
                              'patient_dynamics_sha256': sha(target / 'patient_dynamics.csv')})
    provenance = {
        'classification': 'SYNTHETIC_RESEARCH_SCENARIOS_TRIAGE_MIX',
        'builder': 'experiments/build_simulate_triage_mix.py', 'experiment': 'E11_triage_mix',
        'source': SOURCE.relative_to(BASE).as_posix(),
        'source_sha256': {n: sha(SOURCE / n) for n in ('patients.csv', 'patient_dynamics.csv', 'config.json')},
        'mixes_red_yellow_green_weights': MIXES, 'sizes': SIZES, 'replicates': REPLICATES,
        'sampling': 'Per replicate, each triage pool shuffled once; every mix/size takes the first patients it needs.',
        'scenarios': index, 'created_at_utc': datetime.now(timezone.utc).isoformat()}
    (ROOT / 'triage_mix_provenance.json').write_text(json.dumps(provenance, indent=2) + '\n', encoding='utf-8')
    return index


if __name__ == '__main__':
    idx = build()
    print(len(idx), 'scenarios under', ROOT.relative_to(BASE))
    for m in MIXES:
        print(m, {n: counts(m, n) for n in SIZES})
