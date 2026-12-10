"""Prepare gold from reference geography and existing 12-ambulance/one-fire inventory.

From dynamic_mci: python -m experiments.prepare_gold --update-dynamic
Only --update-dynamic authorizes replacing dynamic hospitals/stations/config.
Original files are backed up locally before replacement. No resources are made up.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from uuid import uuid4

from experiments.generate_patients import write_inventory
from experiments.prepare_reference_data import build_reference_inventory

BASE = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def csv_write(path, records):
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def validate(directory):
    keys = {'hospitals': 'hospital_id', 'stations': 'station_id',
            'ambulances': 'ambulance_id', 'response_units': 'unit_id',
            'ems_personnel': 'personnel_id', 'incidents': 'incident_id'}
    tables = {name: read(directory / f'{name}.csv') for name in keys}
    for name, key in keys.items():
        ids = [r[key] for r in tables[name]]
        if len(ids) != len(set(ids)):
            raise ValueError(f'Duplicate {name} IDs')
    units = {r['unit_id']: r for r in tables['response_units']}
    stations = {r['station_id'] for r in tables['stations']}
    aids = {r['ambulance_id'] for r in tables['ambulances']}
    if aids != {r['unit_id'] for r in units.values() if r['unit_type'] == 'AMBULANCE'}:
        raise ValueError('Ambulance/response-unit mismatch')
    for unit in units.values():
        if unit['station_id'] not in stations:
            raise ValueError('Unknown unit station')
    for person in tables['ems_personnel']:
        if person['unit_id'] not in units:
            raise ValueError('Unknown personnel unit')
    for a in tables['ambulances']:
        if a['station_id'] != units[a['ambulance_id']]['station_id']:
            raise ValueError('Ambulance station disagreement')
        if sum(p['unit_id'] == a['ambulance_id'] for p in tables['ems_personnel']) != 2:
            raise ValueError('Ambulance needs exactly two crew members')
    for name in ('hospitals', 'stations'):
        for r in tables[name]:
            if not (-90 <= float(r['latitude']) <= 90 and -180 <= float(r['longitude']) <= 180):
                raise ValueError('Invalid coordinates')
    hospitals = {r['hospital_id']: r for r in tables['hospitals']}
    comp = read(directory / 'hospital_compatibility.csv')
    pairs = {(r['triage'], r['hospital_id']) for r in comp}
    if len(pairs) != len(comp) or pairs != {(t,h) for t in ('RED','YELLOW','GREEN','BLACK') for h in hospitals}:
        raise ValueError('Incomplete or duplicate compatibility matrix')
    config_path = directory / 'config.json'
    config = json.loads(config_path.read_text(encoding='utf-8-sig')) if config_path.exists() else {}
    from simulation.treatment_spaces import ED, capacity_inputs, compatibility_rows
    if config.get('capacity_method') == ED:
        capacity_inputs(tables['hospitals'], config)
        expected = {(r['triage'], r['hospital_id']): bool(r['compatible'])
                    for r in compatibility_rows(tables['hospitals'])}
    else:
        expected = {}
        for h, hospital in hospitals.items():
            trauma = hospital['trauma_level'] in ('PARC','I','II')
            expected.update({(t,h): allowed for t,allowed in
                {'RED':trauma,'YELLOW':True,'GREEN':not trauma,'BLACK':False}.items()})
    for r in comp:
        if r['compatible'] not in ('0','1') or (r['compatible'] == '1') != expected[r['triage'],r['hospital_id']]:
            raise ValueError('Compatibility differs from configured capacity policy')
    return {**{name: len(rows) for name, rows in tables.items()},
            'fire_ems_units': sum(r['unit_type'] == 'FIRE_EMS' for r in units.values()),
            'active_stations': len({r['station_id'] for r in units.values()}),
            'hospital_compatibility': len(comp)}


def prepare(update_dynamic=False):
    source = BASE / 'data/scenarios/camden_yards_dynamic'
    target = BASE / 'data/scenarios/camden_yards_gold'
    if target.exists():
        raise FileExistsError('Gold scenario exists; refusing to overwrite')
    counts = validate(source)
    if (counts['ambulances'], counts['fire_ems_units'], counts['ems_personnel']) != (12,1,28):
        raise ValueError('Expected existing 12 ambulance units plus one fire unit and 28 people')
    refs = [BASE / f'data/reference/{name}_baltimore.csv' for name in ('hospitals','stations')]
    ref_hashes = {p.name: sha(p) for p in refs}
    hospitals,stations,reference_provenance=build_reference_inventory(source)
    backup = BASE / 'outputs/input_backups' / ('dynamic_' + datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S') + '_' + uuid4().hex[:8])
    backup.mkdir(parents=True, exist_ok=False)
    original_hashes = {p.name: sha(p) for p in source.iterdir() if p.is_file()}
    for name in ('hospitals.csv','stations.csv','config.json'):
        shutil.copy2(source / name, backup / name)
    shutil.copytree(source, target, ignore=shutil.ignore_patterns('patients.csv','patient_dynamics.csv'))
    config = json.loads((source / 'config.json').read_text(encoding='utf-8-sig'))
    config.update(optimization_mode='SEQUENTIAL_DISPATCH', hospital_assignment_policy='NORMAL',
                  ambulance_count=None, patient_count=None, gurobi_mip_gap=0.0, gurobi_mip_gap_abs=0.0)
    for directory in [target] + ([source] if update_dynamic else []):
        csv_write(directory / 'hospitals.csv', hospitals)
        csv_write(directory / 'stations.csv', stations)
        effective = {**config, **({'patient_count': 1000, 'random_seed': 42} if directory == target else {})}
        (directory / 'config.json').write_text(json.dumps(effective, indent=2) + '\n', encoding='utf-8')
        (directory / 'reference_data_provenance.json').write_text(
            json.dumps({**reference_provenance,'scenario':directory.name},indent=2)+'\n',encoding='utf-8')
    incident = read(target / 'incidents.csv')[0]['incident_id']
    write_inventory(target, 1000, 42, incident)
    new_counts = validate(target)
    assert new_counts['stations'] == 99
    assert all(sha(p) == ref_hashes[p.name] for p in refs)
    for name in ('ambulances.csv','response_units.csv','ems_personnel.csv','hospital_compatibility.csv','incidents.csv'):
        assert sha(target / name) == original_hashes[name]
    manifest = {
        'source_code_commit': subprocess.check_output(['git','rev-parse','HEAD'],cwd=BASE,text=True).strip(),
        'resource_source_scenario': source.name, 'reference_sha256': ref_hashes,
        'original_dynamic_sha256': original_hashes,
        'backup_relative_to_application': backup.relative_to(BASE).as_posix(),
        'dynamic_updated_by_explicit_user_instruction': update_dynamic,
        'before_counts': counts, 'after_counts': new_counts,
        'provenance': {'hospital_and_station_attributes': 'Copied from immutable reference CSVs by existing IDs.',
            'available_beds': 'Retained existing 999 placeholders, not measured free beds.',
            'licensed_capacity': 'Reference attributes only, not substituted for MCI intake capacity.',
            'vehicle_exits': 'Existing overrides preserved; other stations use reference coordinates.',
            'resources': 'Existing scenario records copied byte-for-byte; no vehicles or people generated.',
            'patients': 'Approved synthetic cohort; see patient_generation.json.'},
        'remaining_assumptions': ['Existing ambulance placement and staffing are simulation inventory, not verified operational rosters.',
            '99 station locations do not imply 99 ambulances; only 12 stations have assigned units.',
            'Station S030/S032 share a name but have distinct IDs, addresses and coordinates.',
            'Blank hospital specialties are unrecorded, not confirmed absence of specialty services.',
            'Triage compatibility remains the existing modeling rule, not a clinical referral guideline.'],
        'gold_file_sha256': {p.name: sha(p) for p in target.iterdir() if p.is_file()},
    }
    (target / 'resource_provenance.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    (backup / 'transformation_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--update-dynamic', action='store_true')
    print(json.dumps(prepare(parser.parse_args().update_dynamic), indent=2))
