"""Run fresh triage and unchanged sequential simulation, with local provenance.

From dynamic_mci: python -m experiments.run_scenario --scenario camden_yards_gold
Native output is redirected to a local console.log, never to publication tools.
"""
import argparse
from collections import Counter
import contextlib
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
from uuid import uuid4

BASE = Path(__file__).resolve().parents[1]


def hashes(directory):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in directory.iterdir() if p.is_file()}


def execute(scenario_name, horizon=None,scenario_path=None):
    scenario = Path(scenario_path).resolve() if scenario_path else BASE / 'data/scenarios' / scenario_name
    if not scenario.resolve().is_relative_to(BASE) or not scenario.is_dir():
        raise ValueError('Choose an existing scenario by name')
    from simulation.run_config import load_config, select_inventory
    from experiments.prepare_gold import validate
    config = load_config(scenario)
    duration = horizon if horizon is not None else float(config.get('simulation_horizon_min', 240))
    selected, inventory = select_inventory(scenario, config)
    resources = validate(scenario)
    original = hashes(scenario)
    control = BASE / 'outputs/run_controls' / (scenario_name + '_' + uuid4().hex[:8])
    control.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    with (control / 'console.log').open('w', encoding='utf-8') as console:
        with contextlib.redirect_stdout(console), contextlib.redirect_stderr(console):
            from simulation.integrated_scheduler import run
            previous = set((BASE / 'outputs' / scenario.name / 'integrated_tests').glob('*/integrated_results.json'))
            stage_start = time.perf_counter()
            result = run(scenario, horizon=duration, save=True)
            simulation_seconds = time.perf_counter() - stage_start
    created = set((BASE / 'outputs' / scenario.name / 'integrated_tests').glob('*/integrated_results.json')) - previous
    if len(created) != 1:
        raise RuntimeError('Unable to identify the generated integrated run')
    out = created.pop().parent
    if hashes(scenario) != original:
        raise RuntimeError('Source scenario changed during execution')
    triage=result['triage_results']
    triage_path=out/'triage_results.json'
    triage_seconds=None  # Initial triage now executes concurrently inside the integrated clock.
    # Separate derived research metrics from the existing simulation results.
    patients = result['patients']
    transitions = [e for e in result['events'] if e['event'] == 'PATIENT_STATE_CHANGED']
    changed_black = {e['patient_id'] for e in transitions if e['to_triage'] == 'BLACK'}
    initial_by_id = {p['id']: p['initial'] for p in patients}
    means = {}
    for triage_label in ('RED','YELLOW','GREEN','BLACK'):
        delivered = [p['arrival'] for p in patients if p['initial'] == triage_label and p['status'] == 'DELIVERED']
        means[triage_label] = sum(delivered)/len(delivered) if delivered else None
    statuses = Counter(d['optimizer_status'] for d in result['optimizer_decisions'])
    route_info = json.loads((out / 'routing/route_matrix_current.json').read_text())
    manifest = {
        'original_run_id': out.name, 'triage_run_id': out.name+'_actual_triage',
        'scenario': scenario_name, 'hospital_assignment_policy': config['hospital_assignment_policy'],
        'source_code_commit': subprocess.check_output(['git','rev-parse','HEAD'],cwd=BASE,text=True).strip(),
        'working_tree_has_uncommitted_changes': bool(subprocess.check_output(['git','status','--porcelain'],cwd=BASE,text=True).strip()),
        'scenario_sha256': original,
        'execution_tool_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'simulation_code_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                   for p in sorted((BASE / 'simulation').glob('*.py'))},
        'runtime_seconds': {'total_including_imports_triage_routing_solver_reports': time.perf_counter()-started,
                            'triage': triage_seconds, 'integrated_simulation': simulation_seconds,
                            'summed_gurobi_solver': sum(d.get('solver_runtime_sec',0) for d in result['optimizer_decisions'])},
        'inventory_selection': inventory, 'available_resource_counts': resources,
        'triage_validation': triage['validation'], 'simulation_summary': result['summary'],
        'personnel_validation':result['personnel_validation'],
        'experiment_controls':{'quantity':config['ambulance_count'],
            'prepositioned_composition':config.get('prepositioned_ambulance_count'),
            'category_mobilization':config.get('resource_mobilization_delays_min',{}),
            'unit_mobilization':config.get('mobilization_delay_overrides_min',{}),
            'selection_policy':inventory['selection_policy'],
            'interpretation':'Quantity uses fixed documented inventory order; composition and mobilization changes are separate controls.'},
        'initial_triage_distribution': dict(Counter(p['initial'] for p in patients)),
        'final_dispositions': dict(Counter(p['disposition'] for p in patients)),
        'initially_black': sum(p['initial']=='BLACK' for p in patients),
        'patients_deteriorating_to_black': len(changed_black),
        'deterioration_transitions': dict(Counter(e['from_triage']+'->'+e['to_triage'] for e in transitions)),
        'mean_delivery_time_min_by_initial_triage': means,
        'delivered_by_initial_triage': dict(Counter(initial_by_id[a['patient_id']] for a in result['assignments'])),
        'hospital_capacity_final': result['hospital_capacity_final'],
        'ambulance_delivery_counts': dict(Counter(a['ambulance_id'] for a in result['assignments'])),
        'optimizer_status_counts': dict(statuses),
        'route_count': route_info['route_count'], 'successful_routes': route_info['successful_routes'],
        'input_files_unchanged': True,
        'output_directory_relative_to_application': out.relative_to(BASE).as_posix(),
        'triage_output_relative_to_application': triage_path.relative_to(BASE).as_posix(),
        'interpretation': 'Synthetic deterioration and expectant outcomes are not verified deaths; delivery makespan alone is not an outcome ranking.',
    }
    (out / 'run_manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    (control / 'output_location.json').write_text(json.dumps({'integrated_output':out.relative_to(BASE).as_posix()},indent=2),encoding='utf-8')
    print(json.dumps(manifest, indent=2))
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario', default='camden_yards_gold')
    parser.add_argument('--horizon', type=float)
    args = parser.parse_args()
    execute(args.scenario, args.horizon)
