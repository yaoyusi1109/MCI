"""Rule-based dispatch baselines (no optimizer): FCFS and priority + random hospital."""
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation.gurobi_dispatch import choose_dispatch
from simulation.run_config import load_config
from simulation.treatment_spaces import MONITORED as M,NON_MONITORED as N

CONFIG={'hospital_assignment_policy':'NORMAL','gurobi_mip_gap':0.0,'gurobi_mip_gap_abs':0.0,'gurobi_reporting_enabled':False}
TRAVEL={'H1':1,'H2':2,'H3':3}


def run(patients,capacity,t=10.0,**extra):
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
        return choose_dispatch(patients,capacity,{(c,h) for c in ('RED','YELLOW','GREEN') for h in capacity},
                               TRAVEL,'A',decision_time_min=t,config={**CONFIG,**extra})


class RuleBaselineTests(unittest.TestCase):
    PATIENTS=[{'id':'G','observed':'GREEN','ready_min':0},{'id':'R','observed':'RED','ready_min':8}]
    BEDS={'H1':{M:5,N:5},'H2':{M:5,N:5},'H3':{M:5,N:5}}

    def test_default_is_the_optimizer(self):
        d,info=run(self.PATIENTS,self.BEDS)
        self.assertEqual((d['patient_id'],d['hospital_id']),('R','H1'))
        self.assertEqual(info['optimizer_status'],'OPTIMAL');self.assertEqual(info['dispatch_rule'],'GUROBI')

    def test_fcfs_ignores_triage_and_takes_nearest_hospital(self):
        d,info=run(self.PATIENTS,self.BEDS,dispatch_rule='FCFS')
        self.assertEqual((d['patient_id'],d['hospital_id']),('G','H1'))
        self.assertEqual(info['optimizer_status'],'RULE');self.assertNotIn('solver_runtime_sec',info)

    def test_fcfs_skips_full_hospital(self):
        d,_=run(self.PATIENTS,{'H1':{M:5,N:0},'H2':{M:5,N:0},'H3':{M:0,N:1}},dispatch_rule='FCFS')
        self.assertEqual((d['patient_id'],d['hospital_id'],d['space_type']),('G','H3',N))

    def test_random_hospital_keeps_priority_and_stays_feasible(self):
        seen=set()
        for seed in range(30):
            d,info=run(self.PATIENTS,{'H1':{M:5,N:5},'H2':{M:0,N:5},'H3':{M:5,N:5}},
                       dispatch_rule='PRIORITY_RANDOM_HOSPITAL',dispatch_rule_seed=seed)
            self.assertEqual(d['patient_id'],'R');self.assertIn(d['hospital_id'],('H1','H3'))
            seen.add(d['hospital_id'])
        self.assertEqual(seen,{'H1','H3'})  # both feasible hospitals get drawn; H2 has no monitored space

    def test_random_hospital_is_reproducible(self):
        kw=dict(dispatch_rule='PRIORITY_RANDOM_HOSPITAL',dispatch_rule_seed=7)
        self.assertEqual(run(self.PATIENTS,self.BEDS,**kw)[0],run(self.PATIENTS,self.BEDS,**kw)[0])

    def test_rule_respects_fair_filter(self):
        with contextlib.redirect_stdout(io.StringIO()):
            d,_=choose_dispatch([{'id':'R','observed':'RED','ready_min':0}],self.BEDS,
                                {('RED',h) for h in self.BEDS},TRAVEL,'A',decision_time_min=5,
                                config={**CONFIG,'hospital_assignment_policy':'FAIR','dispatch_rule':'FCFS'},last_hospital='H1')
        self.assertEqual(d['hospital_id'],'H2')

    def test_no_feasible_pair_returns_none(self):
        d,info=run(self.PATIENTS,{'H1':{M:0,N:0}},dispatch_rule='FCFS')
        self.assertIsNone(d);self.assertEqual(info['optimizer_status'],'NO_FEASIBLE_PAIR')

    def test_invalid_rule_rejected(self):
        with self.assertRaises(ValueError):
            run(self.PATIENTS,self.BEDS,dispatch_rule='NEAREST_ONLY')
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp)/'config.json').write_text('{"dispatch_rule": "NEAREST_ONLY"}')
            with self.assertRaises(ValueError):
                load_config(tmp)


if __name__=='__main__':
    unittest.main()
