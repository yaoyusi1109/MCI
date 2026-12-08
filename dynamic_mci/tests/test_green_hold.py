"""Eligibility, information boundary and report-event tests; no solver/network."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation.green_hold import evaluate_green_hold


def patient(pid,triage,**extras):
    return {'id':pid,'observed':triage,'ready_min':0,**extras}


class GreenHoldTests(unittest.TestCase):
    def evaluate(self,patients,untriaged=1,enabled=True,capacity=None,compatible=None):
        return evaluate_green_hold(patients,untriaged,capacity or {'H':10},
            compatible if compatible is not None else {(t,'H') for t in ('RED','YELLOW','GREEN')},
            {'H':5,'URGENT':4,'MINOR':6},enabled)

    def test_only_green_is_held_until_initial_triage_complete(self):
        green=patient('G','GREEN')
        eligible,info=self.evaluate([green])
        self.assertEqual(eligible,[]);self.assertTrue(info['active'])
        eligible,info=self.evaluate([green],untriaged=0)
        self.assertEqual(eligible,[green]);self.assertEqual(info['reason'],'INITIAL_TRIAGE_COMPLETE')

    def test_feasible_urgent_transports_are_not_blocked(self):
        for triage in ('RED','YELLOW'):
            patients=[patient('G','GREEN'),patient('U',triage)]
            eligible,info=self.evaluate(patients)
            self.assertEqual([p['id'] for p in eligible],['U']);self.assertTrue(info['active'])
            self.assertEqual(info['reason'],'GREEN_DEFERRED_URGENT_TRANSPORT_ALLOWED')

    def test_blocked_urgent_does_not_authorize_green_fallback_before_triage(self):
        patients=[patient('G','GREEN'),patient('R','RED')]
        kwargs={'capacity':{'URGENT':0,'MINOR':10},'compatible':{('RED','URGENT'),('GREEN','MINOR')}}
        eligible,info=self.evaluate(patients,**kwargs)
        self.assertEqual([p['id'] for p in eligible],['R'])
        self.assertEqual(info['reason'],'URGENT_WAITING_WITH_NO_FEASIBLE_HOSPITAL')
        eligible,info=self.evaluate(patients,untriaged=0,**kwargs)
        self.assertEqual(eligible,patients);self.assertFalse(info['active'])

    def test_disabled_policy_and_hidden_state(self):
        p=patient('G','GREEN',true='RED',threshold=1,unobserved_future_assessment='RED')
        eligible,info=self.evaluate([p])
        self.assertTrue(info['active']);self.assertEqual(eligible,[])
        eligible,info=self.evaluate([p],enabled=False)
        self.assertEqual(eligible,[p]);self.assertEqual(info['reason'],'POLICY_DISABLED')

    def test_actual_scheduler_records_activation_and_release(self):
        from test_scheduler_reproduction import reproduce
        result,_=reproduce(green_hold_enabled=True)
        held=[e for e in result['events'] if e['event']=='GREEN_HOLD_ACTIVATED']
        released=[e for e in result['events'] if e['event']=='GREEN_HOLD_RELEASED']
        assigned=[e for e in result['events'] if e['event']=='PATIENT_ASSIGNED']
        self.assertEqual(len(held),1);self.assertEqual(len(released),1)
        self.assertEqual(released[0]['reason'],'INITIAL_TRIAGE_COMPLETE')
        actual=result['triage_results']['triage_completion_min']
        self.assertEqual(released[0]['time_min'],actual)
        self.assertLess(actual,20)  # Imported preview's second completion is ignored.
        self.assertTrue(all(e['time_min']>=actual for e in assigned))
        self.assertTrue(result['summary']['green_hold_enabled'])

    def test_unreleased_future_patient_does_not_activate_hold(self):
        from test_scheduler_reproduction import reproduce
        result,_=reproduce(green_hold_enabled=True,second_ready_min=50,second_assessment_min=50.75)
        self.assertFalse(any(e['event']=='GREEN_HOLD_ACTIVATED' for e in result['events']))
        self.assertTrue(any(e['event']=='PATIENT_ASSIGNED' and e['time_min']<21 for e in result['events']))


if __name__=='__main__':unittest.main()
