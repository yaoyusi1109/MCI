"""Sampling is stable across cohort selections and does not redraw per timestep."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.randomize_deterioration import DEFAULT_RANGES,sample_interval
from simulation.patient_progression import validate_randomization,read_patient_stage_intervals


class RandomizedDeteriorationTests(unittest.TestCase):
    def test_reproducible_order_independent_bounded_draws(self):
        def draw(ids):
            return {(pid,stage):sample_interval(42,pid,stage,*bounds)
                    for pid in ids for stage,bounds in DEFAULT_RANGES.items()}
        ids=[f'P{i:06d}' for i in range(1,301)]
        values=draw(ids)
        self.assertEqual(values,draw(reversed(ids)))
        self.assertEqual(draw(ids[:50]),{key:value for key,value in values.items() if key[0] in ids[:50]})
        for (pid,stage),value in values.items():
            low,high=DEFAULT_RANGES[stage]
            self.assertTrue(low<=value<=high)
        self.assertNotEqual(sample_interval(42,'P000001','RED',30,60),sample_interval(43,'P000001','RED',30,60))

    def test_bounds_checked_when_loading_saved_draws(self):
        settings={'seed':42,'distributions':{stage:{'distribution':'uniform','min_minutes':low,'max_minutes':high}
                    for stage,(low,high) in DEFAULT_RANGES.items()}}
        validate_randomization(settings)
        with self.assertRaises(ValueError):
            read_patient_stage_intervals({'green_to_yellow_minutes':'1441'},settings)
        settings['distributions']['RED']['min_minutes']=61
        with self.assertRaises(ValueError):validate_randomization(settings)


if __name__=='__main__':
    unittest.main()
