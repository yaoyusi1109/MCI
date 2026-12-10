"""Install the explicitly approved resource draft after a complete input backup."""
from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
from uuid import uuid4

from experiments.prepare_gold import BASE,read,sha,validate
from experiments.audit_resource_expansion import capacity_rows
from experiments.prepare_reference_data import csv_bytes

DRAFT=BASE/'outputs/resource_expansion_review/inventory_draft_20261208_015217_cfb0e982/inventory_draft'


def install():
    scenario=BASE/'data/scenarios/camden_yards_dynamic'
    if (scenario/'resource_expansion_provenance.json').exists():
        raise FileExistsError('Approved expansion is already installed')
    counts=validate(DRAFT)
    if (counts['ambulances'],counts['fire_ems_units'],counts['ems_personnel'])!=(49,3,110):
        raise ValueError('Unexpected draft inventory')
    before={p.name:sha(p) for p in scenario.iterdir() if p.is_file()}
    backup=BASE/'outputs/input_backups'/('approved_expansion_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8])
    shutil.copytree(scenario,backup/'scenario')
    shutil.copy2(BASE/'config/model_defaults.json',backup/'model_defaults.json')
    capacity=capacity_rows(read(scenario/'hospitals.csv'))
    beds={r['hospital_id']:r['proposed_available_beds_29pct_floor'] for r in capacity}
    if sum(beds.values())!=1371:raise ValueError('Capacity total is not 1371')
    for name in ('ambulances.csv','response_units.csv','ems_personnel.csv','stations.csv'):
        shutil.copy2(DRAFT/name,scenario/name)
    hospitals=read(scenario/'hospitals.csv')
    for row in hospitals:row['available_beds']=str(beds[row['hospital_id']])
    (scenario/'hospitals.csv').write_bytes(csv_bytes(hospitals))
    config=json.loads((scenario/'config.json').read_text())
    config.update(hospital_assignment_policy='NORMAL',ambulance_count=None,
        prepositioned_ambulance_count=None,
        resource_mobilization_delays_min={'EVENT_STANDBY':0,'HOSPITAL_STAGED_PRIVATE':10,'PRIVATE_DEPOT':15},
        resource_request_times_min={'EVENT_STANDBY':0,'HOSPITAL_STAGED_PRIVATE':0,'PRIVATE_DEPOT':0})
    (scenario/'config.json').write_text(json.dumps(config,indent=2)+'\n',encoding='utf-8')
    for name in ('patients.csv','patient_dynamics.csv','patient_generation.json','hospital_compatibility.csv','incidents.csv'):
        assert sha(scenario/name)==before[name]
    provenance={'status':'APPROVED_AND_INSTALLED','input_backup_relative_to_application':backup.relative_to(BASE).as_posix(),
        'before_sha256':before,'draft_sha256':{p.name:sha(p) for p in DRAFT.iterdir() if p.is_file()},
        'installed_resource_counts':validate(scenario),'capacity_total':1371,'capacity_calculations':capacity,
        'capacity_classification':'Estimated allocatable simulation capacity: floor(0.29 * mean of available licensed capacity sources). Not measured real-time ED or trauma availability.',
        'private_resources':'User-authorized synthetic availability and one-ALS/one-BLS staffing; approximate approved staging locations. Preserve confidence in station data and staging source review.',
        'ordering':'Two MedStar event ambulances first; then municipal A001-A012; hospital H001-H014 with units 01/02 per hospital; then depots 001-007. Requested ambulance totals include event units.',
        'experiment_controls':'Changing total N preserves this order (quantity). Changing event count or category order changes composition. Mobilization overrides change timing; report separately.',
        'patients_and_deterioration_unchanged':True}
    (scenario/'resource_expansion_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8')
    (backup/'installation_manifest.json').write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'counts':provenance['installed_resource_counts'],'capacity_total':1371,'backup':str(backup)},indent=2))
    return provenance


if __name__=='__main__':install()
