"""Build simulate_camden_yards_distance_edge: the active scenario with synthetic hospital travel times.

Purpose: test the model on edge cases of hospital distance (very short, very long, all equal,
order reversed, trauma centres far) that the real Baltimore geography does not produce.

What is copied, unchanged: every input file of camden_yards_dynamic (300 saved patients and
seed-42 stage draws, 49 ambulances, three fire/EMS units, 110 personnel, 14 hospitals, stations,
ED spaces). Only config.json differs: it selects routing_mode REPLAY with the 'real' profile.

What is synthetic: the route files under data/route_cache/simulate_distance_edge/. Each is a copy of the
recorded Valhalla cache in which every leg between a hospital and the MCI is multiplied by a
per-hospital factor:
- MCI_TO_HOSPITAL (patient transport), and
- the hospital site to MCI leg. The scheduler uses it for the ambulance's return trip and, because
  hospital-staged private units are stationed at the hospital site (S_HOSP_Hxxx), for their
  first response too. Moving a hospital therefore also moves the two units staged there.
Travel minutes, per-vertex minutes, distance and the explanation's alternative minutes are scaled;
the drawn road geometry stays the recorded path (illustration only). Municipal, depot and MedStar
station legs are not changed. Each scaled route carries routing_provider SYNTHETIC_SCALED_REPLAY,
so reports never present it as a Valhalla answer.

Profiles (factor per hospital; outbound real minutes in brackets):
- real        x1 everywhere (control; identical times to the recorded cache)
- compressed  x0.1: every hospital 0.4-3.1 min away, mostly shorter than the 0.75-min clock step
- stretched   x6: 25-185 min away (a remote incident)
- equal       every hospital exactly 15.0 min outbound (and 15.0 back): travel never breaks a tie
- inverted    the nearest hospital takes the farthest one's outbound time and vice versa (rank mirror)
- trauma_far  only the four RED/YELLOW-eligible services (H001, H002, H003, H006) x6; GREEN-only
              hospitals keep real times

From dynamic_mci: python -B -m experiments.build_distance_edge
"""
from datetime import datetime, timezone
import copy
import hashlib
import json
from pathlib import Path
import shutil

BASE = Path(__file__).resolve().parents[1]
SOURCE = BASE / 'data/scenarios/camden_yards_dynamic'
TARGET = BASE / 'data/scenarios/simulate_camden_yards_distance_edge'
CACHE = BASE / 'data/route_cache/camden_yards_valhalla_routes.json'
ROUTES = BASE / 'data/route_cache/simulate_distance_edge'
PROVIDER = 'SYNTHETIC_SCALED_REPLAY'
TRAUMA = ('H001', 'H002', 'H003', 'H006')
EQUAL_MIN = 15.0
PROFILES = ('real', 'compressed', 'stretched', 'equal', 'inverted', 'trauma_far')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def outbound(routes):
    return {e['destination_id']: float(e['travel_minutes']) for e in routes if e['route_type'] == 'MCI_TO_HOSPITAL'}


def legs(routes):
    """Per hospital: (outbound entry, hospital-site-to-MCI entry). The return leg is matched by
    coordinates: the scheduler requests it from the same hospital point as the outbound leg."""
    out = {e['destination_id']: e for e in routes if e['route_type'] == 'MCI_TO_HOSPITAL'}
    by_origin = {tuple(e['origin']): e for e in routes if e['route_type'] == 'STATION_TO_MCI'}
    pairs = {}
    for hid, e in out.items():
        back = by_origin.get(tuple(e['destination']))
        assert back is not None and back['origin_id'] == f'S_HOSP_{hid}', hid
        pairs[hid] = (e, back)
    return pairs


def factors(profile, real):
    """Factor applied to both legs of each hospital (the outbound target / real outbound)."""
    if profile == 'real':
        return {h: 1.0 for h in real}
    if profile == 'compressed':
        return {h: 0.1 for h in real}
    if profile == 'stretched':
        return {h: 6.0 for h in real}
    if profile == 'equal':
        return {h: EQUAL_MIN / m for h, m in real.items()}
    if profile == 'inverted':
        order = sorted(real, key=lambda h: (real[h], h))
        mirror = dict(zip(order, reversed(order)))
        return {h: real[mirror[h]] / real[h] for h in real}
    if profile == 'trauma_far':
        return {h: 6.0 if h in TRAUMA else 1.0 for h in real}
    raise ValueError(profile)


def scaled(entry, factor, profile):
    e = copy.deepcopy(entry)
    e['travel_minutes'] = float(entry['travel_minutes']) * factor
    e['distance_miles'] = float(entry['distance_miles']) * factor
    if e.get('vertex_minutes') is not None:
        e['vertex_minutes'] = [float(v) * factor for v in entry['vertex_minutes']]
    why = e.get('why') or {}
    alt = why.get('alternative')
    if isinstance(alt, dict):
        for k in ('minutes', 'extra_min'):
            if isinstance(alt.get(k), (int, float)):
                alt[k] = alt[k] * factor
    why['synthetic_time_factor'] = factor
    why['synthetic_profile'] = profile
    why['synthetic_note'] = ('Recorded Valhalla route with time and distance scaled for an edge-case '
                             'experiment; the geometry is the original road path.')
    e['why'] = why
    e['routing_provider'] = PROVIDER
    e['synthetic_time_factor'] = factor
    return e


def build_profile(data, profile):
    real = outbound(data['routes'])
    f = factors(profile, real)
    pairs = legs(data['routes'])
    replace = {}
    for hid, (out, back) in pairs.items():
        if f[hid] != 1.0:
            replace[out['route_id']] = scaled(out, f[hid], profile)
            replace[back['route_id']] = scaled(back, f[hid], profile)
    new = copy.deepcopy(data)
    new['routes'] = [replace.get(e['route_id'], e) for e in data['routes']]
    new['description'] = (f'Distance edge-case profile "{profile}": recorded Valhalla routes with every '
                          'hospital-to-MCI leg (both directions) multiplied by a per-hospital factor. '
                          'Synthetic; not a Valhalla answer. Built by experiments/build_distance_edge.py.')
    new['synthetic_profile'] = {'profile': profile, 'source_cache': CACHE.relative_to(BASE).as_posix(),
                                'source_cache_sha256': sha(CACHE), 'factor_by_hospital': f,
                                'outbound_minutes': {h: real[h] * f[h] for h in sorted(real)},
                                'return_minutes': {h: float(pairs[h][1]['travel_minutes']) * f[h] for h in sorted(real)},
                                'scaled_route_ids': sorted(replace)}
    return new, f, real


def main():
    data = json.loads(CACHE.read_text(encoding='utf-8'))
    ROUTES.mkdir(parents=True, exist_ok=True)
    summary = {}
    for profile in PROFILES:
        new, f, real = build_profile(data, profile)
        path = ROUTES / f'{profile}.json'
        path.write_text(json.dumps(new) + '\n', encoding='utf-8')
        summary[profile] = {'file': path.relative_to(BASE).as_posix(), 'sha256': sha(path),
                            'outbound_minutes': new['synthetic_profile']['outbound_minutes'],
                            'return_minutes': new['synthetic_profile']['return_minutes'],
                            'factor_by_hospital': f}
    if TARGET.exists():
        shutil.rmtree(TARGET)
    shutil.copytree(SOURCE, TARGET)
    config = json.loads((SOURCE / 'config.json').read_text(encoding='utf-8'))
    config.update(routing_mode='REPLAY', route_replay_file=summary['real']['file'])
    (TARGET / 'config.json').write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
    unchanged = sorted(p.name for p in SOURCE.iterdir() if p.is_file() and p.name != 'config.json')
    for name in unchanged:
        assert sha(SOURCE / name) == sha(TARGET / name), name
    provenance = {
        'built_at_utc': datetime.now(timezone.utc).isoformat(),
        'builder': 'experiments/build_distance_edge.py',
        'source_scenario': SOURCE.relative_to(BASE).as_posix(),
        'files_copied_unchanged': {n: sha(TARGET / n) for n in unchanged},
        'config_changes': {'routing_mode': 'REPLAY', 'route_replay_file': summary['real']['file']},
        'synthetic_routes': summary,
        'scaled_legs': ['MCI_TO_HOSPITAL', 'hospital site to MCI (return trip and first response of the '
                        'two hospital-staged private units at that site)'],
        'unchanged_legs': 'municipal, depot and MedStar station-to-MCI legs',
        'assumptions': ['Synthetic travel times for edge-case testing; not Baltimore geography.',
                        'No new resources, hospitals or patients; ED spaces, compatibility and patients are '
                        'the active scenario\'s.',
                        'Road geometry in route files is the recorded path, kept only for display.'],
    }
    (TARGET / 'distance_edge_provenance.json').write_text(json.dumps(provenance, indent=2) + '\n', encoding='utf-8')
    for p, s in summary.items():
        o = s['outbound_minutes']
        print(f"{p:11s} outbound min {min(o.values()):7.2f}  max {max(o.values()):7.2f}  "
              f"H001 {o['H001']:6.2f} H002 {o['H002']:6.2f} H006 {o['H006']:6.2f} H003 {o['H003']:6.2f}")


if __name__ == '__main__':
    main()
