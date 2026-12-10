"""External route information; never used as an optimizer input."""
import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from simulation.engine import get_route, get_station_location, get_hospital_location
from simulation.road_events import current_exclusions


def _atomic(path, writer):
    temp = path.with_name(path.name + '.' + uuid4().hex + '.tmp')
    try:
        with temp.open('w', encoding='utf-8', newline='') as f:
            writer(f)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def publish_routes(directory, stations, hospitals, pickup, *, version=0,
                   simulation_time_min=0.0, reason='INITIAL'):
    directory = Path(directory)
    history = directory / 'history'
    history.mkdir(parents=True, exist_ok=True)
    records = []
    def add(kind, origin_id, destination_id, origin_fn, destination_fn):
        rec = dict(route_id=f'{kind}:{origin_id}:{destination_id}',
                   route_type=kind, origin_id=origin_id, destination_id=destination_id,
                   routing_provider='valhalla', matrix_version=version,
                   simulation_time_min=simulation_time_min, update_reason=reason,
                   origin_lat=None, origin_lon=None, destination_lat=None,
                   destination_lon=None, travel_minutes=None, distance_miles=None,
                   coordinates=[], status='ERROR', error=None)
        try:
            origin, destination = origin_fn(), destination_fn()
            rec.update(origin_lat=origin[0], origin_lon=origin[1],
                       destination_lat=destination[0], destination_lon=destination[1])
            if tuple(origin)==tuple(destination):
                route={'travel_minutes':0.0,'distance_miles':0.0,'coordinates':[list(origin),list(destination)]}
                rec['routing_provider']='EXACT_ZERO_DISTANCE'
            else:
                route = get_route(origin, destination)
                rec['routing_provider']=route.get('routing_provider','valhalla')
            for key in ('travel_minutes', 'distance_miles'):
                if not math.isfinite(float(route[key])) or float(route[key]) < 0:
                    raise ValueError(f'Invalid {key}')
            if not route['coordinates']:
                raise ValueError('Missing route geometry')
            rec.update(travel_minutes=route['travel_minutes'],
                       distance_miles=route['distance_miles'],
                       coordinates=route['coordinates'], status='OK')
        except Exception as exc:
            rec['error'] = f'{type(exc).__name__}: {exc}'
        rec['calculated_at_utc'] = datetime.now(timezone.utc).isoformat()
        records.append(rec)
    for sid, station in sorted(stations.items()):
        add('STATION_TO_MCI', sid, 'MCI', lambda: get_station_location(station), lambda: pickup)
    for hospital in sorted(hospitals, key=lambda h: h['hospital_id']):
        hid = hospital['hospital_id']
        add('MCI_TO_HOSPITAL', 'MCI', hid, lambda: pickup, lambda: get_hospital_location(hospital))
        add('HOSPITAL_TO_MCI', hid, 'MCI', lambda: get_hospital_location(hospital), lambda: pickup)
    payload = dict(schema_version=1, matrix_version=version, simulation_time_min=simulation_time_min,
                   update_reason=reason, published_at_utc=datetime.now(timezone.utc).isoformat(),
                   active_exclusions=current_exclusions(), route_count=len(records),
                   successful_routes=sum(r['status']=='OK' for r in records), routes=records)
    def write_json(f):
        json.dump(payload, f, indent=2, allow_nan=False)
    fields = [k for k in records[0] if k != 'coordinates'] if records else ['route_id']
    def write_csv(f):
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader(); w.writerows(records)
    _atomic(history / f'route_matrix_v{version:03d}.json', write_json)
    _atomic(directory / 'route_matrix_current.csv', write_csv)
    _atomic(directory / 'route_matrix_current.json', write_json)
    print(f'Route information v{version}: {payload["successful_routes"]}/{len(records)} successful')
    return payload
