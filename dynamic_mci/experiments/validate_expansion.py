"""Small real-solver acceptance run; never modifies the active 300-patient scenario."""
import contextlib
import io
import json
from datetime import datetime, timezone
from pathlib import Path
import shutil
from uuid import uuid4

from experiments.run_scenario import BASE, execute, hashes


def main():
    source=BASE/'data/scenarios/camden_yards_dynamic'
    original=hashes(source)
    name='expanded_acceptance_50_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]
    scenario=BASE/'outputs/validation_inputs'/name
    shutil.copytree(source,scenario)
    config=json.loads((scenario/'config.json').read_text())
    config.update(patient_count=50,ambulance_count=None,hospital_assignment_policy='NORMAL',simulation_horizon_min=180)
    (scenario/'config.json').write_text(json.dumps(config,indent=2)+'\n',encoding='utf-8')
    # Suppress the verbose manifest, not the native reports saved by execute().
    with contextlib.redirect_stdout(io.StringIO()):out=execute(name,horizon=180,scenario_path=scenario)
    audit_saved(out,source,original)


def audit_saved(out,source=None,original=None):
    out=Path(out).resolve()
    source=source or BASE/'data/scenarios/camden_yards_dynamic'
    original=original or hashes(source)
    result=json.loads((out/'integrated_results.json').read_text())
    manifest=json.loads((out/'run_manifest.json').read_text())
    routing=json.loads((out/'routing/route_matrix_current.json').read_text())
    checks={}
    def check(label,value):checks[label]=bool(value)
    check('active_inputs_unchanged',hashes(source)==original)
    provenance=json.loads((source/'resource_expansion_provenance.json').read_text())
    check('original_patient_cohort_and_draws_unchanged',all(original[n]==provenance['before_sha256'][n]
          for n in ('patients.csv','patient_dynamics.csv','patient_generation.json')))
    check('internal_validation',result['summary']['validation']['status']=='PASS')
    check('independent_personnel_intervals',result['personnel_validation']['status']=='PASS')
    check('all_resources_selected',manifest['inventory_selection']['ambulances_selected']==49
          and len(result['resource_response_timeline'])==52)
    command=result['command_history']
    check('medstar_initial_command',command[0]['time_min']==0 and command[0]['unit_id'].startswith('A_EVT_'))
    check('fire_command_transfer',len(command)>=2 and command[1]['unit_id'].startswith('F'))
    assignments=[e for e in result['events'] if e['event']=='PATIENT_ASSIGNED']
    complete=result['triage_results']['triage_completion_min']
    check('transport_before_initial_triage_complete',complete is not None and any(e['time_min']<complete for e in assignments))
    check('actual_initial_triage_recorded',len(result['triage_results']['assessments'])==50)
    check('green_waits_for_actual_triage',all(e['time_min']>=complete for e in assignments if e['optimizer_known_triage']=='GREEN'))
    check('command_ambulance_stays_until_transfer',all(e['time_min']>=command[1]['time_min'] for e in assignments if e['ambulance_id']==command[0]['unit_id']))
    check('green_hold_events',any(e['event']=='GREEN_HOLD_ACTIVATED' for e in result['events'])
          and any(e['event']=='GREEN_HOLD_RELEASED' and e['time_min']==complete for e in result['events']))
    responses=result['resource_response_timeline']
    check('initial_travel_added_once',all(abs(r['arrival_min']-r['request_min']-r['mobilization_delay_min']-r['travel_minutes'])<1e-6 for r in responses))
    check('two_time_zero_medstar',sum(r['prepositioned'] and r['arrival_min']==0 and r['travel_minutes']==0 for r in responses)==2)
    check('approved_private_delays',all(r['request_min']==0 and r['mobilization_delay_min']=={'HOSPITAL_STAGED_PRIVATE':10,'PRIVATE_DEPOT':15}[r['resource_category']]
          for r in responses if r['resource_category'] in ('HOSPITAL_STAGED_PRIVATE','PRIVATE_DEPOT')))
    check('external_routes_complete',routing['route_count']==149 and routing['successful_routes']==149)
    check('external_zero_route_explicit',sum(r['routing_provider']=='EXACT_ZERO_DISTANCE' for r in routing['routes'])==1)
    check('external_route_history',(out/'routing/history/route_matrix_v000.json').exists())
    check('native_solver_reports',bool(list((out/'gurobi').glob('decision_*/model.lp')))
          and bool(list((out/'gurobi').glob('decision_*/solution.sol'))))
    capacities=result['hospital_capacity_final']
    check('bed_conservation',sum(r['initial'] for r in capacities.values())==1371
          and all(r['initial']==r['available']+r['occupied']+r['reserved'] and min(r[k] for k in ('initial','available','occupied','reserved'))>=0 for r in result['hospital_capacity_timeline']))
    check('all_admissions_match_reservations',all(
          len([e for e in result['events'] if e['event']=='BED_RESERVED' and e['patient_id']==a['patient_id'] and e['hospital_id']==a['hospital_id'] and e['time_min']<=a['hospital_arrival_min']])==1
          for a in result['assignments']))
    from simulation.run_config import read_rows
    import math
    hospitals=read_rows(source/'hospitals.csv')
    check('approved_capacity_formula',all(int(h['available_beds'])==math.floor(.29*(float(h['licensed_beds_fy2026'])+float(h['imap_license_capacity']))/2) for h in hospitals))
    people=read_rows(out/'scenario_snapshot/ems_personnel.csv')
    crews={r['unit_id']:{p['personnel_id'] for p in people if p['unit_id']==r['unit_id']} for r in responses if r['unit_type']=='AMBULANCE'}
    check('complete_crews_reserved_at_loading',all(
          {e['personnel_id'] for e in result['events'] if e['event']=='CREW_RESERVED' and e['ambulance_id']==a['ambulance_id'] and e['patient_id']==a['patient_id'] and e['time_min']==a['time_min']}==crews[a['ambulance_id']]
          and len(crews[a['ambulance_id']])==2 for a in assignments))
    check('ambulance_cycles_returned',all(a['phase']=='ON_SCENE' for a in result['ambulance_final_state'].values()))
    check('full_transport_cycle_phases_recorded',{'LOADING','TO_HOSPITAL','TURNOVER','RETURN'}<=
          {r['phase'] for r in result['staff_timeline'] if r['role']=='TRANSPORT_RESERVED'})
    check('initial_triage_tasks_match_completions',all(any(
          r['personnel_id']==a['personnel_id'] and r['patient_id']==a['patient_id'] and r['role']=='TRIAGING'
          and r['start_min']==a['triage_start_min'] and r['end_min']==a['triage_complete_min']
          for r in result['staff_timeline']) for a in result['triage_results']['assessments']))
    check('native_optimal_solutions_per_assignment',all((out/'gurobi'/f'decision_{i+1:03d}'/'solution.sol').exists()
          for i,d in enumerate(result['optimizer_decisions']) if d.get('selected_patient_id')))
    check('all_solver_terminations_optimal',all(d['optimizer_status']=='OPTIMAL' for d in result['optimizer_decisions']))
    check('sequential_formulation_unchanged',__import__('subprocess').check_output(
          ['git','diff','--','simulation/gurobi_dispatch.py'],cwd=BASE,text=True)=='')
    report={'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,
            'run_directory':out.relative_to(BASE).as_posix(),'summary':result['summary'],
            'command_history':command,'runtime_seconds':manifest['runtime_seconds'],
            'scope':'50 existing patient records, all approved resources; not the full 300-patient experiment.'}
    (out/'expanded_validation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))
    if report['status']!='PASS':raise AssertionError('Acceptance checks failed; see expanded_validation.json')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit-run',type=Path,help='Re-audit an existing small run without simulation')
    args=parser.parse_args()
    if args.audit_run:audit_saved(args.audit_run)
    else:main()
