"""Which entity the game swaps for another in place: an upgrade (X10, X11, K16).

A paste of an entity over another of the same fast-replace group, box and kind standing on the
same cell (assembling-machine-2 over -1, a red belt over a yellow one, a fast inserter over an
inserter) lays no ghost and orders nothing out: the game marks the standing one to be upgraded,
and robots (or the paste itself, where building is free) swap it, keeping what it holds, its
settings and its wires. The entity the layout replaces in place is therefore not "dropped"
(X11), and the paste is built once the swap is done (K16).

The fast-replace groups and collision boxes are the game's own (``fk/facts/data/
replace-groups.json``, read from the prototypes of a laptop server). A belt and an underground
share a group and a box but not a kind: the game orders the belt out and lays a ghost, so that
is no swap in place.
"""
from __future__ import annotations

import functools
import json
import os

__all__ = ["groups", "upgrades_in_place"]


@functools.lru_cache(maxsize=1)
def groups() -> dict:
    """{entity name: (fast-replace group, collision box text)}."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "facts",
                        "data", "replace-groups.json")
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return {k: (v[0], v[1]) for k, v in (data.get("entities") or {}).items()}


def _kind(catalog, name):
    try:
        if catalog is None:
            from ..facts import facts as _facts
            return _facts.entity(name).get("type")
        return catalog.kind(name) if catalog.has_entity(name) else None
    except (KeyError, ValueError):
        return None


def upgrades_in_place(old: str, new: str, catalog=None) -> bool:
    """A paste of ``new`` on the cell where ``old`` stands swaps it in place (an upgrade, or a
    downgrade: the game's rule is the group, not the tier): two names of one fast-replace group
    and one collision box, of one kind (by ``catalog``, else by the game's facts)."""
    if not old or not new or old == new:
        return False
    g = groups()
    a, b = g.get(old), g.get(new)
    if a is None or b is None or a != b:
        return False
    ka, kb = _kind(catalog, old), _kind(catalog, new)
    return ka is not None and ka == kb

# TEST: X11 assembling-machine-1 -> -2 and transport-belt -> fast-transport-belt swap in place;
# a belt -> an underground, a chest -> a furnace do not
