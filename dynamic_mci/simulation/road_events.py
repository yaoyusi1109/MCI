"""Road closures applied to Valhalla routing: what-if road blocks a user places on the map.

Each closure lists Valhalla `exclude_locations`. A closure is in effect from its start time onward and
has no reopening time, so it stays closed for the rest of the run.

The closures in effect live in a context variable, so one request's closures never leak into another
request handled on a different thread. A run can add closures as its clock passes their start time
(add_closure); every later routing call in that run then avoids them.
"""

import contextvars
from contextlib import contextmanager

_active = contextvars.ContextVar("active_road_closures", default=None)


def label(closure):
    return closure.get("road") or closure.get("label") or closure.get("id", "road closure")


def exclusions_for(closures):
    return [loc for c in closures for loc in c["exclude_locations"]]


@contextmanager
def use_closures(closures):
    token = _active.set([dict(c) for c in closures])
    try:
        yield
    finally:
        _active.reset(token)


def add_closure(closure):
    """Put one more closure in effect for the rest of the current run."""
    active = _active.get()
    if active is None:
        raise RuntimeError("add_closure needs an enclosing use_closures()")
    active.append(dict(closure))


def current_closures():
    return list(_active.get() or [])


def current_exclusions():
    return exclusions_for(current_closures()) or None
