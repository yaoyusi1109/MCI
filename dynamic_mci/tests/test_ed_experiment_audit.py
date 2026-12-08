"""Independent saved-decision audit fixtures; no solver or incident run."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from reporting.ed_experiment_audit import crew_audit,delivery_stats,fair_decision_audit,no_dispatch_tables,outcome_rows

M='MONITORED'
N='NON_MONITORED'
HOSPITALS=[{'hospital_id':'H1'},{'hospital_id':'H2'}]
COMPATIBLE={(t,h) for t in ('RED','YELLOW','GREEN') for h in ('H1','H2')}


def decision(selected='H1',last=None,capacity=None,travel=None,excluded=0,exception=False,aid='A1'):
    capacity=capacity or {'H1':{M:1,N:0},'H2':{M:1,N:0}}
    travel=travel or {'H1':1,'H2':3}
    nearest=min((h for h,c in capacity.items() if c[M]>0),key=travel.get)
    return {'ambulance_id':aid,'selected_patient_id':'P','selected_hospital_id':selected,
        'selected_space_type':M,'hospital_assignment_policy':'FAIR','last_hospital':last,
        'optimizer_input_snapshot':{'P':'RED'},'available_beds_snapshot':deepcopy(capacity),
        'outbound_travel_snapshot':travel.copy(),'fair_pairs_excluded':excluded,
        'fair_repeat_exception':exception,'fair_pre_policy_nearest_hospital_id':nearest,
        'fair_nearest_feasible_outbound_min':travel[nearest],
        'selected_outbound_travel_min':travel[selected],
        'fair_additional_outbound_travel_min':travel[selected]-travel[nearest],
        'fair_assignment_affected':selected!=nearest,
        'fair_destination_affected_for_selected_patient':selected!=nearest,
        'fair_normal_snapshot_patient_id':'P','fair_normal_snapshot_hospital_id':nearest,
        'fair_normal_snapshot_space_type':M}


class FairSavedDecisionAuditTests(unittest.TestCase):
    def audit(self,rows):return fair_decision_audit(rows,HOSPITALS,COMPATIBLE)

    def test_wrong_space_alternative_allows_repeat_across_ambulances(self):
        capacity={'H1':{M:1,N:0},'H2':{M:0,N:99}}
        rows=[decision(capacity=capacity),decision(last='H1',capacity=capacity,exception=True,aid='A2')]
        summary,_,checks=self.audit(rows)
        self.assertTrue(all(checks.values()),checks)
        self.assertEqual(summary['consecutive_assignment_exceptions'],1)
        self.assertEqual(summary['assignments_affected_by_fair'],0)

    def test_diversion_metrics_are_local_to_selected_patient(self):
        rows=[decision(),decision(selected='H2',last='H1',excluded=1,aid='A2')]
        summary,_,checks=self.audit(rows)
        self.assertTrue(all(checks.values()),checks)
        self.assertEqual(summary['assignments_affected_by_fair'],1)
        self.assertEqual(summary['additional_outbound_travel_min'],2)
        self.assertEqual(summary['candidate_assignment_variables_excluded'],1)

    def test_equal_time_diversion_is_affected_without_additional_travel(self):
        rows=[decision(),decision(selected='H2',last='H1',travel={'H1':1,'H2':1},excluded=1)]
        summary,_,checks=self.audit(rows)
        self.assertTrue(all(checks.values()),checks)
        self.assertEqual(summary['assignments_affected_by_fair'],1)
        self.assertEqual(summary['additional_outbound_travel_min'],0)

    def test_unjustified_repeat_is_rejected(self):
        rows=[decision(),decision(last='H1',excluded=1,exception=True)]
        _,_,checks=self.audit(rows)
        self.assertFalse(checks['fair_patient_specific_exception'])

    def test_fleet_history_is_not_reset_by_different_ambulance(self):
        rows=[decision(),decision(selected='H2',last=None,excluded=1,aid='A2')]
        _,_,checks=self.audit(rows)
        self.assertFalse(checks['fleet_wide_committed_history'])

    def test_reported_penalty_tampering_is_detected(self):
        rows=[decision(),decision(selected='H2',last='H1',excluded=1)]
        rows[1]['fair_additional_outbound_travel_min']=0
        _,_,checks=self.audit(rows)
        self.assertFalse(checks['fair_travel_metrics_reconcile'])


class OutcomeSavedRunAuditTests(unittest.TestCase):
    def test_coalesced_samples_are_not_reported_as_continuous_duration(self):
        result={'no_dispatch_checks':[{'time_min':3,'blocked_patient_count':1}],
            'no_dispatch_observations':[{'patient_id':'P','first_seen_min':3,'last_seen_min':30,
                'observation_count':2,'reasons':['MONITORED_CAPACITY']}]}
        tables=no_dispatch_tables(result)
        row=tables['ed_no_dispatch_observations.csv'][0]
        self.assertEqual(row['observation_count'],2)
        self.assertIn('not a continuous',row['observation_semantics'])
        self.assertNotIn('duration_min',row)
        self.assertNotIn('observation_semantics',result['no_dispatch_observations'][0])

    def test_capacity_unserved_does_not_become_expectant(self):
        patients=[{'initial':'GREEN','true':'YELLOW','observed':'GREEN','disposition':'AWAITING',
                   'status':'AWAITING','arrival':None}]
        stats={r['initial_triage']:r for r in delivery_stats(patients)}
        self.assertEqual(stats['GREEN']['remaining_unserved_or_in_transport'],1)
        self.assertEqual(stats['GREEN']['expectant'],0)
        self.assertIsNone(stats['GREEN']['mean_delivery_min'])
        self.assertEqual(outcome_rows(patients)[0]['final_true_triage'],'YELLOW')
        self.assertEqual(outcome_rows(patients)[0]['final_observed_triage'],'GREEN')

    def test_delivery_statistics_use_initial_category(self):
        patients=[{'initial':'GREEN','true':'RED','observed':'YELLOW','disposition':'DELIVERED',
                   'status':'DELIVERED','arrival':100},
                  {'initial':'GREEN','true':'GREEN','observed':'GREEN','disposition':'DELIVERED',
                   'status':'DELIVERED','arrival':200}]
        stats={r['initial_triage']:r for r in delivery_stats(patients)}
        self.assertEqual(stats['GREEN']['mean_delivery_min'],150)
        self.assertEqual(stats['GREEN']['median_delivery_min'],150)
        self.assertEqual(stats['GREEN']['maximum_delivery_min'],200)
        self.assertEqual(sum(row['patients'] for row in outcome_rows(patients)),2)


class CrewSavedRunAuditTests(unittest.TestCase):
    def fixture(self):
        people=[{'personnel_id':p,'unit_id':'A1'} for p in ('E1','E2')]
        events=[];timeline=[]
        for patient,start,end in (('P1',10,20),('P2',20,30)):
            events.append({'event':'PATIENT_ASSIGNED','ambulance_id':'A1','patient_id':patient,'time_min':start})
            events.append({'event':'AMBULANCE_RETURNED','ambulance_id':'A1','time_min':end})
            for person in ('E1','E2'):
                events.append({'event':'CREW_RESERVED','ambulance_id':'A1','patient_id':patient,
                               'personnel_id':person,'time_min':start})
                for phase,a,b in (('LOADING',start,start+2),('TO_HOSPITAL',start+2,start+4),
                                  ('TURNOVER',start+4,start+8),('RETURN',start+8,end)):
                    timeline.append({'personnel_id':person,'patient_id':patient,'role':'TRANSPORT_RESERVED',
                                     'phase':phase,'start_min':a,'end_min':b})
        return {'events':events,'staff_timeline':timeline},people

    def test_return_and_reassignment_at_same_time_use_next_trip_return(self):
        result,people=self.fixture()
        checks=crew_audit(result,people,40,2,4)
        self.assertTrue(all(checks.values()),checks)

    def test_missing_phase_is_detected(self):
        result,people=self.fixture()
        result['staff_timeline']=[r for r in result['staff_timeline'] if not (
            r['personnel_id']=='E1' and r['patient_id']=='P2' and r['phase']=='RETURN')]
        checks=crew_audit(result,people,40,2,4)
        self.assertFalse(checks['complete_crews_throughout_transport_cycles'])


if __name__=='__main__':unittest.main()
