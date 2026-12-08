"""Build camden_yards_dynamic_1000: the active Dynamic resources with all 1,000 Gold patients.

A separate scenario folder, so the active 300-patient scenario is never modified.
- Resources, hospitals, stations, configuration: copied unchanged from camden_yards_dynamic,
  except config patient_count = 1000.
- Patients: all 1,000 rows of camden_yards_gold/patients.csv. Its first 300 rows are exactly the
  active Dynamic cohort.
- Stage intervals: drawn with experiments.randomize_deterioration.sample_interval (SHA-256 of
  [seed, patient_id, stage]), so each draw depends only on the patient, not on the cohort size.
  The build fails unless patients 1-300 reproduce the saved Dynamic draws exactly.

From dynamic_mci: python -B -m experiments.build_cohort_1000
"""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
from statistics import mean

from experiments.randomize_deterioration import sample_interval
from simulation.patient_progression import STAGE_COLUMNS

BASE = Path(__file__).resolve().parents[1]
DYNAMIC = BASE / 'data/scenarios/camden_yards_dynamic'
GOLD = BASE / 'data/scenarios/camden_yards_gold'
TARGET = BASE / 'data/scenarios/camden_yards_dynamic_1000'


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


def build():
    if TARGET.exists():
        raise FileExistsError(f'{TARGET.name} already exists; it is never overwritten')
    dynamic_patients, gold_patients = rows(DYNAMIC / 'patients.csv'), rows(GOLD / 'patients.csv')
    dynamic_dynamics, gold_dynamics = rows(DYNAMIC / 'patient_dynamics.csv'), rows(GOLD / 'patient_dynamics.csv')
    assert len(gold_patients) == 1000 and gold_patients[:300] == dynamic_patients
    assert [r['patient_id'] for r in gold_dynamics] == [r['patient_id'] for r in gold_patients]
    config = json.loads((DYNAMIC / 'config.json').read_text(encoding='utf-8'))
    settings = config['deterioration_randomization']
    seed = settings['seed']
    ranges = {s: (d['min_minutes'], d['max_minutes']) for s, d in settings['distributions'].items()}
    initial = {p['patient_id']: p['triage'] for p in gold_patients}
    fields = list(dynamic_dynamics[0])
    dynamics, values = [], {s: [] for s in STAGE_COLUMNS}
    for g in gold_dynamics:
        pid = g['patient_id']
        row = {'patient_id': pid, 'stabilization_multiplier': g['stabilization_multiplier']}
        for stage, column in STAGE_COLUMNS.items():
            row[column] = '' if initial[pid] == 'BLACK' else sample_interval(seed, pid, stage, *ranges[stage])
            if initial[pid] != 'BLACK':
                values[stage].append(row[column])
        row['minutes_per_deterioration'] = (g['minutes_per_deterioration'] if initial[pid] == 'BLACK'
                                            else row[STAGE_COLUMNS[initial[pid]]])
        dynamics.append({k: row.get(k, '') for k in fields})
    # The first 300 must reproduce the saved Dynamic draws exactly (as written to CSV).
    def as_text(records):
        return [{k: str(v) for k, v in r.items()} for r in records]
    assert as_text(dynamics[:300]) == as_text(dynamic_dynamics), 'Draws for patients 1-300 differ from Dynamic'
    shutil.copytree(DYNAMIC, TARGET)
    shutil.copy2(GOLD / 'patients.csv', TARGET / 'patients.csv')
    write(TARGET / 'patient_dynamics.csv', dynamics, fields)
    assert rows(TARGET / 'patient_dynamics.csv')[:300] == dynamic_dynamics
    config['patient_count'] = 1000
    (TARGET / 'config.json').write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
    generation = json.loads((DYNAMIC / 'patient_generation.json').read_text(encoding='utf-8'))
    generation.update(patient_count=1000, source_cohort_selection='All 1,000 camden_yards_gold patients; '
                      'the first 300 are the active camden_yards_dynamic cohort.')
    (TARGET / 'patient_generation.json').write_text(json.dumps(generation, indent=2) + '\n', encoding='utf-8')
    randomization = json.loads((DYNAMIC / 'deterioration_randomization.json').read_text(encoding='utf-8'))
    randomization.update(scenario=TARGET.name, draws_per_stage=len(values['GREEN']),
                         sample_statistics_minutes={s: {'min': min(v), 'max': max(v), 'mean': mean(v)}
                                                    for s, v in values.items()})
    (TARGET / 'deterioration_randomization.json').write_text(json.dumps(randomization, indent=2) + '\n', encoding='utf-8')
    counts = {}
    for p in gold_patients:
        counts[p['triage']] = counts.get(p['triage'], 0) + 1
    provenance = {
        'scenario': TARGET.name,
        'classification': 'SYNTHETIC_RESEARCH_COHORT_NOT_CLINICALLY_VALIDATED',
        'purpose': 'Cohort-size robustness run (E4) of the final-report matrix; the active 300-patient '
                   'scenario camden_yards_dynamic is unchanged.',
        'patients': {'source': 'camden_yards_gold/patients.csv', 'count': 1000, 'initial_triage': counts,
                     'first_300_identical_to_camden_yards_dynamic': True},
        'stage_intervals': {'algorithm': randomization['algorithm'], 'settings': settings,
                            'first_300_reproduce_saved_dynamic_draws': True,
                            'new_draws': 'patients P000301-P001000 (non-BLACK)'},
        'resources_and_configuration': 'Copied unchanged from camden_yards_dynamic except patient_count = 1000.',
        'source_sha256': {'camden_yards_gold/patients.csv': sha(GOLD / 'patients.csv'),
                          'camden_yards_gold/patient_dynamics.csv': sha(GOLD / 'patient_dynamics.csv'),
                          'camden_yards_dynamic/patient_dynamics.csv': sha(DYNAMIC / 'patient_dynamics.csv'),
                          'camden_yards_dynamic/config.json': sha(DYNAMIC / 'config.json')},
        'output_sha256': {n: sha(TARGET / n) for n in ('patients.csv', 'patient_dynamics.csv', 'config.json',
                                                       'patient_generation.json', 'deterioration_randomization.json')},
        'created_at_utc': datetime.now(timezone.utc).isoformat()}
    (TARGET / 'cohort_1000_provenance.json').write_text(json.dumps(provenance, indent=2) + '\n', encoding='utf-8')
    return provenance


if __name__ == '__main__':
    p = build()
    print(json.dumps({k: p[k] for k in ('scenario', 'patients', 'stage_intervals')}, indent=2))
