"""Build simulate_camden_yards_all_red / all_yellow / all_green: single-triage cohorts.

Purpose (E9): see how the sequential dispatch behaves when every patient has the same triage, with
compatible beds below, equal to or above the number of patients, and check how close its result is
to incident-level bounds (reporting/optimality_check.py).

Patients: the first 60 patients of one triage category in camden_yards_dynamic_1000, in cohort
order; rows and saved stage draws copied verbatim. No new patients and no new draws.
Everything else (49-ambulance inventory, personnel, hospitals, stations, timing, deterioration
settings, GREEN hold, horizon) is copied unchanged; the matrix sets ambulances and beds per run.
Separate folders: no existing scenario is modified.

From dynamic_mci: python -B -m experiments.build_simulate_single_triage
"""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'data/scenarios/camden_yards_dynamic_1000'
COHORT_SIZE = 60
TARGETS = {t: BASE / f'data/scenarios/simulate_camden_yards_all_{t.lower()}' for t in ('RED', 'YELLOW', 'GREEN')}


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


def build(triage):
    target = TARGETS[triage]
    if target.exists():
        raise FileExistsError(f'{target.name} already exists; it is never overwritten')
    patients, dynamics = rows(SOURCE / 'patients.csv'), rows(SOURCE / 'patient_dynamics.csv')
    selected = [p for p in patients if p['triage'] == triage][:COHORT_SIZE]
    assert len(selected) == COHORT_SIZE, (triage, len(selected))
    ids = {p['patient_id'] for p in selected}
    chosen = [d for d in dynamics if d['patient_id'] in ids]
    assert [d['patient_id'] for d in chosen] == [p['patient_id'] for p in selected]
    shutil.copytree(SOURCE, target)
    (target / 'cohort_1000_provenance.json').unlink()
    write(target / 'patients.csv', selected, list(patients[0]))
    write(target / 'patient_dynamics.csv', chosen, list(dynamics[0]))
    config = json.loads((SOURCE / 'config.json').read_text(encoding='utf-8'))
    config.update(patient_count=COHORT_SIZE, hospital_assignment_policy='NORMAL')
    (target / 'config.json').write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
    generation = json.loads((SOURCE / 'patient_generation.json').read_text(encoding='utf-8'))
    generation.update(patient_count=COHORT_SIZE, source_cohort_selection=(
        f'First {COHORT_SIZE} {triage} patients of camden_yards_dynamic_1000, in cohort order; '
        'rows and saved stage draws copied verbatim.'))
    (target / 'patient_generation.json').write_text(json.dumps(generation, indent=2) + '\n', encoding='utf-8')
    provenance = {
        'scenario': target.name,
        'classification': 'SYNTHETIC_RESEARCH_SCENARIO_SINGLE_TRIAGE',
        'purpose': 'E9: single-triage cohort; beds below/equal/above need set per run by the matrix.',
        'patients': {'source': 'camden_yards_dynamic_1000', 'triage': triage, 'count': COHORT_SIZE,
                     'patient_ids': [p['patient_id'] for p in selected],
                     'draws': 'Copied verbatim; no new patients or draws.'},
        'unchanged': 'Resources, personnel, hospitals, stations, timing, deterioration settings, GREEN hold, horizon.',
        'source_sha256': {n: sha(SOURCE / n) for n in ('patients.csv', 'patient_dynamics.csv', 'config.json')},
        'output_sha256': {n: sha(target / n) for n in ('patients.csv', 'patient_dynamics.csv', 'config.json')},
        'created_at_utc': datetime.now(timezone.utc).isoformat()}
    (target / 'single_triage_provenance.json').write_text(json.dumps(provenance, indent=2) + '\n', encoding='utf-8')
    return target


if __name__ == '__main__':
    for t in TARGETS:
        print('built', build(t).relative_to(BASE))
