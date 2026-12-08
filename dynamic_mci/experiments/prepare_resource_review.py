"""Prepare a review-only expanded inventory; never install it into a scenario.

Adds authorized hypothetical private resources to copies of the existing records.
The draft deliberately contains no patients/config and is not an executable run.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
from uuid import uuid4

from experiments.prepare_gold import BASE,read,sha,validate
from experiments.audit_resource_expansion import capacity_rows
from simulation.run_config import DEFAULTS

DEFAULT_DEPOT_REVIEW=BASE/'outputs/resource_expansion_review/audit_20261208_012330_7953f1c0/private_depot_review.csv'
METADATA=['provider','ownership','resource_category','service_level','prepositioned',
          'request_min','mobilization_delay_min','availability_basis','data_provenance']


def write_csv(path,records):
    fields=list(dict.fromkeys(key for row in records for key in row))
    with path.open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(records)


def build_review(output=None,depot_review=None):
    source=BASE/'data/scenarios/camden_yards_dynamic'
    source_hashes={p.name:sha(p) for p in source.iterdir() if p.is_file()}
    original={name:read(source/(name+'.csv')) for name in ('ambulances','response_units','ems_personnel','stations','hospitals','hospital_compatibility','incidents')}
    counts=validate(source)
    if (counts['ambulances'],counts['fire_ems_units'],counts['ems_personnel'])!=(12,3,36):
        raise ValueError('Expected the preserved municipal 12-ambulance/three-fire inventory')
    config=json.loads((BASE/'config/model_defaults.json').read_text())
    assert (config['hospital_assignment_policy'],config['patient_count'],config['ambulance_count'])==('NORMAL',None,None)
    assert (DEFAULTS['hospital_assignment_policy'],DEFAULTS['patient_count'],DEFAULTS['ambulance_count'])==('NORMAL',None,None)
    depot_path=Path(depot_review) if depot_review else DEFAULT_DEPOT_REVIEW
    depots=read(depot_path)
    if len(depots)!=7 or len({d['depot_id'] for d in depots})!=7:
        raise ValueError('Expected seven unique reviewed depot sites')
    out=Path(output) if output else BASE/'outputs/resource_expansion_review'/('inventory_draft_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8])
    if out.resolve().is_relative_to(source.resolve()):
        raise ValueError('Review output cannot be inside the active scenario')
    out.mkdir(parents=True,exist_ok=False)
    draft=out/'inventory_draft';draft.mkdir()
    shutil.copytree(source,out/'input_backup/camden_yards_dynamic')
    shutil.copy2(BASE/'config/model_defaults.json',out/'input_backup/model_defaults.json')
    units_by_id={u['unit_id']:u for u in original['response_units']}
    def metadata(provider,category,level,request=0,mobilization=0,event=False,source_text=''):
        return {'provider':provider,'ownership':'MUNICIPAL' if category in ('MUNICIPAL_EMS','FIRE_EMS') else ('UNKNOWN_PRIVATE' if category=='HOSPITAL_STAGED_PRIVATE' else 'PRIVATE_ASSUMED'),
                'resource_category':category,'service_level':level,'prepositioned':'TRUE' if event else 'FALSE',
                'request_min':str(request),'mobilization_delay_min':str(mobilization),
                'availability_basis':'EXISTING_SCENARIO' if category in ('MUNICIPAL_EMS','FIRE_EMS') else 'AUTHORIZED_SYNTHETIC_AVAILABILITY_PENDING_ASSUMPTION_APPROVAL',
                'data_provenance':source_text}
    def existing_meta(uid):
        u=units_by_id[uid];fire=u['unit_type']=='FIRE_EMS'
        return metadata('BCFD','FIRE_EMS' if fire else 'MUNICIPAL_EMS','MIXED_FIRE_EMS' if fire else 'ALS_EXISTING_SCENARIO',
                        request=u.get('dispatch_min','0'),source_text=f'Preserved camden_yards_dynamic resource {uid}; existing placement and staffing are scenario records, not independently verified rosters.')
    ambulances=[{**r,**{k:v for k,v in existing_meta(r['ambulance_id']).items() if k not in r}} for r in original['ambulances']]
    units=[{**r,**{k:v for k,v in existing_meta(r['unit_id']).items() if k not in r}} for r in original['response_units']]
    people=[{**r,**{k:v for k,v in existing_meta(r['unit_id']).items() if k not in r}} for r in original['ems_personnel']]
    stations=[dict(r) for r in original['stations']]
    staging=[];event_ambulances=[];event_units=[]
    def stage(sid,name,lat,lon,provider,category,address='',confidence='',provenance=''):
        row={'station_id':sid,'station_name':name,'street_address':address,'city':'','jurisdiction':'',
             'staffing':'SCENARIO_ASSUMPTION','latitude':str(lat),'longitude':str(lon),'km_to_camden_yards':'',
             'vehicle_exit_lat':str(lat),'vehicle_exit_lon':str(lon),'provider':provider,'resource_category':category,
             'coordinate_confidence':confidence,'data_provenance':provenance}
        stations.append(row);staging.append(row)
    def add_ambulance(aid,sid,provider,category,mobilization,provenance,event=False):
        meta=metadata(provider,category,'ALS_ASSUMED',mobilization=mobilization,event=event,source_text=provenance)
        a={'ambulance_id':aid,'station_id':sid,'status':'AVAILABLE_AT_MCI' if event else 'AT_STATION',
           'available_min':'0','capacity_patients':'1',**meta}
        u={'unit_id':aid,'unit_type':'AMBULANCE','station_id':sid,'dispatch_min':str(mobilization),
           'status':'ON_SCENE' if event else 'AT_STATION',**meta,
           'initial_travel_policy':'PREPOSITIONED_ZERO_TRAVEL' if event else 'VALHALLA_REQUIRED'}
        (event_ambulances if event else ambulances).append(a)
        (event_units if event else units).append(u)
        for role in ('ALS','BLS'):
            people.append({'personnel_id':aid+'_'+role,'unit_id':aid,'qualification':role,
                           'triage_capable':'TRUE','stabilization_capable':'TRUE',
                           'command_eligible':'TRUE' if event and role=='ALS' else 'FALSE',**meta})
    incident=original['incidents'][0]
    lat,lon=incident['pickup_latitude'],incident['pickup_longitude']
    stage('S_EVT_CCP','Camden Yards CCP MedStar event standby (assumed)',lat,lon,'MEDSTAR','EVENT_STANDBY',
          incident.get('pickup_address',''),'EXISTING_INCIDENT_CCP','Existing incidents.csv pickup coordinates; event standby is user-authorized assumption.')
    for i in (1,2):
        add_ambulance(f'A_EVT_{i:03d}','S_EVT_CCP','MEDSTAR','EVENT_STANDBY',0,
                      'Two user-authorized MedStar ALS event ambulances at CCP from minute zero; no verified event contract or fleet count implied.',True)
    for hospital in original['hospitals']:
        hid=hospital['hospital_id'];sid='S_HOSP_'+hid
        entrance=bool(hospital.get('ambulance_entrance_lat') and hospital.get('ambulance_entrance_lon'))
        lat=hospital['ambulance_entrance_lat'] if entrance else hospital['latitude']
        lon=hospital['ambulance_entrance_lon'] if entrance else hospital['longitude']
        provenance=f'Existing hospitals.csv {hid}; staging point uses '+('documented ambulance entrance.' if entrance else 'hospital reference coordinates; entrance unverified.')
        stage(sid,hospital['name']+' private staging (assumed)',lat,lon,'PRIVATE_UNSPECIFIED','HOSPITAL_STAGED_PRIVATE',
              confidence='EXISTING_HOSPITAL_ENTRANCE' if entrance else 'EXISTING_HOSPITAL_REFERENCE_POINT',provenance=provenance)
        for i in (1,2):
            add_ambulance(f'A_HOSP_{hid}_{i:02d}',sid,'PRIVATE_UNSPECIFIED','HOSPITAL_STAGED_PRIVATE',10,
                          provenance+' Two private ambulances per hospital are a synthetic availability assumption, not hospital ownership.')
    for index,depot in enumerate(depots,1):
        lat=depot.get('preferred_latitude_for_review') or depot['latitude']
        lon=depot.get('preferred_longitude_for_review') or depot['longitude']
        if not lat or not lon or depot['geocode_status']!='ONE_MATCH':
            raise ValueError(f"Missing reviewed coordinate for {depot['depot_id']}")
        sid=f'S_DEPOT_{index:03d}'
        provenance=depot['source_url']+'; '+depot['notes']+'; '+depot.get('coordinate_review_note','')
        stage(sid,depot['provider']+' candidate staging (assumed)',lat,lon,depot['provider'],'PRIVATE_DEPOT',
              depot['candidate_address'],depot['address_confidence']+' / CENSUS_STREET_INTERPOLATION',provenance)
        add_ambulance(f'A_DEPOT_{index:03d}',sid,depot['provider'],'PRIVATE_DEPOT',15,
                      provenance+' One ambulance and two personnel assumed; not evidence of a continuously staffed depot.')
    ambulances=event_ambulances+ambulances;units=event_units+units
    tables={'ambulances':ambulances,'response_units':units,'ems_personnel':people,'stations':stations}
    for name,rows in tables.items():write_csv(draft/(name+'.csv'),rows)
    for name in ('hospitals','hospital_compatibility','incidents'):
        shutil.copy2(source/(name+'.csv'),draft/(name+'.csv'))
    after=validate(draft)
    if (after['ambulances'],after['fire_ems_units'],after['ems_personnel'],after['stations'])!=(49,3,110,121):
        raise ValueError('Expanded inventory totals do not match the authorized target')
    for name,key in [('ambulances','ambulance_id'),('response_units','unit_id'),('ems_personnel','personnel_id'),('stations','station_id')]:
        new={r[key]:r for r in tables[name]}
        for old in original[name]:
            if any(new[old[key]].get(k)!=value for k,value in old.items()):
                raise ValueError(f'An existing {name} record changed')
    assert [a['ambulance_id'] for a in ambulances[:2]]==['A_EVT_001','A_EVT_002']
    for size in (2,8,12,24,49):
        assert sum(a['resource_category']=='EVENT_STANDBY' for a in ambulances[:size])==2
    capacities=capacity_rows(original['hospitals'])
    write_csv(out/'hospital_capacity_proposal.csv',capacities)
    write_csv(out/'staging_coordinates.csv',staging)
    shutil.copy2(depot_path,out/'private_depot_review.csv')
    assert all(sha(source/name)==value for name,value in source_hashes.items())
    summary={'status':'DRAFT_NOT_INSTALLED_NOT_RUN_ASSUMPTIONS_PENDING_APPROVAL','source_scenario':source.name,
        'source_scenario_sha256':source_hashes,'depot_review_sha256':sha(depot_path),
        'before_counts':counts,'draft_counts':after,
        'ambulances_by_category':dict(Counter(a['resource_category'] for a in ambulances)),
        'personnel_by_category':dict(Counter(p['resource_category'] for p in people)),
        'patient_files_in_draft':False,'patient_cohort_and_draws_unchanged':True,
        'json_defaults':{k:config[k] for k in ('hospital_assignment_policy','patient_count','ambulance_count','green_hold_enabled')},
        'python_defaults':{k:DEFAULTS[k] for k in ('hospital_assignment_policy','patient_count','ambulance_count','green_hold_enabled')},
        'proposed_initial_request_min':0,'proposed_mobilization_delay_min':{'EVENT_STANDBY':0,'HOSPITAL_STAGED_PRIVATE':10,'PRIVATE_DEPOT':15},
        'crew_assumption':'Each added ambulance: one ALS plus one BLS clinician; both triage/stabilization capable. MedStar ALS clinicians command eligible. All other added private crew not command eligible.',
        'time_zero_requirement':'EVENT_STANDBY bypasses initial routing; initial travel exactly zero. Existing scheduler does not yet implement this requirement.',
        'dispatch_min_semantics':'New units: request_min + mobilization_delay_min; add Valhalla travel exactly once for arrival. Existing values preserved.',
        'available_min_semantics':'Retained legacy staging availability field; not proof of scene arrival. Dynamic arrival ledger must be authoritative.',
        'scaling':'First N ambulances includes event standby, ordered first. N<2 requires explicitly reducing event count, never silently exceeding N.',
        'double_counting_assumption':'Municipal, hospital-staged and depot pools are assumed disjoint. No aggregate fleet estimate was converted into duplicate unit rows; actual private fleet overlap cannot be verified without operational identifiers.',
        'capacity_proposal_applied':False,'proposed_29pct_capacity_total':sum(r['proposed_available_beds_29pct_floor'] for r in capacities),
        'requires_approval':['private ALS/BLS assumption','request and mobilization delays','lower-confidence depot origins and Procare North normalization','29% bed estimates separately','shared personnel scheduler correction'],
        'draft_csv_sha256':{p.name:sha(p) for p in draft.iterdir() if p.is_file()},
        'output_directory_relative_to_application':out.relative_to(BASE).as_posix()}
    (out/'proposal.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    try:
        from openpyxl import Workbook
    except ImportError:pass
    else:
        workbook=Workbook();workbook.remove(workbook.active)
        for title,records in [('Ambulance Draft',ambulances),('Response Unit Draft',units),('Personnel Draft',people),('Staging Coordinates',staging),('Hospital Capacity Proposal',capacities)]:
            sheet=workbook.create_sheet(title);fields=list(dict.fromkeys(k for r in records for k in r));sheet.append(fields)
            for row in records:sheet.append([row.get(k,'') for k in fields])
            sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
            for column in sheet.columns:sheet.column_dimensions[column[0].column_letter].width=min(70,max(14,max(len(str(c.value or '')) for c in column)))
        workbook.save(out/'Expanded_Resource_Proposal.xlsx')
    print(json.dumps({k:v for k,v in summary.items() if k not in ('source_scenario_sha256','draft_csv_sha256')},indent=2))
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--depot-review',type=Path)
    args=parser.parse_args();build_review(args.output,args.depot_review)
