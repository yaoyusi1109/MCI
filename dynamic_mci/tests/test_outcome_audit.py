"""BLACK state must not be silently counted as expectant disposition or death."""
import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location('outcome_audit',
    Path(__file__).resolve().parents[1] / 'reporting/outcome_audit.py')
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class OutcomeAuditTests(unittest.TestCase):
    def test_deteriorated_delivered_black_is_distinct_from_expectant(self):
        result = {'patients': [
            {'id':'P1','initial':'BLACK','true':'BLACK','observed':'BLACK','disposition':'EXPECTANT'},
            {'id':'P2','initial':'RED','true':'BLACK','observed':'RED','disposition':'DELIVERED'},
            {'id':'P3','initial':'YELLOW','true':'BLACK','observed':'BLACK','disposition':'EXPECTANT'},
        ], 'events': [{'event':'PATIENT_STATE_CHANGED','patient_id':pid,'to_triage':'BLACK'}
                      for pid in ('P2','P3')]}
        summary = audit.summarize(result)
        self.assertEqual(summary['initially_black'],1)
        self.assertEqual(summary['patients_deteriorating_to_black'],2)
        self.assertEqual(summary['final_dispositions'],{'EXPECTANT':2,'DELIVERED':1})
        self.assertEqual(summary['delivered_with_final_true_black'],1)
        self.assertEqual(summary['delivered_with_final_observed_black'],0)
        self.assertEqual(sum(row['patients'] for row in summary['state_disposition_breakdown']),3)


if __name__ == '__main__':
    unittest.main()
