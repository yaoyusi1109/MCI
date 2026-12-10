"""Tiny MILP FAIR attribution fixtures; these are not incident experiments."""
import contextlib
import io
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation.gurobi_dispatch import choose_dispatch
from simulation.treatment_spaces import MONITORED as M,NON_MONITORED as N

CONFIG={'hospital_assignment_policy':'FAIR','gurobi_mip_gap':0.0,
        'gurobi_mip_gap_abs':0.0,'gurobi_reporting_enabled':False}


class FairMetricsTests(unittest.TestCase):
    def solve(self,triage,capacity,travel,last='H1'):
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            return choose_dispatch([{'id':'P','observed':triage,'ready_min':0}],capacity,
                {(triage,h) for h in capacity},travel,'A',config=CONFIG,last_hospital=last)

    def test_forced_diversion_records_positive_extra_outbound_travel(self):
        decision,info=self.solve('RED',{'H1':{M:1,N:0},'H2':{M:1,N:0}},{'H1':1,'H2':4})
        self.assertEqual(decision['hospital_id'],'H2')
        self.assertEqual(info['fair_pre_policy_nearest_hospital_id'],'H1')
        self.assertEqual(info['fair_nearest_feasible_outbound_min'],1)
        self.assertEqual(info['selected_outbound_travel_min'],4)
        self.assertEqual(info['fair_additional_outbound_travel_min'],3)
        self.assertTrue(info['fair_assignment_affected'])
        self.assertTrue(info['fair_destination_affected_for_selected_patient'])
        self.assertTrue(info['fair_candidate_restriction_applied'])
        self.assertFalse(info['fair_repeat_exception'])

    def test_equal_time_diversion_changes_assignment_without_extra_travel(self):
        decision,info=self.solve('GREEN',{'H1':{M:0,N:1},'H2':{M:0,N:1}},{'H1':2,'H2':2})
        self.assertEqual(decision['hospital_id'],'H2')
        self.assertEqual(info['fair_pre_policy_nearest_hospital_id'],'H1')
        self.assertEqual(info['fair_nearest_feasible_outbound_min'],2)
        self.assertEqual(info['selected_outbound_travel_min'],2)
        self.assertEqual(info['fair_additional_outbound_travel_min'],0)
        self.assertTrue(info['fair_assignment_affected'])
        self.assertTrue(info['fair_destination_affected_for_selected_patient'])
        self.assertTrue(info['fair_candidate_restriction_applied'])

    def test_wrong_bed_alternative_does_not_avoid_consecutive_exception(self):
        decision,info=self.solve('YELLOW',{'H1':{M:1,N:0},'H2':{M:0,N:99}},{'H1':3,'H2':.5})
        self.assertEqual(decision['hospital_id'],'H1')
        self.assertEqual(info['fair_pre_policy_nearest_hospital_id'],'H1')
        self.assertEqual(info['fair_nearest_feasible_outbound_min'],3)
        self.assertEqual(info['selected_outbound_travel_min'],3)
        self.assertEqual(info['fair_additional_outbound_travel_min'],0)
        self.assertFalse(info['fair_assignment_affected'])
        self.assertFalse(info['fair_destination_affected_for_selected_patient'])
        self.assertFalse(info['fair_candidate_restriction_applied'])
        self.assertTrue(info['fair_repeat_exception'])

    def test_restriction_can_apply_without_changing_selected_destination(self):
        decision,info=self.solve('RED',{'H1':{M:1,N:0},'H2':{M:1,N:0}},{'H1':4,'H2':1})
        self.assertEqual(decision['hospital_id'],'H2')
        self.assertEqual(info['fair_pre_policy_nearest_hospital_id'],'H2')
        self.assertTrue(info['fair_candidate_restriction_applied'])
        self.assertFalse(info['fair_assignment_affected'])
        self.assertFalse(info['fair_destination_affected_for_selected_patient'])
        self.assertEqual(info['fair_additional_outbound_travel_min'],0)


if __name__=='__main__':unittest.main()
