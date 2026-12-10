"""Deterministic approved hospital/space policy and independent reservation invariants."""
import copy
import csv
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation.treatment_spaces import *
from simulation.gurobi_dispatch import choose_dispatch
from experiments.hospital_capacity import calculate
from experiments.prepare_reference_data import prepare_scenario,build_reference_inventory,sha
from simulation.run_config import read_rows
from experiments.prepare_ed_policy_review import assignment_bound
from experiments.prepare_ed_capacity_review import extract_counts

BASE=Path(__file__).resolve().parents[1]
SOURCE=BASE/'data/reference/hospital_capacity_review/mhcc_table13_ed_capacity.csv'


class TreatmentSpaceTests(unittest.TestCase):
    def typed_row(self):
        return {'hospital_id':'H002','trauma_level':'I','receiving_service_type':'GENERAL_ED',
            'capacity_method':ED,'capacity_scope_status':'VERIFIED','ed_capacity_source':'UNIT_FIXTURE',
            'ed_capacity_reference_date':'2024-06-01','ed_capacity_definition':'Unit fixture',
            'capacity_provenance':'Unit fixture','ed_monitored_spaces':10,'ed_non_monitored_spaces':4,
            'ed_total_treatment_spaces':14,'available_monitored_beds':2,'available_non_monitored_beds':1,
            'available_beds':3,'mci_availability_fraction':.29}

    def test_fraction_change_requires_explicit_repreparation(self):
        h=self.typed_row()
        self.assertEqual(capacity_inputs([h],{'capacity_method':ED,'mci_availability_fraction':.29})['H002'][MONITORED],2)
        with self.assertRaisesRegex(ValueError,'Reprepare'):
            capacity_inputs([h],{'capacity_method':ED,'mci_availability_fraction':.5})

    def test_reporting_total_cannot_be_a_third_capacity_pool(self):
        h=self.typed_row();h['available_beds']=4
        with self.assertRaisesRegex(ValueError,'reporting|derived'):
            capacity_inputs([h],{'capacity_method':ED,'mci_availability_fraction':.29})

    def test_static_red_yellow_share_one_pool_not_double_counted(self):
        h={'hospital_id':'H002','trauma_level':'I','receiving_service_type':'GENERAL_ED',
           'available_monitored_beds':'1','available_non_monitored_beds':'1'}
        value,matched=assignment_bound([h],{'RED':1,'YELLOW':1,'GREEN':1})
        self.assertEqual(value,2);self.assertEqual(matched['RED']+matched['YELLOW'],1)

    def test_conditional_h001_does_not_add_unverified_trauma_monitored_capacity(self):
        h={'hospital_id':'H001','trauma_level':'PARC','receiving_service_type':'UNRESOLVED',
           'available_monitored_beds':'20','available_non_monitored_beds':'4'}
        demand={'RED':21,'YELLOW':75,'GREEN':201}
        self.assertEqual(assignment_bound([h],demand,False)[0],0)
        self.assertEqual(assignment_bound([h],demand,True)[0],4)

    def test_source_extraction_rejects_missing_or_inconsistent_rows(self):
        self.assertEqual(extract_counts('UMMC 89 72 17 1','UMMC'),(89,72,17,1))
        with self.assertRaises(ValueError):extract_counts('UMMC Midtown 28 21 7 7','UMMC')
        with self.assertRaises(ValueError):extract_counts('UMMC 90 72 17 1','UMMC')

    def test_general_ummc_does_not_inherit_dedicated_parc_eligibility(self):
        h={'trauma_level':'PARC','receiving_service_type':'GENERAL_ED'}
        self.assertTrue(designation_allowed('GREEN',h))
        self.assertFalse(designation_allowed('RED',h));self.assertFalse(designation_allowed('YELLOW',h))

    def test_no_implicit_ed_to_legacy_downgrade(self):
        with self.assertRaisesRegex(ValueError,'explicit ED'):
            capacity_inputs([{'capacity_method':ED}],{'capacity_method':LEGACY})

    def test_designation_and_space_cross_product(self):
        for level in ('PARC','I','II','III','NONE'):
            h={'hospital_id':'H','trauma_level':level,'receiving_service_type':'DEDICATED_TRAUMA' if level=='PARC' else 'GENERAL_ED'}
            compatible={(t,'H') for t in ('RED','YELLOW','GREEN','BLACK') if designation_allowed(t,h)}
            for t in ('RED','YELLOW','GREEN','BLACK'):
                for space in SPACES:
                    capacity={'H':{s:int(s==space) for s in SPACES}}
                    choices,_=feasible_assignments([{'id':'P','observed':t}],capacity,compatible,{'H':1})
                    expected=(t in ('RED','YELLOW') and level in ('PARC','I','II') and space==MONITORED) or (t=='GREEN' and level!='PARC' and space==NON_MONITORED)
                    with self.subTest(level=level,t=t,space=space):self.assertEqual(bool(choices),expected)

    def test_hidden_state_does_not_change_eligibility(self):
        choices,_=feasible_assignments([{'id':'P','observed':'GREEN','true':'RED','future':'BLACK'}],
            {'H':{MONITORED:0,NON_MONITORED:1}},{('GREEN','H')},{'H':1})
        self.assertEqual(choices[0][2],NON_MONITORED)

    def test_no_feasible_assignment_does_not_construct_milp(self):
        for t in ('RED','YELLOW','GREEN','BLACK'):
            with patch('simulation.gurobi_dispatch.gp.Env',side_effect=AssertionError('No solve needed')):
                d,info=choose_dispatch([{'id':'P','observed':t}],{'H':{MONITORED:0,NON_MONITORED:0}},
                    {(t,'H')},{'H':1},'A')
            self.assertIsNone(d);self.assertEqual(info['optimizer_status'],'NO_FEASIBLE_PAIR')
            if t!='BLACK':self.assertIn(REQUIRED_SPACE[t]+'_CAPACITY',info['blocked_patients'][0]['reasons'])

    def test_route_and_designation_block_reasons(self):
        p=[{'id':'P','observed':'RED'}];c={'H':{MONITORED:1,NON_MONITORED:9}}
        self.assertIn('HOSPITAL_DESIGNATION',feasible_assignments(p,c,set(),{'H':1})[1][0]['reasons'])
        self.assertIn('ROUTE_AVAILABILITY',feasible_assignments(p,c,{('RED','H')},{})[1][0]['reasons'])

    def test_zero_capacity_not_rounded_up(self):
        self.assertEqual(estimate(2,.29),0)
        self.assertEqual(estimate(100,.29),29)
        for rate in (-1,1.01,float('nan'),True):
            with self.assertRaises(ValueError):fraction(rate)

    def test_independent_pools_no_replenishment_and_saturation(self):
        ledger=TreatmentSpaceBedLedger({'H':{MONITORED:1,NON_MONITORED:2}})
        ledger.reserve('R','H',2,MONITORED)
        self.assertEqual(ledger.available('H',NON_MONITORED),2)
        before=copy.deepcopy(ledger.snapshot_by_space())
        with self.assertRaises(ValueError):ledger.reserve('R2','H',3,MONITORED)
        self.assertEqual(before,ledger.snapshot_by_space())
        with self.assertRaises(ValueError):ledger.occupy('R','H',4,NON_MONITORED)
        ledger.occupy('R','H',5,MONITORED)
        self.assertEqual(ledger.available('H',MONITORED),0)
        self.assertEqual(ledger.counts('H',MONITORED),{'initial':1,'available':0,'reserved':0,'occupied':1})
        ledger.reserve('G','H',6,NON_MONITORED);ledger.occupy('G','H',7,NON_MONITORED)
        self.assertEqual(ledger.available('H',NON_MONITORED),1)
        self.assertEqual(ledger.saturation[('H',MONITORED)],2)
        self.assertEqual(ledger.validate(),[])
        self.assertFalse(hasattr(ledger,'release'))

    def test_invalid_negative_capacity_and_duplicate_patient_rejected(self):
        with self.assertRaises(ValueError):TreatmentSpaceBedLedger({'H':{MONITORED:-1,NON_MONITORED:2}})
        l=TreatmentSpaceBedLedger({'H':{MONITORED:2,NON_MONITORED:2}});l.reserve('P','H',0,MONITORED)
        with self.assertRaises(ValueError):l.reserve('P','H',1,NON_MONITORED)

    def test_legacy_1371_estimate_is_reproducible(self):
        rows=read_rows(BASE/'results/expanded_300_normal_baseline/integrated_20261208_023023_ab90e7ce/scenario_snapshot/hospitals.csv')
        out,issues=calculate(rows,{'capacity_method':LEGACY,'mci_availability_fraction':.29})
        self.assertFalse(issues);self.assertEqual(sum(int(h['available_beds']) for h in out),1371)
        self.assertEqual([h['available_beds'] for h in out],[h['available_beds'] for h in rows])

    def test_ed_round_each_pool_and_block_unresolved_ummc_installation(self):
        scenario=BASE/'data/scenarios/camden_yards_dynamic'
        before={p.name:sha(p) for p in scenario.iterdir() if p.is_file()}
        config={'capacity_method':ED,'mci_availability_fraction':.29}
        h,issues=calculate(read_rows(scenario/'hospitals.csv'),config,read_rows(SOURCE))
        self.assertEqual(sum(int(r['available_monitored_beds']) for r in h),176)
        self.assertEqual(sum(int(r['available_non_monitored_beds']) for r in h),58)
        self.assertTrue(any('H001' in x for x in issues))
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'scenario';shutil.copytree(scenario,target)
            with self.assertRaisesRegex(ValueError,'Do not install unsupported'):
                prepare_scenario(target,True,capacity_config=config,ed_source=SOURCE)
            self.assertEqual(before,{p.name:sha(p) for p in target.iterdir() if p.is_file()})
        self.assertEqual(before,{p.name:sha(p) for p in scenario.iterdir() if p.is_file()})

    def test_hospital_override_and_schema_preservation(self):
        scenario=BASE/'data/scenarios/camden_yards_dynamic'
        config={'capacity_method':ED,'mci_availability_fraction':.29,'hospital_availability_fractions':{'H002':.5}}
        h,_=calculate(read_rows(scenario/'hospitals.csv'),config,read_rows(SOURCE))
        j=next(r for r in h if r['hospital_id']=='H002')
        self.assertEqual((int(j['available_monitored_beds']),int(j['available_non_monitored_beds'])),(27,17))
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'scenario';shutil.copytree(scenario,target)
            with (target/'hospitals.csv').open('w',newline='',encoding='utf-8') as f:
                w=csv.DictWriter(f,fieldnames=list(h[0]));w.writeheader();w.writerows(h)
            regenerated,_,_=build_reference_inventory(target)
            for before,after in zip(h,regenerated):
                for field in ED_FIELDS:
                    if field in before:self.assertEqual(str(before[field]),after[field])


if __name__=='__main__':unittest.main()
