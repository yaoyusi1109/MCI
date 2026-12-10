"""Small mocked operational acceptance; no Valhalla/Gurobi scenario execution."""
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
from simulation.treatment_spaces import *
from simulation.run_config import read_rows
from reporting.integrated_report import generate
from openpyxl import load_workbook

BASE=Path(__file__).resolve().parents[1]


def write(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)


class TypedSchedulerTests(unittest.TestCase):
    def fixture_run(self,directory,route_failure=False,timed_closures=None):
        scenario=Path(directory)/'typed_unit_fixture';shutil.copytree(BASE/'data/scenarios/camden_yards_dynamic',scenario)
        config=json.loads((scenario/'config.json').read_text());config.update(patient_count=20,capacity_method=ED,mci_availability_fraction=1.0)
        (scenario/'config.json').write_text(json.dumps(config))
        hospitals=read_rows(scenario/'hospitals.csv')
        for h in hospitals:
            m=int(h['trauma_level'] in ('PARC','I','II'));n=int(h['trauma_level']!='PARC')
            h.update(ed_monitored_spaces=m,ed_non_monitored_spaces=n,ed_total_treatment_spaces=m+n,
                available_monitored_beds=m,available_non_monitored_beds=n,available_beds=m+n,
                capacity_method=ED,mci_availability_fraction=1,capacity_scope_status='VERIFIED',
                receiving_service_type='DEDICATED_TRAUMA' if h['trauma_level']=='PARC' else 'GENERAL_ED',
                ed_capacity_source='SYNTHETIC_UNIT_FIXTURE_ONLY',ed_capacity_reference_date='2024-06-01',
                ed_capacity_definition='Unit fixture only',capacity_provenance='Not installed research data')
        write(scenario/'hospitals.csv',hospitals);write(scenario/'hospital_compatibility.csv',compatibility_rows(hospitals))
        pickup=tuple(float(read_rows(scenario/'incidents.csv')[0][k]) for k in ('pickup_latitude','pickup_longitude'))
        destination=tuple(float(hospitals[1][k]) for k in ('latitude','longitude'))
        def route(origin,dest,**kw):
            if route_failure and tuple(origin)==pickup and tuple(dest)==destination:raise ConnectionError('Unit fixture blocked route')
            return {'travel_minutes':1,'distance_miles':.1,'coordinates':[list(origin),list(dest)],'vertex_minutes':[0,1]}
        def dispatch(patients,capacity,compatible,travel,aid,**kw):
            choices,blocked=feasible_assignments(patients,capacity,compatible,travel)
            self.assertTrue(choices,'An empty ED feasible set must not invoke the optimizer')
            choices.sort(key=lambda c:(-{'RED':3,'YELLOW':2,'GREEN':1}[c[0]['observed']],c[0]['id'],c[1]))
            info={'optimizer_status':'TEST_STUB' if choices else 'NO_FEASIBLE_PAIR','blocked_patients':blocked,
                  'decision_time_min':kw['decision_time_min'],'ambulance_id':aid}
            if not choices:return None,info
            p,h,s=choices[0]
            return {'patient_id':p['id'],'hospital_id':h,'space_type':s,'ambulance_id':aid},info
        with patch.object(scheduler,'get_route',side_effect=route),patch.object(scheduler,'choose_dispatch',side_effect=dispatch),patch.object(scheduler.road_events,'add_closure'),contextlib.redirect_stdout(io.StringIO()):
            return scheduler.run(scenario,horizon=30,save=False,timed_closures=timed_closures)

    def test_typed_reservations_hold_command_personnel_and_blocked_outcomes(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=self.fixture_run(tmp)
            self.assertEqual(r['summary']['validation']['status'],'PASS')
            self.assertEqual(r['personnel_validation']['status'],'PASS')
            self.assertEqual(r['command_history'][0]['time_min'],0)
            self.assertTrue(r['command_history'][1]['unit_id'].startswith('F'))
            self.assertTrue(r['summary']['green_hold_releases'])
            self.assertTrue(r['unserved_patients_at_horizon'])
            self.assertTrue(all(p['clinical_disposition']=='PENDING' for p in r['unserved_patients_at_horizon']))
            self.assertTrue(r['no_dispatch_checks'])
            self.assertTrue(all(d['optimizer_status']!='NO_FEASIBLE_PAIR' for d in r['optimizer_decisions']))
            self.assertEqual(len(r['optimizer_patient_registry_history']),len(r['optimizer_decisions']))
            self.assertTrue(all(a['space_type'] in SPACES for a in r['assignments']))
            self.assertTrue(all(h['initial']==h['available']+h['reserved']+h['occupied'] for h in r['hospital_capacity_by_space_final']))
            report=Path(tmp)/'report';report.mkdir();generate(report,r)
            w=load_workbook(report/'MCI_Dynamic_Results.xlsx',read_only=True)
            self.assertIn('Capacity by Space',w.sheetnames);self.assertIn('Unserved Patients',w.sheetnames);w.close()
            self.assertTrue((report/'space_capacity_timeline.csv').is_file())

    def test_no_dispatch_evidence_records_samples_without_duplicate_registries(self):
        with tempfile.TemporaryDirectory() as tmp:r=self.fixture_run(tmp)
        checks=r['no_dispatch_checks'];observations=r['no_dispatch_observations']
        self.assertTrue(checks);self.assertTrue(observations)
        self.assertIn('not continuous',r['no_dispatch_observation_semantics'])
        for check in checks:
            self.assertEqual(check['eligible_patient_count'],check['blocked_patient_count'])
            self.assertFalse({'patients','patient_registry','optimizer_input_snapshot','available_beds_snapshot'}&set(check))
        self.assertTrue(any(row['observation_count']>1 for row in observations))
        for row in observations:
            self.assertGreater(row['observation_count'],0)
            self.assertLessEqual(row['first_seen_min'],row['last_seen_min'])
            self.assertTrue(any(check['time_min']==row['first_seen_min'] for check in checks))
            self.assertTrue(any(check['time_min']==row['last_seen_min'] for check in checks))
            self.assertFalse({'patients','patient_registry','blocked_duration_min','continuous_duration_min'}&set(row))
        # The check table retains individual observed opportunities. Per-patient
        # first/last/count summaries do not represent continuous blocked minutes.
        self.assertGreater(len(checks),0)
        self.assertEqual(len(r['optimizer_patient_registry_history']),len(r['optimizer_decisions']))

    def test_unavailable_initial_hospital_route_is_reported_not_forced(self):
        with tempfile.TemporaryDirectory() as tmp:r=self.fixture_run(tmp,True)
        self.assertTrue(any(e['event']=='HOSPITAL_ROUTE_UNAVAILABLE' and e['hospital_id']=='H002' for e in r['events']))
        self.assertTrue(any('ROUTE_AVAILABILITY' in p['reasons'] for p in r['unserved_capacity_reasons_at_horizon']))
        self.assertFalse(any(a['hospital_id']=='H002' for a in r['assignments']))

    def test_route_refresh_handles_previously_unavailable_ed_route(self):
        closure={'id':'UNIT_ROAD','road':'Unit fixture','at_min':5,'exclude_locations':[{'lat':0,'lon':0}]}
        with tempfile.TemporaryDirectory() as tmp:r=self.fixture_run(tmp,True,[closure])
        self.assertEqual(r['summary']['validation']['status'],'PASS')
        self.assertTrue(any(e['event']=='HOSPITAL_ROUTE_UNAVAILABLE' and e['time_min']>0 for e in r['events']))


if __name__=='__main__':unittest.main()
