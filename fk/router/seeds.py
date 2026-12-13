"""``fk seeds``: a route printed as ``seed`` lines for the source (S5)."""
from __future__ import annotations

__all__ = ["seed_lines"]


def seed_lines(layout, net: str) -> tuple:
    """A net's route in ``layout`` as ``seed NET: <entity line>`` lines, in key order."""
    from ..layout.text import entity_line
    return tuple(f"seed {net}: {entity_line(layout, e, key=False)}" for e in layout.route_of(net))

# TEST: S5 the lines `fk seeds` prints, written into the source, give the same route as seeds
