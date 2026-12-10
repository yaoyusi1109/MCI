"""Authoritative, non-destructive reference-to-scenario data preparation.

Default is review-only. --write backs up affected scenario files before applying.
This pipeline never creates/repositions vehicles or crews. Capacity recalculation
is explicit and defaults to a review-only preview; ordinary regeneration preserves it.
"""
import argparse
import csv
from datetime import datetime,timezone
import hashlib
import io
import json
from pathlib import Path
import shutil
from uuid import uuid4
from experiments.hospital_capacity import calculate
from simulation.treatment_spaces import ED_FIELDS,ED,LEGACY,H001_PROVISIONAL,compatibility_rows

BASE=Path(__file__).resolve().parents[1]
REFERENCE=BASE/'data/reference'


def read(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def indexed(rows,key):
    result={row[key]:row for row in rows}
    if len(result)!=len(rows) or '' in result:
        raise ValueError(f'Duplicate or empty {key}')
    return result


def coordinates(row,lat='latitude',lon='longitude',optional=False):
    a,b=row.get(lat,''),row.get(lon,'')
    if optional and not a and not b:
        return
    if not a or not b or not (-90<=float(a)<=90 and -180<=float(b)<=180):
        raise ValueError(f'Invalid coordinate pair {lat}/{lon}')


def merge_rows(existing,reference,key,protected):
    old=indexed(existing,key);ref=indexed(reference,key)
    rows=[];field_sources={}
    for identifier in [*old,*(identifier for identifier in ref if identifier not in old)]:
        scenario=old.get(identifier,{})
        source=ref.get(identifier,{})
        row=dict(scenario);origins={k:'SCENARIO_PRESERVED' for k in row}
        for field,value in source.items():
            if field in protected and scenario.get(field,'')!='':
                continue
            if value!='' or field not in row:
                row[field]=value;origins[field]='REFERENCE'
        rows.append(row);field_sources[identifier]=origins
    # Keep all existing columns, then append newly sourced columns in stable order.
    fields=list(dict.fromkeys(field for row in [*existing,*reference,*rows] for field in row))
    return [{field:row.get(field,'') for field in fields} for row in rows],field_sources


def build_reference_inventory(scenario,reference_dir=None,capacity_config=None,ed_source=None):
    scenario=Path(scenario);reference_dir=Path(reference_dir) if reference_dir else REFERENCE
    sources={name:reference_dir/f'{name}_baltimore.csv' for name in ('hospitals','stations')}
    existing={name:read(scenario/f'{name}.csv') for name in sources}
    references={name:read(path) for name,path in sources.items()}
    # Different IDs in older reference collections must never be joined silently.
    old=indexed(existing['hospitals'],'hospital_id')
    for reference in references['hospitals']:
        previous=old.get(reference['hospital_id'])
        if previous and any(abs(float(previous[k])-float(reference[k]))>0.005 for k in ('latitude','longitude')):
            raise ValueError(f"Hospital identity/location mismatch for {reference['hospital_id']}; explicit crosswalk required")
    hospitals,hospital_sources=merge_rows(existing['hospitals'],references['hospitals'],'hospital_id',
        {'available_beds','licensed_beds_fy2026','imap_license_capacity','trauma_level','latitude','longitude','ambulance_entrance_lat','ambulance_entrance_lon',*ED_FIELDS})
    stations,station_sources=merge_rows(existing['stations'],references['stations'],'station_id',
        {'latitude','longitude','vehicle_exit_lat','vehicle_exit_lon'})
    for h in hospitals:
        if not h.get('available_beds',''):
            raise ValueError(f"No approved available_beds for {h['hospital_id']}; no placeholder or estimate will be invented")
        if int(h['available_beds'])<0:
            raise ValueError('Negative available beds')
        for field in ('licensed_beds_fy2026','imap_license_capacity'):
            if h.get(field,'') and int(h[field])<0:
                raise ValueError(f'Invalid {field}')
        h.setdefault('ambulance_entrance_lat','');h.setdefault('ambulance_entrance_lon','')
        coordinates(h);coordinates(h,'ambulance_entrance_lat','ambulance_entrance_lon',optional=True)
    for s in stations:
        s['vehicle_exit_lat']=s.get('vehicle_exit_lat') or s['latitude']
        s['vehicle_exit_lon']=s.get('vehicle_exit_lon') or s['longitude']
        coordinates(s);coordinates(s,'vehicle_exit_lat','vehicle_exit_lon')
    compatible=read(scenario/'hospital_compatibility.csv')
    ids={h['hospital_id'] for h in hospitals}
    pairs={(r['triage'],r['hospital_id']) for r in compatible}
    if len(pairs)!=len(compatible) or pairs!={(t,h) for t in ('RED','YELLOW','GREEN','BLACK') for h in ids}:
        raise ValueError('Compatibility matrix requires explicit review; pipeline will not manufacture clinical rules')
    station_ids={s['station_id'] for s in stations}
    for name,id_key in [('ambulances.csv','ambulance_id'),('response_units.csv','unit_id')]:
        if (scenario/name).exists():
            for unit in read(scenario/name):
                if unit['station_id'] not in station_ids:
                    raise ValueError(f"Unknown station for {unit[id_key]}")
    report={'schema_version':1,'scenario':scenario.name,
        'source_files':{path.name:{'sha256':sha(path),'role':'IMMUTABLE_REFERENCE'} for path in sources.values()},
        'field_sources':{'hospitals':hospital_sources,'stations':station_sources},
        'available_beds_policy':'Preserve approved scenario value; no implicit 999 or 29% replacement.',
        'clinical_policy':'Preserve existing trauma, coordinates and entrance/exit overrides. Compatibility is read/validated, never regenerated.',
        'inventory_policy':'No ambulances, response units, personnel, patients or dynamics generated, deleted or relocated.',
        'capacity_fields':'Retain both licensed capacity source columns, available_beds and every additional source/scenario column.'}
    if capacity_config is not None:
        hospitals,issues=calculate(hospitals,capacity_config,read(ed_source) if ed_source else None)
        report['capacity_preparation_issues']=issues
        report['capacity_method']=capacity_config['capacity_method']
        report['available_beds_policy']='Explicit requested recalculation with source-backed, separately documented method; ordinary regeneration preserves approved values.'
        if capacity_config['capacity_method']==ED:
            report['clinical_policy']='Approved ED designation matrix generated only for explicit verified or user-approved provisional installation. Trauma labels, coordinates and entrances/exits remain preserved; unsupported receiving scope blocks installation.'
        report['capacity_fields']='Licensed inpatient sources preserved; ED counts, two estimated pools, source/date/definition and provenance retained.'
        if ed_source:report['source_files'][Path(ed_source).name]={'sha256':sha(ed_source),'role':'SOURCE_DERIVED_ED_REVIEW'}
        for h in hospitals:
            origins=report['field_sources']['hospitals'][h['hospital_id']]
            for key in (*ED_FIELDS,'available_beds'):
                if key in h:origins[key]='EXPLICIT_CAPACITY_PREPARATION'
    return hospitals,stations,report


def csv_bytes(rows):
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\r\n')
    writer.writeheader();writer.writerows(rows)
    return stream.getvalue().encode('utf-8')


def prepare_scenario(scenario,write=False,reference_dir=None,backup_root=None,capacity_config=None,ed_source=None):
    scenario=Path(scenario)
    hospitals,stations,report=build_reference_inventory(scenario,reference_dir,capacity_config,ed_source)
    products={'hospitals.csv':csv_bytes(hospitals),'stations.csv':csv_bytes(stations)}
    if capacity_config and capacity_config['capacity_method']==ED and not report.get('capacity_preparation_issues'):
        products['hospital_compatibility.csv']=csv_bytes(compatibility_rows(hospitals))
    if capacity_config:
        config_path=scenario/'config.json'
        updated_config=json.loads(config_path.read_text(encoding='utf-8-sig')) if config_path.exists() else {}
        for key in ('capacity_method','mci_availability_fraction','hospital_availability_fractions','h001_capacity_representation'):
            if key in capacity_config:updated_config[key]=capacity_config[key]
        products['config.json']=(json.dumps(updated_config,indent=2)+'\n').encode('utf-8')
    changed=[name for name,data in products.items() if not (scenario/name).exists() or (scenario/name).read_bytes()!=data]
    summary={'scenario':scenario.name,'mode':'APPLY' if write else 'DRY_RUN',
        'hospitals':len(hospitals),'stations':len(stations),'changed_data_files':changed,
        'source_files':report['source_files'],'provenance_file':'reference_data_provenance.json',
        'resources_and_patients_modified':False}
    if capacity_config:
        summary['hospital_capacity_preview']=[{k:h.get(k) for k in ('hospital_id','capacity_method','available_beds','available_monitored_beds','available_non_monitored_beds','capacity_scope_status')} for h in hospitals]
        summary['capacity_preparation_issues']=report.get('capacity_preparation_issues',[])
    if not write:
        return summary
    if report.get('capacity_preparation_issues'):raise ValueError('Do not install unsupported capacity: '+'; '.join(report['capacity_preparation_issues']))
    provenance=scenario/'reference_data_provenance.json'
    if not changed and provenance.exists() and json.loads(provenance.read_text())==report:
        summary['idempotent_no_changes']=True
        return summary
    protected={p.name:sha(p) for p in scenario.iterdir() if p.is_file() and p.name not in (*products,'reference_data_provenance.json')}
    backup_root=Path(backup_root) if backup_root else BASE/'outputs/input_backups'
    backup=backup_root/('reference_prepare_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8])
    backup.mkdir(parents=True,exist_ok=False)
    for name in [*products,'reference_data_provenance.json']:
        if (scenario/name).exists():shutil.copy2(scenario/name,backup/name)
    (backup/'input_hashes.json').write_text(json.dumps({p.name:sha(p) for p in scenario.iterdir() if p.is_file()},indent=2)+'\n',encoding='utf-8')
    products['reference_data_provenance.json']=(json.dumps(report,indent=2)+'\n').encode('utf-8')
    for name,data in products.items():
        path=scenario/name;temp=path.with_name(path.name+'.'+uuid4().hex+'.tmp')
        try:
            temp.write_bytes(data);temp.replace(path)
        finally:temp.unlink(missing_ok=True)
    assert all(sha(scenario/name)==value for name,value in protected.items())
    for name,info in report['source_files'].items():
        path=Path(ed_source) if ed_source and name==Path(ed_source).name else (Path(reference_dir) if reference_dir else REFERENCE)/name
        assert sha(path)==info['sha256']
    summary['backup_directory']=str(backup)
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario',default='camden_yards_dynamic')
    parser.add_argument('--write',action='store_true',help='Apply after backup; default only reviews proposed output')
    parser.add_argument('--capacity-method',choices=(LEGACY,ED),help='Explicit capacity recalculation; omitted preserves existing approved capacity')
    parser.add_argument('--availability-fraction',type=float)
    parser.add_argument('--ed-source',type=Path)
    parser.add_argument('--h001-capacity-representation',choices=(H001_PROVISIONAL,),help='Explicit approved provisional shared UMMC/trauma inventory; never adds TRU bays')
    args=parser.parse_args()
    if Path(args.scenario).name!=args.scenario:parser.error('Use a scenario name, not a path')
    scenario=BASE/'data/scenarios'/args.scenario
    config=None
    if args.capacity_method:
        from simulation.run_config import load_config
        config=load_config(scenario);config['capacity_method']=args.capacity_method
        if args.availability_fraction is not None:config['mci_availability_fraction']=args.availability_fraction
        if args.h001_capacity_representation is not None:config['h001_capacity_representation']=args.h001_capacity_representation
    elif args.availability_fraction is not None or args.ed_source or args.h001_capacity_representation:parser.error('Capacity options require an explicit --capacity-method')
    print(json.dumps(prepare_scenario(scenario,args.write,capacity_config=config,ed_source=args.ed_source),indent=2))


if __name__=='__main__':main()
