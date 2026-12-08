"""Prepare review artifacts without changing resource or patient inputs.

From dynamic_mci: python -m experiments.audit_resource_expansion --geocode
Geocodes are public Census street-address matches, not verified vehicle entrances.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime,timezone
from decimal import Decimal,ROUND_FLOOR
import json
from pathlib import Path
import shutil
import urllib.parse
import urllib.request
from uuid import uuid4

from experiments.prepare_gold import BASE,read,sha,validate
from reporting.personnel_audit import audit_personnel
from simulation.run_config import DEFAULTS,load_config

DEPOTS=[
 {'depot_id':'DEPOT_PROCARE_MR','provider':'PROCARE','candidate_address':'1116 Middle River Rd, Ste D, Middle River, MD 21220',
  'geocode_address':'1116 Middle River Rd, Middle River, MD 21220','address_confidence':'HIGH_PROVIDER_SITE',
  'source_url':'https://procareambulance.com/','notes':'Provider currently lists corporate office. Vehicle availability remains an explicit scenario assumption.'},
 {'depot_id':'DEPOT_PROCARE_LIN','provider':'PROCARE','candidate_address':'611 Hammonds Ferry Rd, Suite Q, Linthicum Heights, MD 21090',
  'geocode_address':'611 Hammonds Ferry Rd, Linthicum Heights, MD 21090','address_confidence':'HIGH_PROVIDER_SITE',
  'source_url':'https://procareambulance.com/','notes':'Provider lists Linthicum office; suite Q. Check shared-building relationship with Hart to Heart.'},
 {'depot_id':'DEPOT_PROCARE_ROS','provider':'PROCARE','candidate_address':'9411 Philadelphia Rd, Suite A, Rosedale, MD 21237',
  'geocode_address':'9411 Philadelphia Rd, Rosedale, MD 21237','address_confidence':'MEDIUM_HISTORICAL_OFFICIAL',
  'source_url':'https://www.wmatc.gov/AnnualReports2022/3201.pdf',
  'notes':'2022 official carrier filing and 2023 MIEMSS directory support address; not listed on current provider home page. Current depot function not established.'},
 {'depot_id':'DEPOT_HART_FOREST','provider':'HART_TO_HEART','candidate_address':'355 Granary Rd, Ste A, Forest Hill, MD 21050',
  'geocode_address':'355 Granary Rd, Forest Hill, MD 21050','address_confidence':'HIGH_PROVIDER_SITE_BUILDING_ONLY',
  'source_url':'https://h2htransportation.com/contact/',
  'notes':'Provider contact page lists headquarters at 355 Granary Road; suite A not independently confirmed.'},
 {'depot_id':'DEPOT_HART_LIN','provider':'HART_TO_HEART','candidate_address':'611 N Hammonds Ferry Rd, Linthicum Heights, MD 21090',
  'geocode_address':'611 N Hammonds Ferry Rd, Linthicum Heights, MD 21090','address_confidence':'LOW_SECONDARY_DIRECTORY',
  'source_url':'https://hart-to-heart-transportation.hub.biz/',
  'notes':'Secondary directory lists suite K. No current provider confirmation found. May share building with Procare; do not merge operators or claim verified stationed vehicles.'},
 {'depot_id':'DEPOT_LIFESTAR_AJ','provider':'LIFESTAR_RESPONSE','candidate_address':'10840 Guilford Rd, Ste 414, Annapolis Junction, MD 20701',
  'geocode_address':'10840 Guilford Rd, Annapolis Junction, MD 20701','address_confidence':'HIGH_PROVIDER_SITE_BUILDING_ONLY',
  'source_url':'https://lifestar-response.net/contact-us/',
  'notes':'Provider contact page gives suite 414; 2023 MIEMSS directory and some payer records give 404. Building address agrees; operational vehicle availability unknown.'},
 {'depot_id':'DEPOT_LIFESTAR_COM','provider':'LIFESTAR_RESPONSE','candidate_address':'3620 Commerce Dr, Suite 715, Halethorpe, MD 21227',
  'geocode_address':'3620 Commerce Dr, Halethorpe, MD 21227','address_confidence':'MEDIUM_SECONDARY_PRACTICE_RECORD',
  'source_url':'https://npiprofile.com/npi/1699774018/record',
  'notes':'Address appears as mailing/secondary practice location; a current job listing also uses the building. Do not treat a mailing record as proof of an active staffed depot.'},
]


def write_csv(path,records):
    with path.open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)


def capacity_rows(hospitals):
    rows=[]
    for h in hospitals:
        a=Decimal(h['licensed_beds_fy2026']) if h.get('licensed_beds_fy2026') else None
        b=Decimal(h['imap_license_capacity']) if h.get('imap_license_capacity') else None
        present=[v for v in (a,b) if v is not None]
        reference=sum(present)/len(present) if present else None
        proposal=int((reference*Decimal('0.29')).to_integral_value(rounding=ROUND_FLOOR)) if reference is not None else None
        rows.append({'hospital_id':h['hospital_id'],'name':h['name'],'trauma_level':h['trauma_level'],
            'existing_available_beds':int(h['available_beds']),
            'licensed_beds_fy2026':str(a) if a is not None else '',
            'imap_license_capacity':str(b) if b is not None else '',
            'reference_licensed_capacity':str(reference) if reference is not None else '',
            'proposed_available_beds_29pct_floor':proposal,
            'source_difference':str(a-b) if a is not None and b is not None else '',
            'data_issue':'SOURCES_DIFFER' if a is not None and b is not None and a!=b else ('MISSING_SOURCE' if len(present)<2 else ''),
            'proposal_status':'NOT_APPLIED_PENDING_APPROVAL',
            'assumption':'0.29 times arithmetic mean when both sources exist; single available source otherwise; round down to whole beds. Not measured MCI availability.'})
    return rows


def geocode(depot):
    row=dict(depot)
    url='https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?'+urllib.parse.urlencode({
        'address':row['geocode_address'],'benchmark':'Public_AR_Current','format':'json'})
    row.update(geocoder='US_CENSUS_PUBLIC_AR_CURRENT',geocoder_url=url,latitude=None,longitude=None,
               matched_address='',coordinate_confidence='UNRESOLVED',geocode_status='NOT_REQUESTED')
    raw={}
    try:
        with urllib.request.urlopen(url,timeout=25) as response:raw=json.load(response)
        matches=raw['result']['addressMatches']
        if len(matches)==1:
            match=matches[0]
            row.update(latitude=match['coordinates']['y'],longitude=match['coordinates']['x'],
                       matched_address=match['matchedAddress'],coordinate_confidence='STREET_RANGE_INTERPOLATION_NOT_ENTRANCE',geocode_status='ONE_MATCH')
        else:row['geocode_status']='NO_MATCH' if not matches else 'AMBIGUOUS_MULTIPLE_MATCHES'
    except Exception as error:
        row['geocode_status']='ERROR_'+type(error).__name__
    return row,raw


def execute(output=None,use_geocoder=False):
    scenario=BASE/'data/scenarios/camden_yards_dynamic'
    out=Path(output) if output else BASE/'outputs/resource_expansion_review'/('audit_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8])
    out.mkdir(parents=True,exist_ok=False)
    original={p.name:sha(p) for p in scenario.iterdir() if p.is_file()}
    default_path=BASE/'config/model_defaults.json';default_hash=sha(default_path)
    shutil.copytree(scenario,out/'input_snapshot/camden_yards_dynamic')
    shutil.copy2(default_path,out/'input_snapshot/model_defaults.json')
    for name in ('hospitals_baltimore.csv','stations_baltimore.csv'):
        shutil.copy2(BASE/'data/reference'/name,out/'input_snapshot'/name)
    counts=validate(scenario)
    capacities=capacity_rows(read(scenario/'hospitals.csv'))
    write_csv(out/'hospital_capacity_proposal.csv',capacities)
    global_config=json.loads(default_path.read_text(encoding='utf-8-sig'))
    controls=('optimization_mode','hospital_assignment_policy','patient_count','ambulance_count','gurobi_mip_gap','gurobi_mip_gap_abs','gurobi_reporting_enabled')
    overrides=[]
    for folder in sorted((BASE/'data/scenarios').iterdir()):
        path=folder/'config.json'
        if not path.is_file():continue
        local=json.loads(path.read_text(encoding='utf-8-sig'))
        for key in controls:
            if key in local:
                overrides.append({'scenario':folder.name,'setting':key,'global_value':json.dumps(global_config.get(key,DEFAULTS.get(key))),
                    'scenario_value':json.dumps(local[key]),'overrides_different_global_value':local[key]!=global_config.get(key,DEFAULTS.get(key)),
                    'active_research_scenario':folder==scenario})
    write_csv(out/'configuration_overrides.csv',overrides)
    historical=BASE/'outputs/camden_yards_dynamic/integrated_tests/integrated_20261208_005453_32ab921f'
    result=json.loads((historical/'integrated_results.json').read_text())
    triage=json.loads((historical/'triage_results.json').read_text())
    personnel=audit_personnel(result,triage['unit_arrivals_min'])
    personnel.update(original_run_id=historical.name,original_internal_validation=result['summary']['validation'],
                     source_results_sha256=sha(historical/'integrated_results.json'),command_history=triage['command_history'])
    (out/'personnel_exclusivity_audit.json').write_text(json.dumps(personnel,indent=2)+'\n',encoding='utf-8')
    if use_geocoder:
        with ThreadPoolExecutor(max_workers=3) as pool:geocoded=list(pool.map(geocode,DEPOTS))
        depots=[row for row,_ in geocoded]
        (out/'census_geocoder_responses.json').write_text(json.dumps({row['depot_id']:raw for row,raw in geocoded},indent=2)+'\n',encoding='utf-8')
    else:
        depots=[{**row,'latitude':None,'longitude':None,'geocode_status':'NOT_REQUESTED'} for row in DEPOTS]
    for row in depots:
        row['preferred_latitude_for_review']=row['latitude']
        row['preferred_longitude_for_review']=row['longitude']
        row['coordinate_review_note']='Census street interpolation; suite, building entrance and actual stationed vehicle not verified.'
        row['additional_verification_url']=''
    # Retain the literal supplied-address match, but document the directional
    # discrepancy rather than silently placing the vehicle two km away.
    linthicum=next(row for row in depots if row['depot_id']=='DEPOT_PROCARE_LIN')
    north=next(row for row in depots if row['depot_id']=='DEPOT_HART_LIN')
    linthicum['preferred_latitude_for_review']=north['latitude']
    linthicum['preferred_longitude_for_review']=north['longitude']
    linthicum['coordinate_review_note']='Provider home page omits N; provider company profile and current recruiting listing specify 611 N Hammonds Ferry. North-address Census point is the proposed origin, pending approval. Literal no-N point retained separately.'
    linthicum['additional_verification_url']='https://www.linkedin.com/company/procare-ambulance-of-maryland-inc ; https://www.indeed.com/viewjob?jk=b148f5c41a6bf22b'
    write_csv(out/'private_depot_review.csv',depots)
    target=[{'category':'MUNICIPAL_EMS','vehicles':12,'personnel':24,'unit_type':'AMBULANCE'},
            {'category':'HOSPITAL_STAGED_PRIVATE','vehicles':28,'personnel':56,'unit_type':'AMBULANCE'},
            {'category':'PRIVATE_DEPOT','vehicles':7,'personnel':14,'unit_type':'AMBULANCE'},
            {'category':'EVENT_STANDBY','vehicles':2,'personnel':4,'unit_type':'AMBULANCE'},
            {'category':'FIRE_EMS','vehicles':3,'personnel':12,'unit_type':'FIRE_EMS'}]
    write_csv(out/'proposed_inventory.csv',target)
    assert all(sha(scenario/name)==value for name,value in original.items())
    assert sha(default_path)==default_hash
    report={'status':'REVIEW_ONLY_NO_SIMULATION_OR_INVENTORY_CHANGE','input_sha256':original,
            'global_defaults_sha256':default_hash,'current_counts':counts,
            'proposed_ambulances':49,'proposed_fire_units':3,'proposed_vehicles':52,'proposed_personnel':110,
            'existing_available_beds_total':sum(row['existing_available_beds'] for row in capacities),
            'proposed_available_beds_total':sum(row['proposed_available_beds_29pct_floor'] or 0 for row in capacities),
            'capacity_proposal_applied':False,'personnel_audit_status':personnel['status'],
            'overlapping_task_pairs':personnel['overlapping_task_pairs'],'personnel_with_overlaps':personnel['personnel_with_overlaps'],
            'depot_geocode_statuses':{row['depot_id']:row['geocode_status'] for row in depots},
            'existing_internal_validation_does_not_establish_personnel_feasibility':True,
            'global_settings_already_match_requested_values':all(global_config[k]==v for k,v in {
                'optimization_mode':'SEQUENTIAL_DISPATCH','hospital_assignment_policy':'NORMAL','patient_count':None,
                'ambulance_count':None,'gurobi_mip_gap':0.0,'gurobi_mip_gap_abs':0.0,'gurobi_reporting_enabled':True}.items()),
            'resource_requests_consumed_by_active_simulation':False,
            'scheduler_changes_require_plan_approval':True,'inputs_unchanged':True,
            'output_directory_relative_to_application':out.relative_to(BASE).as_posix()}
    (out/'audit_summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    try:
        from openpyxl import Workbook
    except ImportError:
        pass
    else:
        workbook=Workbook();workbook.remove(workbook.active)
        for title,rows in [('Inventory Proposal',target),('Hospital Capacity Proposal',capacities),('Private Depot Review',depots),('Configuration Overrides',overrides)]:
            sheet=workbook.create_sheet(title);sheet.append(list(rows[0]))
            for row in rows:sheet.append(list(row.values()))
            sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
            for column in sheet.columns:sheet.column_dimensions[column[0].column_letter].width=min(70,max(16,max(len(str(cell.value or '')) for cell in column)))
        sheet=workbook.create_sheet('Personnel Audit')
        sheet.append(['Original run',historical.name]);sheet.append(['Original internal validation',result['summary']['validation']['status']])
        sheet.append(['Independent personnel audit',personnel['status']]);sheet.append(['Overlapping task pairs',personnel['overlapping_task_pairs']])
        sheet.append(['Personnel affected',personnel['personnel_with_overlaps']]);sheet.append([])
        sheet.append(['Person','First role','Second role','Start min','End min','Overlap min'])
        for row in personnel['overlaps']:
            sheet.append([row['personnel_id'],row['first']['role'],row['second']['role'],row['start_min'],row['end_min'],row['overlap_min']])
        workbook.save(out/'Resource_Expansion_Review.xlsx')
    print(json.dumps(report,indent=2))
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--geocode',action='store_true')
    args=parser.parse_args();execute(args.output,args.geocode)
