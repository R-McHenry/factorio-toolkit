"""``join_standing``: what a reading shows standing, passed in to the cover tools (Q3, X1).

A cover tool decides from its inputs alone (Q3): a pole or a roboport that stands in the game
serves a compile only when the compile's layout holds it and names it as standing. A make script
has what stands as a reading (``fk read -o FILE``, ``fk.api.read_reading``); this adds the
reading's poles and roboports to the compile's layout, so a pasted layout is wired to the grid
that stands and its chests are in the network that stands. It adds the reading's sources of power
too (a generator, a solar panel, an energy interface), so the power budget weighs the layout's
consumers against the power that stands (Q14).
"""
from __future__ import annotations

from ..facts.catalog import Catalog
from ..game.reading import ORDERED_OUT
from ..layout import WireRec
from . import areas as A
from .power import DEFAULT_ID

__all__ = ["join_standing"]


def join_standing(layout, reading, *, name="stands", catalog=None, power_ids=None):
    """``layout`` with the electric poles, the roboports and the sources of power that stand in
    ``reading`` (ghosts among them, nothing ordered out), and the copper wires between those
    poles. Returns ``(layout, poles, roboports)``: the layout, and the keys it gave the poles and
    the roboports (``+<name>/p0`` ..., ``+<name>/r0`` ...), to pass to
    ``place_poles(..., standing=poles)`` and ``place_roboports(..., standing=roboports)``. The
    sources (``+<name>/s0`` ...) stand as the reading shows them, turned and set as they are; the
    power budget counts them (Q14).

    power_ids maps reading pole keys to declared power ids. Unspecified poles use 0.
    The reading's cells are read as the layout's own, so the layout is one pasted at ``@0,0``.
    The poles stay in the layout with the wires they have: a paste gives a pole exactly the
    wires its file lists, and pasting a pole where it stands with those wires changes nothing.
    """
    # TEST: Q3 tests/test_runner_pass_standing.py a reading's poles and roboports join a layout
    # TEST: Q3 Q14 tests/test_power_kinds_budget.py a reading's steam engine joins a layout
    cat = catalog or Catalog.load()
    src = reading.layout
    power_ids = dict(power_ids or {})
    seen = getattr(reading, "seen", None) or {}
    rows = []
    for k, e in src.entities.items():
        if getattr(seen.get(k), "state", "") == ORDERED_OUT:
            continue
        kind = ("p" if A.is_pole(cat, e.name) else "r" if A.is_roboport(cat, e.name)
                else "s" if A.makes_power(e.name, cat) else None)
        if kind:
            x, y = src.xy(e)
            rows.append((kind, y, x, k, e.name))
    rows.sort()
    keys, ents, poles, roboports, sources = {}, [], [], [], []
    for kind, y, x, k, ename in rows:
        mine = poles if kind == "p" else roboports if kind == "r" else sources
        key = f"+{name}/{kind}{len(mine)}"
        keys[k] = key
        mine.append(key)
        if kind == "s":                         # a source keeps its direction and its settings
            ents.append(layout.entity(key, ename, x, y, src.dir(src.entities[k]),
                                      src.entities[k].attrs))
        elif kind == "p" and k in power_ids:
            ents.append(layout.entity(key, ename, x, y, attrs={"power": str(power_ids[k])}))
        else:
            ents.append(layout.entity(key, ename, x, y))
    wires = {tuple(sorted((keys[w.a], keys[w.b]), key=A.natkey)) for w in src.wires
             if w.colour == "copper" and w.a in keys and w.b in keys}
    ids = {e.key: e.attr("power", DEFAULT_ID) for e in ents}
    if any(ids[a] != ids[b] for a, b in wires):
        raise ValueError("standing copper already joins poles assigned different power ids")
    out = layout.with_entities(add=ents)._replace(
        covers=tuple(layout.covers) + ((name,) if name not in layout.covers else ()),
        wires=tuple(layout.wires) + tuple(WireRec(ids[a], "copper", a, b)
                                          for a, b in sorted(wires)))
    return out, tuple(poles), tuple(roboports)
