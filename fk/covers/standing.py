"""``join_standing``: what a reading shows standing, passed in to the cover tools (Q3, X1).

A cover tool decides from its inputs alone (Q3): a pole or a roboport that stands in the game
serves a compile only when the compile's layout holds it and names it as standing. A make script
has what stands as a reading (``fk read -o FILE``, ``fk.api.read_reading``); this adds the
reading's poles and roboports to the compile's layout, so a pasted layout is wired to the grid
that stands and its chests are in the network that stands.
"""
from __future__ import annotations

from ..facts.catalog import Catalog
from ..game.reading import ORDERED_OUT
from ..layout import WireRec
from . import areas as A
from .power import DEFAULT_ID

__all__ = ["join_standing"]


def join_standing(layout, reading, *, name="stands", catalog=None):
    """``layout`` with the electric poles and the roboports that stand in ``reading`` (ghosts
    among them, nothing ordered out), and the copper wires between those poles. Returns
    ``(layout, poles, roboports)``: the layout, and the keys it gave them (``+<name>/p0`` ...,
    ``+<name>/r0`` ...), to pass to ``place_poles(..., standing=poles)`` and
    ``place_roboports(..., standing=roboports)``.

    The reading's cells are read as the layout's own, so the layout is one pasted at ``@0,0``.
    The poles stay in the layout with the wires they have: a paste gives a pole exactly the
    wires its file lists, and pasting a pole where it stands with those wires changes nothing.
    """
    # TEST: Q3 tests/test_runner_pass_standing.py a reading's poles and roboports join a layout
    cat = catalog or Catalog.load()
    src = reading.layout
    seen = getattr(reading, "seen", None) or {}
    rows = []
    for k, e in src.entities.items():
        if getattr(seen.get(k), "state", "") == ORDERED_OUT:
            continue
        kind = "p" if A.is_pole(cat, e.name) else "r" if A.is_roboport(cat, e.name) else None
        if kind:
            x, y = src.xy(e)
            rows.append((kind, y, x, k, e.name))
    rows.sort()
    keys, ents, poles, roboports = {}, [], [], []
    for kind, y, x, k, ename in rows:
        mine = poles if kind == "p" else roboports
        key = f"+{name}/{kind}{len(mine)}"
        keys[k] = key
        mine.append(key)
        ents.append(layout.entity(key, ename, x, y))
    wires = {tuple(sorted((keys[w.a], keys[w.b]), key=A.natkey)) for w in src.wires
             if w.colour == "copper" and w.a in keys and w.b in keys}
    out = layout.with_entities(add=ents)._replace(
        covers=tuple(layout.covers) + ((name,) if name not in layout.covers else ()),
        wires=tuple(layout.wires) + tuple(WireRec(DEFAULT_ID, "copper", a, b)
                                          for a, b in sorted(wires)))
    return out, tuple(poles), tuple(roboports)
