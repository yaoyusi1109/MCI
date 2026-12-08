"""Publish reviewed simulation artifacts locally; never read raw solver logs.

Run from the repository root:
    python dynamic_mci/reporting/publish_results.py --preliminary

Or supply --run PATH repeatedly and --destination PATH. Existing run directories
are rejected. Source outputs are never modified. Screening is deliberately
conservative and is not a substitute for reviewing provenance of new datasets.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
import zipfile


BASE = Path(__file__).resolve().parents[1]
ARTIFACTS = (
    'MCI_Dynamic_Results.xlsx', 'patient_results.csv', 'simulation_summary.json',
    'integrated_results.json', 'resolved_config.json', 'inventory_selection.json',
)
SNAPSHOT = (
    'ambulances.csv', 'config.json', 'ems_personnel.csv', 'hospitals.csv',
    'hospital_compatibility.csv', 'incidents.csv', 'patients.csv',
    'patient_dynamics.csv', 'resource_requests.csv', 'response_units.csv',
    'road_conditions.csv', 'stations.csv',
)
BENCHMARKS = (
    ('integrated_20261207_214710_8cf5eb69', 12, 'NORMAL', 19.5),
    ('integrated_20261207_215600_29499ea5', 12, 'FAIR', 19.5),
    ('integrated_20261207_215731_f0f504d4', 2, 'FAIR', 92.25),
)
# Do not include the matched text in errors or console output.
SENSITIVE = re.compile(
    r'WLSACCESSID|WLSSECRET|LICENSEID|GRB_LICENSE_FILE|BEGIN [A-Z ]*PRIVATE KEY|'
    r'(?i:password|api[_-]?key|access[_-]?token|client[_-]?secret)'
    r'[\s\"\x27]*[:=]\s*[\"\x27]?[^\s\"\x27,}]+|'
    r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}|'
    r'(?i:[A-Z]:[\\/]+Users[\\/]|(?<![A-Za-z0-9._:/-])/(?:Users|home)/)|'
    r'\b\d{3}-\d{2}-\d{4}\b'
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def screen(data, label):
    if SENSITIVE.search(data.decode('utf-8-sig')):
        raise ValueError(f'Sensitive content detected in {label}; publication stopped')


def workbook_copy(data):
    """Strip author metadata and screen XML; preserve all workbook cell values."""
    output = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as source, zipfile.ZipFile(output, 'w') as target:
        for item in source.infolist():
            member = source.read(item.filename)
            if item.filename == 'docProps/core.xml':
                root = ET.fromstring(member)
                for child in list(root):
                    if child.tag.rsplit('}', 1)[-1] in ('creator', 'lastModifiedBy'):
                        root.remove(child)
                member = ET.tostring(root, encoding='utf-8', xml_declaration=True)
            if item.filename.endswith(('.xml', '.rels')):
                screen(member, 'workbook XML')
                # Also inspect decoded cell/attribute text to catch XML escaping.
                tree = ET.fromstring(member)
                for node in tree.iter():
                    for value in [node.text or '', *node.attrib.values()]:
                        screen(value.encode('utf-8'), 'workbook text')
            elif not item.is_dir():
                raise ValueError('Unsupported binary workbook member; review required')
            target.writestr(item, member)
    return output.getvalue()


def rows(data):
    return list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))


def prepare_run(source, expected=None):
    source = Path(source).resolve()
    files, checksums = {}, {}
    optional = ['run_manifest.json', 'triage_results.json', 'expanded_validation.json', 'personnel_validation.json','ambulance_utilization.json','outcome_audit.json', 'MCI_Outcome_Audit.xlsx',
                'scenario_snapshot/patient_generation.json', 'scenario_snapshot/resource_provenance.json',
                'scenario_snapshot/fire_support_provenance.json',
                'scenario_snapshot/research_scenario_provenance.json']
    optional.append('scenario_snapshot/deterioration_randomization.json')
    optional.append('scenario_snapshot/reference_data_provenance.json')
    optional.append('scenario_snapshot/resource_expansion_provenance.json')
    optional.extend(('capacity_by_space.csv','space_capacity_timeline.csv','dispatch_blockages.csv',
                     'unserved_capacity_reasons.csv','unserved_patients.csv'))
    optional.extend(('run_preflight.json','ed_experiment_summary.json','ed_experiment_validation.json',
        'ed_experiment_report.txt','MCI_ED_Experiment_Analysis.xlsx',
        'ed_delivery_statistics.csv','ed_outcome_transitions.csv','ed_hospital_space_utilization.csv',
        'ed_ambulance_category_utilization.csv','ed_personnel_activity_utilization.csv',
        'ed_personnel_utilization.csv','ed_fair_decisions.csv','ed_blockage_counts.csv',
        'ed_unserved_patients.csv','ed_no_dispatch_checks.csv','ed_no_dispatch_observations.csv',
        'software_test_evidence.json','README.md',
        'analysis_revisions/publication_screening_fix/software_test_evidence.json',
        'source_provenance/README.md','source_provenance/mhcc_table13_ed_capacity.csv',
        'source_provenance/original_source_verification.json',
        'source_provenance/static_feasibility.csv','source_provenance/capacity_by_fraction.csv',
        'source_provenance/hospital_capacity_comparison.csv',
        'source_provenance/trauma_designation_audit.csv',
        'source_provenance/review_manifest.json','source_provenance/Hospital_Capacity_Review.xlsx',
        'source_provenance/implementation_changed_files.txt'))
    optional.extend(('baseline_preflight.json','stage_execution.json','baseline_summary.json',
        'baseline_validation.json','baseline_report.txt','baseline_analysis_manifest.json',
        'MCI_Baseline_Analysis.xlsx','patient_outcome_transitions.csv','delivery_statistics.csv',
        'hospital_utilization.csv','ambulance_category_utilization.csv',
        'personnel_activity_utilization.csv','personnel_utilization.csv',
        'triage_preview/triage_results.json','triage_preview/resolved_config.json',
        'triage_preview/inventory_selection.json',
        'analysis_revisions/initial_cycle_audit/baseline_validation.json',
        'analysis_revisions/initial_cycle_audit/revision_reason.json',
        'analysis_code/experiments/run_expanded_baseline.py',
        'analysis_code/reporting/baseline_report.py',
        'analysis_code/tests/test_baseline_report.py'))
    solver = source / 'gurobi'
    if solver.exists():
        if solver.is_symlink():
            raise ValueError('Unsupported symlink in solver artifacts')
        optional.append('gurobi/gurobi_summary.csv')
        for decision in sorted(solver.glob('decision_*')):
            if decision.is_symlink() or not decision.is_dir():
                raise ValueError('Unsupported solver decision directory')
            optional.extend((decision / name).relative_to(source).as_posix() for name in
                            ('decision_summary.json','model.lp','solution.sol','variable_mapping.csv'))
    routes = source / 'routing'
    if routes.exists():
        if routes.is_symlink():
            raise ValueError('Unsupported symlink in route artifacts')
        optional.extend(f'routing/{name}' for name in ('route_matrix_current.json','route_matrix_current.csv'))
        history = routes / 'history'
        if history.is_symlink():
            raise ValueError('Unsupported symlink in route history')
        optional.extend(path.relative_to(source).as_posix() for path in sorted(history.glob('route_matrix_v*.json')))
    relative_files = [*ARTIFACTS, *(f'scenario_snapshot/{name}' for name in SNAPSHOT),
                      *(name for name in optional if (source / name).exists())]
    for relative in relative_files:
        path = source / relative
        if path.is_symlink() or not path.is_file():
            raise ValueError(f'Missing or unsupported artifact: {relative}')
        data = path.read_bytes()
        checksums[relative] = {'source_sha256': digest(data)}
        if path.suffix == '.xlsx':
            data = workbook_copy(data)
        else:
            screen(data, relative)
            if path.suffix == '.json':
                screen(json.dumps(json.loads(data)).encode('utf-8'), relative)
        files[relative] = data
        checksums[relative]['published_sha256'] = digest(data)
    load = lambda name: json.loads(files[name])
    result = load('integrated_results.json')
    summary, config, inventory = (load(name) for name in (
        'simulation_summary.json', 'resolved_config.json', 'inventory_selection.json'))
    if result['summary'] != summary:
        raise ValueError('Integrated and standalone summaries differ')
    if summary['validation'] != {'status': 'PASS', 'issues': []}:
        raise ValueError('Only validated runs may be published')
    if 'personnel_validation.json' in files and load('personnel_validation.json')['status']!='PASS':
        raise ValueError('Personnel feasibility validation failed')
    if 'baseline_validation.json' in files and load('baseline_validation.json')['status']!='PASS':
        raise ValueError('Full baseline validation failed')
    if 'ed_experiment_validation.json' in files and load('ed_experiment_validation.json')['status']!='PASS':
        raise ValueError('ED experiment validation failed')
    if config['optimization_mode'] != 'SEQUENTIAL_DISPATCH':
        raise ValueError('Unsupported optimizer')
    if load('scenario_snapshot/config.json') != config:
        raise ValueError('Snapshot and resolved configurations differ')
    for table, key, stem in (('patients', 'patient_id', 'patient'),
                             ('ambulances', 'ambulance_id', 'ambulance')):
        records = rows(files[f'scenario_snapshot/{table}.csv'])
        ids = [r[key] for r in records]
        if len(ids) != len(set(ids)) or ids != inventory[f'{stem}_ids']:
            raise ValueError(f'{table} IDs differ from selection metadata')
        if len(ids) != inventory[f'{table}_selected']:
            raise ValueError(f'{table} count differs from selection metadata')
        requested = config[f'{stem}_count']
        available = inventory.get('ambulances_eligible_after_composition_filter',inventory[f'{table}_available']) if table=='ambulances' else inventory[f'{table}_available']
        if requested != inventory[f'{table}_requested'] or len(ids) != (
                available if requested is None else min(requested, available)):
            raise ValueError(f'{table} requested/available/selected counts disagree')
    patient_ids = inventory['patient_ids']
    if (summary['patients_total'] != len(patient_ids)
            or {p['id'] for p in result['patients']} != set(patient_ids)
            or {p['id'] for p in rows(files['patient_results.csv'])} != set(patient_ids)):
        raise ValueError('Patient result population differs from selected inventory')
    if len(result['assignments']) != summary['delivered']:
        raise ValueError('Delivered count differs from assignment records')
    if set(summary['ambulances'].split(', ')) != set(inventory['ambulance_ids']):
        raise ValueError('Reported fleet differs from selected inventory')
    if expected:
        ambulances, policy, makespan = expected
        actual = (inventory['ambulances_selected'],
                  config['hospital_assignment_policy'], summary['observed_makespan_min'])
        if actual != expected or inventory['patients_selected'] != 4:
            raise ValueError('Run does not match the expected benchmark')
        if (summary['delivered'], summary['expectant']) != (3, 1):
            raise ValueError('Unexpected benchmark patient dispositions')
    manifest = {
        'original_run_id': source.name,
        'source_relative_to_application': source.relative_to(BASE).as_posix(),
        'published_at_utc': datetime.now(timezone.utc).isoformat(),
        'publication_code_commit': subprocess.check_output(
            ['git', 'rev-parse', 'HEAD'], cwd=BASE, text=True).strip(),
        'source_code_commit': None,
        'source_code_commit_note': 'Original run artifacts do not record a code commit.',
        'user_validated_checkpoint': '9520d2a',
        'hospital_assignment_policy': config['hospital_assignment_policy'],
        'inventory_selection': inventory,
        'observed_makespan_min': summary['observed_makespan_min'],
        'delivered': summary['delivered'], 'expectant': summary['expectant'],
        'validation': summary['validation'],
        'publication_review': {
            'raw_gurobi_logs_read_or_copied': False,
            'artifact_policy': 'Explicit report, snapshot, route and solver model/solution/summary allowlists. Raw logs excluded.',
            'workbook_change': 'Removed creator and lastModifiedBy metadata; cell values preserved.',
            'screening': 'Credential markers, email addresses, user-home paths and SSN patterns; XML text decoded.',
            'identifiers': 'Scenario patient/personnel/unit IDs retained as simulation identifiers; no real person names expected.',
        },
        'files': checksums,
    }
    if 'run_manifest.json' in files:
        execution = load('run_manifest.json')
        if execution['original_run_id'] != source.name:
            raise ValueError('Execution provenance refers to another run')
        manifest['source_code_commit'] = execution['source_code_commit']
        manifest['source_code_commit_note'] = 'Recorded during execution; see run_manifest.json for uncommitted state and input hashes.'
        manifest['working_tree_has_uncommitted_changes'] = execution['working_tree_has_uncommitted_changes']
    files['publication_manifest.json'] = (json.dumps(manifest, indent=2) + '\n').encode()
    return source.name, files, manifest


def publish_runs(sources, destination):
    """Preflight every run before creating any publication directories."""
    destination = Path(destination).resolve()
    prepared = [prepare_run(path, expected) for path, expected in sources]
    names = [name for name, _, _ in prepared]
    if len(set(names)) != len(names):
        raise ValueError('Duplicate run IDs requested')
    for name in names:
        if (destination / name).exists():
            raise FileExistsError(f'Publication already exists: {name}')
    for name, files, _ in prepared:
        target = destination / name
        target.mkdir(parents=True, exist_ok=False)
        for relative, data in files.items():
            path = target / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(data)
    return [manifest for _, _, manifest in prepared]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preliminary', action='store_true')
    parser.add_argument('--run', type=Path, action='append', default=[])
    parser.add_argument('--destination', type=Path)
    args = parser.parse_args()
    if bool(args.preliminary) == bool(args.run):
        parser.error('Choose --preliminary or one or more --run arguments')
    sources = [(path, None) for path in args.run]
    if args.preliminary:
        root = BASE / 'outputs/camden_yards_dynamic/integrated_tests'
        sources = [(root / name, (count, policy, span))
                   for name, count, policy, span in BENCHMARKS]
    destination = args.destination or BASE / 'results/preliminary_validation'
    for manifest in publish_runs(sources, destination):
        print(f"Published {manifest['original_run_id']}: "
              f"{manifest['hospital_assignment_policy']}, "
              f"{manifest['inventory_selection']['ambulances_selected']} ambulances, "
              f"{manifest['observed_makespan_min']} minutes")


if __name__ == '__main__':
    main()
