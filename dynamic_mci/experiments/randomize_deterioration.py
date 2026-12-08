"""Persist synthetic per-patient stage intervals with stable, independent draws.

From dynamic_mci: python -m experiments.randomize_deterioration
Original parameters/configuration are backed up locally. Resource data are unchanged.
"""
import argparse
import csv
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import random
import shutil
from statistics import mean
from uuid import uuid4

from experiments.prepare_gold import BASE,read,sha
from simulation.patient_progression import STAGE_COLUMNS,validate_randomization

DEFAULT_RANGES = {'GREEN':(180,1440),'YELLOW':(90,180),'RED':(30,60)}


def sample_interval(seed,patient_id,stage,low,high):
    key=json.dumps([seed,patient_id,stage],separators=(',',':')).encode()
    rng=random.Random(int.from_bytes(hashlib.sha256(key).digest(),'big'))
    return round(rng.uniform(low,high),6)


def randomize(scenario_name='camden_yards_dynamic',seed=42,ranges=None):
    if Path(scenario_name).name != scenario_name:
        raise ValueError('Use a scenario name, not a path')
    ranges = DEFAULT_RANGES if ranges is None else ranges
    settings={'seed':seed,'distributions':{stage:{'distribution':'uniform','min_minutes':low,'max_minutes':high}
                                          for stage,(low,high) in ranges.items()}}
    validate_randomization(settings)
    scenario=BASE/'data/scenarios'/scenario_name
    patients=read(scenario/'patients.csv');dynamics=read(scenario/'patient_dynamics.csv')
    initial={p['patient_id']:p['triage'] for p in patients}
    if len(initial)!=len(patients) or len({d['patient_id'] for d in dynamics})!=len(dynamics) or set(initial)!={d['patient_id'] for d in dynamics}:
        raise ValueError('Patients and dynamics must have unique matching IDs')
    originals={p.name:sha(p) for p in scenario.iterdir() if p.is_file()}
    backup=BASE/'outputs/input_backups'/('dynamic_randomized_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8])
    backup.mkdir(parents=True,exist_ok=False)
    for name in ['config.json','patient_dynamics.csv','patient_generation.json','research_scenario_provenance.json','deterioration_randomization.json']:
        if (scenario/name).exists():shutil.copy2(scenario/name,backup/name)
    values={stage:[] for stage in STAGE_COLUMNS}
    for row in dynamics:
        pid=row['patient_id']
        for stage,column in STAGE_COLUMNS.items():
            row[column]='' if initial[pid]=='BLACK' else sample_interval(seed,pid,stage,*ranges[stage])
            if initial[pid]!='BLACK':values[stage].append(row[column])
        if initial[pid]!='BLACK':row['minutes_per_deterioration']=row[STAGE_COLUMNS[initial[pid]]]
    with (scenario/'patient_dynamics.csv').open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(dynamics[0]));writer.writeheader();writer.writerows(dynamics)
    config=json.loads((scenario/'config.json').read_text());config['deterioration_randomization']=settings
    (scenario/'config.json').write_text(json.dumps(config,indent=2)+'\n',encoding='utf-8')
    generation=json.loads((scenario/'patient_generation.json').read_text())
    generation['deterioration_randomization']=settings
    generation['fallback_deterioration_minutes_by_triage']=config.get('deterioration_minutes_by_triage')
    generation.pop('minutes_per_deterioration',None)
    generation.pop('deterioration_minutes_by_triage',None)
    generation['parameter_provenance']='Synthetic uniform ranges: GREEN 180-1440, YELLOW 90-180, RED 30-60 exposure minutes. Not clinically validated.'
    generation['interval_semantics']='Persisted patient-specific stage draws override fallback category constants. Each stage is sampled once using seed, patient ID and category; current true triage selects the stage and exposure resets after transition. Stabilization slows exposure.'
    (scenario/'patient_generation.json').write_text(json.dumps(generation,indent=2)+'\n',encoding='utf-8')
    provenance=json.loads((scenario/'research_scenario_provenance.json').read_text())
    provenance['deterioration_randomization']=settings
    provenance['deterioration_minutes_by_current_triage_role']='Fallback only; persisted patient-specific stage draws take precedence.'
    provenance['randomized_parameters_backup']=backup.relative_to(BASE).as_posix()
    provenance['updated_input_sha256']={name:sha(scenario/name) for name in ['patients.csv','patient_dynamics.csv','patient_generation.json','config.json']}
    (scenario/'research_scenario_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8')
    protected=['patients.csv','ambulances.csv','response_units.csv','ems_personnel.csv','stations.csv','hospitals.csv','hospital_compatibility.csv','incidents.csv']
    assert all(sha(scenario/name)==originals[name] for name in protected)
    manifest={'scenario':scenario_name,'classification':'SYNTHETIC_RESEARCH_PARAMETERS_NOT_CLINICALLY_VALIDATED',
        'settings':settings,'algorithm':'SHA256([seed,patient_id,current_stage]) seeds independent Python Random.uniform; round to six decimals.',
        'stage_columns':STAGE_COLUMNS,'draws_per_stage':len(values['GREEN']),
        'sample_statistics_minutes':{s:{'min':min(v),'max':max(v),'mean':mean(v)} for s,v in values.items()},
        'bounds_semantics':'Untreated exposure intervals; stabilization can extend elapsed time beyond these bounds.',
        'information_boundary':'Stage draws are simulator-only; optimizer inputs remain observed/communicated triage.',
        'staffing':'Existing one provider per assigned stabilization patient remains; no group-care ratio change.',
        'unchanged_files':protected,'prior_sha256':originals,
        'backup_relative_to_application':backup.relative_to(BASE).as_posix(),
        'simulation_executed':False}
    (scenario/'deterioration_randomization.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario',default='camden_yards_dynamic')
    parser.add_argument('--seed',type=int,default=42)
    args=parser.parse_args()
    print(json.dumps(randomize(args.scenario,args.seed),indent=2))
