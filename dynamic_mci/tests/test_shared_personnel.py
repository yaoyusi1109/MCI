"""Integrated acceptance of concurrent triage/transport and command handover."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation import integrated_scheduler as scheduler

BASE=Path(__file__).resolve().parents[1]


class SharedPersonnelTests(unittest.TestCase):
    def test_concurrency_command_green_hold_and_optimizer_information_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            scenario=Path(tmp)/'shared_personnel';shutil.copytree(BASE/'results/expanded_resource_acceptance/integrated_20261208_021552_c86e5838/scenario_snapshot',scenario)
            config=json.loads((scenario/'config.json').read_text());config.update(patient_count=20,green_hold_enabled=True)
            (scenario/'config.json').write_text(json.dumps(config),encoding='utf-8')
            captured=[]
            def route(*args,**kwargs):
                self.assertNotEqual(tuple(args[0]),tuple(args[1]))
                return {'travel_minutes':1,'distance_miles':0.1,'coordinates':[list(args[0]),list(args[1])],'vertex_minutes':[0,1]}
            def dispatch(patients,capacity,compatible,travel,aid,**kwargs):
                captured.append((patients,kwargs['config']))
                for p in sorted(patients,key=lambda p:(-{'RED':3,'YELLOW':2,'GREEN':1}[p['observed']],p['id'])):
                    for h,n in capacity.items():
                        if n>0 and (p['observed'],h) in compatible:
                            return {'patient_id':p['id'],'hospital_id':h,'ambulance_id':aid},{'optimizer_status':'TEST_STUB'}
                return None,{'optimizer_status':'NO_FEASIBLE_PAIR'}
            with patch.object(scheduler,'get_route',side_effect=route),patch.object(scheduler,'choose_dispatch',side_effect=dispatch),contextlib.redirect_stdout(io.StringIO()):
                result=scheduler.run(scenario,horizon=30,save=False)
        self.assertEqual(result['personnel_validation']['status'],'PASS')
        history=result['command_history']
        self.assertEqual(history[0]['time_min'],0)
        self.assertTrue(history[0]['unit_id'].startswith('A_EVT_'))
        self.assertTrue(history[1]['unit_id'].startswith('F'))
        assigned=[e for e in result['events'] if e['event']=='PATIENT_ASSIGNED']
        completed=result['triage_results']['triage_completion_min']
        self.assertTrue(any(e['time_min']<completed for e in assigned))
        self.assertTrue(all(e['time_min']>=completed for e in assigned if e['optimizer_known_triage']=='GREEN'))
        self.assertTrue(all(e['time_min']>=history[1]['time_min'] for e in assigned if e['ambulance_id']==history[0]['unit_id']))
        for patients,solver_config in captured:
            self.assertEqual(set(solver_config),{'hospital_assignment_policy','gurobi_mip_gap','gurobi_mip_gap_abs','gurobi_reporting_enabled'})
            self.assertTrue(all(set(p)=={'id','observed','ready_min'} for p in patients))
        responses=result['resource_response_timeline']
        self.assertEqual(sum(r['prepositioned'] and r['arrival_min']==0 for r in responses),2)


if __name__=='__main__':unittest.main()
