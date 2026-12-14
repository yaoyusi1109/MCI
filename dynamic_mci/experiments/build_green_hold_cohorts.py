"""Build two scenarios for testing the GREEN hold (E8).

In the main 300-patient scenario the GREEN hold never binds: urgent patients keep every free
ambulance busy until RED/YELLOW beds run out at minute 120-126, long after initial triage ends
(26.25). These two cohorts isolate the hold's cost and its intended benefit:

- camden_yards_green_only: the first 200 GREEN patients of the 1,000-patient cohort. No urgent
  patient exists, so a held ambulance can only wait: this measures the hold's cost.
- camden_yards_green_late_red: the first 190 GREEN patients plus the 10 RED patients with the
  highest IDs in the 1,000 cohort. Initial triage runs in (ready time, patient ID) order and every
  patient is ready at minute 0, so these RED patients are triaged last. With the hold off,
  ambulances leave with GREEN patients before the RED patients are found; with it on, they wait.
  This measures the benefit the hold is meant to provide.

Rows and saved stage draws are copied verbatim from camden_yards_dynamic_1000 (no new patients or
draws); rows stay in patient-ID order. Beds: availability fraction 1.0 (225 non-monitored spaces
in total), so GREEN capacity does not bind. Everything else is copied unchanged. Separate folders:
no existing scenario is modified, and an existing target is never overwritten.

From dynamic_mci: python -B -m experiments.build_green_hold_cohorts
"""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'data/scenarios/camden_yards_dynamic_1000'
FRACTION = 1.0
COHORTS = {
    'camden_yards_green_only': {'GREEN': ('first', 200)},
    'camden_yards_green_late_red': {'GREEN': ('first', 190), 'RED': ('last', 10)},
}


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


def select(patients, rule):
    ids = set()
    for triage, (end, n) in rule.items():
        of_type = [p['patient_id'] for p in patients if p['triage'] == triage]
        assert len(of_type) >= n, (triage, n)
        ids.update(of_type[:n] if end == 'first' else of_type[-n:])
    return [p for p in patients if p['patient_id'] in ids]  # cohort (ID) order


def build(name, rule):
    from experiments.hospital_capacity import calculate
    target = BASE / 'data/scenarios' / name
    if target.exists():
        raise FileExistsError(f'{name} already exists; it is never overwritten')
    patients, dynamics = rows(SOURCE / 'patients.csv'), rows(SOURCE / 'patient_dynamics.csv')
    assert {p['ready_min'] for p in patients} == {'0'}, 'triage order assumes every patient ready at 0'
    selected = select(patients, rule)
    ids = [p['patient_id'] for p in selected]
    chosen_dynamics = [d for d in dynamics if d['patient_id'] in set(ids)]
    assert [d['patient_id'] for d in chosen_dynamics] == ids
    shutil.copytree(SOURCE, target)
    (target / 'cohort_1000_provenance.json').unlink()
    write(target / 'patients.csv', selected, list(patients[0]))
    write(target / 'patient_dynamics.csv', chosen_dynamics, list(dynamics[0]))
    config = json.loads((SOURCE / 'config.json').read_text(encoding='utf-8'))
    config.update(patient_count=len(selected), mci_availability_fraction=FRACTION,
                  hospital_assignment_policy='NORMAL')
    (target / 'config.json').write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
    hospitals = rows(target / 'hospitals.csv')
    recalculated, issues = calculate(hospitals, config)
    write(target / 'hospitals.csv', recalculated, list(hospitals[0]))
    counts = {t: n for t, (_, n) in rule.items()}
    description = '; '.join(f"{end} {n} {t}" for t, (end, n) in rule.items())
    generation = json.loads((SOURCE / 'patient_generation.json').read_text(encoding='utf-8'))
    generation.update(patient_count=len(selected), source_cohort_selection=(
        f'{description} patients of camden_yards_dynamic_1000 by patient ID; rows and saved stage '
        'draws copied verbatim, kept in patient-ID order.'))
    (target / 'patient_generation.json').write_text(json.dumps(generation, indent=2) + '\n', encoding='utf-8')
    provenance = {
        'scenario': name,
        'classification': 'SYNTHETIC_RESEARCH_SCENARIO_FOR_GREEN_HOLD_TEST',
        'purpose': ('Cost of the GREEN hold when no urgent patient exists.' if 'RED' not in rule else
                    'Benefit of the GREEN hold when RED patients are triaged last.'),
        'patients': {'source': 'camden_yards_dynamic_1000', 'selection': counts, 'rule': description,
                     'patient_ids': ids,
                     'triage_order_note': 'Initial triage runs in (ready_min, patient_id) order; all ready_min are 0.',
                     'draws': 'Copied verbatim; no new patients or draws.'},
        'settings': {'mci_availability_fraction': FRACTION, 'hospital_assignment_policy_default': 'NORMAL'},
        'capacity_preparation_issues': issues,
        'unchanged': 'Resources, personnel, hospitals (except recalculated availability), stations, '
                     'timing, deterioration settings, GREEN hold default, horizon.',
        'source_sha256': {n: sha(SOURCE / n) for n in ('patients.csv', 'patient_dynamics.csv', 'config.json')},
        'output_sha256': {n: sha(target / n) for n in ('patients.csv', 'patient_dynamics.csv', 'config.json', 'hospitals.csv')},
        'created_at_utc': datetime.now(timezone.utc).isoformat()}
    (target / 'green_hold_cohort_provenance.json').write_text(json.dumps(provenance, indent=2) + '\n', encoding='utf-8')
    return provenance


if __name__ == '__main__':
    for name, rule in COHORTS.items():
        p = build(name, rule)
        print(name, p['patients']['selection'], p['patients']['patient_ids'][-3:])
