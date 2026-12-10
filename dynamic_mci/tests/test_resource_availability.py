"""Approved resource counts, prefix scaling and one-time initial travel accounting."""
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from simulation.resource_response import initial_response
from simulation.run_config import load_config,select_inventory

SCENARIO=Path(__file__).resolve().parents[1]/'data/scenarios/camden_yards_dynamic'


class ResourceAvailabilityTests(unittest.TestCase):
    def test_time_zero_standby_does_not_call_router(self):
        router=Mock(side_effect=AssertionError('Identical-coordinate routing must be bypassed'))
        unit={'unit_id':'EVENT','unit_type':'AMBULANCE','station_id':'CCP','prepositioned':'TRUE','request_min':0,'mobilization_delay_min':0}
        r=initial_response(unit,{},(1,2),{},router,lambda s:(1,2))
        self.assertEqual((r['dispatch_min'],r['travel_minutes'],r['arrival_min']),(0,0,0))
        router.assert_not_called()

    def test_mobilization_override_does_not_add_old_dispatch_or_travel_twice(self):
        unit={'unit_id':'PRIVATE','unit_type':'AMBULANCE','station_id':'S','resource_category':'PRIVATE_DEPOT',
              'request_min':0,'mobilization_delay_min':15,'dispatch_min':15}
        route={'travel_minutes':5,'distance_miles':1,'coordinates':[[0,0],[1,2]]}
        r=initial_response(unit,{},(1,2),{'resource_mobilization_delays_min':{'PRIVATE_DEPOT':20}},lambda *a,**kw:route,lambda s:(0,0))
        self.assertEqual((r['mobilization_delay_min'],r['dispatch_min'],r['arrival_min']),(20,20,25))

    def test_scaling_includes_standby_and_reports_composition(self):
        config=load_config(SCENARIO)
        for n,expected in [(2,{'EVENT_STANDBY':2}),(8,{'EVENT_STANDBY':2,'MUNICIPAL_EMS':6}),
                           (14,{'EVENT_STANDBY':2,'MUNICIPAL_EMS':12}),
                           (49,{'EVENT_STANDBY':2,'MUNICIPAL_EMS':12,'HOSPITAL_STAGED_PRIVATE':28,'PRIVATE_DEPOT':7})]:
            selected,meta=select_inventory(SCENARIO,{**config,'ambulance_count':n})
            self.assertEqual(len(selected['ambulances.csv']),n)
            self.assertEqual(meta['ambulances_by_category'],expected)
            self.assertEqual(len(selected['ems_personnel.csv']),2*n+12)
        with self.assertRaises(ValueError):select_inventory(SCENARIO,{**config,'ambulance_count':1})

    def test_dedicated_standby_composition_control_does_not_increase_requested_total(self):
        config=load_config(SCENARIO)
        selected,meta=select_inventory(SCENARIO,{**config,'ambulance_count':8,'prepositioned_ambulance_count':0})
        self.assertEqual(len(selected['ambulances.csv']),8)
        self.assertEqual(meta['prepositioned_ambulances_selected'],0)
        self.assertEqual(meta['ambulances_eligible_after_composition_filter'],47)


if __name__=='__main__':unittest.main()
