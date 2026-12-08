"""Stage clocks, stabilization and legacy behavior without routing or solver calls."""
import importlib.util
from pathlib import Path
import unittest

SPEC = importlib.util.spec_from_file_location('patient_progression',
    Path(__file__).resolve().parents[1] / 'simulation/patient_progression.py')
progression = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(progression)
STAGES = {'GREEN':360,'YELLOW':180,'RED':60}


def patient(triage='GREEN', threshold=360):
    return {'id':'P1','true':triage,'observed':triage,'optimizer_known':triage,
            'status':'WAITING','assessed':0,'mult':0.5,'threshold':threshold,
            'care_min':0,'exposure':0,'transition_count':0}


class ProgressionTests(unittest.TestCase):
    def test_current_state_selects_new_stage_clock(self):
        p=patient(); events=[]
        progression.advance_patient(p,0,600,False,lambda t,*a,**kw:events.append((t,kw['to_triage'])),STAGES)
        self.assertEqual(events,[(360,'YELLOW'),(540,'RED'),(600,'BLACK')])
        self.assertEqual((p['observed'],p['optimizer_known']),('GREEN','GREEN'))

    def test_initial_red_changes_at_sixty_minutes(self):
        p=patient('RED',30); events=[]
        progression.advance_patient(p,0,59.9,False,lambda *a,**kw:events.append(a),STAGES)
        self.assertEqual(p['true'],'RED')
        progression.advance_patient(p,59.9,60,False,lambda *a,**kw:events.append(a),STAGES)
        self.assertEqual(p['true'],'BLACK')
        self.assertEqual(len(events),1)

    def test_stabilization_halves_exposure(self):
        p=patient('YELLOW',180); events=[]
        progression.advance_patient(p,0,480,True,lambda t,*a,**kw:events.append(t),STAGES)
        self.assertEqual(events,[360,480])
        self.assertEqual(p['care_min'],480)

    def test_no_configuration_preserves_legacy_patient_interval(self):
        p=patient(threshold=90); events=[]
        progression.advance_patient(p,0,270,False,lambda t,*a,**kw:events.append(t))
        self.assertEqual(events,[90,180,270])

    def test_split_steps_reset_exposure_at_transition(self):
        p=patient('YELLOW',180)
        progression.advance_patient(p,0,179.75,False,lambda *a,**kw:None,STAGES)
        progression.advance_patient(p,179.75,180.75,False,lambda *a,**kw:None,STAGES)
        self.assertEqual(p['true'],'RED')
        self.assertAlmostEqual(p['exposure'],0.75)

    def test_clock_starts_after_assessment_and_transport_freezes_it(self):
        p=patient('RED',60);p['assessed']=10
        progression.advance_patient(p,0,20,False,lambda *a,**kw:None,STAGES)
        self.assertEqual(p['exposure'],10)
        p['status']='LOADING'
        progression.advance_patient(p,20,200,False,lambda *a,**kw:None,STAGES)
        self.assertEqual(p['exposure'],10)

    def test_invalid_stage_configurations_are_rejected(self):
        for value in ({'RED':60},{**STAGES,'RED':0},{**STAGES,'RED':True},
                      {**STAGES,'GREEN':float('nan')},{**STAGES,'YELLOW':float('inf')}):
            with self.assertRaises(ValueError):progression.validate_stage_intervals(value)
        self.assertIsNone(progression.validate_stage_intervals(None))
        self.assertEqual(progression.validate_stage_intervals(STAGES),STAGES)


if __name__ == '__main__':
    unittest.main()
