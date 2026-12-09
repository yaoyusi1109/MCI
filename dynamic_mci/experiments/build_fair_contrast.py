"""Build camden_yards_fair_contrast: a scenario where FAIR and NORMAL are expected to differ.

Why the main matrix shows no FAIR effect: compatible beds run out under both policies, so both
fill the same beds. FAIR can only change outcomes when beds do NOT bind and ambulance time does.
This scenario is set up for that:
- Patients: urgent only. The first 25 RED and first 45 YELLOW patients of the 1,000-patient Gold
  cohort (camden_yards_dynamic_1000), rows and saved stage draws copied verbatim, cohort order
  kept. No new patients and no new draws.
- Beds: availability fraction 1.0 (all published ED spaces). The nearest trauma-eligible hospital
  H001 (4.2 min) then has 72 monitored spaces, enough for all 70 patients. NORMAL can send every
  patient there; FAIR must alternate, so every other trip goes to H002 (12.1 min) or farther.
- Ambulances: 12 (scarce relative to 70 urgent patients), so longer trips delay later patients.
  RED patients become BLACK 30-60 untreated minutes after triage, so delays show up as outcomes.
Resources, hospitals, stations and all other settings are copied unchanged from the 1,000 cohort.
A separate folder: no existing scenario is modified.

From dynamic_mci: python -B -m experiments.build_fair_contrast
"""
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'data/scenarios/camden_yards_dynamic_1000'
TARGET = BASE / 'data/scenarios/camden_yards_fair_contrast'
COUNTS = {'RED': 25, 'YELLOW': 45}
AMBULANCES = 12
FRACTION = 1.0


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
    from experiments.hospital_capacity import calculate
    if TARGET.exists():
        raise FileExistsError(f'{TARGET.name} already exists; it is never overwritten')
    patients, dynamics = rows(SOURCE / 'patients.csv'), rows(SOURCE / 'patient_dynamics.csv')
    taken = {t: 0 for t in COUNTS}
    selected = []
    for p in patients:  # cohort order
        t = p['triage']
        if t in COUNTS and taken[t] < COUNTS[t]:
            taken[t] += 1
            selected.append(p)
    assert taken == COUNTS, taken
    ids = {p['patient_id'] for p in selected}
    chosen_dynamics = [d for d in dynamics if d['patient_id'] in ids]
    assert [d['patient_id'] for d in chosen_dynamics] == [p['patient_id'] for p in selected]
    shutil.copytree(SOURCE, TARGET)
    (TARGET / 'cohort_1000_provenance.json').unlink()
    write(TARGET / 'patients.csv', selected, list(patients[0]))
    write(TARGET / 'patient_dynamics.csv', chosen_dynamics, list(dynamics[0]))
    config = json.loads((SOURCE / 'config.json').read_text(encoding='utf-8'))
    config.update(patient_count=len(selected), ambulance_count=AMBULANCES, mci_availability_fraction=FRACTION,
                  hospital_assignment_policy='NORMAL')
    (TARGET / 'config.json').write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
    hospitals = rows(TARGET / 'hospitals.csv')
    recalculated, issues = calculate(hospitals, config)
    write(TARGET / 'hospitals.csv', recalculated, list(hospitals[0]))
    generation = json.loads((SOURCE / 'patient_generation.json').read_text(encoding='utf-8'))
    generation.update(patient_count=len(selected), source_cohort_selection=(
        'First 25 RED and first 45 YELLOW patients of camden_yards_dynamic_1000, in cohort order; '
        'rows and saved stage draws copied verbatim.'))
    (TARGET / 'patient_generation.json').write_text(json.dumps(generation, indent=2) + '\n', encoding='utf-8')
    provenance = {
        'scenario': TARGET.name,
        'classification': 'SYNTHETIC_RESEARCH_SCENARIO_FOR_POLICY_CONTRAST',
        'purpose': 'Show conditions under which FAIR and NORMAL differ: beds do not bind, ambulances do.',
        'patients': {'source': 'camden_yards_dynamic_1000', 'selection': COUNTS,
                     'patient_ids': [p['patient_id'] for p in selected],
                     'draws': 'Copied verbatim; no new patients or draws.'},
        'settings': {'ambulance_count': AMBULANCES, 'mci_availability_fraction': FRACTION,
                     'hospital_assignment_policy_default': 'NORMAL'},
        'capacity_preparation_issues': issues,
        'unchanged': 'Resources, personnel, hospitals (except recalculated availability), stations, '
                     'timing, deterioration settings, GREEN hold, horizon.',
        'source_sha256': {n: sha(SOURCE / n) for n in ('patients.csv', 'patient_dynamics.csv', 'config.json')},
        'output_sha256': {n: sha(TARGET / n) for n in ('patients.csv', 'patient_dynamics.csv', 'config.json', 'hospitals.csv')},
        'created_at_utc': datetime.now(timezone.utc).isoformat()}
    (TARGET / 'fair_contrast_provenance.json').write_text(json.dumps(provenance, indent=2) + '\n', encoding='utf-8')
    return provenance


if __name__ == '__main__':
    p = build()
    print(json.dumps({k: p[k] for k in ('scenario', 'settings')}, indent=2), p['patients']['selection'])
