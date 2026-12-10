"""Prepare approved-policy source/comparison/static-feasibility artifacts only.

No capacity installation, simulation, FAIR experiment or resource experiment.
"""
import argparse
from collections import Counter
from datetime import datetime,timezone
import csv
import hashlib
import json
from pathlib import Path
from uuid import uuid4
import networkx as nx
from openpyxl import Workbook,load_workbook
from openpyxl.styles import Font,PatternFill

from experiments.prepare_reference_data import BASE,read,csv_bytes
from experiments.hospital_capacity import calculate
from simulation.treatment_spaces import ED,H001_PROVISIONAL,MONITORED,NON_MONITORED,REQUIRED_SPACE,designation_allowed

REVIEW=BASE/'data/reference/hospital_capacity_review'
MIEMSS='https://www.miemss.org/home/hospitals/specialty-referral-centers'
RATES=(.10,.20,.29,.40,.50,.75,1.0)
LEGACY_SNAPSHOT=BASE/'results/expanded_resource_acceptance/integrated_20261208_021552_c86e5838/scenario_snapshot'


def assignment_bound(hospitals,demand,include_general_ummc=False,*,approved_h001=False):
    """Static type-compatible max flow; one node per physical hospital/pool.

    The default retains the historical unresolved-H001 review scopes. Explicit
    approved mode uses the same designation gate as dispatch, including both
    receiving destinations within H001's single physical capacity inventory.
    """
    ids=[h['hospital_id'] for h in hospitals]
    if len(ids)!=len(set(ids)):raise ValueError('Duplicate physical hospital capacity in static assessment')
    if approved_h001:
        shared=[h for h in hospitals if (h.get('parent_hospital_id') or h['hospital_id'])=='H001']
        if len(shared)>1:raise ValueError('H001 receiving destinations cannot duplicate physical capacity')
    graph=nx.DiGraph();graph.add_nodes_from(('SOURCE','SINK'))
    for t,n in demand.items():graph.add_edge('SOURCE',t,capacity=n)
    for h in hospitals:
        hid=h['hospital_id']
        if hid=='H001' and not approved_h001 and not include_general_ummc:continue
        for s,key in ((MONITORED,'available_monitored_beds'),(NON_MONITORED,'available_non_monitored_beds')):
            node=(hid,s);graph.add_edge(node,'SINK',capacity=int(h[key]))
            for t,n in demand.items():
                # Historical mode never infers a verified dedicated-trauma
                # inventory from the unresolved combined facility source.
                compatible=((t=='GREEN') if hid=='H001' else designation_allowed(t,h)) if not approved_h001 else designation_allowed(t,h)
                if compatible and REQUIRED_SPACE.get(t)==s:graph.add_edge(t,node,capacity=n)
    value,flow=nx.maximum_flow(graph,'SOURCE','SINK')
    return value,{t:flow['SOURCE'][t] for t in demand}


def write_csv(path,records):path.write_bytes(csv_bytes(records))


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--approved-h001',action='store_true',
        help='Review the explicitly approved provisional shared UMMC/Shock Trauma 72/17 inventory; never install or simulate.')
    args=parser.parse_args(argv)
    approved=args.approved_h001
    scenario=BASE/'data/scenarios/camden_yards_dynamic'
    originals={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in scenario.iterdir() if p.is_file()}
    source=read(REVIEW/'mhcc_table13_ed_capacity.csv')
    # Always compare to the immutable licensed-capacity experiment. Active
    # scenario inputs may already contain the ED revision and are not legacy.
    legacy_path=LEGACY_SNAPSHOT/'hospitals.csv'
    legacy_sha=hashlib.sha256(legacy_path.read_bytes()).hexdigest()
    existing=read(legacy_path)
    legacy_total=sum(int(h['available_beds']) for h in existing)
    if len(existing)!=14 or legacy_total!=1371:raise ValueError('Immutable legacy comparison inventory changed')
    published={'MONITORED':sum(int(h['ed_monitored_spaces']) for h in source),
        'NON_MONITORED':sum(int(h['ed_non_monitored_spaces']) for h in source)}
    published['TOTAL']=sum(published.values())
    prefix='ed_policy_approved_h001_' if approved else 'ed_policy_'
    out=BASE/'outputs/hospital_capacity_review'/(prefix+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8])
    out.mkdir(parents=True,exist_ok=False)
    config={'capacity_method':ED,'mci_availability_fraction':.29}
    if approved:config['h001_capacity_representation']=H001_PROVISIONAL
    candidates,issues=calculate(existing,config,source)
    if approved and issues:raise ValueError(f'Approved capacity representation has unresolved installation issues: {issues}')
    candidate_name='hospitals_approved_candidate_REVIEW_ONLY.csv' if approved else 'hospitals_candidate_NOT_INSTALLED.csv'
    write_csv(out/candidate_name,candidates)
    compare=[];long=[];feasibility=[];designation=[]
    expected={'H001':'PARC','H002':'I','H003':'II','H006':'II'}
    for h in existing:
        level=expected.get(h['hospital_id'],'NONE')
        designation.append({'hospital_id':h['hospital_id'],'name':h['name'],'existing_adult_designation':h['trauma_level'],
            'miemss_adult_designation':level,'matches_existing':h['trauma_level']==level,
            'source':MIEMSS,'designation_year':2023 if level!='NONE' else '',
            'expiration_year':2028 if level!='NONE' else '',
            'scope_issue':'PARC is specifically Shock Trauma; do not apply it automatically to general ED.' if h['hospital_id']=='H001' else
                ('Not listed as designated adult trauma center; specialty designations do not imply adult Level II capability.' if level=='NONE' else '')})
    for h,s in zip(existing,source):
        if h['hospital_id']!=s['hospital_id']:raise ValueError('Explicit source crosswalk order changed')
        compare.append({**h,**{k:v for k,v in s.items() if k not in h},
            'available_beds_legacy_licensed_estimate':int(h['available_beds']),
            'legacy_comparison_snapshot':legacy_path.relative_to(BASE).as_posix()})
    populations={'INITIAL':{'RED':21,'YELLOW':75,'GREEN':201},'PREVIOUS_REALIZED_REFERENCE':{'RED':22,'YELLOW':100,'GREEN':175}}
    initial=Counter(p['triage'] for p in read(scenario/'patients.csv'))
    if dict(initial)!=dict(GREEN=201,YELLOW=75,RED=21,BLACK=3):raise ValueError('Patient cohort changed')
    for rate in RATES:
        rows,_=calculate(existing,{**config,'mci_availability_fraction':rate},source)
        for i,h in enumerate(rows):
            label=str(int(rate*100))+'pct'
            for key in ('available_monitored_beds','available_non_monitored_beds','available_beds'):
                compare[i][key+'_'+label]=h[key]
            long.append({'hospital_id':h['hospital_id'],'availability_fraction':rate,
                **{key:int(h[key]) for key in ('available_monitored_beds','available_non_monitored_beds','available_beds')},
                'scope':h['capacity_scope_status'],
                'review_mode':'APPROVED_PROVISIONAL_H001' if approved else 'HISTORICAL_UNRESOLVED_H001',
                'status':'STATIC_REVIEW_ONLY_NO_INSTALL_OR_SIMULATION'})
        eligible_mon=sum(int(h['available_monitored_beds']) for h in rows
            if (approved or h['hospital_id']!='H001') and designation_allowed('RED',h))
        verified_non=sum(int(h['available_non_monitored_beds']) for h in rows if h['hospital_id']!='H001')
        for cohort,demand in populations.items():
            for include in ((True,) if approved else (False,True)):
                bound,matched=assignment_bound(rows,demand,include,approved_h001=approved)
                non=verified_non+(int(rows[0]['available_non_monitored_beds']) if include else 0)
                record={'availability_fraction':rate,'cohort':cohort,
                    'scope':'APPROVED_PROVISIONAL_H001_COMBINED_PHYSICAL_LIMIT' if approved else
                        ('CONDITIONAL_H001_GENERAL_ED_GREEN_ONLY' if include else 'VERIFIED_13_H001_EXCLUDED'),
                    'published_monitored_spaces_all14':published['MONITORED'],'published_non_monitored_spaces_all14':published['NON_MONITORED'],
                    'estimated_monitored_all14':sum(int(h['available_monitored_beds']) for h in rows),
                    'estimated_non_monitored_all14':sum(int(h['available_non_monitored_beds']) for h in rows),
                    'eligible_monitored_level_II_or_higher':eligible_mon,'green_eligible_non_monitored':non,
                    'red_yellow_demand':demand['RED']+demand['YELLOW'],'green_demand':demand['GREEN'],
                    'monitored_trauma_shortfall':max(0,demand['RED']+demand['YELLOW']-eligible_mon),
                    'non_monitored_shortfall':max(0,demand['GREEN']-non),
                    'static_assignable_patients':bound,'static_capacity_shortfall':297-bound,'static_feasible':bound==297,
                    'legacy_available_beds_all14':legacy_total,
                    'interpretation':'Static max-flow bound with shared type capacities; no times, turnover, deterioration or throughput inferred.'}
                if not approved:
                    record.update(estimated_monitored_all14_unresolved_H001_included=record['estimated_monitored_all14'],
                        estimated_non_monitored_all14_unresolved_H001_included=record['estimated_non_monitored_all14'],
                        verified_eligible_monitored_level_II_or_higher=eligible_mon)
                feasibility.append(record)
    write_csv(out/'hospital_capacity_comparison.csv',compare)
    write_csv(out/'capacity_by_fraction.csv',long)
    write_csv(out/'static_feasibility.csv',feasibility)
    write_csv(out/'trauma_designation_audit.csv',designation)
    workbook=Workbook();workbook.remove(workbook.active)
    for title,records in [('Hospital Comparison',compare),('Estimated Pools',long),('Static Feasibility',feasibility),('Designation Audit',designation)]:
        ws=workbook.create_sheet(title);fields=list(dict.fromkeys(k for r in records for k in r));ws.append(fields)
        for r in records:ws.append([r.get(k,'') for k in fields])
        ws.freeze_panes='C2';ws.auto_filter.ref=ws.dimensions
        for cell in ws[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='17365D')
        for col in ws.columns:ws.column_dimensions[col[0].column_letter].width=min(65,max(15,max(len(str(c.value or '')) for c in col)))
    workbook.save(out/'Hospital_Capacity_Review.xlsx')
    w=load_workbook(out/'Hospital_Capacity_Review.xlsx',read_only=True);w.close()
    manifest={'status':'APPROVED_H001_STATIC_REVIEW_NO_INSTALL_NO_SIMULATION' if approved else 'IMPLEMENTATION_REVIEW_NO_INSTALL_NO_SIMULATION',
        'review_mode':'APPROVED_PROVISIONAL_H001' if approved else 'HISTORICAL_UNRESOLVED_H001',
        'review_id':out.name,
        'source_dataset':str((REVIEW/'mhcc_table13_ed_capacity.csv').relative_to(BASE)),
        'source_sha256':hashlib.sha256((REVIEW/'mhcc_table13_ed_capacity.csv').read_bytes()).hexdigest(),
        'source_reference_date':'2024-06-01','published_spaces':published,
        'pending_installation_issues':issues,'legacy_capacity_total':legacy_total,
        'legacy_comparison_snapshot':legacy_path.relative_to(BASE).as_posix(),
        'legacy_comparison_sha256':legacy_sha,
        'candidate_29pct_monitored':sum(int(h['available_monitored_beds']) for h in candidates),
        'candidate_29pct_non_monitored':sum(int(h['available_non_monitored_beds']) for h in candidates),
        'h001_proposed_representation':('Approved provisional combined physical limit: one H001 record and one ledger with 72 monitored/17 non-monitored published spaces (20/4 available at 29%). H001_TRU receives known RED/YELLOW and H001_ED receives known GREEN from the applicable shared type pool. Receiving destinations create no independent capacity, ambulance, or station. Source nesting remains unresolved; no historical 13 TRU bays are added.' if approved else
            'Two receiving-service IDs H001_ED and H001_TRU linked to physical parent H001; routing/coordinates inherited from the same site; no ambulance or station creation. Separate physical source capacities and non-overlap must be verified before any installation. This is the historical unresolved-scope review, independent of later approved installations.'),
        'h001_evidence':'MHCC UMMC ED 72 monitored +17 non-monitored as of 2024-06-01; separate provider PDF dated 2020-07-24 reports TRU 13 bays. Whether the 13 are included in MHCC 89 is unknown. Never sum these counts.',
        'configuration_proposal':{**config,'hospital_availability_fractions':{}},
        'clinical_policy':'Conservative trauma-focused research destination assumption, not a universal START destination rule.',
        'definition_limit':'MHCC headings distinguish monitored/non-monitored and non-treatment spaces; detailed equipment/staffing definitions and instantaneous occupancy are not supplied.',
        'input_sha256':originals,'installation_performed':False,'simulation_performed':False,
        'source_values_not_installed_by_review':True,
        'all_inputs_unchanged':all(hashlib.sha256((scenario/n).read_bytes()).hexdigest()==v for n,v in originals.items()),
        'legacy_snapshot_unchanged':hashlib.sha256(legacy_path.read_bytes()).hexdigest()==legacy_sha,
        'verified_hospital_designation_changes':[],'designation_scope_issue':'H001 PARC belongs to dedicated Shock Trauma service, not a generic UMMC ED designation.',
        'additional_source_issue':'Table 14 separates Johns Hopkins Main ED 89 from Pediatric ED 35; only Table 13 count 89 is used. No extra pediatric capacity is added.'}
    if not approved:manifest['source_values_not_installed']=True
    (out/'review_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    note=('This review uses the approved provisional combined H001 physical limit. '
        'H001_TRU and H001_ED are receiving destinations sharing the one H001 inventory; '
        '72 monitored and 17 non-monitored published spaces become 20 and 4 available beds at 29%. '
        'The original source scope remains unresolved. The historical 13 TRU bays are not added.' if approved else
        'This is the historical unresolved-H001 review. The first scope excludes H001; '
        'the conditional second scope uses its general-ED non-monitored inventory for GREEN only. '
        'Its monitored inventory is excluded from both historical scopes.')
    summary=[r for r in feasibility if r['availability_fraction']==.29]
    table='\n'.join(f"| {r['cohort']} | {r['scope']} | {r['eligible_monitored_level_II_or_higher']} | {r['green_eligible_non_monitored']} | {r['static_assignable_patients']} | {r['static_capacity_shortfall']} |" for r in summary)
    (out/'README.md').write_text(
        f"# ED capacity static review: {out.name}\n\n{note}\n\n"
        f"The legacy comparison is the immutable 50-patient acceptance snapshot `{legacy_path.relative_to(BASE).as_posix()}`, totaling {legacy_total:,} estimated licensed-inpatient beds. "
        "It is not the current active scenario. In the comparison CSV, `available_beds` and `available_beds_legacy_licensed_estimate` refer to that legacy inventory; suffixed percentage columns contain the ED estimates.\n\n"
        f"Published all-hospital inventories contain {published['MONITORED']} monitored and {published['NON_MONITORED']} non-monitored spaces. "
        f"At 29%, separately floored estimates total {manifest['candidate_29pct_monitored']} monitored and {manifest['candidate_29pct_non_monitored']} non-monitored beds before designation filtering.\n\n"
        "| Demand mix | Scope | Eligible monitored | Eligible non-monitored | Maximum assigned | Shortfall |\n"
        "| --- | --- | ---: | ---: | ---: | ---: |\n"+table+"\n\n"
        "Both demand mixes have 297 non-BLACK patients. The initial cohort additionally has three initially BLACK patients, with no automatic transport. "
        "All seven availability fractions are static capacity audits, not simulation or resource sensitivity experiments. "
        "Maximum flow shares each hospital/type pool across RED and YELLOW; it does not implement clinical dispatch priority. "
        "No travel, personnel, deterioration, turnover, critical-care constraint, bed reuse, or receiving throughput is inferred. "
        "29% remains an assumed availability fraction, not measured real-time ED availability. "
        "This command creates review artifacts only and does not change scenarios or execute a simulation.\n",encoding='utf-8')
    print(json.dumps({'review_directory':out.relative_to(BASE).as_posix(),'issues':issues,
        'review_mode':manifest['review_mode'],'legacy_capacity_total':legacy_total,
        'published_spaces':manifest['published_spaces'],'29pct_all14_candidate':{'monitored':manifest['candidate_29pct_monitored'],'non_monitored':manifest['candidate_29pct_non_monitored']},
        '29pct_static':[r for r in feasibility if r['availability_fraction']==.29]},indent=2))
    return out


if __name__=='__main__':main()
