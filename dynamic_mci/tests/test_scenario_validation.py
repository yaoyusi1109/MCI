"""Scenario validation covers explicit ED pools and immutable legacy snapshots."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.prepare_gold import validate,read
from simulation.treatment_spaces import ED,LEGACY

BASE=Path(__file__).resolve().parents[1]
ACTIVE=BASE/'data/scenarios/camden_yards_dynamic'
LEGACY_ACCEPTANCE=BASE/'results/expanded_resource_acceptance/integrated_20261208_021552_c86e5838/scenario_snapshot'


def hashes(directory):
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest()
            for p in directory.iterdir() if p.is_file()}


def write_rows(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)


class ScenarioValidationTests(unittest.TestCase):
    def test_active_ed_inventory_validates_without_mutation(self):
        original=hashes(ACTIVE)
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'ed_copy';shutil.copytree(ACTIVE,directory)
            config=json.loads((directory/'config.json').read_text())
            self.assertEqual(config['capacity_method'],ED)
            before=hashes(directory);counts=validate(directory)
            self.assertEqual((counts['hospitals'],counts['ambulances'],counts['fire_ems_units'],counts['ems_personnel']),(14,49,3,110))
            self.assertEqual(counts['hospital_compatibility'],56)
            self.assertEqual(before,hashes(directory))
        self.assertEqual(original,hashes(ACTIVE))

    def test_immutable_legacy_acceptance_snapshot_still_validates(self):
        original=hashes(LEGACY_ACCEPTANCE)
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'legacy_copy';shutil.copytree(LEGACY_ACCEPTANCE,directory)
            config=json.loads((directory/'config.json').read_text())
            self.assertEqual(config.get('capacity_method',LEGACY),LEGACY)
            self.assertEqual(len(read(directory/'patients.csv')),50)
            self.assertEqual(sum(int(h['available_beds']) for h in read(directory/'hospitals.csv')),1371)
            before=hashes(directory);counts=validate(directory)
            self.assertEqual((counts['hospitals'],counts['ambulances'],counts['fire_ems_units'],counts['ems_personnel']),(14,49,3,110))
            self.assertEqual(before,hashes(directory))
        self.assertEqual(original,hashes(LEGACY_ACCEPTANCE))

    def test_corrupt_ed_designation_compatibility_is_rejected(self):
        original=hashes(ACTIVE)
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'bad_compatibility';shutil.copytree(ACTIVE,directory)
            rows=read(directory/'hospital_compatibility.csv')
            record=next(r for r in rows if r['triage']=='RED' and r['hospital_id']=='H004')
            self.assertEqual(record['compatible'],'0')
            record['compatible']='1'  # Non-trauma general ED must not receive RED.
            write_rows(directory/'hospital_compatibility.csv',rows)
            with self.assertRaisesRegex(ValueError,'Compatibility differs from configured capacity policy'):
                validate(directory)
        self.assertEqual(original,hashes(ACTIVE))

    def test_missing_ed_pool_is_rejected_instead_of_using_reporting_total(self):
        original=hashes(ACTIVE)
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)/'missing_pool';shutil.copytree(ACTIVE,directory)
            rows=read(directory/'hospitals.csv')
            for row in rows:row.pop('available_monitored_beds')
            write_rows(directory/'hospitals.csv',rows)
            with self.assertRaisesRegex(ValueError,'available_monitored_beds'):
                validate(directory)
        self.assertEqual(original,hashes(ACTIVE))


if __name__=='__main__':unittest.main()
