"""Independent audit and additive reports for the approved acuity-specific ED run.

No simulation or optimization is performed here. Original artifacts are read-only;
native Gurobi logs and license files are deliberately never read.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics

from reporting.personnel_audit import audit_personnel
from simulation.run_config import read_rows

BASE=Path(__file__).resolve().parents[1]
LABELS=('RED','YELLOW','GREEN','BLACK')
SPACES=('MONITORED','NON_MONITORED')
REQUIRED={'RED':'MONITORED','YELLOW':'MONITORED','GREEN':'NON_MONITORED'}
EPS=1e-4
# Settings of the originally approved FAIR ED run. A run_preflight.json may override any of these
# under 'audit_expectations' (the final-report matrix runner records them per run).
DEFAULT_EXPECTED={'hospital_assignment_policy':'FAIR','optimizer_observation_policy':'NORMAL',
    'green_hold_enabled':True,'simulation_horizon_min':1440,'mci_availability_fraction':'0.29',
    'patients':300,'ambulances':49,'personnel':110,'fire_ems_units':3,'transport_required':297,
    'prepositioned_ambulances':2,'route_exports':149}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def close(a,b):
    return isinstance(a,(int,float)) and isinstance(b,(int,float)) and math.isfinite(a) and math.isfinite(b) and abs(a-b)<=EPS


def positive_route(value):return isinstance(value,(int,float)) and math.isfinite(value) and value>=0


def allowed_category(triage,h):
    service=h.get('receiving_service_type','GENERAL_ED');level=h['trauma_level']
    if triage in ('RED','YELLOW'):
        return level in ('I','II') or (level=='PARC' and service in ('DEDICATED_TRAUMA','SHARED_ED_TRAUMA'))
    return triage=='GREEN' and service in ('GENERAL_ED','SHARED_ED_TRAUMA')


def fair_decision_audit(decisions,hospitals,compatible):
    """Reconstruct per-patient pre-FAIR feasibility, independent of solver helpers.

    Travel is conditional on the same selected patient and decision-time ledger.
    This is not a NORMAL-policy incident counterfactual.
    """
    parents={h['hospital_id']:h.get('parent_hospital_id') or h['hospital_id'] for h in hospitals}
    checks={'fleet_wide_committed_history':True,'fair_patient_specific_exception':True,
            'fair_excluded_variable_counts':True,'fair_travel_metrics_reconcile':True,
            'selected_patient_destination_feasible':True,'decision_travel_snapshot_present':True}
    rows=[];previous=None
    for d in decisions:
        pid=d.get('selected_patient_id');selected=d.get('selected_hospital_id')
        if pid is None or selected is None:continue
        known=d.get('optimizer_input_snapshot',{})
        triage=known.get(pid,d.get('selected_priority'))
        required=REQUIRED.get(triage)
        capacity=d.get('available_beds_snapshot',{})
        travel=d.get('outbound_travel_snapshot',{})
        checks['decision_travel_snapshot_present'] &= bool(travel)
        def options(label):
            space=REQUIRED.get(label)
            return [h for h,c in capacity.items() if isinstance(c,dict) and space is not None
                    and c.get(space,0)>0 and (label,h) in compatible and positive_route(travel.get(h))]
        feasible=options(triage)
        checks['selected_patient_destination_feasible'] &= selected in feasible and d.get('selected_space_type')==required
        checks['fleet_wide_committed_history'] &= d.get('last_hospital')==previous
        alternatives={parents.get(h,h) for h in feasible if parents.get(h,h)!=previous}
        repeat=previous is not None and parents.get(selected,selected)==previous
        exception=repeat and not alternatives
        policy=d.get('hospital_assignment_policy','FAIR')
        if policy=='FAIR':
            checks['fair_patient_specific_exception'] &= not repeat or exception
            checks['fair_patient_specific_exception'] &= bool(d.get('fair_repeat_exception',False))==exception
            excluded=0
            for label in known.values():
                opts=options(label)
                if previous is not None and any(parents.get(h,h)!=previous for h in opts):
                    excluded+=sum(parents.get(h,h)==previous for h in opts)
            checks['fair_excluded_variable_counts'] &= int(d.get('fair_pairs_excluded',0))==excluded
        else:exception=False
        nearest=min(feasible,key=lambda h:travel[h]) if feasible else None
        nearest_time=travel.get(nearest) if nearest is not None else None
        actual_time=travel.get(selected)
        extra=max(0,actual_time-nearest_time) if nearest_time is not None and actual_time is not None else None
        destination_affected=policy=='FAIR' and selected!=nearest
        ready={p['patient_id']:p.get('assessment_complete_min') or 0 for p in d.get('patient_registry',[])}
        unfiltered=[(patient,h,REQUIRED[label]) for patient,label in known.items() for h in options(label)]
        priority={'RED':3,'YELLOW':2,'GREEN':1}
        normal=min(enumerate(unfiltered),key=lambda item:(-priority[known[item[1][0]]],
            -max(0,(d.get('decision_time_min') or 0)-ready.get(item[1][0],0)),
            travel[item[1][1]],item[0]))[1] if unfiltered else (None,None,None)
        affected=policy=='FAIR' and (pid,selected,required)!=normal
        checks['fair_travel_metrics_reconcile'] &= (
            nearest is not None and d.get('fair_pre_policy_nearest_hospital_id')==nearest
            and close(d.get('fair_nearest_feasible_outbound_min'),nearest_time)
            and close(d.get('selected_outbound_travel_min'),actual_time)
            # Recorded as a FAIR effect only; a NORMAL rule baseline may pick a farther hospital.
            and close(d.get('fair_additional_outbound_travel_min'),extra if policy=='FAIR' else 0.0)
            and bool(d.get('fair_assignment_affected'))==affected
            and bool(d.get('fair_destination_affected_for_selected_patient'))==destination_affected
            and (d.get('fair_normal_snapshot_patient_id'),d.get('fair_normal_snapshot_hospital_id'),
                 d.get('fair_normal_snapshot_space_type'))==normal)
        rows.append({'decision_time_min':d.get('decision_time_min'),'ambulance_id':d.get('ambulance_id'),
            'patient_id':pid,'optimizer_known_triage':triage,'hospital_id':selected,
            'receiving_destination':d.get('receiving_destination',d.get('selected_receiving_destination')),
            'solver_status':d.get('optimizer_status'),'solver_runtime_seconds':d.get('solver_runtime_sec'),
            **{'objective_'+k:v for k,v in d.get('objective_values',{}).items()},
            'space_type':required,'previous_physical_hospital':previous,
            'normal_nearest_feasible_hospital':nearest,'nearest_feasible_outbound_min':nearest_time,
            'actual_outbound_min':actual_time,'additional_outbound_min':extra,'affected_by_fair':affected,
            'selected_patient_destination_affected_by_fair':destination_affected,
            'normal_snapshot_patient_id':normal[0],'normal_snapshot_hospital_id':normal[1],
            'fair_candidate_variables_excluded':int(d.get('fair_pairs_excluded',0)),
            'consecutive_assignment_exception':exception,'feasible_alternative_physical_hospitals':len(alternatives)})
        previous=parents.get(selected,selected)
    summary={'assignments_audited':len(rows),
        'assignments_affected_by_fair':sum(r['affected_by_fair'] for r in rows),
        'selected_patient_destinations_affected_by_fair':sum(r['selected_patient_destination_affected_by_fair'] for r in rows),
        'assignments_with_candidate_restrictions':sum(r['fair_candidate_variables_excluded']>0 for r in rows),
        'candidate_assignment_variables_excluded':sum(r['fair_candidate_variables_excluded'] for r in rows),
        'consecutive_assignment_exceptions':sum(r['consecutive_assignment_exception'] for r in rows),
        'assignments_with_positive_extra_travel':sum((r['additional_outbound_min'] or 0)>EPS for r in rows),
        'additional_outbound_travel_min':sum(r['additional_outbound_min'] or 0 for r in rows),
        'actual_outbound_travel_min':sum(r['actual_outbound_min'] or 0 for r in rows),
        'nearest_same_patient_outbound_travel_min':sum(r['nearest_feasible_outbound_min'] or 0 for r in rows),
        'interpretation':'Local same-patient, same-time pre-FAIR feasible-destination comparison, including capacity, designation, required space and route. Not an incident-level NORMAL counterfactual.'}
    return summary,rows,checks


def outcome_rows(patients):
    counts=Counter((p['initial'],p['true'],p['observed'],p['disposition'],p['status']) for p in patients)
    return [dict(zip(('initial_triage','final_true_triage','final_observed_triage','disposition','status','patients'),(*k,n)))
            for k,n in sorted(counts.items(),key=lambda item:tuple(str(v) for v in item[0]))]


def delivery_stats(patients):
    result=[]
    for t in LABELS:
        group=[p for p in patients if p['initial']==t]
        times=[p['arrival'] for p in group if p['status']=='DELIVERED']
        result.append({'initial_triage':t,'initial_patients':len(group),'delivered':len(times),
            'expectant':sum(p['disposition']=='EXPECTANT' for p in group),
            'remaining_unserved_or_in_transport':sum(p['status'] not in ('DELIVERED','EXPECTANT') for p in group),
            'mean_delivery_min':statistics.mean(times) if times else None,
            'median_delivery_min':statistics.median(times) if times else None,'maximum_delivery_min':max(times) if times else None})
    return result


def crew_audit(result,people,horizon,loading,turnover):
    by_kind=defaultdict(list)
    for e in result['events']:by_kind[e['event']].append(e)
    crew=defaultdict(set)
    for p in people:crew[p['unit_id']].add(p['personnel_id'])
    reservations=defaultdict(list)
    for e in by_kind['CREW_RESERVED']:reservations[(e['ambulance_id'],e['patient_id'])].append(e)
    timeline=defaultdict(list)
    for row in result['staff_timeline']:
        if row['role']=='TRANSPORT_RESERVED':timeline[(row['personnel_id'],row['patient_id'])].append(row)
    returns=defaultdict(list)
    for e in by_kind['AMBULANCE_RETURNED']:returns[e['ambulance_id']].append(e['time_min'])
    assignments=defaultdict(list)
    for e in by_kind['PATIENT_ASSIGNED']:assignments[e['ambulance_id']].append(e)
    checks={'complete_crews_reserved_at_assignment':True,'complete_crews_throughout_transport_cycles':True,
            'loading_duration_respected':True,'hospital_turnover_duration_respected':True,'ambulance_reuse_after_return':True}
    for aid,trips in assignments.items():
        previous_return=-math.inf
        for event in sorted(trips,key=lambda e:e['time_min']):
            pid=event['patient_id'];start=event['time_min']
            end=min((t for t in returns[aid] if t>start+EPS),default=float(horizon))
            booked=reservations[(aid,pid)]
            checks['complete_crews_reserved_at_assignment'] &= len(crew[aid])==2 and len(booked)==2 and {e['personnel_id'] for e in booked}==crew[aid] and all(close(e['time_min'],start) for e in booked)
            checks['ambulance_reuse_after_return'] &= start>=previous_return-EPS
            previous_return=end
            for wid in crew[aid]:
                spans=sorted(timeline[(wid,pid)],key=lambda r:r['start_min'])
                checks['complete_crews_throughout_transport_cycles'] &= bool(spans) and close(spans[0]['start_min'],start) and close(spans[-1]['end_min'],end) and all(close(a['end_min'],b['start_min']) for a,b in zip(spans,spans[1:]))
                for r in spans:
                    if r['end_min']<horizon-EPS:
                        if r['phase']=='LOADING':checks['loading_duration_respected'] &= r['end_min']-r['start_min']>=loading-EPS
                        if r['phase']=='TURNOVER':checks['hospital_turnover_duration_respected'] &= r['end_min']-r['start_min']>=turnover-EPS
    return checks


def table_write(path,rows,headers=()):
    fields=list(dict.fromkeys([*headers,*(k for row in rows for k in row)]))
    if not fields:fields=['note']
    with Path(path).open('x',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        writer.writerows({k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in row.items()} for row in rows)


def no_dispatch_tables(result):
    """Publish sampled checks explicitly, without inferring continuous blockage."""
    return {
        'ed_no_dispatch_checks.csv':[{**row,'observation_semantics':'One feasibility-check sample; reason counts may overlap.'}
                                     for row in result.get('no_dispatch_checks',[])],
        'ed_no_dispatch_observations.csv':[{**row,'observation_semantics':'First/last observed sample and sample count; not a continuous blockage interval.'}
                                           for row in result.get('no_dispatch_observations',[])]}


def export_no_dispatch_evidence(directory):
    """Add the two evidence tables to an existing additive analysis workbook.

    This supports extending a newly generated audit without rewriting original
    simulation artifacts or its completed validation evidence.
    """
    from openpyxl import load_workbook
    from openpyxl.styles import Font,PatternFill
    out=Path(directory)
    result=json.loads((out/'integrated_results.json').read_text(encoding='utf-8-sig'))
    tables=no_dispatch_tables(result)
    workbook_path=out/'MCI_ED_Experiment_Analysis.xlsx'
    wb=load_workbook(workbook_path)
    for name,rows in tables.items():
        title=name.removeprefix('ed_').removesuffix('.csv').replace('_',' ').title()[:31]
        if (out/name).exists() or title in wb.sheetnames:
            wb.close();raise FileExistsError('No-dispatch evidence already exists')
        table_write(out/name,rows)
        ws=wb.create_sheet(title);fields=list(dict.fromkeys(k for row in rows for k in row))
        ws.append(fields or ['No records'])
        for row in rows:ws.append([json.dumps(row.get(k)) if isinstance(row.get(k),(dict,list)) else row.get(k) for k in fields])
        ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        for cell in ws[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='17365D')
        for column in ws.columns:ws.column_dimensions[column[0].column_letter].width=min(65,max(14,max(len(str(c.value or '')) for c in column)))
    wb.save(workbook_path);wb.close()
    wb=load_workbook(workbook_path,read_only=True);assert len(wb.sheetnames)>=2;wb.close()
    return {name:len(rows) for name,rows in tables.items()}


def create(directory,expected=None):
    out=Path(directory).resolve()
    if (out/'ed_experiment_summary.json').exists():raise FileExistsError('ED experiment audit already exists')
    def load(name,default=None):
        p=out/name
        return json.loads(p.read_text(encoding='utf-8-sig')) if p.exists() else default
    r=load('integrated_results.json');config=load('resolved_config.json');manifest=load('run_manifest.json',{})
    preflight=load('run_preflight.json',load('baseline_preflight.json',{}));stages=load('stage_execution.json',{})
    E={**DEFAULT_EXPECTED,**preflight.get('audit_expectations',{}),**(expected or {})}
    from decimal import Decimal,ROUND_FLOOR
    rate=Decimal(str(E['mci_availability_fraction']))
    hospital_rates={h:Decimal(str(v)) for h,v in (E.get('hospital_availability_fractions') or {}).items()}
    def rate_for(hid):return hospital_rates.get(hid,rate)  # E1c per-hospital availability; else one fraction
    def floor_rate(n,hid=None):return int((Decimal(str(n))*rate_for(hid)).to_integral_value(rounding=ROUND_FLOOR))
    snapshot=out/'scenario_snapshot';hospitals=read_rows(snapshot/'hospitals.csv')
    people=read_rows(snapshot/'ems_personnel.csv');ambulances=read_rows(snapshot/'ambulances.csv')
    units=read_rows(snapshot/'response_units.csv');source_patients=read_rows(snapshot/'patients.csv')
    hbyid={h['hospital_id']:h for h in hospitals};patients=r['patients'];decisions=r['optimizer_decisions']
    compatible={(x['triage'],x['hospital_id']) for x in read_rows(snapshot/'hospital_compatibility.csv') if str(x['compatible']).upper() in ('1','TRUE','YES')}
    events=defaultdict(list)
    for e in r['events']:events[e['event']].append(e)
    commits=events['PATIENT_ASSIGNED'];deliveries=r['assignments'];horizon=float(config['simulation_horizon_min'])
    checks={}
    def check(name,value):checks[name]=bool(value)
    check('internal_validation',r['summary']['validation']=={'status':'PASS','issues':[]})
    check('approved_ed_experiment_configuration',config['hospital_assignment_policy']==E['hospital_assignment_policy'] and config['capacity_method']=='ED_TREATMENT_SPACE_ESTIMATE'
        and config.get('optimizer_observation_policy','NORMAL')==E['optimizer_observation_policy'] and config['optimization_mode']=='SEQUENTIAL_DISPATCH'
        and config['green_hold_enabled']==E['green_hold_enabled'] and config['gurobi_mip_gap']==config['gurobi_mip_gap_abs']==0.0
        and config['gurobi_reporting_enabled'] and horizon==float(E['simulation_horizon_min']))
    check('approved_inventory_counts',len(hospitals)==len(hbyid)==14 and len(ambulances)==E['ambulances'] and len(people)==E['personnel']
          and sum(u['unit_type']=='FIRE_EMS' for u in units)==E['fire_ems_units'] and len(source_patients)==E['patients'])
    check('all_selected_patients_accounted',len(patients)==len({p['id'] for p in patients})==E['patients'] and {p['id'] for p in patients}=={p['patient_id'] for p in source_patients})
    check('no_duplicate_transports',len(commits)==len({e['patient_id'] for e in commits}) and len(deliveries)==len({e['patient_id'] for e in deliveries}))
    check('all_initial_nonblack_transport_flags_retained',sum(str(p.get('requires_transport','TRUE')).upper() in ('TRUE','1','YES') for p in source_patients)==E['transport_required'])
    check('seed_and_persisted_distribution_config',config.get('random_seed')==42 and config.get('deterioration_randomization',{}).get('seed')==42)
    check('snapshot_resolved_configuration',load('scenario_snapshot/config.json')==config and (not preflight.get('resolved_config') or preflight['resolved_config']==config))
    expected_compat={(t,h['hospital_id']) for h in hospitals for t in LABELS if allowed_category(t,h)}
    check('approved_designation_matrix',compatible==expected_compat)
    check('assignment_designation_and_type_compatibility',all((e['optimizer_known_triage'],e['hospital_id']) in compatible and REQUIRED.get(e['optimizer_known_triage'])==e.get('space_type') for e in commits))
    h001=hbyid.get('H001',{})
    check('h001_single_shared_inventory_no_trauma_bay_addition',int(h001.get('ed_monitored_spaces',-1))==72 and int(h001.get('ed_non_monitored_spaces',-1))==17
        and int(h001.get('available_monitored_beds',-1))==floor_rate(72,'H001') and int(h001.get('available_non_monitored_beds',-1))==floor_rate(17,'H001')
        and sum((h.get('parent_hospital_id') or h['hospital_id'])=='H001' for h in hospitals)==1)
    check('h001_destinations_separated_without_green_trauma',all(e.get('receiving_destination')==('H001_ED' if e['optimizer_known_triage']=='GREEN' else 'H001_TRU') for e in commits if e['hospital_id']=='H001'))
    final=r['hospital_capacity_by_space_final'];space_timeline=r['hospital_capacity_by_space_timeline']
    expected_initial={(h['hospital_id'],s):int(h['available_monitored_beds' if s=='MONITORED' else 'available_non_monitored_beds']) for h in hospitals for s in SPACES}
    check('initial_type_capacity_exact',len(final)==28 and {(h['hospital_id'],h['space_type']):h['initial'] for h in final}==expected_initial
          and sum(h['initial'] for h in final)==sum(floor_rate(h['ed_monitored_spaces'],h['hospital_id'])+floor_rate(h['ed_non_monitored_spaces'],h['hospital_id'])
                                                    for h in read_rows(BASE/'data/reference/hospital_capacity_review/mhcc_table13_ed_capacity.csv')))
    verified=read_rows(BASE/'data/reference/hospital_capacity_review/mhcc_table13_ed_capacity.csv')
    check('published_ed_inventory_matches_verified_source',
        {(h['hospital_id'],int(h['ed_monitored_spaces']),int(h['ed_non_monitored_spaces']),h['ed_capacity_reference_date']) for h in hospitals}
        =={(h['hospital_id'],int(h['ed_monitored_spaces']),int(h['ed_non_monitored_spaces']),h['ed_capacity_reference_date']) for h in verified})
    check('separately_floored_fraction_pools',all(
        Decimal(str(h.get('mci_availability_fraction')))==rate_for(h['hospital_id'])
        and int(h['available_monitored_beds'])==floor_rate(h['ed_monitored_spaces'],h['hospital_id'])
        and int(h['available_non_monitored_beds'])==floor_rate(h['ed_non_monitored_spaces'],h['hospital_id'])
        and int(h['available_beds'])==int(h['available_monitored_beds'])+int(h['available_non_monitored_beds']) for h in hospitals))
    check('separate_type_capacity_conservation',all(min(row[k] for k in ('available','reserved','occupied'))>=0 and row['available']+row['reserved']+row['occupied']==row['initial'] for row in space_timeline))
    by_pool=defaultdict(list)
    for row in space_timeline:by_pool[(row['hospital_id'],row['space_type'])].append(row)
    check('nonreusable_capacity_never_replenished',all(all(b['available']<=a['available'] and b['occupied']>=a['occupied'] and b['initial']==a['initial'] for a,b in zip(rows,rows[1:])) for rows in by_pool.values()))
    reserves={(e['patient_id'],e['hospital_id'],e.get('space_type')):e['time_min'] for e in events['BED_RESERVED']}
    admits={(e['patient_id'],e['hospital_id'],e.get('space_type')):e['time_min'] for e in events['BED_OCCUPIED']}
    check('typed_reservations_and_admissions_reconcile',len(reserves)==len(events['BED_RESERVED'])==len(commits)
        and set(reserves)=={(e['patient_id'],e['hospital_id'],e.get('space_type')) for e in commits}
        and len(admits)==len(events['BED_OCCUPIED'])==len(deliveries)
        and set(admits)=={(e['patient_id'],e['hospital_id'],e.get('space_type')) for e in deliveries}
        and all(key in reserves and reserves[key]<=t for key,t in admits.items())
        and all(row['occupied']==sum(k[1:]==(row['hospital_id'],row['space_type']) for k in admits)
                and row['reserved']==sum(k[1:]==(row['hospital_id'],row['space_type']) and k not in admits for k in reserves) for row in final))
    check('aggregate_reporting_total_not_third_pool',all(
        all(r['hospital_capacity_final'][hid][key]==sum(row[key] for row in final if row['hospital_id']==hid) for key in ('initial','available','reserved','occupied'))
        for hid in hbyid))
    check('saturation_timestamps_reconcile',all(row.get('saturation_time_min')==next((x['time_min'] for x in by_pool[(row['hospital_id'],row['space_type'])] if x['available']==0),None) for row in final))
    responses={x['unit_id']:x for x in r['resource_response_timeline']}
    personnel=audit_personnel(r,{uid:x['arrival_min'] for uid,x in responses.items()})
    check('no_overlapping_personnel_activities',personnel['overlapping_task_pairs']==0)
    check('no_personnel_activity_before_arrival',not personnel['tasks_before_arrival'])
    checks.update(crew_audit(r,people,horizon,float(config.get('loading_minutes',5)),float(config.get('hospital_turnover_minutes',60))))
    command=r['command_history']
    check('medstar_command_established_at_zero',bool(command) and command[0]['time_min']==0 and command[0]['unit_id'].startswith('A_EVT_'))
    check('chronological_fire_command_transfer',len(command)>=2 and command[1]['unit_id'].startswith('F')
        and command[1]['time_min']>=responses[command[1]['unit_id']]['arrival_min']-EPS
        and command[1]['time_min']-responses[command[1]['unit_id']]['arrival_min']<.75+EPS)
    command_spans=sorted((x for x in r['staff_timeline'] if x['role']=='COMMAND'),key=lambda x:x['start_min'])
    check('continuous_exclusive_incident_command',bool(command_spans) and command_spans[0]['start_min']==0 and command_spans[-1]['end_min']==horizon
        and all(close(a['end_min'],b['start_min']) for a,b in zip(command_spans,command_spans[1:])))
    check('command_ambulance_waits_for_handoff',len(command)>=2 and all(e['time_min']>=command[1]['time_min'] for e in commits if e['ambulance_id']==command[0]['unit_id']))
    triage=r['triage_results'];completion=triage['triage_completion_min']
    releases=[e['time_min'] for e in events['GREEN_HOLD_RELEASED'] if e['reason']=='INITIAL_TRIAGE_COMPLETE']
    check('actual_triage_completed_for_all_patients',completion is not None and len(triage['assessments'])==E['patients'] and triage['execution_source']=='SHARED_PERSONNEL_INTEGRATED_SCHEDULER')
    if E['green_hold_enabled']:
        if any(str(p['triage']).upper()=='GREEN' for p in source_patients):
            check('green_hold_uses_actual_triage_completion',releases==[completion] and all(e['time_min']>=completion for e in commits if e['optimizer_known_triage']=='GREEN'))
        else:
            # Cohort with no initial GREEN (E6): the hold has nothing to hold and must stay inactive
            # until triage completes; GREEN commits (deterioration cannot create GREEN) are impossible.
            check('green_hold_uses_actual_triage_completion',all(e['time_min']>=completion for e in events['GREEN_HOLD_ACTIVATED'])
                  and all(t>=completion for t in releases) and not any(e['optimizer_known_triage']=='GREEN' for e in commits))
    else:
        check('green_hold_disabled_never_activates',not events['GREEN_HOLD_ACTIVATED'] and not releases)
    tasks={(e['personnel_id'],e['patient_id'],e['start_min'],e['end_min']) for e in r['staff_timeline'] if e['role']=='TRIAGING'}
    check('initial_triage_tasks_match_executed_completion',all((a['personnel_id'],a['patient_id'],a['triage_start_min'],a['triage_complete_min']) in tasks for a in triage['assessments']))
    if E.get('urgent_triaged_last'):
        # E10 late-RED cohort: urgent patients are triaged last by design, so an urgent commit before
        # completion is not guaranteed (whether one happens is the measured outcome). Check instead
        # that the design held (every urgent initial triage completes after every GREEN one starts
        # and no earlier than any GREEN completes) and that no urgent patient is committed before
        # its own executed triage.
        done={a['patient_id']:a for a in triage['assessments']}
        urgent_done=[a['triage_complete_min'] for a in done.values() if a['triage'] in ('RED','YELLOW')]
        green_done=[a['triage_complete_min'] for a in done.values() if a['triage']=='GREEN']
        check('urgent_triaged_last_and_committed_after_own_triage',bool(urgent_done) and min(urgent_done)>=max(green_done)-EPS
              and all(e['time_min']>=done[e['patient_id']]['triage_complete_min']-EPS for e in commits if e['optimizer_known_triage'] in ('RED','YELLOW')))
    elif any(str(p['triage']).upper() in ('RED','YELLOW') for p in source_patients):
        check('urgent_transports_before_initial_triage_complete',any(e['time_min']<completion and e['optimizer_known_triage'] in ('RED','YELLOW') for e in commits))
    else:
        # Cohort with no initial RED/YELLOW (E9 all-GREEN): nothing urgent exists before triage
        # completes (GREEN deterioration takes hours), so no urgent commit may precede completion.
        check('urgent_transports_before_initial_triage_complete',not any(e['time_min']<completion and e['optimizer_known_triage'] in ('RED','YELLOW') for e in commits))
    check('independent_preview_not_used',stages.get('preview_supplied_to_integrated_scheduler',False) is False)
    check('initial_travel_and_mobilization_not_double_counted',all(close(x['arrival_min'],x['request_min']+x['mobilization_delay_min']+x['travel_minutes']) for x in responses.values())
          and sum(x['prepositioned'] and x['arrival_min']==x['travel_minutes']==0 for x in responses.values())==E['prepositioned_ambulances'])
    fair_summary,fair_rows,fair_checks=fair_decision_audit(decisions,hospitals,compatible)
    checks.update(fair_checks)
    delayed=E['optimizer_observation_policy']=='DELAYED'
    check('optimizer_inputs_match_known_observations',all(
        d.get('observation_policy')==E['optimizer_observation_policy']
        and all(label in REQUIRED and (delayed or label==d.get('ems_observed_snapshot',{}).get(pid))
                and label==next((row['known_triage'] for row in d.get('patient_registry',[]) if row['patient_id']==pid),None)
                for pid,label in d.get('optimizer_input_snapshot',{}).items()) for d in decisions))
    check('each_commit_has_auditable_solver_decision',len(fair_rows)==len(commits)
        and {(x['patient_id'],x['hospital_id'],x['space_type']) for x in fair_rows}==set(reserves))
    native=[];native_ok=True
    for i,d in enumerate(decisions):
        decision_dir=out/'gurobi'/f'decision_{i+1:03d}'
        p=decision_dir/'decision_summary.json'
        if not p.exists():native_ok=False;continue
        n=json.loads(p.read_text());native.append(n)
        native_ok &= n.get('optimizer_status')==d.get('optimizer_status')
        if d.get('solution_count',0)>0:
            native_ok &= all((decision_dir/name).exists() for name in ('model.lp','solution.sol','variable_mapping.csv'))
            with (decision_dir/'variable_mapping.csv').open(encoding='utf-8-sig',newline='') as stream:
                fields=csv.DictReader(stream).fieldnames or []
            native_ok &= 'space_type' in fields
    check('native_solver_status_and_exports',native_ok and len(native)==len(decisions))
    check('zero_relative_and_absolute_mip_gaps_recorded',all(d.get('mip_gap_configured')==d.get('mip_gap_abs_configured')==0.0 for d in [*decisions,*native]))
    actual_solves=[d for d in decisions if 'solver_runtime_sec' in d]
    if config.get('dispatch_rule','GUROBI')=='GUROBI':
        check('actual_solver_terminations_optimal',bool(actual_solves) and all(d['optimizer_status']=='OPTIMAL' for d in actual_solves))
    else:  # rule baseline: no optimizer runs; every committed decision must come from the rule
        check('rule_baseline_decisions_only',not actual_solves and any(d['optimizer_status']=='RULE' for d in decisions)
              and all(d['optimizer_status'] in ('RULE','NO_FEASIBLE_PAIR') and d.get('dispatch_rule')==config['dispatch_rule'] for d in decisions))
    check('four_objective_values_recorded',all(set(d.get('objective_values',{}))=={'triage_priority','waiting_time','travel_time','deterministic_tiebreak'} for d in actual_solves))
    route_files=[out/'routing/route_matrix_current.json',*sorted((out/'routing/history').glob('route_matrix_v*.json'))]
    route_payloads=[json.loads(p.read_text()) for p in route_files]
    check('all_external_route_exports_successful',bool(route_payloads) and all(v['route_count']==v['successful_routes']==E['route_exports'] for v in route_payloads))
    check('runtime_simulation_code_hashes_match',bool(manifest.get('simulation_code_sha256')) and all(sha(BASE/'simulation'/name)==value for name,value in manifest['simulation_code_sha256'].items()))
    actual_hashes=preflight.get('experiment_input_sha256',preflight.get('installed_scenario_sha256',{}))
    source_hashes=preflight.get('source_scenario_sha256',{})
    draw_names=('patients.csv','patient_dynamics.csv','patient_generation.json','deterioration_randomization.json')
    source_dir=preflight.get('source_scenario_relative_to_application')
    if source_dir:
        # First-N selection: the snapshot must hold exactly the first N source rows, unchanged.
        source_dir=BASE/source_dir
        experiment_dir=BASE/preflight['experiment_scenario_relative_to_application']
        check('source_scenario_unchanged',all(sha(source_dir/name)==value for name,value in source_hashes.items()))
        check('exact_hospital_and_ambulance_snapshot_match_execution',bool(actual_hashes) and sha(snapshot/'hospitals.csv')==actual_hashes.get('hospitals.csv')
              and read_rows(snapshot/'ambulances.csv')==read_rows(experiment_dir/'ambulances.csv')[:E['ambulances']])
        scale=float(E.get('deterioration_scale',1.0))
        stage_columns=('minutes_per_deterioration','green_to_yellow_minutes','yellow_to_red_minutes','red_to_black_minutes')
        def scaled(rows):
            # E5 deterioration scaling: saved draws times one factor, never resampled.
            return rows if scale==1.0 else [{k:(float(v)*scale if k in stage_columns and v not in (None,'') else v) for k,v in r.items()} for r in rows]
        def as_float(rows):
            return rows if scale==1.0 else [{k:(float(v) if k in stage_columns and v not in (None,'') else v) for k,v in r.items()} for r in rows]
        check('original_cohort_and_deterioration_draws_unchanged',bool(source_hashes)
              and read_rows(snapshot/'patients.csv')==read_rows(source_dir/'patients.csv')[:E['patients']]
              and as_float(read_rows(snapshot/'patient_dynamics.csv'))==scaled(read_rows(source_dir/'patient_dynamics.csv'))[:E['patients']]
              and all(sha(snapshot/name)==source_hashes.get(name) for name in draw_names[2:]))
    else:
        check('exact_hospital_and_ambulance_snapshot_match_execution',bool(actual_hashes) and all(sha(snapshot/name)==actual_hashes.get(name) for name in ('hospitals.csv','ambulances.csv')))
        check('original_cohort_and_deterioration_draws_unchanged',bool(source_hashes) and all(sha(snapshot/name)==source_hashes.get(name) for name in draw_names))
    changed_black={e['patient_id'] for e in events['PATIENT_STATE_CHANGED'] if e['to_triage']=='BLACK'}
    check('expectant_disposition_has_clinical_black_evidence',all(p['initial']=='BLACK' or p['id'] in changed_black for p in patients if p['disposition']=='EXPECTANT'))
    global_config=json.loads((BASE/'config/model_defaults.json').read_text(encoding='utf-8-sig'))
    check('global_defaults_remain_normal_and_unlimited',global_config['hospital_assignment_policy']=='NORMAL' and global_config['patient_count'] is None and global_config['ambulance_count'] is None)
    from openpyxl import load_workbook
    workbook=load_workbook(out/'MCI_Dynamic_Results.xlsx',read_only=True);check('original_excel_workbook_opens',bool(workbook.sheetnames));workbook.close()

    delivered_ids={p['id'] for p in patients if p['status']=='DELIVERED'}
    unserved=[p for p in patients if p['status'] not in ('DELIVERED','EXPECTANT')]
    horizon_known={p['patient_id']:p for p in r.get('unserved_patients_at_horizon',[])}
    horizon_blocked={p['patient_id']:p for p in r.get('unserved_capacity_reasons_at_horizon',[])}
    unserved_rows=[{**p,'optimizer_known_triage_at_horizon':horizon_known.get(p['id'],{}).get('optimizer_known_triage'),
        'required_space_type_at_horizon':horizon_blocked.get(p['id'],{}).get('required_space_type'),
        'no_dispatch_reasons_at_horizon':horizon_blocked.get(p['id'],{}).get('reasons',[])} for p in unserved]
    check('unserved_count_reconciles',len(unserved)==r['summary']['still_awaiting_or_in_transport'])
    activity=Counter();per_person=defaultdict(Counter)
    for row in r['staff_timeline']:
        name=row['phase'] if row['role']=='TRANSPORT_RESERVED' else row['role']
        minutes=row['end_min']-row['start_min'];activity[name]+=minutes;per_person[row['personnel_id']][name]+=minutes
    recorded_minutes=sum(activity.values())
    activity_rows=[{'activity':k,'person_minutes':v,'fraction_of_recorded_post_arrival_time':v/recorded_minutes if recorded_minutes else 0} for k,v in sorted(activity.items())]
    personnel_rows=[{'personnel_id':p['personnel_id'],'unit_id':p['unit_id'],
        'recorded_post_arrival_minutes':sum(per_person[p['personnel_id']].values()),
        'active_minutes':sum(v for k,v in per_person[p['personnel_id']].items() if k!='AVAILABLE'),
        **{k:per_person[p['personnel_id']][k] for k in sorted(activity)}} for p in people]
    check('personnel_minutes_reconcile',all(close(sum(per_person[p['personnel_id']].values()),max(0,horizon-.75*math.ceil(responses[p['unit_id']]['arrival_min']/.75-1e-7))) for p in people))
    hospital_rows=[{**row,'hospital_name':hbyid[row['hospital_id']]['name'],
        'published_source_spaces':int(hbyid[row['hospital_id']]['ed_monitored_spaces' if row['space_type']=='MONITORED' else 'ed_non_monitored_spaces']),
        'admission_fraction_of_initial':row['occupied']/row['initial'] if row['initial'] else None,
        'initially_unavailable':row['initial']==0} for row in final]
    ambulance_rows=[]
    for category in sorted({row['resource_category'] for row in r['ambulance_utilization']}):
        group=[row for row in r['ambulance_utilization'] if row['resource_category']==category]
        ids={row['ambulance_id'] for row in group};minutes=sum(row['transport_cycle_busy_minutes'] for row in group)
        denominator=sum(row['on_scene_or_cycle_minutes'] for row in group)
        ambulance_rows.append({'resource_category':category,'ambulances':len(group),
            'committed_trips':sum(e['ambulance_id'] in ids for e in commits),'delivered_trips':sum(e['ambulance_id'] in ids for e in deliveries),
            'completed_return_cycles':sum(e['ambulance_id'] in ids for e in events['AMBULANCE_RETURNED']),
            'transport_cycle_minutes':minutes,'post_arrival_fleet_minutes':denominator,'transport_cycle_utilization':minutes/denominator if denominator else 0})
    observations=list(r.get('no_dispatch_observations',[]))
    for d in decisions:
        for p in d.get('blocked_patients',[]):observations.append({**p,'first_seen_min':d.get('decision_time_min'),'last_seen_min':d.get('decision_time_min'),'observation_count':1})
    if not observations:observations=list(r.get('dispatch_blockages',[]))
    blocked=defaultdict(set)
    for row in observations:
        reasons=row.get('reasons',[])
        if isinstance(reasons,str):reasons=reasons.split(';')
        for reason in reasons:
            if reason:blocked[reason].add(row['patient_id'])
    blockage_rows=[{'reason':reason,'distinct_patients_ever_observed_blocked':len(ids)} for reason,ids in sorted(blocked.items())]
    summary={'run_id':out.name,'hospital_assignment_policy':config['hospital_assignment_policy'],
        'patients_total':len(patients),'delivered':len(deliveries),'expectant':sum(p['disposition']=='EXPECTANT' for p in patients),
        'initially_black':sum(p['initial']=='BLACK' for p in patients),'newly_deteriorated_to_black':len(changed_black),
        'delivered_with_final_true_black':sum(p['id'] in delivered_ids and p['true']=='BLACK' for p in patients),
        'initial_triage_distribution':dict(Counter(p['initial'] for p in patients)),
        'final_true_triage_distribution':dict(Counter(p['true'] for p in patients)),
        'final_ems_observed_triage_distribution':dict(Counter(p['observed'] for p in patients)),
        'delivered_by_initial_triage':dict(Counter(p['initial'] for p in patients if p['id'] in delivered_ids)),
        'delivered_by_optimizer_known_triage_at_assignment':dict(Counter(e['optimizer_known_triage'] for e in commits if e['patient_id'] in delivered_ids)),
        'unserved_or_in_transport':len(unserved),'unserved_by_final_true_triage':dict(Counter(p['true'] for p in unserved)),
        'unserved_by_final_observed_triage':dict(Counter(p['observed'] for p in unserved)),
        'unserved_by_initial_triage':dict(Counter(p['initial'] for p in unserved)),
        'final_status_counts':dict(Counter(p['status'] for p in patients)),
        'deterioration_transitions':dict(Counter(e['from_triage']+'->'+e['to_triage'] for e in events['PATIENT_STATE_CHANGED'])),
        'observed_last_delivery_min':r['summary']['observed_makespan_min'],
        'incident_transport_clearance_complete':bool(r['summary']['completed_incident']) and not unserved,
        'all_initial_transport_required_delivered':len(deliveries)==E['transport_required'],
        'audit_expectations':E,
        'actual_initial_triage_completion_min':completion,'green_hold_release_times_min':releases,
        'first_urgent_assignment_min':min((e['time_min'] for e in commits if e['optimizer_known_triage'] in ('RED','YELLOW')),default=None),
        'incident_command_timeline':command,'hospital_capacity_by_space':hospital_rows,
        'ambulance_category_utilization':ambulance_rows,'personnel_activity_utilization':activity_rows,
        'fair':fair_summary,'blocked_patient_counts':{k:len(v) for k,v in blocked.items()},
        'unserved_capacity_blockages_at_horizon':dict(Counter(reason for row in horizon_blocked.values() for reason in row.get('reasons',[]))),
        'patients_capacity_blocked_at_horizon':len(horizon_blocked),
        'unique_patients_with_any_blockage_observation':len(set().union(*blocked.values())) if blocked else 0,
        'no_dispatch_feasibility_checks':len(r.get('no_dispatch_checks',[])),
        'gurobi_model_solves':len(actual_solves),'optimizer_status_counts':dict(Counter(d['optimizer_status'] for d in decisions)),
        'solver_status_counts':dict(Counter(d['optimizer_status'] for d in actual_solves)),
        'cumulative_solver_runtime_seconds':sum(d.get('solver_runtime_sec',0) for d in decisions),
        'execution_runtime_seconds':{**manifest.get('runtime_seconds',{}),**{k:v for k,v in stages.items() if 'runtime_seconds' in k}},
        'route_exports':{'successful':route_payloads[0]['successful_routes'],'total':route_payloads[0]['route_count']},
        'validation_status':'PASS' if all(checks.values()) else 'FAIL',
        'definitions_and_limitations':[
            'Observed last delivery is not complete incident clearance when patients remain unserved/in transport. Model transport-clearance status excludes clinical EXPECTANT dispositions; all-initial-cohort delivery is reported separately.',
            'BLACK/EXPECTANT do not establish death and delivery does not establish survival. Final true, observed and assignment-known categories are distinct retrospective measures.',
            f'H001 provisionally uses one shared UMMC source inventory of 72 monitored and 17 non-monitored spaces, yielding {floor_rate(72,"H001")} and {floor_rate(17,"H001")} estimated beds.'
            ' Dedicated trauma and general ED are receiving destinations, not additional capacity pools. Historical13 TRU bays are not added; source nesting remains unresolved.',
            f'Published treatment spaces are not measured staffed/free beds. The {("per-hospital E1c" if hospital_rates else format(float(rate),".0%"))} initial availability and conservative designation/type constraints are approved research assumptions, not universal START destination rules.',
            'Pools are non-reusable. occupied/admitted means cumulative admissions, not measured real-time occupancy. A saturation time of zero for an initially zero pool indicates no initial modeled availability.',
            'A MONITORED_CAPACITY blockage means the designation-compatible monitored pool is exhausted, even if monitored capacity remains at non-trauma general EDs. Zero designation-only blockages does not mean designation constraints had no effect.',
            'Blockage counts are unique patients per reason and may overlap across reasons. Coalesced observations record first/last observations and counts, not continuous blockage duration or patient waiting-time exposure.',
            'FAIR affected assignments compare the actual patient/hospital/space choice with the deterministic four-objective optimum from the same snapshot before FAIR. Selected-patient destination changes compare that patient with its own nearest pre-FAIR feasible destination, including equal-time diversions. Candidate variable exclusions are reported separately.',
            'FAIR additional outbound travel sums local same-patient decision-time differences, respecting designation, required space, remaining beds and routes. It is not a paired NORMAL simulation or a causal estimate of incident outcome differences.',
            'Ambulance utilization includes loading, outbound travel, turnover and return through minute1440, divided by post-arrival fleet minutes. Personnel utilization uses recorded post-arrival person-minutes including availability/command after final delivery; initial response travel is excluded.',
            'The sequential optimizer retains its four lexicographic objectives. Zero configured gaps with OPTIMAL termination establish only individual-dispatch MILP optimality, not global incident optimality.',
            'Each run is one replay of the saved seed42 deterioration draws; a single run is not an uncertainty analysis. Initial assessment starts exposure and transport commitment freezes exposure as in the preserved clinical model.']}
    validation={'status':summary['validation_status'],'checks':checks,'personnel_audit':personnel,'run_id':out.name,
        'scope':'Independent saved-run audit; no optimization, simulation, report correction of task overlaps, or capacity adjustment.'}
    tables={'ed_delivery_statistics.csv':delivery_stats(patients),'ed_outcome_transitions.csv':outcome_rows(patients),
        'ed_hospital_space_utilization.csv':hospital_rows,'ed_ambulance_category_utilization.csv':ambulance_rows,
        'ed_personnel_activity_utilization.csv':activity_rows,'ed_personnel_utilization.csv':personnel_rows,
        'ed_fair_decisions.csv':fair_rows,'ed_blockage_counts.csv':blockage_rows,
        'ed_unserved_patients.csv':unserved_rows,**no_dispatch_tables(r)}
    for name,rows in tables.items():table_write(out/name,rows)
    _write_workbook(out,summary,validation,tables,patients)
    for name,value in (('ed_experiment_summary.json',summary),('ed_experiment_validation.json',validation)):
        with (out/name).open('x',encoding='utf-8') as stream:json.dump(value,stream,indent=2);stream.write('\n')
    _write_text(out,summary,validation,tables)
    if validation['status']!='PASS':raise AssertionError('ED experiment audit failed: '+', '.join(k for k,v in checks.items() if not v))
    return summary


def _write_workbook(out,summary,validation,tables,patients):
    from openpyxl import Workbook,load_workbook
    from openpyxl.styles import Font,PatternFill
    wb=Workbook();ws=wb.active;ws.title='Summary'
    for k,v in summary.items():
        if not isinstance(v,(dict,list)):ws.append([k,v])
    for name,rows in tables.items():
        title=name.removeprefix('ed_').removesuffix('.csv').replace('_',' ').title()[:31]
        ws=wb.create_sheet(title)
        fields=list(dict.fromkeys(k for row in rows for k in row))
        ws.append(fields or ['No records'])
        for row in rows:ws.append([json.dumps(row.get(k)) if isinstance(row.get(k),(dict,list)) else row.get(k) for k in fields])
    ws=wb.create_sheet('Initial Final Triage')
    ws.append(['Triage','Initial','Final true','Final EMS observed','Delivered initial','Delivered assignment','Unserved true','Unserved observed'])
    for t in LABELS:ws.append([t,*[summary[k].get(t,0) for k in ('initial_triage_distribution','final_true_triage_distribution','final_ems_observed_triage_distribution','delivered_by_initial_triage','delivered_by_optimizer_known_triage_at_assignment','unserved_by_final_true_triage','unserved_by_final_observed_triage')]])
    ws=wb.create_sheet('Transition Matrix')
    grouped=Counter((p['initial'],p['true'],p['disposition']) for p in patients)
    cols=sorted({(p['true'],p['disposition']) for p in patients})
    ws.append(['Initial',*[f'{t}/{d}' for t,d in cols],'Total'])
    for t in LABELS:
        values=[grouped[(t,f,d)] for f,d in cols];ws.append([t,*values,sum(values)])
    ws=wb.create_sheet('FAIR Summary')
    for k,v in summary['fair'].items():ws.append([k,v])
    ws=wb.create_sheet('Runtime and Status')
    for k,v in summary['execution_runtime_seconds'].items():ws.append([k,v])
    for k,v in summary['optimizer_status_counts'].items():ws.append(['Optimizer '+k,v])
    ws=wb.create_sheet('Command')
    rows=summary['incident_command_timeline'];fields=list(dict.fromkeys(k for row in rows for k in row));ws.append(fields)
    for row in rows:ws.append([row.get(k) for k in fields])
    ws=wb.create_sheet('Validation');ws.append(['Check','Passed'])
    for k,v in validation['checks'].items():ws.append([k,v])
    ws=wb.create_sheet('Definitions')
    for line in summary['definitions_and_limitations']:ws.append([line])
    for ws in wb:
        ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        for cell in ws[1]:cell.font=Font(bold=True,color='FFFFFF');cell.fill=PatternFill('solid',fgColor='17365D')
        for column in ws.columns:ws.column_dimensions[column[0].column_letter].width=min(65,max(14,max(len(str(c.value or '')) for c in column)))
    target=out/'MCI_ED_Experiment_Analysis.xlsx';wb.save(target)
    check=load_workbook(target,read_only=True);assert check.sheetnames;check.close()


def _write_text(out,summary,validation,tables):
    lines=['ACUITY-SPECIFIC ED CAPACITY EXPERIMENT',summary['run_id'],'',
        f"Policy: {summary['hospital_assignment_policy']}; validation: {validation['status']} ({len(validation['checks'])} checks).",
        f"Delivered {summary['delivered']}; expectant {summary['expectant']}; unserved/in transport {summary['unserved_or_in_transport']}.",
        f"Initially BLACK {summary['initially_black']}; newly deteriorated to BLACK {summary['newly_deteriorated_to_black']}.",
        f"Observed last delivery {summary['observed_last_delivery_min']} minutes; model transport-clearance complete: {summary['incident_transport_clearance_complete']}.",
        f"All initially transport-required patients delivered: {summary['all_initial_transport_required_delivered']}.",
        f"Actual initial triage {summary['actual_initial_triage_completion_min']} minutes; GREEN release {summary['green_hold_release_times_min']}.",
        'Initial triage: '+json.dumps(summary['initial_triage_distribution'],sort_keys=True),
        'Final true triage: '+json.dumps(summary['final_true_triage_distribution'],sort_keys=True),
        'Final observed triage: '+json.dumps(summary['final_ems_observed_triage_distribution'],sort_keys=True),
        'Delivered by initial triage: '+json.dumps(summary['delivered_by_initial_triage'],sort_keys=True),
        'Delivered by assignment-known triage: '+json.dumps(summary['delivered_by_optimizer_known_triage_at_assignment'],sort_keys=True),
        'Unserved by final true triage: '+json.dumps(summary['unserved_by_final_true_triage'],sort_keys=True),
        'Unserved by final observed triage: '+json.dumps(summary['unserved_by_final_observed_triage'],sort_keys=True),
        'Deterioration transitions: '+json.dumps(summary['deterioration_transitions'],sort_keys=True),'',
        'FAIR: '+json.dumps(summary['fair'],sort_keys=True),'',
        'Solver statuses: '+json.dumps(summary['solver_status_counts'],sort_keys=True),
        f"Actual model solves: {summary['gurobi_model_solves']}; cumulative solver runtime: {summary['cumulative_solver_runtime_seconds']:.6f} seconds.",
        'Execution runtimes: '+json.dumps(summary['execution_runtime_seconds'],sort_keys=True),
        'External routes: '+json.dumps(summary['route_exports'],sort_keys=True),'']
    for name,rows in tables.items():
        if name in ('ed_fair_decisions.csv','ed_personnel_utilization.csv','ed_unserved_patients.csv',
                    'ed_no_dispatch_checks.csv','ed_no_dispatch_observations.csv'):continue
        lines.append(name)
        for row in rows:lines.append(json.dumps(row,sort_keys=True))
        lines.append('')
    lines.append('Incident command: '+json.dumps(summary['incident_command_timeline'],sort_keys=True))
    lines.extend(['','VALIDATION',*[f"{'PASS' if value else 'FAIL'}: {key}" for key,value in validation['checks'].items()],
        '', 'DEFINITIONS AND LIMITATIONS',*summary['definitions_and_limitations']])
    with (out/'ed_experiment_report.txt').open('x',encoding='utf-8') as stream:stream.write('\n'.join(lines)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    report=create(parser.parse_args().directory)
    print(json.dumps({k:report[k] for k in ('run_id','validation_status','delivered','expectant','unserved_or_in_transport','observed_last_delivery_min','fair')},indent=2))
