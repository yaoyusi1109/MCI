"""Acceptance tests for the previously reproduced command/triage defects.

Requires the project Python environment, but no network or Gurobi solve.
The former expected failures are now ordinary passing safety assertions.
"""
import contextlib
import csv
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
from simulation.run_config import load_config,select_inventory
from reporting.personnel_audit import audit_personnel

BASE=Path(__file__).resolve().parents[1]


def write_rows(path,records):
    with path.open('w',encoding='utf-8',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(records[0]))
        writer.writeheader();writer.writerows(records)


def reproduce(green_hold_enabled=False,second_ready_min=0,second_assessment_min=20):
    with tempfile.TemporaryDirectory() as temp:
        scenario=Path(temp)/'command_triage_reproduction'
        # Pin the legacy regression fixture; active inputs may now use ED pools.
        shutil.copytree(BASE/'results/expanded_resource_acceptance/integrated_20261208_021552_c86e5838/scenario_snapshot',scenario)
        config=json.loads((scenario/'config.json').read_text())
        config.update(patient_count=None,ambulance_count=None,hospital_assignment_policy='NORMAL',green_hold_enabled=green_hold_enabled)
        (scenario/'config.json').write_text(json.dumps(config),encoding='utf-8')
        def read(name):
            with (scenario/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
        patients=read('patients.csv')[:2];pids={p['patient_id'] for p in patients}
        patients[1]['ready_min']=str(second_ready_min)
        write_rows(scenario/'patients.csv',patients)
        write_rows(scenario/'patient_dynamics.csv',[r for r in read('patient_dynamics.csv') if r['patient_id'] in pids])
        ambulances=[r for r in read('ambulances.csv') if r['ambulance_id']=='A001']
        ambulances[0].update(prepositioned='TRUE',resource_category='EVENT_STANDBY',station_id='S_EVT_CCP')
        write_rows(scenario/'ambulances.csv',ambulances)
        units=[r for r in read('response_units.csv') if r['unit_id'] in ('A001','F001')]
        for unit in units:
            unit.update(request_min='0' if unit['unit_id']=='A001' else '9',mobilization_delay_min='0')
            if unit['unit_id']=='A001':unit.update(prepositioned='TRUE',resource_category='EVENT_STANDBY',station_id='S_EVT_CCP')
            else:unit['prepositioned']='FALSE'
        write_rows(scenario/'response_units.csv',units)
        write_rows(scenario/'ems_personnel.csv',[r for r in read('ems_personnel.csv') if r['unit_id'] in ('A001','F001')])
        _,inventory=select_inventory(scenario,load_config(scenario))
        triage={'scenario':scenario.name,'validation':{'status':'PASS','issues':[]},
                'inventory_selection':inventory,'mode':'AMBULANCE_PLUS_FIRE','units':['A001','F001'],
                'incident_commander':'FIRE001','triage_duration_seconds':45,
                'unit_arrivals_min':{'A001':0.0,'F001':10.0},
                'command_history':[{'time_min':0.0,'personnel_id':'EMS001','unit_id':'A001','action':'ESTABLISHED'},
                                   {'time_min':10.0,'personnel_id':'FIRE001','unit_id':'F001','action':'TRANSFERRED'}],
                'assessments':[{'patient_id':patients[0]['patient_id'],'personnel_id':'EMS002','triage_complete_min':0.75},
                               {'patient_id':patients[1]['patient_id'],'personnel_id':'EMS002','triage_complete_min':second_assessment_min}]}
        path=scenario/'triage_results.json';path.write_text(json.dumps(triage),encoding='utf-8')
        def route(*args,**kwargs):
            return {'travel_minutes':1.0,'distance_miles':0.1,'coordinates':[[39.28,-76.62],[39.29,-76.62]],'vertex_minutes':[0,1]}
        def dispatch(patients,capacity,compatible,travel,ambulance_id,**kwargs):
            for p in patients:
                for hospital,beds in capacity.items():
                    if beds>0 and (p['observed'],hospital) in compatible:
                        return {'patient_id':p['id'],'hospital_id':hospital,'ambulance_id':ambulance_id},{'optimizer_status':'TEST_STUB'}
            return None,{'optimizer_status':'NO_FEASIBLE_PAIR'}
        with patch.object(scheduler,'get_route',side_effect=route),patch.object(scheduler,'choose_dispatch',side_effect=dispatch),contextlib.redirect_stdout(io.StringIO()):
            result=scheduler.run(scenario,path,horizon=21,save=False)
        return result,triage


class AuditTests(unittest.TestCase):
    def test_touching_intervals_do_not_overlap(self):
        rows=[{'personnel_id':'P','unit_id':'U','role':'TRIAGING','start_min':0,'end_min':1},
              {'personnel_id':'P','unit_id':'U','role':'TRANSPORT_RESERVED','start_min':1,'end_min':2}]
        self.assertEqual(audit_personnel({'staff_timeline':rows},{'U':0})['status'],'PASS')

    def test_corrected_schedule_is_exclusive_and_waits_for_handover(self):
        result,triage=reproduce()
        audit=audit_personnel(result,triage['unit_arrivals_min'])
        self.assertEqual(audit['overlapping_task_pairs'],0)
        assigned=[e for e in result['events'] if e['event']=='PATIENT_ASSIGNED']
        self.assertTrue(assigned)
        self.assertTrue(all(e['time_min']>=10 for e in assigned))
        self.assertEqual(result['command_history'][0]['personnel_id'],'EMS001')
        self.assertEqual(result['command_history'][1]['personnel_id'],'FIRE001')

    def test_tasks_before_arrival_are_flagged(self):
        rows=[{'personnel_id':'P','unit_id':'U','role':'TRIAGING','start_min':0,'end_min':1}]
        result=audit_personnel({'staff_timeline':rows},{'U':2})
        self.assertEqual(result['status'],'FAIL')
        self.assertEqual(len(result['tasks_before_arrival']),1)

    def test_command_crew_cannot_load_before_handover(self):
        result,_=reproduce()
        # PATIENT_ASSIGNED currently lacks ambulance_id. CREW_RESERVED records
        # identify the actual unit and time when its crew is committed to loading.
        self.assertFalse(any(e['event']=='CREW_RESERVED' and e['ambulance_id']=='A001' and e['time_min']<10 for e in result['events']))

    def test_initial_triage_is_exclusive_with_transport(self):
        result,triage=reproduce()
        self.assertEqual(audit_personnel(result,triage['unit_arrivals_min'])['overlapping_task_pairs'],0)

    def test_former_failures_pass_without_expected_failure_wrappers(self):
        for method in ('test_command_crew_cannot_load_before_handover','test_initial_triage_is_exclusive_with_transport'):
            with self.subTest(method=method):
                self.assertFalse(getattr(getattr(AuditTests,method),'__unittest_expecting_failure__',False))
                getattr(AuditTests(method),method)()


if __name__=='__main__':
    unittest.main()
