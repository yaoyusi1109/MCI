"""Verify research cohort balance, nesting and patient-dynamics integrity."""
from collections import Counter
import importlib.util
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location('generate_patients',
    Path(__file__).resolve().parents[1] / 'experiments/generate_patients.py')
generation = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(generation)


class PatientGenerationTests(unittest.TestCase):
    def test_exact_full_cohort_and_balanced_prefixes(self):
        patients, _ = generation.generate()
        self.assertEqual(Counter(p['triage'] for p in patients),
                         {'BLACK': 10, 'RED': 70, 'YELLOW': 250, 'GREEN': 670})
        for n in (50, 100, 250, 500):
            counts = Counter(p['triage'] for p in patients[:n])
            for triage, percent in generation.WEIGHTS.items():
                self.assertLessEqual(abs(counts[triage] - n * percent / 100), 1)

    def test_seeded_reproduction_and_nested_generation(self):
        patients, dynamics = generation.generate()
        self.assertEqual((patients, dynamics), generation.generate())
        self.assertEqual(generation.generate(100), (patients[:100], dynamics[:100]))
        self.assertNotEqual(patients, generation.generate(seed=43)[0])

    def test_patient_dynamics_pairing_and_approved_values(self):
        patients, dynamics = generation.generate()
        self.assertEqual(len({p['patient_id'] for p in patients}), 1000)
        for p, d in zip(patients, dynamics):
            self.assertEqual(p['patient_id'], d['patient_id'])
            self.assertEqual(d['minutes_per_deterioration'], generation.THRESHOLDS[p['triage']])
            self.assertEqual(d['stabilization_multiplier'], 1.0 if p['triage'] == 'BLACK' else 0.5)
            self.assertEqual(p['requires_transport'], 'FALSE' if p['triage'] == 'BLACK' else 'TRUE')

    def test_refuses_to_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            generation.write_inventory(directory)
            before = (Path(directory) / 'patients.csv').read_bytes()
            with self.assertRaises(FileExistsError):
                generation.write_inventory(directory, seed=43)
            self.assertEqual((Path(directory) / 'patients.csv').read_bytes(), before)


if __name__ == '__main__':
    unittest.main()
