import json
import unittest
from pathlib import Path

from simulation import route_replay
from simulation.engine import get_route
from simulation.road_events import use_closures

BASE = Path(__file__).resolve().parents[1]
CACHE = 'data/route_cache/camden_yards_valhalla_routes.json'


class RouteReplayTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((BASE / CACHE).read_text(encoding='utf-8'))
        route_replay.configure({'routing_mode': 'REPLAY', 'route_replay_file': CACHE})

    def tearDown(self):
        route_replay.configure({'routing_mode': 'VALHALLA'})

    def test_every_recorded_pair_replays_exactly(self):
        for entry in self.data['routes']:
            route = get_route(tuple(entry['origin']), tuple(entry['destination']), explain=True)
            self.assertEqual(route['travel_minutes'], entry['travel_minutes'])
            self.assertEqual(route['distance_miles'], entry['distance_miles'])
            self.assertEqual(route['coordinates'], entry['coordinates'])
            self.assertEqual(len(route['vertex_minutes']), len(route['coordinates']))
            self.assertEqual(route['routing_provider'], route_replay.PROVIDER)
            self.assertIn('why', route)

    def test_plain_request_has_no_explanation(self):
        entry = self.data['routes'][0]
        route = get_route(tuple(entry['origin']), tuple(entry['destination']))
        self.assertNotIn('why', route)
        self.assertNotIn('vertex_minutes', route)

    def test_synthetic_distance_profile_is_labelled_and_scaled(self):
        route_replay.configure({'routing_mode': 'REPLAY',
                                'route_replay_file': 'data/route_cache/simulate_distance_edge/stretched.json'})
        synthetic = json.loads((BASE / 'data/route_cache/simulate_distance_edge/stretched.json').read_text(encoding='utf-8'))
        by_id = {e['route_id']: e for e in self.data['routes']}
        scaled = set(synthetic['synthetic_profile']['scaled_route_ids'])
        self.assertEqual(len(scaled), 28)
        for entry in synthetic['routes']:
            route = get_route(tuple(entry['origin']), tuple(entry['destination']))
            if entry['route_id'] in scaled:
                self.assertEqual(route['routing_provider'], 'SYNTHETIC_SCALED_REPLAY')
                self.assertAlmostEqual(route['travel_minutes'], 6 * by_id[entry['route_id']]['travel_minutes'])
            else:
                self.assertEqual(route['routing_provider'], route_replay.PROVIDER)
                self.assertEqual(route['travel_minutes'], by_id[entry['route_id']]['travel_minutes'])

    def test_unrecorded_pair_is_refused(self):
        with self.assertRaises(route_replay.RouteReplayError):
            get_route((39.0, -76.0), (39.1, -76.1))

    def test_active_closure_is_refused(self):
        entry = self.data['routes'][0]
        closure = {'id': 'T1', 'exclude_locations': [{'lat': 39.28, 'lon': -76.62}]}
        with use_closures([closure]):
            with self.assertRaises(route_replay.RouteReplayError):
                get_route(tuple(entry['origin']), tuple(entry['destination']))

    def test_valhalla_mode_disables_replay(self):
        route_replay.configure({'routing_mode': 'VALHALLA'})
        self.assertFalse(route_replay.enabled())

    def test_invalid_mode_rejected(self):
        with self.assertRaises(ValueError):
            route_replay.configure({'routing_mode': 'CACHE'})
        with self.assertRaises(ValueError):
            route_replay.configure({'routing_mode': 'REPLAY'})


if __name__ == '__main__':
    unittest.main()
