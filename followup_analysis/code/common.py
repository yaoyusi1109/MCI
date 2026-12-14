"""Shared helpers for the follow-up analysis scripts.

Read-only: these scripts only read published run outputs and write CSV/PNG into followup_analysis/.
They never import or change the simulation.
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLLOWUP = ROOT / 'followup_analysis'
EXPERIMENTS = ROOT / 'dynamic_mci/results/final_report_experiments'
RUNS = EXPERIMENTS / 'runs'
LEGACY_RUN = ROOT / 'dynamic_mci/results/expanded_300_normal_baseline/integrated_20261208_023023_ab90e7ce'


def run_dir(run_key):
    """Latest run folder for a run key (run IDs start with a timestamp, so sorted order is time order)."""
    folders = sorted(p for p in (RUNS / run_key).glob('integrated_*') if p.is_dir())
    if not folders:
        raise FileNotFoundError(run_key)
    return folders[-1]


def read_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write_csv(path, rows, fields=None):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = fields or list(dict.fromkeys(k for r in rows for k in r))
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return path


def comparisons():
    """Every experiment's comparison.csv rows, tagged with the experiment folder name."""
    rows = []
    for path in sorted(EXPERIMENTS.glob('*/comparison.csv')):
        for r in read_csv(path):
            r['experiment'] = path.parent.name
            rows.append(r)
    return rows


def compatibility(run):
    """(RED/YELLOW-eligible hospitals, GREEN-eligible hospitals) from the run's own snapshot."""
    rows = read_csv(run / 'scenario_snapshot/hospital_compatibility.csv')
    ok = lambda t: {r['hospital_id'] for r in rows if r['triage'] == t and r['compatible'] == '1'}
    return ok('RED') | ok('YELLOW'), ok('GREEN')
