"""Build the route-replay cache from routes Valhalla computed in saved runs.

No Valhalla call is made. Sources are read-only:
- routing/route_matrix_current.json: origin/destination coordinates, travel time, distance and
  geometry for every station-to-CCP and CCP-hospital pair of that run;
- integrated_results.json: the explained routes the simulation actually used (station-to-CCP per
  unit, CCP-to-hospital and hospital-to-CCP per trip), which add per-vertex timing and the
  route explanation.

Only runs with no active road closures and the same CCP pickup are used. Every recorded copy of a
pair must agree exactly on travel time, distance and geometry, or the build fails. Pairs with no
explained record get per-vertex timing interpolated by segment length and a placeholder
explanation, both labelled in the cache.

Run from dynamic_mci:
    python -B -m experiments.build_route_cache [--output PATH] [RUN_DIR ...]
"""
import argparse
import csv
import glob
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = BASE / 'data/route_cache/camden_yards_valhalla_routes.json'
DEFAULT_RUNS = [
    'results/expanded_300_fair_ed_capacity/integrated_20261208_040408_0d09b73c',
    'results/expanded_300_normal_baseline/integrated_20261208_023023_ab90e7ce',
    'results/expanded_resource_acceptance/integrated_20261208_021552_c86e5838',
]
ROUTE_KEYS = ('travel_minutes', 'distance_miles', 'coordinates')


def k(lat_o, lon_o, lat_d, lon_d):
    return tuple(round(float(v), 7) for v in (lat_o, lon_o, lat_d, lon_d))


def rows(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def segment_m(a, b):
    lat = math.radians((a[0] + b[0]) / 2)
    return math.hypot((b[0] - a[0]) * 110570.0, (b[1] - a[1]) * 111320.0 * math.cos(lat))


def interpolate(coordinates, minutes):
    seg = [segment_m(a, b) for a, b in zip(coordinates, coordinates[1:])]
    total = sum(seg)
    out = [0.0]
    for length in seg:
        out.append(out[-1] + (minutes * length / total if total else 0.0))
    return [round(v, 4) for v in out]


def same(a, b):
    return (abs(float(a['travel_minutes']) - float(b['travel_minutes'])) < 1e-9
            and abs(float(a['distance_miles']) - float(b['distance_miles'])) < 1e-9
            and [[round(x, 7) for x in p] for p in a['coordinates']]
            == [[round(x, 7) for x in p] for p in b['coordinates']])


def build(run_dirs):
    entries, sources, pickup = {}, [], None
    for run in run_dirs:
        run = Path(run)
        run = run if run.is_absolute() else BASE / run
        matrix_path = run / 'routing/route_matrix_current.json'
        result_path = run / 'integrated_results.json'
        matrix = json.loads(matrix_path.read_text(encoding='utf-8'))
        if matrix.get('active_exclusions'):
            raise ValueError(f'{run.name}: route matrix was computed with road closures')
        result = json.loads(result_path.read_text(encoding='utf-8'))
        sources.append({'run_id': run.name, 'path': str(run.relative_to(BASE)),
                        'route_matrix_sha256': hashlib.sha256(matrix_path.read_bytes()).hexdigest(),
                        'integrated_results_sha256': hashlib.sha256(result_path.read_bytes()).hexdigest()})
        by_id = {}
        for r in matrix['routes']:
            if r['status'] != 'OK':
                continue
            if r['destination_id'] == 'MCI':
                p = (round(float(r['destination_lat']), 7), round(float(r['destination_lon']), 7))
                if pickup not in (None, p):
                    raise ValueError(f'{run.name}: different CCP pickup')
                pickup = p
            by_id[(r['route_type'], r['origin_id'], r['destination_id'])] = r
            if r['routing_provider'] == 'EXACT_ZERO_DISTANCE':
                continue
            key = k(r['origin_lat'], r['origin_lon'], r['destination_lat'], r['destination_lon'])
            route = {x: r[x] for x in ROUTE_KEYS}
            if key in entries:
                if not same(entries[key], route):
                    raise ValueError(f'{run.name}: {r["route_id"]} differs from an earlier recording')
                entries[key]['matrix_sources'].append(run.name)
            else:
                entries[key] = {'route_id': r['route_id'], 'route_type': r['route_type'],
                                'origin_id': r['origin_id'], 'destination_id': r['destination_id'],
                                'origin': [float(r['origin_lat']), float(r['origin_lon'])],
                                'destination': [float(r['destination_lat']), float(r['destination_lon'])],
                                **route, 'vertex_minutes': None, 'why': None,
                                'explanation_source': None, 'matrix_sources': [run.name]}
        # Map explained route records onto matrix pairs.
        snapshot = run / 'scenario_snapshot'
        station_of = {u['unit_id']: u['station_id'] for u in rows(snapshot / 'response_units.csv')}
        station_of.update({a['ambulance_id']: a['station_id'] for a in rows(snapshot / 'ambulances.csv')})
        explained = list(result.get('routes', []))
        explained += (result.get('triage_results') or {}).get('routes', [])
        for rec in explained:
            if rec.get('routing_provider') == 'PREPOSITIONED_ZERO_TRAVEL' or 'why' not in rec:
                continue
            purpose = rec['purpose']
            if purpose == 'STATION_TO_MCI':
                unit = rec.get('ambulance_id') or rec.get('unit_id')
                ident = (purpose, station_of[unit], 'MCI')
            elif purpose == 'MCI_TO_HOSPITAL':
                ident = (purpose, 'MCI', rec['hospital_id'])
            elif purpose == 'HOSPITAL_TO_MCI':
                ident = (purpose, rec['hospital_id'], 'MCI')
            else:
                continue
            m = by_id.get(ident)
            if m is None or m['routing_provider'] == 'EXACT_ZERO_DISTANCE':
                continue
            entry = entries[k(m['origin_lat'], m['origin_lon'], m['destination_lat'], m['destination_lon'])]
            if not same(entry, rec):
                raise ValueError(f'{run.name}: explained {ident} differs from the route matrix')
            vm = rec.get('vertex_minutes')
            if vm is not None and len(vm) != len(rec['coordinates']):
                vm = None
            if entry['why'] is None:
                entry.update(vertex_minutes=vm, why=rec['why'], explanation_source=run.name)
    interpolated = 0
    for e in entries.values():
        if e['vertex_minutes'] is None:
            e['vertex_minutes'] = interpolate(e['coordinates'], float(e['travel_minutes']))
            e['vertex_minutes_interpolated'] = True
            interpolated += 1
        else:
            e['vertex_minutes_interpolated'] = False
        if e['why'] is None:
            e['why'] = {'rule': 'lowest-cost route on the road network (Valhalla car costing: driving time '
                                'plus penalties for turns, signals and minor roads)',
                        'via': [], 'alternative': None, 'avoided_closures': [], 'unobstructed_minutes': None,
                        'replay_note': 'Explanation not recorded for this pair; travel time, distance and '
                                       'geometry are the recorded Valhalla values'}
    routes = sorted(entries.values(), key=lambda e: e['route_id'])
    return {'schema_version': 1,
            'built_at_utc': datetime.now(timezone.utc).isoformat(),
            'description': 'Valhalla routes recorded by saved runs, for routing_mode REPLAY. Valid only '
                           'for the same road network with no road closures.',
            'pickup': list(pickup),
            'sources': sources,
            'route_count': len(routes),
            'explained_routes': sum(e['explanation_source'] is not None for e in routes),
            'vertex_minutes_interpolated_routes': interpolated,
            'routes': routes}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('runs', nargs='*', default=DEFAULT_RUNS)
    parser.add_argument('--output', default=str(DEFAULT_OUTPUT))
    args = parser.parse_args()
    cache = build(args.runs)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(cache, indent=1), encoding='utf-8')
    print(json.dumps({k: cache[k] for k in ('route_count', 'explained_routes',
                                            'vertex_minutes_interpolated_routes')}), '->', out)


if __name__ == '__main__':
    main()
