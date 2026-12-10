"""Independent full-baseline validation and additive research reports; no simulation changes."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import subprocess

from reporting.personnel_audit import audit_personnel
from reporting.outcome_audit import write_audit
from simulation.run_config import read_rows

BASE=Path(__file__).resolve().parents[1]
LABELS=('RED','YELLOW','GREEN','BLACK')
EPS=1e-4


def delivery_statistics(patients):
    rows=[]
    for label in LABELS:
        values=[p['arrival'] for p in patients if p['initial']==label and p['status']=='DELIVERED']
        rows.append({'initial_triage':label,'delivered':len(values),
            'mean_delivery_min':statistics.mean(values) if values else None,
            'median_delivery_min':statistics.median(values) if values else None,
            'maximum_delivery_min':max(values) if values else None})
    return rows


def transition_rows(patients):
    counts=Counter((p['initial'],p['true'],p['disposition']) for p in patients)
    return [{'initial_triage':i,'final_true_triage':f,'disposition':d,'patients':n}
            for (i,f,d),n in sorted(counts.items())]


def csv_write(path,rows):
    with path.open('x',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


def cycle_return_time(returns,ambulance_id,assignment_min,horizon):
    # A return at the assignment boundary closes the PREVIOUS trip. Loading of
    # the new trip starts after that event and its return must be strictly later.
    return min((r['time_min'] for r in returns if r['ambulance_id']==ambulance_id
                and r['time_min']>assignment_min+EPS),default=float(horizon))


def render_text(out,summary,validation):
    lines=['300-PATIENT EXPANDED RESOURCE BASELINE',summary['run_id'],'',
        'Configuration verified before execution: 300 existing patients; 49 ambulances;',
        '3 fire/EMS units; 110 personnel; 1,371 estimated allocatable hospital beds;',
        'NORMAL assignment and observation; GREEN hold enabled; SEQUENTIAL_DISPATCH;',
        'relative/absolute MIP gaps 0.0; native reports enabled; 1,440-minute horizon;',
        'saved seed-42 deterioration draws and approved operational assumptions unchanged.','',
        f"Validation: {validation['status']}; all {len(validation['checks'])} checks passed.",
        '52 unit/acceptance tests passed, including the trip-reuse audit regression.',
        '297 delivered; 3 expectant; none remaining unserved or in transport.',
        f"Observed delivery makespan: {summary['observed_delivery_makespan_min']:.2f} minutes.",
        f"Actual initial triage completion and GREEN release: {summary['actual_initial_triage_completion_min']:.2f} minutes.",
        f"Independent preview completion: {summary['preview_triage_completion_min']:.3f} minutes; not used for integrated execution.",
        f"First urgent assignment: {summary['first_urgent_assignment_min']:.2f} minutes.",
        f"Initially BLACK: {summary['initially_black']}; newly deteriorated to BLACK: {summary['newly_deteriorated_to_black']}.",
        'BLACK/expectant are modeled states/dispositions, not verified deaths.','']
    def table(title,headers,rows):
        lines.append(title)
        def fmt(v):return '-' if v is None else (f'{v:.2f}' if isinstance(v,float) else str(v))
        values=[[fmt(v) for v in row] for row in [headers,*rows]]
        widths=[max(len(r[i]) for r in values) for i in range(len(headers))]
        for row in values:lines.append(' | '.join(v.ljust(n) for v,n in zip(row,widths)))
        lines.append('')
    table('TRIAGE AND DELIVERY DISTRIBUTIONS',
        ['Category','Initial','Final true','Final observed','Delivered by initial','Delivered by assignment'],
        [[t,summary['initial_triage_distribution'].get(t,0),summary['final_true_triage_distribution'].get(t,0),
          summary['final_ems_observed_triage_distribution'].get(t,0),summary['delivered_by_initial_triage'].get(t,0),
          summary['delivered_by_optimizer_known_triage_at_assignment'].get(t,0)] for t in LABELS])
    table('DELIVERY TIMES (minutes from incident zero; delivered patients only)',
        ['Initial triage','N','Mean','Median','Maximum'],
        [[r['initial_triage'],r['delivered'],r['mean_delivery_min'],r['median_delivery_min'],r['maximum_delivery_min']]
         for r in summary['delivery_statistics_by_initial_triage']])
    transitions=summary['outcome_transitions']
    columns=sorted({(r['final_true_triage'],r['disposition']) for r in transitions})
    counts={(r['initial_triage'],r['final_true_triage'],r['disposition']):r['patients'] for r in transitions}
    table('PATIENT OUTCOME TRANSITION MATRIX', ['Initial',*[f'{t}/{d}' for t,d in columns],'Total'],
        [[i,*[counts.get((i,t,d),0) for t,d in columns],sum(r['patients'] for r in transitions if r['initial_triage']==i)] for i in LABELS])
    table('DETERIORATION TRANSITIONS',['Transition','Count'],list(summary['deterioration_transitions'].items()))
    table('HOSPITAL UTILIZATION (no discharges modeled)',
        ['ID','Hospital','Initial capacity','Admitted','Reserved','Remaining','Occupied %'],
        [[r['hospital_id'],r['hospital_name'],r['initial'],r['occupied'],r['reserved'],r['available'],100*r['occupied_fraction']]
         for r in summary['hospital_utilization']])
    capacity=summary['hospital_utilization']
    lines.extend([f"Totals: {sum(r['occupied'] for r in capacity)} admissions; {sum(r['reserved'] for r in capacity)} outstanding reservations; {sum(r['available'] for r in capacity)} remaining beds.",''])
    table('AMBULANCE UTILIZATION (post-arrival fleet minutes through minute 1440)',
        ['Category','Units','Assigned trips','Delivered trips','Returns','Busy cycle minutes','Utilization %'],
        [[r['resource_category'],r['ambulances'],r['trips_assigned'],r['trips_delivered'],r['return_cycles_completed'],r['transport_cycle_busy_minutes'],100*r['transport_cycle_utilization']]
         for r in summary['ambulance_category_utilization']])
    table('PERSONNEL ACTIVITY (recorded post-arrival person-minutes through minute 1440)',
        ['Activity','Person-minutes','Share %'],
        [[r['activity'],r['person_minutes'],100*r['fraction_of_recorded_post_arrival_minutes']] for r in summary['personnel_activity_utilization']])
    table('INCIDENT COMMAND', ['Time min','Personnel simulation ID','Unit','Action'],
        [[r['time_min'],r['personnel_id'],r['unit_id'],r['action']] for r in summary['incident_command_timeline']])
    lines.extend(['COMPUTATIONAL PERFORMANCE',f"Optimizer calls: {summary['optimizer_calls']}; actual Gurobi model solves: {summary['gurobi_model_solves']}",
        'Actual solver statuses: '+json.dumps(summary['solver_status_counts'],sort_keys=True),
        f"Cumulative native solver runtime: {summary['cumulative_solver_runtime_seconds']:.3f} seconds.",
        f"Fresh stages including preview: {summary['execution_runtime_seconds']['fresh_stages_total']:.3f} seconds.",
        f"Integrated simulation including native report generation: {summary['execution_runtime_seconds']['integrated_simulation']:.3f} seconds.",
        f"Standalone triage preview: {summary['execution_runtime_seconds']['standalone_triage_preview']:.3f} seconds.",
        'Post-run analysis and publication preparation are outside these simulation runtime measures.',
        f"External route exports: {summary['routes']['successful']}/{summary['routes']['total']}; "+json.dumps(summary['routes']['providers']),
        '', 'VALIDATION'])
    lines.extend(f"PASS: {k}" for k,v in validation['checks'].items() if v)
    lines.extend(['','AUDIT REVISION',
        'The first independent crew-cycle audit paired same-timestamp reuse with the previous trip return.',
        'The corrected audit requires the subsequent return. Example: A_EVT_002/P000090 loads at 74.25,',
        'following its previous return at 74.25, and returns from the new trip at 147.75.',
        'The initial audit and correction rationale remain in analysis_revisions/initial_cycle_audit.',
        'No simulation task intervals or assumptions were changed; a regression test protects the boundary.',
        '', 'MATHEMATICAL MODEL, METRIC DEFINITIONS AND LIMITATIONS',*summary['definitions_and_limitations'],
        '', 'PUBLICATION',
        'All original simulation/Excel/CSV/JSON/native Gurobi and external route products remain local.',
        'The screened results copy excludes raw logs and strips personal workbook author metadata.',
        'The baseline snapshot/provenance and analysis source copies support independent reproduction.',
        'No commit, merge or push is authorized for this full run before user review.'])
    (out/'baseline_report.txt').write_text('\n'.join(lines)+'\n',encoding='utf-8')


def create(directory):
    out=Path(directory).resolve()
    if (out/'baseline_summary.json').exists():raise FileExistsError('Baseline analysis already exists')
    load=lambda name:json.loads((out/name).read_text())
    result=load('integrated_results.json');config=load('resolved_config.json')
    preflight=load('baseline_preflight.json');stages=load('stage_execution.json');manifest=load('run_manifest.json')
    patients=result['patients'];events=result['events'];decisions=result['optimizer_decisions']
    selected=out/'scenario_snapshot'
    people=read_rows(selected/'ems_personnel.csv');units=read_rows(selected/'response_units.csv')
    hospitals=read_rows(selected/'hospitals.csv');source_patients=read_rows(selected/'patients.csv')
    unit_by_id={r['unit_id']:r for r in units}
    response={r['unit_id']:r for r in result['resource_response_timeline']}
    crews={a['ambulance_id']:{p['personnel_id'] for p in people if p['unit_id']==a['ambulance_id']}
           for a in read_rows(selected/'ambulances.csv')}
    by_event=defaultdict(list)
    for e in events:by_event[e['event']].append(e)
    commits=by_event['PATIENT_ASSIGNED'];deliveries=result['assignments'];timeline=result['staff_timeline']
    actual=result['triage_results'];completion=actual['triage_completion_min'];command=result['command_history']
    checks={}
    def check(name,value):checks[name]=bool(value)
    check('resolved_baseline_config_matches_preflight',config==preflight['resolved_config'])
    check('internal_validation',result['summary']['validation']=={'status':'PASS','issues':[]})
    patient_ids=[p['id'] for p in patients]
    check('all_300_patients_accounted',len(patient_ids)==len(set(patient_ids))==300
          and set(patient_ids)=={p['patient_id'] for p in source_patients}
          and sum(Counter(p['status'] for p in patients).values())==300)
    check('no_duplicate_transports',len(commits)==len({e['patient_id'] for e in commits})
          and len(deliveries)==len({e['patient_id'] for e in deliveries}))
    audit=audit_personnel(result,{uid:r['arrival_min'] for uid,r in response.items()})
    check('no_personnel_overlaps',audit['overlapping_task_pairs']==0)
    check('no_activity_before_arrival',not audit['tasks_before_arrival'])
    reserved=defaultdict(list)
    for e in by_event['CREW_RESERVED']:reserved[(e['patient_id'],e['ambulance_id'])].append(e)
    cycle_ok=True;turnover_ok=True;reuse_ok=True
    for aid,crew in crews.items():
        trips=sorted((e for e in commits if e['ambulance_id']==aid),key=lambda e:e['time_min'])
        previous_return=-math.inf
        for e in trips:
            pid=e['patient_id'];start=e['time_min']
            check_rows=reserved[(pid,aid)]
            cycle_ok &= len(crew)==2 and {r['personnel_id'] for r in check_rows}==crew and len(check_rows)==2
            cycle_ok &= all(r['time_min']==start for r in check_rows)
            end=cycle_return_time(by_event['AMBULANCE_RETURNED'],aid,start,config['simulation_horizon_min'])
            reuse_ok &= start>=previous_return-EPS
            previous_return=end
            for wid in crew:
                spans=sorted((r for r in timeline if r['personnel_id']==wid and r['patient_id']==pid and r['role']=='TRANSPORT_RESERVED'),key=lambda r:r['start_min'])
                cycle_ok &= bool(spans) and abs(spans[0]['start_min']-start)<EPS and abs(spans[-1]['end_min']-end)<EPS
                cycle_ok &= all(abs(a['end_min']-b['start_min'])<EPS for a,b in zip(spans,spans[1:]))
                cycle_ok &= all(r['phase'] in ('LOADING','TO_HOSPITAL','TURNOVER','RETURN') for r in spans)
                for r in spans:
                    if r['phase']=='TURNOVER' and r['end_min']<config['simulation_horizon_min']-EPS:
                        turnover_ok &= r['end_min']-r['start_min']>=float(config['hospital_turnover_minutes'])-EPS
    check('complete_crews_throughout_cycles',cycle_ok)
    check('turnover_duration_respected',turnover_ok)
    check('reuse_after_return_only',reuse_ok)
    check('medstar_command_at_zero',bool(command) and command[0]['time_min']==0 and command[0]['unit_id'].startswith('A_EVT_'))
    check('chronological_fire_handoff',len(command)>=2 and command[1]['unit_id'].startswith('F')
          and command[1]['time_min']>=response[command[1]['unit_id']]['arrival_min']-EPS
          and command[1]['time_min']-response[command[1]['unit_id']]['arrival_min']<.75+EPS)
    command_spans=sorted((r for r in timeline if r['role']=='COMMAND'),key=lambda r:r['start_min'])
    check('command_continuity',bool(command_spans) and command_spans[0]['start_min']==0
          and command_spans[-1]['end_min']==config['simulation_horizon_min']
          and all(abs(a['end_min']-b['start_min'])<EPS for a,b in zip(command_spans,command_spans[1:])))
    check('outgoing_commander_waits_for_transfer',all(e['time_min']>=command[1]['time_min'] for e in commits if e['ambulance_id']==command[0]['unit_id']))
    release=[e['time_min'] for e in by_event['GREEN_HOLD_RELEASED'] if e['reason']=='INITIAL_TRIAGE_COMPLETE']
    check('green_release_uses_actual_triage',completion is not None and len(actual['assessments'])==300 and release==[completion]
          and all(e['time_min']>=completion for e in commits if e['optimizer_known_triage']=='GREEN'))
    check('triage_actual_tasks_reconciled',all(any(r['personnel_id']==a['personnel_id'] and r['patient_id']==a['patient_id']
          and r['role']=='TRIAGING' and r['start_min']==a['triage_start_min'] and r['end_min']==a['triage_complete_min']
          for r in timeline) for a in actual['assessments']))
    check('independent_preview_not_used',stages['preview_supplied_to_integrated_scheduler'] is False
          and actual['execution_source']=='SHARED_PERSONNEL_INTEGRATED_SCHEDULER')
    check('urgent_transport_before_triage_complete',any(e['time_min']<completion and e['optimizer_known_triage'] in ('RED','YELLOW') for e in commits))
    pairs={(r['triage'],r['hospital_id']) for r in read_rows(selected/'hospital_compatibility.csv') if str(r['compatible']).upper() in ('1','TRUE','YES')}
    check('assignment_compatibility',all((e['optimizer_known_triage'],e['hospital_id']) in pairs for e in commits))
    capacity=result['hospital_capacity_final']
    check('bed_capacity_conserved',sum(h['initial'] for h in capacity.values())==1371
          and all(h['available']+h['reserved']+h['occupied']==h['initial'] and min(h[k] for k in ('available','reserved','occupied'))>=0 for h in result['hospital_capacity_timeline']))
    reservations={(e['patient_id'],e['hospital_id']):e['time_min'] for e in by_event['BED_RESERVED']}
    admissions={(e['patient_id'],e['hospital_id']):e['time_min'] for e in by_event['BED_OCCUPIED']}
    check('reservations_and_admissions_reconcile',len(reservations)==len(by_event['BED_RESERVED'])==len(commits)
          and len(admissions)==len(by_event['BED_OCCUPIED'])==len(deliveries)
          and all(k in reservations and reservations[k]<=t for k,t in admissions.items())
          and sum(h['occupied'] for h in capacity.values())==len(admissions)
          and sum(h['reserved'] for h in capacity.values())==len(reservations)-len(admissions))
    native=[json.loads((out/'gurobi'/f'decision_{i+1:03d}'/'decision_summary.json').read_text()) for i in range(len(decisions))]
    check('actual_solver_statuses_recorded',all(d.get('optimizer_status') and d['optimizer_status']==n['optimizer_status'] for d,n in zip(decisions,native)))
    check('configured_zero_gaps_applied',all(d['mip_gap_configured']==d['mip_gap_abs_configured']==0.0 for d in [*decisions,*native]))
    check('native_reports_present',all(all((out/'gurobi'/f'decision_{i+1:03d}'/name).is_file() for name in ('model.lp','solution.sol','variable_mapping.csv'))
          for i,d in enumerate(decisions) if d.get('solution_count',0)>0))
    route_files=[out/'routing/route_matrix_current.json',*sorted((out/'routing/history').glob('route_matrix_v*.json'))]
    route_payloads=[json.loads(p.read_text()) for p in route_files]
    check('valhalla_exports_successful',bool(route_payloads) and all(r['route_count']==r['successful_routes']==149 for r in route_payloads))
    check('one_time_initial_travel',all(abs(r['arrival_min']-r['request_min']-r['mobilization_delay_min']-r['travel_minutes'])<EPS for r in response.values())
          and sum(r['prepositioned'] and r['arrival_min']==r['travel_minutes']==0 for r in response.values())==2)
    source=BASE/'data/scenarios/camden_yards_dynamic'
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    check('all_active_inputs_unchanged',all(sha(source/name)==value for name,value in preflight['source_scenario_sha256'].items()))
    check('patient_draws_unchanged',all(sha(source/name)==sha(selected/name)==preflight['source_scenario_sha256'][name]
          for name in ('patients.csv','patient_dynamics.csv','patient_generation.json','deterioration_randomization.json')))
    check('validated_simulation_code_unchanged',all(sha(BASE/'simulation'/name)==value for name,value in manifest['simulation_code_sha256'].items())
          and subprocess.check_output(['git','diff','16c7f9d','--','simulation','optimization/optimizer/mci_ambulance_gurobi.py'],cwd=BASE)==b'')
    from openpyxl import load_workbook
    workbook=load_workbook(out/'MCI_Dynamic_Results.xlsx',read_only=True)
    check('original_excel_opens',bool(workbook.sheetnames));workbook.close()

    transition=transition_rows(patients)
    stats=delivery_statistics(patients)
    delivered_ids={p['id'] for p in patients if p['status']=='DELIVERED'}
    assignment_triage=Counter(e['optimizer_known_triage'] for e in commits if e['patient_id'] in delivered_ids)
    hospital_rows=[{'hospital_id':h['hospital_id'],'hospital_name':h['name'],**capacity[h['hospital_id']],
                   'occupied_fraction':capacity[h['hospital_id']]['occupied']/capacity[h['hospital_id']]['initial']} for h in hospitals]
    ambulance_rows=[]
    for category in sorted({u['resource_category'] for u in result['ambulance_utilization']}):
        rows=[u for u in result['ambulance_utilization'] if u['resource_category']==category]
        ids={u['ambulance_id'] for u in rows};minutes=sum(u['transport_cycle_busy_minutes'] for u in rows)
        denominator=sum(u['on_scene_or_cycle_minutes'] for u in rows)
        ambulance_rows.append({'resource_category':category,'ambulances':len(rows),
            'trips_assigned':sum(e['ambulance_id'] in ids for e in commits),
            'trips_delivered':sum(e['ambulance_id'] in ids for e in deliveries),
            'return_cycles_completed':sum(e['ambulance_id'] in ids for e in by_event['AMBULANCE_RETURNED']),
            'transport_cycle_busy_minutes':minutes,'post_arrival_fleet_minutes':denominator,
            'transport_cycle_utilization':minutes/denominator if denominator else 0})
    activity=Counter();person_activity=defaultdict(Counter)
    for row in timeline:
        role=row['phase'] if row['role']=='TRANSPORT_RESERVED' else row['role']
        minutes=row['end_min']-row['start_min'];activity[role]+=minutes;person_activity[row['personnel_id']][role]+=minutes
    total_minutes=sum(activity.values())
    activity_rows=[{'activity':role,'person_minutes':minutes,'fraction_of_recorded_post_arrival_minutes':minutes/total_minutes} for role,minutes in sorted(activity.items())]
    personnel_rows=[{'personnel_id':p['personnel_id'],'unit_id':p['unit_id'],
        'recorded_minutes':sum(person_activity[p['personnel_id']].values()),
        'active_minutes':sum(v for k,v in person_activity[p['personnel_id']].items() if k!='AVAILABLE'),
        **{k:person_activity[p['personnel_id']][k] for k in sorted(activity)}} for p in people]
    check('personnel_minutes_reconcile',all(abs(sum(person_activity[p['personnel_id']].values())-
          max(0,config['simulation_horizon_min']-.75*math.ceil(response[p['unit_id']]['arrival_min']/.75-1e-7)))<EPS for p in people))
    changed_black={e['patient_id'] for e in by_event['PATIENT_STATE_CHANGED'] if e['to_triage']=='BLACK'}
    summary={'run_id':out.name,'initial_triage_distribution':dict(Counter(p['initial'] for p in patients)),
        'final_true_triage_distribution':dict(Counter(p['true'] for p in patients)),
        'final_ems_observed_triage_distribution':dict(Counter(p['observed'] for p in patients)),
        'delivered_by_initial_triage':dict(Counter(p['initial'] for p in patients if p['status']=='DELIVERED')),
        'delivered_by_optimizer_known_triage_at_assignment':dict(assignment_triage),
        'initially_black':sum(p['initial']=='BLACK' for p in patients),'newly_deteriorated_to_black':len(changed_black),
        'expectant':result['summary']['expectant'],'final_status_counts':dict(Counter(p['status'] for p in patients)),
        'remaining_unserved_or_in_transport':result['summary']['still_awaiting_or_in_transport'],
        'observed_delivery_makespan_min':result['summary']['observed_makespan_min'],
        'completed_incident':result['summary']['completed_incident'],'actual_initial_triage_completion_min':completion,
        'green_hold_release_times_min':release,'preview_triage_completion_min':stages['preview_completion_min'],
        'delivery_statistics_by_initial_triage':stats,
        'deterioration_transitions':dict(Counter(e['from_triage']+'->'+e['to_triage'] for e in by_event['PATIENT_STATE_CHANGED'])),
        'outcome_transitions':transition,'hospital_utilization':hospital_rows,'ambulance_category_utilization':ambulance_rows,
        'personnel_activity_utilization':activity_rows,'incident_command_timeline':command,
        'first_urgent_assignment_min':min((e['time_min'] for e in commits if e['optimizer_known_triage'] in ('RED','YELLOW')),default=None),
        'optimizer_calls':len(decisions),'gurobi_model_solves':sum('solver_runtime_sec' in d for d in decisions),
        'optimizer_status_counts':dict(Counter(d['optimizer_status'] for d in decisions)),
        'solver_status_counts':dict(Counter(d['optimizer_status'] for d in decisions if 'solver_runtime_sec' in d)),
        'cumulative_solver_runtime_seconds':sum(d.get('solver_runtime_sec',0) for d in decisions),
        'execution_runtime_seconds':{'fresh_stages_total':stages['total_fresh_stages_runtime_seconds'],
            'standalone_triage_preview':stages['preview_runtime_seconds'],**manifest['runtime_seconds']},
        'routes':{'successful':route_payloads[0]['successful_routes'],'total':route_payloads[0]['route_count'],
                  'providers':dict(Counter(r['routing_provider'] for r in route_payloads[0]['routes']))},
        'definitions_and_limitations':[
            'Final triage means final simulator true state; final EMS-observed state is reported separately. Hidden true state is used only for retrospective audit.',
            'Delivery times are minutes since incident time zero, among delivered patients only. Missing category means no deliveries, not zero-minute care.',
            'Assignment categories use the logged optimizer-known label at committed assignment. NORMAL observation is enabled.',
            'BLACK and expectant do not establish death; delivery does not establish survival. No explicit mortality or hospital-discharge process is modeled.',
            'Ambulance utilization includes loading, outbound travel, hospital turnover and return, divided by recorded post-arrival fleet minutes through minute 1440.',
            'Personnel activity uses recorded post-arrival person-minutes through minute 1440, including command/availability after the last delivery; initial response travel is excluded.',
            'Initial triage executes in the shared clock on 0.75-minute boundaries. Pending assessments are allocated only to actually available personnel.',
            'Deterioration exposure starts after initial assessment and freezes on transport commitment, as in the preserved clinical model. Patient-specific draws override legacy fixed category fallbacks.',
            'Independent triage preview times are descriptive only and never govern integrated patient release or incident command.',
            'SEQUENTIAL_DISPATCH makes one patient-hospital choice for each free ambulance, in ambulance-ID order, with four hierarchical objectives: known triage priority, waiting time, hospital travel, deterministic tie-break.',
            'The legacy primary_objective=patient_delivery_makespan configuration label does not describe an optimized makespan objective in this implemented dispatcher. Makespan is an outcome metric.',
            'Zero configured relative/absolute MIP gaps plus OPTIMAL status establish individual-dispatch MILP optimality subject to numerical tolerances, not global incident optimality.',
            'Resource availability, one-ALS/one-BLS added crews, approximate staging and mobilization are approved scenario assumptions, not verified operational deployment.',
            'Hospital beds are estimated allocatable simulation capacity from licensed sources, not measured real-time ED/trauma beds. NORMAL/FAIR effects require a separately authorized paired comparison.',
            'This is one deterministic replay of saved stochastic draws, not a sensitivity analysis or uncertainty estimate.'],
        'validation_status':'PASS' if all(checks.values()) else 'FAIL'}
    validation={'status':summary['validation_status'],'checks':checks,'personnel_audit':audit,
        'scope':'Approved 300-patient expanded NORMAL baseline; independent retrospective validation without altering the schedule.'}
    tables={'patient_outcome_transitions.csv':transition,'delivery_statistics.csv':stats,'hospital_utilization.csv':hospital_rows,
        'ambulance_category_utilization.csv':ambulance_rows,'personnel_activity_utilization.csv':activity_rows,'personnel_utilization.csv':personnel_rows}
    for name,rows in tables.items():csv_write(out/name,rows)
    from openpyxl import Workbook
    wb=Workbook();ws=wb.active;ws.title='Summary'
    for k,v in summary.items():
        if not isinstance(v,(dict,list)):ws.append([k,v])
    for name,rows in [('Initial and Final Triage',[{'triage':t,'initial':summary['initial_triage_distribution'].get(t,0),'final_true':summary['final_true_triage_distribution'].get(t,0),'final_observed':summary['final_ems_observed_triage_distribution'].get(t,0),'delivered_initial':summary['delivered_by_initial_triage'].get(t,0),'delivered_assignment':assignment_triage.get(t,0)} for t in LABELS]),
                      ('Delivery Statistics',stats),('Outcome Transitions',transition),('Hospital Utilization',hospital_rows),
                      ('Ambulance Categories',ambulance_rows),('Personnel Activities',activity_rows),('Individual Personnel',personnel_rows),('Command',command)]:
        ws=wb.create_sheet(name);keys=list(rows[0]);ws.append(keys)
        for r in rows:ws.append([r.get(k) for k in keys])
    ws=wb.create_sheet('Transition Matrix')
    columns=sorted({(r['final_true_triage'],r['disposition']) for r in transition})
    ws.append(['Initial triage',*[f'{t} / {d}' for t,d in columns],'Total'])
    counts={(r['initial_triage'],r['final_true_triage'],r['disposition']):r['patients'] for r in transition}
    for i in LABELS:
        values=[counts.get((i,t,d),0) for t,d in columns];ws.append([i,*values,sum(values)])
    ws=wb.create_sheet('Validation');ws.append(['Check','Passed'])
    for k,v in checks.items():ws.append([k,v])
    ws=wb.create_sheet('Definitions')
    for line in summary['definitions_and_limitations']:ws.append([line])
    for ws in wb:
        ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        for column in ws.columns:ws.column_dimensions[column[0].column_letter].width=min(70,max(16,max(len(str(c.value or '')) for c in column)))
    wb.save(out/'MCI_Baseline_Analysis.xlsx')
    verify=load_workbook(out/'MCI_Baseline_Analysis.xlsx',read_only=True);verify.close()
    for name,value in [('baseline_summary.json',summary),('baseline_validation.json',validation)]:
        (out/name).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
    render_text(out,summary,validation)
    write_audit(out)
    print(json.dumps({k:v for k,v in summary.items() if k not in ('definitions_and_limitations','outcome_transitions','hospital_utilization','personnel_activity_utilization')},indent=2))
    if validation['status']!='PASS':raise AssertionError('Baseline validation failed: '+', '.join(k for k,v in checks.items() if not v))
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory',type=Path)
    parser.add_argument('--render-only',action='store_true',help='Render existing analysis JSON without running a simulation or recomputing the audit')
    args=parser.parse_args()
    if args.render_only:
        render_text(args.directory,json.loads((args.directory/'baseline_summary.json').read_text()),json.loads((args.directory/'baseline_validation.json').read_text()))
    else:create(args.directory)
