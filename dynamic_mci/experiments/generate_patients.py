"""Generate approved synthetic patients without creating any resource inventory."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import random


WEIGHTS = {'BLACK': 1, 'RED': 7, 'YELLOW': 25, 'GREEN': 67}
THRESHOLDS = {'BLACK': 0, 'RED': 30, 'YELLOW': 45, 'GREEN': 90}
CAPABILITIES = {'BLACK': 'DISPOSITION_PENDING', 'RED': 'HIGH_ACUITY',
                'YELLOW': 'EMERGENCY', 'GREEN': 'MINOR_CARE'}
PATIENT_FIELDS = ['patient_id', 'incident_id', 'triage', 'ready_min', 'status',
                  'requires_transport', 'required_capability', 'disposition']
DYNAMICS_FIELDS = ['patient_id', 'minutes_per_deterioration', 'stabilization_multiplier']


def generate(count=1000, seed=42, incident_id='MCI01'):
    if type(count) is not int or count < 1:
        raise ValueError('Patient count must be a positive integer')
    rng = random.Random(seed)
    used = Counter()
    patients, dynamics = [], []
    for index in range(1, count + 1):
        # Largest cumulative deficit balances prefixes; seeded ties mix order.
        deficits = {t: index * weight - 100 * used[t] for t, weight in WEIGHTS.items()}
        largest = max(deficits.values())
        triage = rng.choice([t for t in WEIGHTS if deficits[t] == largest])
        used[triage] += 1
        pid = f'P{index:06d}'
        black = triage == 'BLACK'
        patients.append(dict(zip(PATIENT_FIELDS, [pid, incident_id, triage, 0,
            'AWAITING_DISPOSITION' if black else 'WAITING', 'FALSE' if black else 'TRUE',
            CAPABILITIES[triage], '' if black else 'TRANSPORT'])))
        dynamics.append(dict(zip(DYNAMICS_FIELDS, [pid, THRESHOLDS[triage], 1.0 if black else 0.5])))
    return patients, dynamics


def write_inventory(directory, count=1000, seed=42, incident_id='MCI01'):
    directory = Path(directory)
    names = ['patients.csv', 'patient_dynamics.csv', 'patient_generation.json']
    if any((directory / name).exists() for name in names):
        raise FileExistsError('Patient inventory already exists; refusing to overwrite')
    patients, dynamics = generate(count, seed, incident_id)
    directory.mkdir(parents=True, exist_ok=True)
    for name, fields, records in [('patients.csv', PATIENT_FIELDS, patients),
                                   ('patient_dynamics.csv', DYNAMICS_FIELDS, dynamics)]:
        with (directory / name).open('x', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(records)
    manifest = {
        'classification': 'SYNTHETIC_SIMULATION_INPUT_NOT_CLINICALLY_VALIDATED',
        'algorithm': 'largest cumulative triage deficit with seeded tie breaking',
        'seed': seed, 'patient_count': count, 'incident_id': incident_id,
        'triage_percentages': WEIGHTS,
        'prefix_distributions': {str(n): dict(Counter(p['triage'] for p in patients[:n]))
                                 for n in sorted({min(count, n) for n in [50, 100, 250, 500, count]})},
        'minutes_per_deterioration': THRESHOLDS,
        'stabilization_multiplier': {'BLACK': 1.0, 'other': 0.5},
        'parameter_provenance': 'Approved existing camden_yards_dynamic patient_dynamics.csv values by initial triage.',
        'assumptions': ['All patients ready at minute zero.',
                        'Initial BLACK patients do not require automatic transport.',
                        'Threshold follows the patient across deterioration stages.',
                        'The existing simulator begins deterioration after initial assessment.',
                        'Stabilization halves exposure accumulation; loading/transport stop deterioration.',
                        'No calibrated mortality or survival process.'],
    }
    (directory / names[2]).write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--count', type=int, default=1000)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--incident-id', default='MCI01')
    args = parser.parse_args()
    print(json.dumps(write_inventory(args.output_dir, args.count, args.seed, args.incident_id), indent=2))


if __name__ == '__main__':
    main()
