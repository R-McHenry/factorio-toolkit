"""``place_beacons``: beacons (Q1, Q4, Q8).

Every target machine is in the effect area of as many beacons as the player asks for it.
Beacons have no connection rule (Q8).

How a cover is made: beacons are placed one at a time, each on the free spot (not a cell to stay
off, not a cell of an entity) whose effect area holds most of the machines still short of their
count, the ones nearest those machines' centroid first among equals; a beacon counts for every
machine it reaches, those past their count too. A beacon carries the modules the call names as
the game's item requests into its module inventory (an ``items`` attribute, written by
``Catalog.module_requests`` as M38's ``modules =`` writes them), so a pasted beacon is filled.
"""
from __future__ import annotations

import math

from ..facts import quality as qmod
from ..facts import rates as _rates
from ..facts.catalog import Catalog
from ..geom import reach as R
from ..layout.record import Layout
from ..report import Finding, Misuse
from . import areas as A
from .result import Cover, UNSERVED, IDLE
from .spots import Spots, BoxIndex, centroid2, lazy_greedy

__all__ = ["place_beacons", "check_beacons"]


def _wants(layout, wants):
    ents = layout.entities
    out = {}
    for k, n in dict(wants).items():
        if k not in ents:
            raise Misuse(f"place_beacons: {k} is not in the layout")
        if int(n) > 0:
            out[k] = int(n)
    return out


def _findings(have, wants, area_of, beacon_keys, mine, step="place_beacons"):
    out = []
    for k in sorted(wants, key=A.natkey):
        if have[k] < wants[k]:
            out.append(Finding(UNSERVED, k, f"{have[k]} of {wants[k]} beacons reach it",
                               step=step))
    for b in sorted(beacon_keys, key=A.natkey):
        if b in mine and not area_of[b]:
            out.append(Finding(IDLE, b, "reaches no machine asked for beacons", step=step))
    return out


def _reach_map(layout, cat, wants, beacons, boxes, idx):
    """{beacon key: [machine keys of wants in its effect area]}."""
    got = {}
    for bk, b in beacons.items():
        area = A.effect_box_at(cat, b.name, layout.xy(b), layout.dir(b))
        got[bk] = [k for k in idx.near(area) if R.cells_in_area(boxes[k], area)]
    return got


def _module_attrs(cat, beacon, modules) -> dict:
    """The beacon's ``items`` attribute for ``modules`` (names in slot order, or one text of
    names joined by commas): the game's item requests (M38), {} for none."""
    from ..circuits.settings import text_of
    from ..facts import facts as factmod
    if isinstance(modules, str):
        modules = [w for w in modules.replace("|", ",").split(",") if w.strip()]
    names = [str(n).strip() for n in modules or ()]
    if not names:
        return {}
    known = factmod.load().get("modules") or {}
    bad = [n for n in names if qmod.split(n)[0] not in known]
    if bad:
        raise Misuse(f"place_beacons: {', '.join(dict.fromkeys(bad))} is no module")
    try:
        return {"items": text_of(cat.module_requests(beacon, names))}
    except ValueError as exc:
        raise Misuse(f"place_beacons: {exc}") from None
    # TEST: Q1 M38 a cover beacon's items are the requests modules = [...] writes for it


def place_beacons(layout, wants, *, beacon="beacon", modules=(), standing=(),
                  keep_off=frozenset(), name="beacons", catalog=None) -> Cover:
    """Place beacons. ``wants`` is {machine key: number of beacons asked for it}. ``standing``
    beacons are worked around and counted (Q3)."""
    cat = catalog or Catalog.load()
    if not A.is_beacon(cat, beacon):
        raise Misuse(f"place_beacons: {beacon} is not a beacon")
    attrs = _module_attrs(cat, beacon, modules)
    ents = layout.entities
    standing = tuple(standing)
    for k in standing:
        if k not in ents or not A.is_beacon(cat, ents[k].name):
            raise Misuse(f"place_beacons: standing {k} is not a beacon of the layout")
    wants = _wants(layout, wants)
    boxes = {k: A.entity_box(layout, ents[k], cat) for k in wants}
    cen = {k: A.entity_centre2(layout, ents[k], cat) for k in wants}
    idx = BoxIndex(16)
    for k, b in boxes.items():
        idx.add(k, b)
    have = {k: 0 for k in wants}
    got = _reach_map(layout, cat, wants, {k: ents[k] for k in standing}, boxes, idx)
    for ks in got.values():
        for k in ks:
            have[k] += 1

    size = tuple(cat.size(beacon))
    rel = A.effect_box_at(cat, beacon, (0, 0), 0)
    lean = A.centre2_at(cat, beacon, (0, 0), 0)
    pad = math.ceil(_rates.beacon_effect_area(beacon, cat)) + max(size)

    def area_of(o):
        return (rel[0] + o[0], rel[1] + o[1], rel[2] + o[0], rel[3] + o[1])

    def reach_of(o):
        a = area_of(o)
        return [k for k in idx.near(a) if R.cells_in_area(boxes[k], a)]

    def gain(o):
        return sum(1 for k in reach_of(o) if have[k] < wants[k])

    new = []

    def pick(o):
        key = f"+{name}/b{len(new)}"
        new.append((key, o))
        r = reach_of(o)
        got[key] = r
        for k in r:
            have[k] += 1

    short = [k for k in wants if have[k] < wants[k]]
    centre = centroid2(cen[k] for k in short)
    spots = Spots(layout, cat, keep_off)
    cands = set()
    for k in sorted(short, key=A.natkey):
        b = boxes[k]
        cands.update((x, y) for y in range(b[1] - pad, b[3] + pad + 1)
                     for x in range(b[0] - pad, b[2] + pad + 1))
    # a machine asked for several beacons needs the greedy run until none is short
    for _round in range(max(wants.values(), default=0) + 1):
        if not any(have[k] < wants[k] for k in wants):
            break
        n = len(new)
        lazy_greedy(spots, size, cands, gain, pick,
                    lambda o: (2 * o[0] + lean[0], 2 * o[1] + lean[1]), centre)
        if len(new) == n:
            break

    mine = [layout.entity(k, beacon, o[0], o[1], None, attrs) for k, o in new]
    cover_layout = Layout(name=name, node=layout.node, entities={e.key: e for e in mine},
                          covers=(name,))
    findings = tuple(_findings(have, wants, got, set(got), {k for k, _ in new}))
    served = tuple(sorted((k for k in wants if have[k] >= wants[k]), key=A.natkey))
    lines = (f"beacons: {len(new)} placed, {len(served)}/{len(wants)} machines have their count",)
    return Cover(name=name, layout=cover_layout, served=served, networks=(), findings=findings,
                 lines=lines)
    # TEST: Q4 each target is in the effect area of as many beacons as asked
    # TEST: Q3 a standing beacon counts toward the number asked
    # TEST: Z5 no beacon stands on a cell to stay off


def check_beacons(layout, wants, *, catalog=None) -> tuple:
    """The same findings from a layout as it stands (Q11). Every beacon of the layout counts."""
    cat = catalog or Catalog.load()
    ents = layout.entities
    wants = _wants(layout, wants)
    boxes = {k: A.entity_box(layout, ents[k], cat) for k in wants}
    idx = BoxIndex(16)
    for k, b in boxes.items():
        idx.add(k, b)
    beacons = {k: e for k, e in ents.items() if A.is_beacon(cat, e.name)}
    got = _reach_map(layout, cat, wants, beacons, boxes, idx)
    have = {k: 0 for k in wants}
    for ks in got.values():
        for k in ks:
            have[k] += 1
    # TEST: Q8 no finding is about beacons not being joined
    return tuple(_findings(have, wants, got, set(beacons), set(beacons)))
