"""Simulator-only deterioration; true state never becomes optimizer input here."""
import math

EPS = 1e-7
NEXT = {'GREEN': 'YELLOW', 'YELLOW': 'RED', 'RED': 'BLACK'}
STAGE_COLUMNS = {'GREEN':'green_to_yellow_minutes', 'YELLOW':'yellow_to_red_minutes',
                 'RED':'red_to_black_minutes'}


def validate_randomization(value):
    if value is None:
        return None
    if not isinstance(value,dict) or type(value.get('seed')) is not int:
        raise ValueError('Deterioration randomization requires an integer seed')
    distributions = value.get('distributions')
    if not isinstance(distributions,dict) or set(distributions) != set(NEXT):
        raise ValueError('Randomized intervals require GREEN, YELLOW and RED distributions')
    for stage, spec in distributions.items():
        if not isinstance(spec,dict) or spec.get('distribution') != 'uniform':
            raise ValueError(f'Unsupported {stage} deterioration distribution')
        low, high = spec.get('min_minutes'), spec.get('max_minutes')
        if any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in (low,high)) or low>high:
            raise ValueError(f'Invalid {stage} deterioration bounds')
    return value


def read_patient_stage_intervals(row, randomization=None, required=False):
    """Read persisted hidden simulator parameters, never resample during a run."""
    values = {}
    for stage,column in STAGE_COLUMNS.items():
        raw = row.get(column)
        if raw is None or str(raw).strip() == '':
            continue
        value = float(raw)
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f'Invalid patient stage interval: {column}')
        if randomization is not None:
            spec = randomization['distributions'][stage]
            if not spec['min_minutes'] <= value <= spec['max_minutes']:
                raise ValueError(f'Patient interval outside configured bounds: {column}')
        values[stage] = value
    if required and set(values) != set(NEXT):
        raise ValueError('Missing persisted randomized patient stage intervals')
    return values


def validate_stage_intervals(value):
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != set(NEXT):
        raise ValueError('deterioration_minutes_by_triage must contain GREEN, YELLOW and RED')
    if any(type(n) not in (int, float) or not math.isfinite(n) or n <= 0 for n in value.values()):
        raise ValueError('Deterioration intervals must be finite positive numbers')
    return dict(value)


def advance_patient(p, start, end, stabilizing, log, stage_intervals=None):
    """Preserve legacy per-patient thresholds unless stage intervals are configured.

    Exposure starts after assessment, resets at each transition, and accumulates
    at the existing stabilization multiplier. Observations are not updated here.
    """
    if p['true'] == 'BLACK' or p['status'] in ('DELIVERED', 'IN_TRANSPORT', 'EXPECTANT', 'LOADING'):
        return
    t = max(start, p['assessed'])
    if t >= end - EPS:
        return
    factor = p['mult'] if stabilizing else 1.0
    if stabilizing:
        p['care_min'] += end - t
    while t < end - EPS and p['true'] != 'BLACK':
        fallback = stage_intervals[p['true']] if stage_intervals is not None else p['threshold']
        threshold = p.get('stage_intervals',{}).get(p['true'],fallback)
        dt = min(end - t, max(0.0, (threshold - p['exposure']) / factor))
        p['exposure'] += dt * factor
        t += dt
        if p['exposure'] >= threshold - EPS:
            old = p['true']
            p['true'] = NEXT[old]
            p['transition_count'] += 1
            p['exposure'] = 0.0
            log(t, 'PATIENT_STATE_CHANGED', patient_id=p['id'], from_triage=old,
                to_triage=p['true'], observed_triage=p['observed'])
