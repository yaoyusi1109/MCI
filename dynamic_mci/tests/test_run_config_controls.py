"""Active controls and backward-compatible retirement of inert settings."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation import run_config


class RunConfigControlTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.scenario=self.root/'scenario';self.scenario.mkdir()

    def load(self):
        with patch.object(run_config,'BASE',self.root):return run_config.load_config(self.scenario)

    def test_hold_defaults_on(self):
        self.assertTrue(self.load()['green_hold_enabled'])

    def test_scenario_can_disable_hold(self):
        (self.scenario/'config.json').write_text(json.dumps({'green_hold_enabled':False}),encoding='utf-8')
        self.assertFalse(self.load()['green_hold_enabled'])

    def test_non_boolean_hold_is_rejected(self):
        (self.scenario/'config.json').write_text(json.dumps({'green_hold_enabled':0}),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'boolean'):self.load()

    def test_retired_keys_do_not_reappear_from_historical_snapshots(self):
        path=self.scenario/'config.json'
        path.write_text(json.dumps({key:15 for key in run_config.RETIRED_SETTINGS}),encoding='utf-8')
        before=path.read_bytes();loaded=self.load()
        self.assertFalse(set(run_config.RETIRED_SETTINGS)&set(loaded))
        self.assertEqual(path.read_bytes(),before)


if __name__=='__main__':unittest.main()
