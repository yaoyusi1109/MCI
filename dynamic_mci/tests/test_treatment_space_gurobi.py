"""Tiny deterministic MILP acceptance fixtures, not FAIR/scenario experiments."""
import contextlib
import csv
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation.gurobi_dispatch import choose_dispatch
from simulation.treatment_spaces import MONITORED as M,NON_MONITORED as N

CONFIG={'hospital_assignment_policy':'NORMAL','gurobi_mip_gap':0.0,'gurobi_mip_gap_abs':0.0,'gurobi_reporting_enabled':False}


class GurobiSpaceTests(unittest.TestCase):
    def test_fair_history_uses_physical_parent_not_receiving_service_name(self):
        with contextlib.redirect_stdout(io.StringIO()):
            d,info=choose_dispatch([{'id':'P','observed':'GREEN'}],
                {'H1_ED':{M:0,N:2},'H2_ED':{M:0,N:2}},
                {('GREEN','H1_ED'),('GREEN','H2_ED')},{'H1_ED':1,'H2_ED':2},'A',
                config={**CONFIG,'hospital_assignment_policy':'FAIR'},last_hospital='H1',
                hospital_parent_ids={'H1_ED':'H1','H2_ED':'H2'})
        self.assertEqual(d['hospital_id'],'H2_ED')

    def solve(self,patients,capacity,policy='NORMAL',last=None,report=None):
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            return choose_dispatch(patients,capacity,{(t,h) for t in ('RED','YELLOW','GREEN') for h in capacity},
                {'H1':1,'H2':2},'A',config={**CONFIG,'hospital_assignment_policy':policy,'gurobi_reporting_enabled':report is not None},
                last_hospital=last,report_dir=report)

    def test_normal_nearest_compatible_space_and_legacy_equivalence(self):
        p=[{'id':'P','observed':'RED','ready_min':0}]
        decision,info=self.solve(p,{'H1':{M:0,N:99},'H2':{M:1,N:0}})
        self.assertEqual((decision['hospital_id'],decision['space_type']),('H2',M))
        legacy,_=self.solve(p,{'H1':1,'H2':1})
        revised,_=self.solve(p,{'H1':{M:1,N:0},'H2':{M:1,N:0}})
        self.assertEqual((legacy['patient_id'],legacy['hospital_id']),(revised['patient_id'],revised['hospital_id']))
        self.assertNotIn('space_type',legacy)

    def test_fair_only_counts_alternatives_with_required_space(self):
        p=[{'id':'P','observed':'RED'}]
        decision,info=self.solve(p,{'H1':{M:1,N:0},'H2':{M:0,N:99}},'FAIR','H1')
        self.assertEqual(decision['hospital_id'],'H1');self.assertTrue(info['fair_repeat_exception'])
        decision,info=self.solve(p,{'H1':{M:1,N:0},'H2':{M:1,N:0}},'FAIR','H1')
        self.assertEqual(decision['hospital_id'],'H2');self.assertFalse(info['fair_repeat_exception'])

    def test_objective_hierarchy_and_native_space_mapping(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/'decision'
            d,info=self.solve([{'id':'Y','observed':'YELLOW','ready_min':-100},
                               {'id':'R','observed':'RED','ready_min':0}],
                {'H1':{M:1,N:5},'H2':{M:1,N:5}},report=out)
            self.assertEqual(d['patient_id'],'R');self.assertEqual(d['hospital_id'],'H1')
            self.assertEqual(info['optimizer_status'],'OPTIMAL')
            self.assertEqual(info['mip_gap_configured'],0.0);self.assertEqual(info['mip_gap_abs_configured'],0.0)
            self.assertEqual(set(info['objective_values']),{'triage_priority','waiting_time','travel_time','deterministic_tiebreak'})
            self.assertTrue((out/'model.lp').is_file());self.assertTrue((out/'solution.sol').is_file())
            self.assertIn('capacity_H1_MONITORED',(out/'model.lp').read_text())
            with (out/'variable_mapping.csv').open(newline='') as f:rows=list(csv.DictReader(f))
            self.assertTrue(all(r['space_type']==M for r in rows))
            native=json.loads((out/'decision_summary.json').read_text())
            self.assertEqual(native['selected_space_type'],M)
            # Native logs deliberately remain unread.


if __name__=='__main__':unittest.main()
