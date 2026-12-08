"""Research summaries retain all patients and distinguish reused transport cycles."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from reporting.baseline_report import cycle_return_time,delivery_statistics,transition_rows


class BaselineReportTests(unittest.TestCase):
    def test_reuse_boundary_return_belongs_to_previous_trip(self):
        returns=[{'ambulance_id':'A','time_min':74.25},{'ambulance_id':'B','time_min':80},
                 {'ambulance_id':'A','time_min':147.75},{'ambulance_id':'A','time_min':225.75}]
        self.assertEqual(cycle_return_time(returns,'A',74.25,1440),147.75)

    def test_cycle_still_busy_at_cutoff_ends_at_cutoff(self):
        self.assertEqual(cycle_return_time([{'ambulance_id':'A','time_min':100}], 'A',110,120),120)

    def test_transition_matrix_keeps_disposition_and_hidden_state_distinct(self):
        patients=[{'initial':'GREEN','true':'BLACK','disposition':'DELIVERED'},
                  {'initial':'GREEN','true':'BLACK','disposition':'EXPECTANT'},
                  {'initial':'BLACK','true':'BLACK','disposition':'EXPECTANT'}]
        rows=transition_rows(patients)
        self.assertEqual(sum(r['patients'] for r in rows),3)
        self.assertEqual(len(rows),3)
        self.assertTrue(any(r['initial_triage']=='GREEN' and r['disposition']=='DELIVERED' for r in rows))

    def test_delivery_statistics_exclude_unserved_and_leave_no_delivery_null(self):
        patients=[{'initial':'RED','status':'DELIVERED','arrival':10},
                  {'initial':'RED','status':'DELIVERED','arrival':20},
                  {'initial':'RED','status':'EXPECTANT','arrival':None},
                  {'initial':'BLACK','status':'EXPECTANT','arrival':None}]
        rows={r['initial_triage']:r for r in delivery_statistics(patients)}
        self.assertEqual((rows['RED']['mean_delivery_min'],rows['RED']['median_delivery_min'],rows['RED']['maximum_delivery_min']),(15,15,20))
        self.assertIsNone(rows['BLACK']['mean_delivery_min'])


if __name__=='__main__':unittest.main()
