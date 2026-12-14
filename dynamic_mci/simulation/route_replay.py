"""Route replay: answer get_route from routes Valhalla already computed in saved runs.

Enabled per run by configuration:
    "routing_mode": "REPLAY",
    "route_replay_file": "data/route_cache/camden_yards_valhalla_routes.json"

The cache is built by experiments/build_route_cache.py from published runs' route matrices
and integrated route records. A replayed route is the same Valhalla answer recorded earlier,
so it is only valid when the road network and active closures are the same as when it was
recorded. Replay therefore refuses any request while road closures are active, and refuses
any origin/destination pair that was never recorded. It never falls back to live Valhalla.
"""
import copy
import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
MODES = ('VALHALLA', 'REPLAY')
PROVIDER = 'VALHALLA_REPLAY'

_state = {'routes': None, 'file': None, 'sha256': None}


class RouteReplayError(RuntimeError):
    pass


def key(origin, destination):
    return tuple(round(float(v), 7) for v in (*origin, *destination))


def configure(config):
    """Enable or disable replay for this process from a resolved run configuration."""
    mode = str(config.get('routing_mode', 'VALHALLA')).upper()
    if mode not in MODES:
        raise ValueError('routing_mode must be VALHALLA or REPLAY')
    if mode == 'VALHALLA':
        _state.update(routes=None, file=None, sha256=None)
        return None
    name = config.get('route_replay_file')
    if not name:
        raise ValueError('REPLAY routing requires route_replay_file')
    path = Path(name)
    path = path if path.is_absolute() else BASE / path
    raw = path.read_bytes()
    data = json.loads(raw)
    routes = {}
    for entry in data['routes']:
        k = key(entry['origin'], entry['destination'])
        if k in routes:
            raise ValueError(f'Duplicate replay route {entry["route_id"]}')
        routes[k] = entry
    _state.update(routes=routes, file=str(path), sha256=hashlib.sha256(raw).hexdigest())
    return info()


def enabled():
    return _state['routes'] is not None


def info():
    if not enabled():
        return {'routing_mode': 'VALHALLA'}
    return {'routing_mode': 'REPLAY', 'route_replay_file': _state['file'],
            'route_replay_sha256': _state['sha256'], 'route_replay_pairs': len(_state['routes'])}


def get(origin, destination, explain, exclusions):
    if exclusions:
        raise RouteReplayError('Route replay cannot answer requests while road closures are active')
    entry = _state['routes'].get(key(origin, destination))
    if entry is None:
        raise RouteReplayError(f'No recorded route from {tuple(origin)} to {tuple(destination)}')
    route = {'travel_minutes': float(entry['travel_minutes']),
             'distance_miles': float(entry['distance_miles']),
             'coordinates': copy.deepcopy(entry['coordinates']),
             'routing_provider': entry.get('routing_provider', PROVIDER)}  # derived caches label their own routes
    if not explain:
        return route
    if entry.get('vertex_minutes') is not None:
        route['vertex_minutes'] = list(entry['vertex_minutes'])
    route['why'] = copy.deepcopy(entry['why'])
    return route
