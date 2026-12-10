"""Approved provisional H001 receiving destinations share one physical inventory."""
import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.hospital_capacity import calculate
from experiments.prepare_reference_data import prepare_scenario,read,sha
from simulation.treatment_spaces import (
    ED,H001_PROVISIONAL,SHARED_ED_TRAUMA,MONITORED,NON_MONITORED,
    capacity_inputs,compatibility_rows,designation_allowed,receiving_destination,
    TreatmentSpaceBedLedger,
)

BASE=Path(__file__).resolve().parents[1]
SCENARIO=BASE/'data/scenarios/camden_yards_dynamic'
SOURCE=BASE/'data/reference/hospital_capacity_review/mhcc_table13_ed_capacity.csv'
CONFIG={'capacity_method':ED,'mci_availability_fraction':.29,
        'h001_capacity_representation':H001_PROVISIONAL}


class H001CapacityTests(unittest.TestCase):
    def rows(self,config=None,source=None):
        return calculate(read(SCENARIO/'hospitals.csv'),config or CONFIG,source or read(SOURCE))

    def test_approved_inventory_is_one_hospital_with_two_source_pools(self):
        rows,issues=self.rows()
        self.assertEqual(issues,[])
        self.assertEqual(len(rows),14)
        h=next(r for r in rows if r['hospital_id']=='H001')
        self.assertEqual((h['ed_monitored_spaces'],h['ed_non_monitored_spaces']),('72','17'))
        self.assertEqual((h['available_monitored_beds'],h['available_non_monitored_beds'],h['available_beds']),('20','4','24'))
        self.assertEqual(h['receiving_service_type'],SHARED_ED_TRAUMA)
        self.assertEqual(h['capacity_scope_status'],'PROVISIONAL_APPROVED')
        provenance=json.loads(h['capacity_provenance'])
        self.assertFalse(provenance['historical_tru_bays_added'])
        self.assertIn('overlap',provenance['unresolved_source_scope'])
        self.assertEqual(sum(int(r['available_beds']) for r in rows),234)
        self.assertEqual(sum(int(r['available_monitored_beds']) for r in rows),176)
        self.assertEqual(sum(int(r['available_non_monitored_beds']) for r in rows),58)

    def test_receiving_destinations_follow_known_triage_without_new_capacity_rows(self):
        rows,_=self.rows();h=next(r for r in rows if r['hospital_id']=='H001')
        for t in ('RED','YELLOW'):
            self.assertTrue(designation_allowed(t,h));self.assertEqual(receiving_destination(h,t),'H001_TRU')
        self.assertTrue(designation_allowed('GREEN',h))
        self.assertEqual(receiving_destination(h,'GREEN'),'H001_ED')
        self.assertFalse(designation_allowed('BLACK',h))
        with self.assertRaises(ValueError):receiving_destination(h,'BLACK')
        capacity=capacity_inputs(rows,CONFIG)
        self.assertEqual(set(capacity),{r['hospital_id'] for r in rows})
        self.assertNotIn('H001_TRU',capacity);self.assertNotIn('H001_ED',capacity)
        allowed={(r['triage'],r['hospital_id']) for r in compatibility_rows(rows) if r['compatible']}
        self.assertTrue({(t,'H001') for t in ('RED','YELLOW','GREEN')}<=allowed)

    def test_no_implicit_provisional_adoption_without_opt_in(self):
        rows,issues=self.rows({'capacity_method':ED,'mci_availability_fraction':.29})
        self.assertTrue(any('H001' in issue for issue in issues))
        approved,_=self.rows()
        with self.assertRaisesRegex(ValueError,'explicit approved configuration'):
            capacity_inputs(approved,{'capacity_method':ED,'mci_availability_fraction':.29})

    def test_historical_thirteen_bays_cannot_be_added(self):
        source=read(SOURCE)
        h=next(r for r in source if r['hospital_id']=='H001')
        h['ed_monitored_spaces']='85';h['ed_treatment_spaces']='102'
        with self.assertRaisesRegex(ValueError,'72/17'):
            self.rows(source=source)
        rows,_=self.rows();h=next(r for r in rows if r['hospital_id']=='H001')
        h.update(ed_monitored_spaces='85',ed_total_treatment_spaces='102',available_monitored_beds='24',available_beds='28')
        with self.assertRaisesRegex(ValueError,'72/17'):
            capacity_inputs(rows,CONFIG)

    def test_duplicate_physical_capacity_under_destination_ids_is_rejected(self):
        rows,_=self.rows();extra=copy.deepcopy(next(r for r in rows if r['hospital_id']=='H001'))
        extra['hospital_id']='H001_TRU';extra['receiving_service_type']='DEDICATED_TRAUMA'
        extra['capacity_scope_status']='VERIFIED'
        with self.assertRaisesRegex(ValueError,'do not duplicate capacity'):
            capacity_inputs([*rows,extra],CONFIG)
        with self.assertRaisesRegex(ValueError,'Duplicate hospital capacity key'):
            capacity_inputs([*rows,copy.deepcopy(rows[0])],CONFIG)

    def test_destinations_share_a_non_reusable_twenty_plus_four_ledger(self):
        rows,_=self.rows();ledger=TreatmentSpaceBedLedger(capacity_inputs(rows,CONFIG))
        for i in range(20):
            ledger.reserve(f'R{i}','H001',i,MONITORED)
            ledger.occupy(f'R{i}','H001',i+.5,MONITORED)
        with self.assertRaises(ValueError):ledger.reserve('R20','H001',30,MONITORED)
        self.assertEqual(ledger.available('H001',NON_MONITORED),4)
        for i in range(4):
            ledger.reserve(f'G{i}','H001',31+i,NON_MONITORED)
            ledger.occupy(f'G{i}','H001',31.5+i,NON_MONITORED)
        self.assertEqual(ledger.counts('H001'),{'initial':24,'available':0,'reserved':0,'occupied':24})
        self.assertEqual(ledger.validate(),[])

    def test_explicit_preparation_preserves_fleet_patients_sources_and_config(self):
        protected=('ambulances.csv','response_units.csv','ems_personnel.csv','stations.csv',
                   'patients.csv','patient_dynamics.csv','patient_generation.json','deterioration_randomization.json')
        before={name:sha(SCENARIO/name) for name in protected};source_sha=sha(SOURCE)
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'scenario';shutil.copytree(SCENARIO,target)
            result=prepare_scenario(target,True,backup_root=Path(tmp)/'backups',capacity_config=CONFIG,ed_source=SOURCE)
            self.assertEqual(result['capacity_preparation_issues'],[])
            self.assertEqual(before,{name:sha(target/name) for name in protected})
            written=json.loads((target/'config.json').read_text())
            self.assertEqual(written['h001_capacity_representation'],H001_PROVISIONAL)
            rows=read(target/'hospitals.csv');capacity=capacity_inputs(rows,written)
            self.assertEqual(capacity['H001'],{MONITORED:20,NON_MONITORED:4})
            self.assertEqual(len(rows),14)
        self.assertEqual(before,{name:sha(SCENARIO/name) for name in protected})
        self.assertEqual(sha(SOURCE),source_sha)


if __name__=='__main__':unittest.main()
