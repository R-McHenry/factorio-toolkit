"""fkcore.beacons: the beacon cover (SPEC part 16, Q1-Q4, Q8-Q10).

:func:`cover` lays beacons so each target machine is in the effect area of as many beacons as
the player asks for it, as data: the layout it is given is not changed. A beacon's effect area
is its box grown by the game's supply distance (``facts.json``, 3), and a machine is in it when
one of its cells is (the game's test). Beacons have no connection rule.

The asks come from the source: ``beacons=N`` and ``beacon=MODULE`` on a machine or row, which the
rate model already takes (``elaborate._beacons``), so the asks and the laid beacons agree. The
step (``steps.cover_beacons``) reads them with :func:`wants`.

The search is greedy on free spots of the layout's frame: the spot whose effect area holds the
most machines still short, ties north, then west. A beacon the layout holds already (the
design's) counts for every machine it reaches. Pure: no game, stock or avail read.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from . import fkp
from .fkp import natural_key
from .spots import Placed, Spots, overlap

__all__ = ["Beacons", "cover", "check", "wants", "reach"]


@dataclass
class Beacons(Placed):
    """What :func:`cover` returns (``spots.Placed``): ``new``, the beacons to add, keys
    ``<owner>/beacon<k>``, each with its modules as the paste's item requests (``config``); ``missed``, [(machine key,
    reason)] for each machine left short of its count; ``have``, {machine key: beacons that reach
    it} after the cover."""
    have: dict = field(default_factory=dict)


def reach():
    """The beacon's supply distance (tiles past its box), from the game's data."""
    from .elaborate import _beacon_params
    return _beacon_params()[1]


def _is_beacon(cat, name):
    return cat.has_entity(name) and cat.kind(name) == "beacon"


def wants(flat):
    """{machine key: (count, [module, ...])} the source asks for: every machine of an instance
    with ``beacons=N`` (``beacon=MODULE`` fills both slots; without it the design's placed
    beacons' modules, as the rate model takes them). A count of 0 asks for none."""
    out = {}
    design = None
    for inst in flat.insts.values():
        for key in inst.machines:
            m = flat.machines.get(key)
            if m is not None and m.prototype == "beacon" and m.extra.get("modules"):
                design = design or list(m.extra["modules"])
    for path, inst in sorted(flat.insts.items()):
        params = dict(getattr(inst, "kparams", None) or {}, **(inst.params or {}))
        if params.get("beacons") is None:
            continue
        try:
            n = int(params["beacons"])
        except (TypeError, ValueError):
            continue                       # elaborate's check names it
        mod = params.get("beacon")
        mods = [mod, mod] if mod else list(design or [])
        for key in inst.machines:
            if key in flat.machines and n > 0:
                out[key] = (n, mods)
    return out


def check(layout, cat, *, wants):
    """SPEC Q11: the layout's beacons as they stand judged, nothing laid: a :class:`Beacons` with
    no ``new``; ``missed``, each machine of ``wants`` short of its count; ``have``, the beacons
    that reach each. Every beacon of the layout counts, whoever laid it."""
    return cover(layout, cat, wants=wants, lay=False)


def cover(layout, cat, *, wants, kinds=("beacon",), owner="beacons", keep_out=(), lay=True):
    """The beacons ``layout`` needs so every machine of ``wants`` ({entity key: (count,
    [modules])}) is in the effect area of at least its count of beacons, as a :class:`Beacons`
    result. ``kinds``: the beacon kinds allowed, first preferred. ``owner``: the new keys,
    ``<owner>/beacon<k>`` after the layout's own. ``keep_out``: cells no beacon may use. A new
    beacon holds the modules of the first machine short of beacons that it reaches (by key).
    ``lay`` False: lay nothing, only judge (:func:`check`). Raises ValueError on a kind that is
    not a beacon or a key that is not the layout's."""
    from . import material
    kinds = tuple(dict.fromkeys((kinds,) if isinstance(kinds, str) else kinds))
    for k in kinds:
        if not _is_beacon(cat, k):
            raise ValueError(f"beacons: {k} is not a beacon")
    if not owner or "/" in owner or " " in owner:
        raise ValueError(f"beacons: owner {owner!r} is one word")
    ents = layout.entities
    bad = sorted((k for k in wants if k not in ents), key=natural_key)
    if bad:
        raise ValueError(f"beacons: wants names {', '.join(bad[:4])}, not in {layout.name}")
    s = reach()
    boxes = {k: _box(layout, cat, ents[k]) for k in wants}
    taken = {}
    for k, e in ents.items():
        try:
            for t in layout.cells(cat, e):
                taken[t] = k
        except fkp.Mismatch:
            raise
        except (KeyError, ValueError):
            continue
    have = {k: 0 for k in wants}
    for e in ents.values():
        if _is_beacon(cat, e.name) and not e.attrs.get("dnp"):
            c2 = _centre2(layout, cat, e)
            half = cat.size(e.name)[0] / 2 + s
            for k, b in boxes.items():
                if overlap(b, c2[0], c2[1], half):
                    have[k] += 1
    placed, tiles = [], set()
    keep_out = {(x, y) for x, y in keep_out}
    for kind in kinds if lay else ():
        w, h = cat.size(kind)
        ground = Spots(taken, keep_out, fkp.extent(layout), (w, h))
        ground.placed = tiles
        half = w / 2 + s
        while True:
            short = sorted((k for k in wants if have[k] < wants[k][0]), key=natural_key)
            if not short:
                break
            best = None
            for k in short:
                for spot in ground.spots_reaching(boxes[k], half):
                    if not ground.free(spot):
                        continue
                    c2 = ground.centre2(spot)
                    got = [q for q in short if overlap(boxes[q], c2[0], c2[1], half)]
                    score = (-len(got), spot[1], spot[0])
                    if best is None or score < best[0]:
                        best = (score, spot, got)
            if best is None:
                break
            _score, spot, got = best
            ground.place(spot)
            mods = next((wants[q][1] for q in got if wants[q][1]), [])
            placed.append((ground.origin(spot), kind, list(mods)))
            c2 = ground.centre2(spot)
            for q in wants:                # it reaches the machines past their count too
                if overlap(boxes[q], c2[0], c2[1], half):
                    have[q] += 1
    used = [int(k.rsplit("beacon", 1)[1]) for k in ents
            if k.startswith(f"{owner}/beacon") and k.rsplit("beacon", 1)[1].isdigit()]
    first = max(used, default=-1) + 1
    placed.sort(key=lambda p: (p[0][1], p[0][0]))
    from .codec import config_text
    from .expand import module_fields
    new = [layout.entity(f"{owner}/beacon{first + i}", kind, cell[0], cell[1],
                         attrs={"config": config_text(module_fields(kind, mods, cat))}
                         if mods else {})
           for i, (cell, kind, mods) in enumerate(placed)]
    missed = [(k, f"{have[k]} of {wants[k][0]} beacons" + (
                  f": no free spot of {', '.join(kinds)} reaches it" if lay else " reach it"))
              for k in sorted(wants, key=natural_key) if have[k] < wants[k][0]]
    return Beacons(new=new, missed=missed, bill=material.bill_of(cat, new),
                   counts={"machines": len(wants), "served": len(wants) - len(missed)},
                   cover=fkp.Cover(owner, "beacons", {"beacon": kinds[0]}), have=have)


def _box(layout, cat, e):
    """The box (first and last cells) of entity ``e`` of ``layout``."""
    tiles = layout.cells(cat, e)
    xs = [t[0] for t in tiles]
    ys = [t[1] for t in tiles]
    return min(xs), min(ys), max(xs), max(ys)


def _centre2(layout, cat, e):
    from . import cells
    return cells.centre2(layout.xy(e), cat.size(e.name), layout.dir(e))
