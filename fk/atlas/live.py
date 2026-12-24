"""A saved reading as one moment of a map (X1, X2)."""
from __future__ import annotations

from .tables import Words, num

__all__ = ["live"]


def live(reading, row_at, n: int) -> dict:
    """The state of a map's ``n`` rows in ``reading``. ``row_at``: {(x, y, name): row}. What
    stands and is in no row comes whole in ``others``."""
    states, doing, places, items = Words(), Words(), Words(), Words()
    out = {"tick": reading.tick, "surface": reading.surface, "area": list(reading.area),
           "state": [-1] * n, "doing": [-1] * n, "progress": [None] * n, "holds": {},
           "requests": {}, "awaits": {}, "upgrade": {}, "network": {}, "grid": {}, "others": []}
    lay = reading.layout
    for k, e in lay.entities.items():
        s = reading.seen.get(k)
        if s is None:
            continue
        x, y = lay.xy(e)
        i = row_at.get((x, y, e.name))
        if i is None:
            out["others"].append({"key": k, "name": e.name, "at": [x, y], "state": s.state,
                                  "doing": s.doing})
            continue
        out["state"][i], out["doing"][i] = states(s.state), doing(s.doing)
        out["progress"][i] = num(s.progress)
        if s.holds:
            out["holds"][i] = [v for place, item, count in s.holds
                               for v in (places(place), items(item), count)]
        for part in ("requests", "awaits", "upgrade", "network", "grid"):
            v = getattr(s, part)
            if v not in (None, ()):
                out[part][i] = v
    out["dict"] = {"state": states.rows, "doing": doing.rows, "place": places.rows,
                   "items": items.rows}
    return out

# TEST: AT8 tests/test_atlas_base.py a reading's states go to the map's rows by cell and name, and
#       what the map does not hold is in ``others``
