"""Add existing scenario fire units and their complete crews to a copied scenario.

Units are reused from the citywide simulation inventory, not represented as a
verified operational roster. Originals and the one-fire comparison are preserved.
"""
import argparse
import csv
import json
import shutil

from experiments.prepare_gold import BASE, read, sha, validate


def prepare(source_name='camden_yards_gold_300_slower',
            target_name='camden_yards_gold_300_slower_3fire'):
    from pathlib import Path
    if any(Path(name).name != name for name in (source_name,target_name)):
        raise ValueError('Use scenario names, not paths')
    root = BASE / 'data/scenarios'
    source, target, donor = root / source_name, root / target_name, root / 'camden_yards_citywide'
    if target.exists():
        raise FileExistsError('Target scenario exists; refusing to overwrite')
    before = validate(source)
    if before['fire_ems_units'] != 1:
        raise ValueError('Expected a one-fire source scenario')
    source_hashes = {p.name:sha(p) for p in source.iterdir() if p.is_file()}
    donor_hashes = {name:sha(donor / name) for name in ('response_units.csv','ems_personnel.csv')}
    units = read(source / 'response_units.csv')
    people = read(source / 'ems_personnel.csv')
    donor_units = {u['unit_id']:u for u in read(donor / 'response_units.csv')}
    donor_people = read(donor / 'ems_personnel.csv')
    unit_ids = {u['unit_id'] for u in units}
    person_ids = {p['personnel_id'] for p in people}
    ambulance_stations = {a['station_id'] for a in read(source / 'ambulances.csv')}
    additions, new_people = [], []
    for uid, station in [('F002','S002'),('F003','S003')]:
        unit = dict(donor_units[uid])
        if uid in unit_ids or unit['unit_type'] != 'FIRE_EMS' or station not in ambulance_stations:
            raise ValueError('Invalid added fire unit or colocation')
        # These donor units are already at the requested EMS stations.
        if unit['station_id'] != station:
            raise ValueError('Donor station differs from the requested EMS station')
        crew = [dict(p) for p in donor_people if p['unit_id'] == uid]
        if len(crew) != 4 or any(p['personnel_id'] in person_ids for p in crew):
            raise ValueError('Crew size or personnel identifier conflict')
        if any(p['stabilization_capable'] != 'TRUE' for p in crew):
            raise ValueError('Added crew must support stabilization')
        additions.append(unit)
        new_people.extend(crew)
        unit_ids.add(uid)
        person_ids.update(p['personnel_id'] for p in crew)
    shutil.copytree(source,target)
    for name, records in [('response_units.csv',units+additions),('ems_personnel.csv',people+new_people)]:
        with (target / name).open('w',encoding='utf-8',newline='') as stream:
            writer = csv.DictWriter(stream,fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    after = validate(target)
    if (after['ambulances'],after['fire_ems_units'],after['ems_personnel']) != (12,3,36):
        raise ValueError('Unexpected resource totals')
    unchanged = [name for name in source_hashes if name not in ('response_units.csv','ems_personnel.csv','resource_provenance.json')]
    for name in unchanged:
        assert sha(target / name) == source_hashes[name]
    for name,value in source_hashes.items():
        assert sha(source / name) == value
    for name,value in donor_hashes.items():
        assert sha(donor / name) == value
    provenance = {
        'source_scenario':source_name,'source_sha256':source_hashes,
        'donor_scenario':donor.name,'donor_sha256':donor_hashes,
        'before_counts':before,'after_counts':after,
        'added_units':additions,'added_personnel_ids':[p['personnel_id'] for p in new_people],
        'transformation':'Existing F002/F003 and all eight assigned personnel copied from citywide inventory. No resource IDs or personnel fabricated.',
        'colocation':'F002 at EMS station S002; F003 at EMS station S003, as authorized by user.',
        'classification':'Scenario-derived resource records, not a verified real-world apparatus or staffing roster.',
        'care_semantics':'Added personnel participate in existing triage, command, reassessment and stabilization scheduling; they are not restricted exclusively to stabilization.',
        'unchanged_files':unchanged,
        'patient_dynamics':'GREEN 360 minutes, YELLOW 180, RED 30; unchanged from the 300-patient one-fire variant.',
        'source_files_unchanged':True,
        'variant_sha256':{p.name:sha(p) for p in target.iterdir() if p.is_file() and p.name!='resource_provenance.json'},
    }
    (target / 'resource_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8')
    return provenance


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',default='camden_yards_gold_300_slower')
    parser.add_argument('--name',default='camden_yards_gold_300_slower_3fire')
    args=parser.parse_args()
    print(json.dumps(prepare(args.source,args.name),indent=2))
