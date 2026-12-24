"""A terrain file as the bundle's ground (Z3)."""
from __future__ import annotations


__all__ = ["ground"]


def _flat(cells) -> list:
    return [v for x, y in sorted(cells, key=lambda c: (c[1], c[0])) for v in (x, y)]


def _runs(cells) -> list:
    from ..terrain.file import _runs as runs
    return [v for run in runs(cells) for v in run]


def ground(t) -> dict:
    """``t``: a ``Terrain``. Tiles are runs along x; ore keeps its amounts."""
    return {"surface": t.surface, "box": list(t.box),
            "tiles": {n: _runs(c) for n, c in sorted(t.blocked.items())},
            "resources": {n: [v for (x, y), a in sorted(c.items(), key=lambda e: (e[0][1], e[0][0]))
                              for v in (x, y, a)] for n, c in sorted(t.resources.items())},
            "cliffs": _flat(t.cliffs), "trees": _flat(t.trees),
            "rocks": {n: _flat(c) for n, c in sorted(t.rocks.items())},
            "nests": {n: _flat(c) for n, c in sorted(t.nests.items())},
            "ungenerated": _runs(t.ungenerated), "properties": dict(t.properties)}
