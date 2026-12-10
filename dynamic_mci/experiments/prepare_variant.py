"""Create a nested patient-cohort variant without changing source resources."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import shutil

from experiments.prepare_gold import BASE, read, sha, validate


def cohort(source, count, green_minutes, yellow_minutes):
    if type(count) is not int or count < 1:
        raise ValueError('Patient count must be positive')
    if not all(math.isfinite(n) and n > 0 for n in (green_minutes, yellow_minutes)):
        raise ValueError('Deterioration intervals must be positive and finite')
    all_patients = read(source / 'patients.csv')
    if count > len(all_patients):
        raise ValueError('Requested cohort exceeds source inventory')
    patients = all_patients[:count]
    all_dynamics = read(source / 'patient_dynamics.csv')
    dynamics_by_id = {r['patient_id']: r for r in all_dynamics}
    if len(dynamics_by_id) != len(all_dynamics):
        raise ValueError('Duplicate patient-dynamics IDs')
    if len({p['patient_id'] for p in all_patients}) != len(all_patients):
        raise ValueError('Duplicate patient IDs')
    dynamics = []
    for patient in patients:
        row = dict(dynamics_by_id[patient['patient_id']])
        if patient['triage'] in ('GREEN', 'YELLOW'):
            row['minutes_per_deterioration'] = str(
                green_minutes if patient['triage'] == 'GREEN' else yellow_minutes)
        dynamics.append(row)
    return patients, dynamics


def prepare(source_name, target_name, count=300, green_minutes=360, yellow_minutes=180):
    root = BASE / 'data/scenarios'
    if any(Path(name).name != name for name in (source_name, target_name)):
        raise ValueError('Use scenario names, not paths')
    source, target = root / source_name, root / target_name
    if target.exists():
        raise FileExistsError('Variant already exists; refusing to overwrite')
    counts = validate(source)
    patients, dynamics = cohort(source, count, green_minutes, yellow_minutes)
    source_hashes = {p.name: sha(p) for p in source.iterdir() if p.is_file()}
    skip = {'patients.csv','patient_dynamics.csv','patient_generation.json','resource_provenance.json'}
    shutil.copytree(source, target, ignore=shutil.ignore_patterns(*skip))
    for name, rows in [('patients.csv',patients),('patient_dynamics.csv',dynamics)]:
        with (target / name).open('x', newline='', encoding='utf-8') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    config = json.loads((source / 'config.json').read_text(encoding='utf-8-sig'))
    config.update(patient_count=count, ambulance_count=None, hospital_assignment_policy='NORMAL')
    (target / 'config.json').write_text(json.dumps(config, indent=2)+'\n',encoding='utf-8')
    generation = json.loads((source / 'patient_generation.json').read_text())
    generation.update(patient_count=count, source_scenario=source_name,
        source_cohort_selection=f'First {count} original records; IDs and initial triage unchanged.',
        prefix_distributions={str(n):dict(Counter(p['triage'] for p in patients[:n]))
                              for n in sorted({min(count,n) for n in (50,100,250,500,count)})},
        minutes_per_deterioration={**generation['minutes_per_deterioration'],
                                   'GREEN':green_minutes,'YELLOW':yellow_minutes},
        parameter_provenance='GREEN six hours requested by user; YELLOW three hours is an explicit modeling assumption for this run. RED and stabilization inherited.',
        interval_semantics='Existing simulator attaches each interval to the patient across later stages; active stabilization slows exposure accumulation. No clinical logic changed.')
    (target / 'patient_generation.json').write_text(json.dumps(generation,indent=2)+'\n',encoding='utf-8')
    resources = ['ambulances.csv','response_units.csv','ems_personnel.csv','hospitals.csv',
                 'stations.csv','hospital_compatibility.csv','incidents.csv']
    assert validate(target) == counts
    for name in resources:
        assert sha(target / name) == source_hashes[name]
    assert all(sha(source / name)==value for name,value in source_hashes.items())
    provenance = {
        'source_scenario':source_name,'source_scenario_sha256':source_hashes,
        'source_resource_provenance':f'data/scenarios/{source_name}/resource_provenance.json',
        'resource_counts':counts,'resources_byte_identical_to_source':resources,
        'patient_count':count,'initial_triage_distribution':dict(Counter(p['triage'] for p in patients)),
        'changed_parameters':{'GREEN_minutes_per_deterioration':green_minutes,
                              'YELLOW_minutes_per_deterioration':yellow_minutes},
        'classification':'Synthetic patient dynamics; no clinically validated deterioration claims.',
        'source_files_unchanged':True,
        'variant_sha256':{p.name:sha(p) for p in target.iterdir() if p.is_file()},
    }
    (target / 'resource_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8')
    return provenance


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',default='camden_yards_gold')
    parser.add_argument('--name',default='camden_yards_gold_300_slower')
    parser.add_argument('--patients',type=int,default=300)
    parser.add_argument('--green-minutes',type=float,default=360)
    parser.add_argument('--yellow-minutes',type=float,default=180)
    args=parser.parse_args()
    print(json.dumps(prepare(args.source,args.name,args.patients,args.green_minutes,args.yellow_minutes),indent=2))
