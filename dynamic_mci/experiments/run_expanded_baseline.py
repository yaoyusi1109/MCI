"""Execute the approved 300-patient baseline once in a unique isolated input copy."""
import argparse
import contextlib
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
from uuid import uuid4

from experiments.run_scenario import BASE, execute, hashes
from simulation.run_config import load_config, select_inventory, read_rows


def preflight():
    source=BASE/'data/scenarios/camden_yards_dynamic'
    config=load_config(source)
    requested=dict(patient_count=300,ambulance_count=49,green_hold_enabled=True,
        hospital_assignment_policy='NORMAL',optimizer_observation_policy='NORMAL',
        optimization_mode='SEQUENTIAL_DISPATCH',gurobi_mip_gap=0.0,
        gurobi_mip_gap_abs=0.0,gurobi_reporting_enabled=True,simulation_horizon_min=1440)
    # Explicitly record scheduler fallbacks and null-means-all counts in the copy.
    effective={**config,**requested}
    for key,value in requested.items():
        current=config.get(key,'NORMAL' if key=='optimizer_observation_policy' else None)
        if key=='ambulance_count' and current is None:continue
        if current!=value:raise ValueError(f'Active configuration disagrees with approved baseline: {key}')
    selected,inventory=select_inventory(source,effective)
    assert len(selected['patients.csv'])==300 and len(selected['ambulances.csv'])==49
    assert len(selected['ems_personnel.csv'])==110
    assert sum(r['unit_type']=='FIRE_EMS' for r in selected['response_units.csv'])==3
    assert sum(int(r['available_beds']) for r in read_rows(source/'hospitals.csv'))==1371
    assert effective['random_seed']==effective['deterioration_randomization']['seed']==42
    expected={'EVENT_STANDBY':0,'HOSPITAL_STAGED_PRIVATE':10,'PRIVATE_DEPOT':15}
    assert effective['resource_mobilization_delays_min']==expected
    assert all(v==0 for v in effective['resource_request_times_min'].values())
    assert not effective.get('resource_request_overrides_min') and not effective.get('mobilization_delay_overrides_min')
    for path in ('simulation/gurobi_dispatch.py','optimization/optimizer/mci_ambulance_gurobi.py',
                 'simulation/integrated_scheduler.py','simulation/engine.py'):
        assert subprocess.check_output(['git','diff','16c7f9d','--',path],cwd=BASE)==b''
    record={'status':'PASS','resolved_config':effective,'inventory_selection':inventory,
        'counts':{'patients':300,'ambulances':49,'fire_ems_units':3,'personnel':110,'estimated_allocatable_beds':1371},
        'source_scenario_sha256':hashes(source),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=BASE,text=True).strip(),
        'effective_configuration_note':'Explicit count 49 resolves active null=all; NORMAL observation records the existing scheduler fallback. No resource or clinical assumptions changed.',
        'verified_at_utc':datetime.now(timezone.utc).isoformat()}
    return source,record


def main(verify_only=False):
    source,record=preflight()
    print(json.dumps({k:record[k] for k in ('status','resolved_config','counts','source_commit')},indent=2),flush=True)
    if verify_only:return
    token=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]
    control=BASE/'outputs/baseline_controls'/token
    scenario=control/'inputs/camden_yards_dynamic'
    shutil.copytree(source,scenario)
    (scenario/'config.json').write_text(json.dumps(record['resolved_config'],indent=2)+'\n',encoding='utf-8')
    (control/'baseline_preflight.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    started=time.perf_counter()
    with (control/'stage_console.log').open('x',encoding='utf-8') as console:
        with contextlib.redirect_stdout(console),contextlib.redirect_stderr(console):
            from simulation.triage_engine import run_triage
            t0=time.perf_counter()
            preview=run_triage(scenario_dir=scenario,include_fire=True,save=True)
            preview_seconds=time.perf_counter()-t0
            if preview['validation']['status']!='PASS':raise RuntimeError('Fresh triage preview failed validation')
            # NEVER supply the independent preview's completion/command times.
            out=execute('camden_yards_dynamic',horizon=1440,scenario_path=scenario)
    assert hashes(source)==record['source_scenario_sha256']
    stages={'preview_run_id':preview['run_id'],'preview_completion_min':preview['triage_completion_min'],
        'preview_runtime_seconds':preview_seconds,'total_fresh_stages_runtime_seconds':time.perf_counter()-started,
        'integrated_run_id':out.name,'preview_supplied_to_integrated_scheduler':False,
        'initial_triage_execution':'Fresh actual assessments execute concurrently inside the authoritative integrated scheduler.',
        'source_inputs_unchanged':True,'execution_tool_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    shutil.copy2(control/'baseline_preflight.json',out/'baseline_preflight.json')
    (out/'stage_execution.json').write_text(json.dumps(stages,indent=2)+'\n',encoding='utf-8')
    preview_dir=BASE/'outputs/camden_yards_dynamic/triage_tests'/preview['run_id']
    (out/'triage_preview').mkdir()
    for name in ('triage_results.json','resolved_config.json','inventory_selection.json'):
        shutil.copy2(preview_dir/name,out/'triage_preview'/name)
    (control/'completed_run.json').write_text(json.dumps({'run_directory':out.relative_to(BASE).as_posix()},indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'run_directory':out.relative_to(BASE).as_posix(),'stages':stages},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify-only',action='store_true')
    main(parser.parse_args().verify_only)
