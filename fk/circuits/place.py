"""Placing wires: a compile step (Y9, Y10, Q9).

It turns each written wire into wire segments between its connectors, each within the reach the
game's data gives, and carries a wire that is too long along poles. It reports each wire it
could not place and places nothing in its place.

How a wire is placed. The ends of a ``WireNet`` (drivers and readers, each once) are joined along a
minimum spanning tree by distance, shortest first, ties by key. A segment whose ends are within
reach (``geom.reach.within_wire``, the lesser of the two entities' circuit reach, Q9) is one
``WireRec``. A longer one goes along poles: the chain with the fewest new poles wins, then the
fewest steps, then the shortest; a pole already placed for this wire costs nothing, a new one stands
on a free spot (no entity, no kept-off cell) and is owned ``=<wire path>`` (L2). Poles placed for a
wire carry no copper (Y13: copper wires are the power cover's, and ``circuits.copper`` leaves the
poles owned by a wire alone), and no pole that is not the wire's is used (Y5: the core puts no
entity on a wire the source did not put it on, and a pole of another use would add its signals).

A wire that fails (an end is no entity of the layout, a connector no entity has, no chain of poles
joins two of its ends) is reported once and nothing of it is placed, poles included (Y10).
"""
from __future__ import annotations

import dataclasses
import heapq
import math
from dataclasses import dataclass

from ..covers import areas as A
from ..covers.spots import Spots
from ..facts import catalog as _catalog
from ..geom import reach as R
from ..layout.record import WireRec, owner_kind
from ..layout.text import _PORTS, sort_wires
from ..report import Finding, Misuse, Result

__all__ = ["Wired", "place_wires"]

#: connector words that name an entity's one circuit connector (a power switch's, a lamp's):
#: the layout's ``w`` row writes no word for it (M18, Y9)
_SOLE = ("circuit",)
HOP_PAD = 8                     # cells beyond the box round two ends a hop pole may stand in
_CAP = 300000                   # nodes one chain search may settle


@dataclass(frozen=True)
class Wired(Result):
    layout: object = None           # the input layout with WireRec rows, and any poles placed (=wire/...)
    placed: tuple = ()                # wire net paths placed
    failed: tuple = ()              # wire net paths not placed (Y10)


def place_wires(design, layout, *, pole="small-electric-pole", keep_off=frozenset(), ride=False,
              span=None, ride_off=None, catalog=None) -> Wired:
    """Place every wire of the design onto a layout.

    The result is the layout with its circuit wire rows and its ``=wire`` poles replaced by the
    ones placed now (copper rows and every other entity as they were). ``pole`` is the pole a long
    wire is carried on; ``keep_off`` the cells nothing is placed on (Z5, taken as data).

    ``ride`` (Y18): ``True``, or the paths of the wires that do, carries a wire on the power poles
    standing in the layout (the covers' and the player's): pole to pole within circuit reach,
    entering and leaving at the poles nearest its ends, with wire-only poles (fewest) only
    where the power poles leave a gap. ``span`` {wire path: pole keys} places a wire to every one
    of those poles as well as to its ends (a wire given a span rides): a signal on every pole of
    a network, of a power net or of a module (``power_poles`` says which). A pole carries one
    wire of each colour: a riding wire keeps off a pole another wire of its colour is on, and a
    span that names one is a finding (Y3, Y10). Default: today's, each wire on poles of its own.

    ``ride_off`` (Y18): power poles no riding wire may use, for the rare case where a wire
    passing through would take a pole another wire needs: pole keys (for every riding wire), or
    {wire path: pole keys}. A wire's own ends are never kept off. A span that names a pole its
    wire is kept off is ``Misuse``.
    """
    cat = catalog or _catalog.Catalog.load()
    if not cat.has_entity(pole) or A.kind_of(cat, pole) != "electric-pole":
        raise Misuse(f"place_wires: {pole!r} is not an electric pole")
    wires = getattr(design, "wires", None) or {}
    keep = [e.key for e in layout.entities.values() if owner_kind(e.owner) == "wire"]
    base = layout.with_entities(remove=keep) if keep else layout
    riding, span = _riding(wires, base, cat, ride, span)
    off_all, off_by = _ride_off(wires, base, ride_off, span)
    rows = [w for w in base.wires if w.colour == "copper"]
    spots = Spots(base, cat, keep_off)
    psize = cat.size(pole)
    placed, failed, findings, lines = [], [], [], []
    new_ents = []
    riders = sorted(((k, e) for k, e in base.entities.items() if A.is_pole(cat, e.name)),
                    key=lambda kv: A.natkey(kv[0]))
    taken, twice = {"red": {}, "green": {}}, set()     # colour -> {pole key: wire path}
    seen_ends = {}
    for path in sorted(wires, key=A.natkey):
        net = wires[path]
        for e in net.drivers + net.readers:
            k = (e.entity, e.connector, net.colour)
            if seen_ends.setdefault(k, path) != path:
                twice.add(k)
            if e.entity in base.entities and A.is_pole(cat, base.entities[e.entity].name):
                taken.get(net.colour, {}).setdefault(e.entity, path)
    order = sorted(wires, key=lambda p: (p not in span, A.natkey(p)))
    for path in order:
        net = wires[path]
        if path in riding:
            off = off_all | off_by.get(path, frozenset())
            got = _ride(net, base, cat, pole, spots,
                        [r for r in riders if r[0] not in off] if off else riders,
                        span.get(path, ()),
                        taken.get(net.colour, {}))
        else:
            got = _place_one(net, base, cat, pole, psize, spots)
        if isinstance(got, Finding):
            findings.append(got)
            failed.append(path)
            continue
        wrows, ents, hopped = got[:3]
        if path in riding:
            for k in got[3]:
                taken.get(net.colour, {}).setdefault(k, path)
        rows.extend(wrows)
        new_ents.extend(ents)
        placed.append(path)
        lines.append((A.natkey(path), f"wire {path} {net.colour}: {len(wrows)} segment"
                      f"{'s' if len(wrows) != 1 else ''}"
                      + (f", {len(ents)} pole{'s' if len(ents) != 1 else ''} placed" if ents else "")
                      + (f"; {hopped[0]}" if hopped and path in riding else
                         f"; on poles: {'; '.join(hopped)}" if hopped else "")))
    out = base.with_entities(add=new_ents)._replace(wires=sort_wires(rows))
    if riding:
        from .ride import merges
        findings.extend(merges(out, written=twice))
    return Wired(layout=out, placed=tuple(sorted(placed, key=A.natkey)),
                 failed=tuple(sorted(failed, key=A.natkey)), findings=tuple(findings),
                 lines=tuple(t for _k, t in sorted(lines)))


def _ride_off(wires, layout, ride_off, span):
    """``ride_off`` checked: (keys every riding wire keeps off, {path: keys}). A key that is no
    entity of the layout, a path that names no wire, or a span over a kept-off pole is
    ``Misuse``."""
    if not ride_off:
        return frozenset(), {}
    if isinstance(ride_off, dict):
        every, by = frozenset(), {p: frozenset([k] if isinstance(k, str) else k)
                                  for p, k in ride_off.items()}
    else:
        every, by = frozenset([ride_off] if isinstance(ride_off, str) else ride_off), {}
    for p in by:
        if p not in wires:
            raise Misuse(f"place_wires: ride_off names {p!r}, which is no wire of the design")
    for k in sorted(every.union(*by.values()) if by else every):
        if k not in layout.entities:
            raise Misuse(f"place_wires: ride_off names {k!r}, which is no entity of the layout")
    for p, keys in span.items():
        hit = sorted(set(keys) & (every | by.get(p, frozenset())))
        if hit:
            raise Misuse(f"place_wires: wire {p!r} spans {hit[0]!r}, which ride_off keeps it off")
    return every, by


def _riding(wires, layout, cat, ride, span):
    """The paths of the wires that ride (a set) and the span {path: pole keys}, checked: a path
    that names no wire, or a span key that is no power pole of the layout, is ``Misuse``."""
    if ride is True:
        riding = set(wires)
    elif not ride:
        riding = set()
    elif isinstance(ride, str):
        riding = {ride}
    else:
        riding = set(ride)
    span = {p: tuple(ks) for p, ks in (span or {}).items()}
    for p in sorted(riding | set(span), key=A.natkey):
        if p not in wires:
            raise Misuse(f"place_wires: {p!r} is no wire of the design")
    for p, ks in span.items():
        for k in ks:
            e = layout.entities.get(k)
            if e is None or not A.is_pole(cat, e.name) or owner_kind(e.owner) == "wire":
                raise Misuse(f"place_wires: span of {p}: {k!r} is no power pole of the layout")
    return riding | set(span), span


def _ride(net, layout, cat, pole, spots, riders, span, taken):
    """A riding wire (``circuits.ride``): (rows, new poles, report phrases, power poles used)."""
    from .ride import ride_one
    ends = _ends(net)
    if isinstance(ends, Finding):
        return ends
    for e in ends:
        if e.entity not in layout.entities:
            return _fail(net, "wire-no-entity", f"{e.entity} is no entity of the layout, so "
                         f"wire {net.path} has nothing to place to",
                         "place the entity, or name another")
        if e.connector and e.connector not in _PORTS:
            return _fail(net, "wire-connector", f"{e.connector!r} is not a connector word "
                         f"({', '.join(_PORTS)}) of {e.entity}")
    if len(ends) < 2 and not span:
        return ([], [], [], ())
    ents = [layout.entities[e.entity] for e in ends]
    got = ride_one(net, ends, ents, layout, cat, pole, spots, riders, span,
                   {k: p for k, p in taken.items() if p != net.path}, _end_text)
    if isinstance(got, Finding):
        return got
    rows, new, phrase, used = got
    return (rows, new, [phrase] if phrase else [], used)


def _ends(net):
    """The wire's ends, each connector once (a sole connector written without its word)."""
    ends, seen = [], set()
    for e in net.drivers + net.readers:
        if e.connector in _SOLE:
            e = dataclasses.replace(e, connector="")
        k = (e.entity, e.connector)
        if k not in seen:
            seen.add(k)
            ends.append(e)
    return ends


# -- one wire ---------------------------------------------------------------------------------

def _fail(net, code, msg, advice=""):
    return Finding(code, net.path, msg, line=net.line or None, step="place_wires", advice=advice)


def _end_text(key, connector):
    return f"{key}.{connector}" if connector else key


def _place_one(net, layout, cat, pole, psize, spots):
    """A wire's rows, its new pole entities and its report phrases; or the ``Finding`` that says
    why it was not placed. ``spots`` takes the poles only when the whole wire is placed (Y10)."""
    ends, seen = [], set()
    for e in net.drivers + net.readers:
        if e.connector in _SOLE:                             # the entity's one circuit connector
            e = dataclasses.replace(e, connector="")
        k = (e.entity, e.connector)
        if k not in seen:
            seen.add(k)
            ends.append(e)
    for e in ends:
        if e.entity not in layout.entities:
            return _fail(net, "wire-no-entity", f"{e.entity} is no entity of the layout, so "
                         f"wire {net.path} has nothing to place to",
                         "place the entity, or name another")
        if e.connector and e.connector not in _PORTS:
            return _fail(net, "wire-connector", f"{e.connector!r} is not a connector word "
                         f"({', '.join(_PORTS)}) of {e.entity}")
    if len(ends) < 2:
        return ([], [], [])                                  # nothing to join (Y7 reports it)
    ents = [layout.entities[e.entity] for e in ends]
    c2 = [A.entity_centre2(layout, e, cat) for e in ents]
    rc = [cat.circuit_reach(e.name) for e in ents]
    edges = sorted((R.dist2_sq(c2[i], c2[j]), A.natkey(ents[i].key), A.natkey(ents[j].key), i, j)
                   for i in range(len(ends)) for j in range(i + 1, len(ends)))
    parent = list(range(len(ends)))

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    snapshot = set(spots.placed)
    mine = []                                                # (key, centre2, reach) of poles placed
    new_ents, rows, hopped = [], [], []
    for _d2, _ka, _kb, i, j in edges:
        ri, rj = find(i), find(j)
        if ri == rj:
            continue
        parent[max(ri, rj)] = min(ri, rj)
        ta, tb = _end_text(ends[i].entity, ends[i].connector), _end_text(ends[j].entity,
                                                                         ends[j].connector)
        if R.within_wire(c2[i], c2[j], rc[i], rc[j]):
            rows.append(WireRec(net.path, net.colour, ta, tb))
            continue
        before = len(new_ents)
        chain = _chain(net, layout, cat, pole, psize, spots, mine, ents[i], ents[j], c2[i], c2[j],
                       rc[i], rc[j], new_ents)
        if chain is None:
            spots.placed.clear()
            spots.placed.update(snapshot)
            d = math.sqrt(R.dist2_sq(c2[i], c2[j])) / 2
            return _fail(net, "wire-too-far", f"{ents[i].key} to {ents[j].key} is {d:.1f} cells; "
                         f"a wire reaches {min(rc[i], rc[j]):g}, and no chain of poles on free "
                         "cells joins them",
                         "move them closer, or leave room for a pole between")
        for x, y in zip([ta] + chain, chain + [tb]):
            rows.append(WireRec(net.path, net.colour, x, y))
        n_new = len(new_ents) - before
        hopped.append(f"{ents[i].key} to {ents[j].key} over {len(chain)} pole"
                      f"{'s' if len(chain) != 1 else ''}"
                      + (f" ({n_new} new)" if n_new != len(chain) else ""))
    return (rows, new_ents, hopped)


def _chain(net, layout, cat, pole, psize, spots, mine, ea, eb, a2, b2, ra, rb, new_ents):
    """The pole keys that carry a wire from ``ea`` to ``eb`` (each step within both ends' circuit
    reach), the new ones added to ``new_ents`` and taken in ``spots``; or None. Positions are
    doubled integers throughout (G1, G6): a reach ``r`` is ``2 * r``."""
    rn = cat.circuit_reach(pole)
    lean = A.centre2_at(cat, pole, (0, 0), 0)
    x0, x1 = min(a2[0], b2[0]) // 2 - HOP_PAD, max(a2[0], b2[0]) // 2 + HOP_PAD
    y0, y1 = min(a2[1], b2[1]) // 2 - HOP_PAD, max(a2[1], b2[1]) // 2 + HOP_PAD
    start = ("a",)
    info = {start: (a2, ra)}
    best = {start: (0, 0, 0)}
    back = {start: None}
    heap = [(0, 0, 0, 0, start)]
    tie, done = 0, set()
    while heap and len(done) < _CAP:
        new, steps, length, _t, node = heapq.heappop(heap)
        if node in done:
            continue
        done.add(node)
        c2, r = info[node]
        if node != start and R.within_wire(c2, b2, r, rb):
            path, n = [], node
            while n != start:
                path.append(n)
                n = back[n]
            return _commit(net, layout, cat, pole, spots, mine, new_ents, path[::-1])
        cands = []
        for idx, (_k, pc2, pr) in enumerate(mine):
            if R.within_wire(c2, pc2, r, pr):
                cands.append((("m", idx), 0, pc2, pr))
        step = min(r, rn)
        cx, cy = c2[0] / 2, c2[1] / 2
        for oy in range(max(y0, math.floor(cy - step) - psize[1]),
                        min(y1, math.ceil(cy + step) + psize[1]) + 1):
            for ox in range(max(x0, math.floor(cx - step) - psize[0]),
                            min(x1, math.ceil(cx + step) + psize[0]) + 1):
                o = (ox, oy)
                if ("s", o) in done:
                    continue
                pc2 = (2 * ox + lean[0], 2 * oy + lean[1])
                if not R.within_wire(c2, pc2, r, rn) or not spots.free(o, psize):
                    continue
                cands.append((("s", o), 1, pc2, rn))
        for nxt, cost, pc2, pr in cands:
            if nxt in done:
                continue
            score = (new + cost, steps + 1, length + math.isqrt(R.dist2_sq(c2, pc2)))
            if nxt in best and best[nxt] <= score:
                continue
            best[nxt], back[nxt], info[nxt] = score, node, (pc2, pr)
            tie += 1
            heapq.heappush(heap, (*score, tie, nxt))
    return None


def _commit(net, layout, cat, pole, spots, mine, new_ents, path):
    """The chain's nodes as pole keys; its new spots become poles (``=<wire>/p<k>``)."""
    owner = "=" + net.path
    n = len(new_ents) + 1
    out = []
    lean = A.centre2_at(cat, pole, (0, 0), 0)
    psize = cat.size(pole)
    for kind, v in path:
        if kind == "m":
            out.append(mine[v][0])
            continue
        key = f"{owner}/p{n}"
        n += 1
        spots.take(v, psize)
        new_ents.append(layout.entity(key, pole, v[0], v[1], None))
        mine.append((key, (2 * v[0] + lean[0], 2 * v[1] + lean[1]), cat.circuit_reach(pole)))
        out.append(key)
    return out
