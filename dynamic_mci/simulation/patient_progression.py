"""Simulator-only deterioration; true state never becomes optimizer input here."""
import math

EPS = 1e-7
NEXT = {'GREEN': 'YELLOW', 'YELLOW': 'RED', 'RED': 'BLACK'}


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
        threshold = stage_intervals[p['true']] if stage_intervals is not None else p['threshold']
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
