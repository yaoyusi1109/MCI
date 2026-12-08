"""Prepare/execute the specifically approved FAIR ED-capacity experiment.

Preparation backs up active inputs, installs approved ED data with NORMAL active
policy, then freezes a FAIR-only isolated experiment. Execution requires that
preflight file and does not modify its inputs or publish/commit automatically.
"""
import argparse
import ast
import contextlib
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
from uuid import uuid4

from experiments.run_scenario import BASE,execute,hashes
from experiments.prepare_reference_data import prepare_scenario
from simulation.run_config import load_config,select_inventory,read_rows
from simulation.treatment_spaces import ED,H001_PROVISIONAL,capacity_inputs

EXPECTED={'H001':(20,4),'H002':(15,9),'H003':(29,8),'H004':(9,4),'H005':(6,2),
    'H006':(11,4),'H007':(9,6),'H008':(8,0),'H009':(15,4),'H010':(6,2),
    'H011':(8,6),'H012':(21,3),'H013':(11,4),'H014':(8,2)}
PRESERVED=('patients.csv','patient_dynamics.csv','patient_generation.json','deterioration_randomization.json',
    'ambulances.csv','response_units.csv','ems_personnel.csv','stations.csv','incidents.csv')


def prepare():
    scenario=BASE/'data/scenarios/camden_yards_dynamic'
    defaults=json.loads((BASE/'config/model_defaults.json').read_text())
    assert (defaults['hospital_assignment_policy'],defaults['patient_count'],defaults['ambulance_count'])==('NORMAL',None,None)
    original=hashes(scenario)
    token=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]
    control=BASE/'outputs/ed_experiment_controls'/token
    backup=control/'input_backup';shutil.copytree(scenario,backup/'scenario')
    shutil.copy2(BASE/'config/model_defaults.json',backup/'model_defaults.json')
    config=load_config(scenario)
    assert config['hospital_assignment_policy']=='NORMAL'
    approved={**config,'capacity_method':ED,'mci_availability_fraction':.29,
        'h001_capacity_representation':H001_PROVISIONAL}
    assert not approved.get('hospital_availability_fractions')
    source=BASE/'data/reference/hospital_capacity_review/mhcc_table13_ed_capacity.csv'
    installation=prepare_scenario(scenario,write=True,capacity_config=approved,ed_source=source)
    installed=hashes(scenario)
    for name in PRESERVED:assert installed[name]==original[name],name
    active=load_config(scenario);assert active['hospital_assignment_policy']=='NORMAL'
    hospitals=read_rows(scenario/'hospitals.csv')
    assert len(hospitals)==14
    actual={h['hospital_id']:(int(h['available_monitored_beds']),int(h['available_non_monitored_beds'])) for h in hospitals}
    assert actual==EXPECTED
    capacity_inputs(hospitals,active)
    isolated=control/'inputs/camden_yards_dynamic_fair_ed_capacity'
    shutil.copytree(scenario,isolated)
    effective={**active,'patient_count':300,'ambulance_count':49,'hospital_assignment_policy':'FAIR',
        'optimizer_observation_policy':'NORMAL','green_hold_enabled':True,'optimization_mode':'SEQUENTIAL_DISPATCH',
        'gurobi_mip_gap':0.0,'gurobi_mip_gap_abs':0.0,'gurobi_reporting_enabled':True,'simulation_horizon_min':1440}
    (isolated/'config.json').write_text(json.dumps(effective,indent=2)+'\n',encoding='utf-8')
    resolved=load_config(isolated);assert resolved==effective
    selected,inventory=select_inventory(isolated,resolved)
    assert (len(selected['patients.csv']),len(selected['ambulances.csv']),len(selected['ems_personnel.csv']))==(300,49,110)
    assert sum(u['unit_type']=='FIRE_EMS' for u in selected['response_units.csv'])==3
    assert resolved['random_seed']==resolved['deterioration_randomization']['seed']==42
    assert resolved['loading_minutes']==5 and resolved['hospital_turnover_minutes']==60
    assert resolved['resource_mobilization_delays_min']=={'EVENT_STANDBY':0,'HOSPITAL_STAGED_PRIVATE':10,'PRIVATE_DEPOT':15}
    assert all(v==0 for v in resolved['resource_request_times_min'].values())
    assert not resolved.get('mobilization_delay_overrides_min') and not resolved.get('resource_request_overrides_min')
    def objective_calls(text):return [ast.dump(n) for n in ast.walk(ast.parse(text)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='setObjectiveN']
    old=subprocess.check_output(['git','show','dcb7479:dynamic_mci/simulation/gurobi_dispatch.py'],cwd=BASE,text=True)
    assert objective_calls(old)==objective_calls((BASE/'simulation/gurobi_dispatch.py').read_text())
    record={'status':'PREFLIGHT_PASS','scenario':'camden_yards_dynamic_fair_ed_capacity',
        'experiment_scenario_relative_to_application':isolated.relative_to(BASE).as_posix(),
        'source_scenario_sha256':original,'installed_scenario_sha256':installed,
        'experiment_input_sha256':hashes(isolated),'resolved_config':resolved,
        'inventory_selection':inventory,'counts':{'patients':300,'ambulances':49,'fire_ems_units':3,'personnel':110,
            'published_monitored_spaces':635,'published_non_monitored_spaces':225,
            'estimated_monitored_beds':176,'estimated_non_monitored_beds':58,'estimated_total_beds':234,
            'red_yellow_eligible_monitored_beds':75,'green_eligible_non_monitored_beds':58},
        'exact_hospital_capacity_inventory':[{'hospital_id':h['hospital_id'],'name':h['name'],
            'monitored':actual[h['hospital_id']][0],'non_monitored':actual[h['hospital_id']][1],
            'source_reference_date':h['ed_capacity_reference_date'],'service_type':h['receiving_service_type']} for h in hospitals],
        'installation':installation,'input_backup_relative_to_application':backup.relative_to(BASE).as_posix(),
        'parent_checkpoint':subprocess.check_output(['git','rev-parse','HEAD'],cwd=BASE,text=True).strip(),
        'simulation_code_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (BASE/'simulation').glob('*.py')},
        'h001_assumption':'Published UMMC 72 monitored/17 non-monitored are the provisional combined limit. No 13-bay addition. Dedicated H001_TRU and general H001_ED are receiving destinations only and share the physical H001 ledger.',
        'policy_scope':'FAIR in this isolated experiment only. Active scenario and global default remain NORMAL.',
        'model_note':'Four single-dispatch objectives unchanged; legacy primary_objective label does not optimize incident makespan.',
        'created_at_utc':datetime.now(timezone.utc).isoformat()}
    target=control/'run_preflight.json';target.write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'preflight':target.relative_to(BASE).as_posix(),'counts':record['counts'],
        'resolved_config':resolved,'exact_hospital_capacity_inventory':record['exact_hospital_capacity_inventory']},indent=2))
    return target


def run(preflight_path):
    preflight_path=Path(preflight_path).resolve()
    record=json.loads(preflight_path.read_text())
    scenario=BASE/record['experiment_scenario_relative_to_application']
    assert hashes(scenario)==record['experiment_input_sha256']
    assert load_config(scenario)==record['resolved_config']
    assert record['resolved_config']['hospital_assignment_policy']=='FAIR'
    assert hashes(BASE/'data/scenarios/camden_yards_dynamic')==record['installed_scenario_sha256']
    assert all(hashlib.sha256((BASE/'simulation'/name).read_bytes()).hexdigest()==value for name,value in record['simulation_code_sha256'].items())
    started=time.perf_counter()
    console=preflight_path.parent/('execution_'+uuid4().hex[:8]+'.log')
    with console.open('x',encoding='utf-8') as stream,contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
        from simulation.triage_engine import run_triage
        t0=time.perf_counter();preview=run_triage(scenario_dir=scenario,include_fire=True,save=True)
        preview_seconds=time.perf_counter()-t0
        assert preview['validation']['status']=='PASS'
        out=execute(scenario.name,horizon=1440,scenario_path=scenario)
    assert hashes(scenario)==record['experiment_input_sha256']
    shutil.copy2(preflight_path,out/'run_preflight.json')
    stages={'preview_run_id':preview['run_id'],'preview_completion_min':preview['triage_completion_min'],
        'preview_runtime_seconds':preview_seconds,'total_fresh_stages_runtime_seconds':time.perf_counter()-started,
        'integrated_run_id':out.name,'preview_supplied_to_integrated_scheduler':False,
        'initial_triage_execution':'Shared actual personnel clock, never independent preview times.'}
    (out/'stage_execution.json').write_text(json.dumps(stages,indent=2)+'\n',encoding='utf-8')
    (out/'triage_preview').mkdir()
    preview_dir=BASE/'outputs'/scenario.name/'triage_tests'/preview['run_id']
    for name in ('triage_results.json','resolved_config.json','inventory_selection.json'):
        shutil.copy2(preview_dir/name,out/'triage_preview'/name)
    (preflight_path.parent/'completed_run.json').write_text(json.dumps({'run_directory':out.relative_to(BASE).as_posix()},indent=2)+'\n')
    print(json.dumps({'run_directory':out.relative_to(BASE).as_posix(),'stages':stages},indent=2))
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group(required=True)
    action.add_argument('--prepare-only',action='store_true')
    action.add_argument('--execute',type=Path,metavar='PREFLIGHT_JSON')
    args=parser.parse_args()
    if args.prepare_only:prepare()
    else:run(args.execute)
