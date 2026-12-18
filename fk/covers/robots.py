"""``place_roboports``: roboports (Q1, Q4, Q5, Q7, Y12).

Two modes, and the player names one (Q5): ``logistic`` has every logistic chest and logistic
gate among the targets in a roboport's logistic area; ``construction`` has every target in a
roboport's construction area. A robot cover is one logistic network (Q7).

How a cover is made: roboports are placed one at a time, each on the free spot (not a cell to stay
off, not a cell of an entity) whose area holds most of the targets not yet served, the ones
nearest the targets' centroid first among equals; then, while the roboports (standing ones
included) are more than one network, a roboport is placed touching the anchor part that joins most
other parts or comes nearest one, and the search stops when none helps.
"""
from __future__ import annotations

import math

from ..facts import rates as _rates
from ..facts.catalog import Catalog
from ..layout.record import Layout
from ..report import Finding, Misuse
from . import areas as A
from .result import Cover, UNSERVED, IDLE, SPLIT
from .spots import Spots, BoxIndex, centroid2, rank, lazy_greedy

__all__ = ["place_roboports", "check_robots", "MODES"]

MODES = ("logistic", "construction")


def _mode(mode):
    if mode not in MODES:
        raise Misuse(f"place_roboports takes a mode: {' or '.join(MODES)}")   # Q5
    return mode


def _radius(cat, name, mode):
    return (_rates.logistic_radius if mode == "logistic" else _rates.construction_radius)(name, cat)


def _parts(nodes):
    """The networks of ``nodes`` [(key, doubled centre, logistic radius)]: [[key]], in order of
    the first node (Q7)."""
    n = len(nodes)
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    order = sorted(range(n), key=lambda i: nodes[i][1])
    for ii, i in enumerate(order):
        for j in order[ii + 1:]:
            far = 2 * (nodes[i][2] + nodes[j][2])
            if nodes[j][1][0] - nodes[i][1][0] > far:
                break
            if A.touch2(nodes[i][1], nodes[i][2], nodes[j][1], nodes[j][2]):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[max(ri, rj)] = min(ri, rj)
    groups = {}
    for i, nd in enumerate(nodes):
        groups.setdefault(find(i), []).append(nd[0])
    return [sorted(groups[g], key=A.natkey) for g in sorted(groups)]


def _is_bridge(key, nodes, serves):
    """Taking roboport ``key`` out of ``nodes`` splits apart roboports that serve."""
    def count(ns):
        return sum(1 for p in _parts(ns) if any(k in serves for k in p))
    return count([n for n in nodes if n[0] != key]) > count(nodes)


def _targets(layout, cat, mode, targets, exclude=()):
    """The keys the mode asks to be served."""
    ents = layout.entities
    if targets is None:
        keys = [k for k, e in ents.items() if not A.is_roboport(cat, e.name) and k not in exclude]
    else:
        keys = []
        for k in targets:
            if k not in ents:
                raise Misuse(f"place_roboports: target {k} is not in the layout")
            if k not in keys and k not in exclude:
                keys.append(k)
    if mode == "logistic":
        keys = [k for k in keys if A.is_logistic(ents[k], cat)]
    return sorted(keys, key=A.natkey)


def _findings(keys_served, tkeys, nodes, ports, mode, mine, step="place_roboports"):
    out = []
    for k in sorted(tkeys, key=A.natkey):
        if k not in keys_served:
            out.append(Finding(UNSERVED, k, f"not in the {mode if mode == 'logistic' else 'construction'}"
                               " area of a roboport", step=step))
    parts = _parts(nodes) if nodes else []
    served_ports = {pk for pk, ks in ports.items() if ks}
    for pk in sorted(ports, key=A.natkey):
        if pk in mine and not ports[pk] and not _is_bridge(pk, nodes, served_ports):
            out.append(Finding(IDLE, pk, "serves no target", step=step))
    if len(parts) > 1:
        out.append(Finding(SPLIT, "robots", f"{len(parts)} parts: " + "; ".join(
            "{" + ", ".join(p[:6]) + (", ..." if len(p) > 6 else "") + "}" for p in parts),
            step=step))
    return out


def place_roboports(layout, mode=None, targets=None, *, roboport="roboport", standing=(),
                 keep_off=frozenset(), name="robots", catalog=None) -> Cover:
    """Place roboports so robots serve ``layout``. The cover's ``layout`` holds the roboports it
    placed (keys ``+<name>/...``); ``merge`` joins it to the layout a plan pastes.

    ``mode`` is named, one of two (Q5):

    - ``"logistic"``: every logistic chest among the targets stands in a roboport's logistic
      area, so logistic robots fill and empty it. A roboport's logistic area reaches 25 cells
      from its centre (a square of 50 by 50).
    - ``"construction"``: every target stands in a roboport's construction area, so robots
      construct it. That area reaches 55 cells from the centre (110 by 110).

    In either mode the roboports are one logistic network (Q7): each one's logistic area
    touches or overlaps another's, a standing one's included. A site far from the roboports
    that stand is reached by a chain of roboports, each within 50 cells of the last.

    ``targets``: entity keys to serve (default: every entity of ``layout`` the mode serves).
    ``roboport``: the kind to place. ``standing``: keys of roboports in ``layout`` that are worked
    around and counted, never moved (Q3); ``join_standing`` adds the ones a reading holds to
    the layout and returns their keys. ``keep_off``: cells to place nothing on (Z5).

    Returns a ``Cover``: ``layout``, ``served`` (the targets served), ``networks``, and as
    ``findings`` what it could not do (Q10): ``unserved`` a target left out, ``serves-nothing``
    a roboport that serves no target, ``not-one-network`` with the parts.
    """
    _mode(mode)
    cat = catalog or Catalog.load()
    if not A.is_roboport(cat, roboport):
        raise Misuse(f"place_roboports: {roboport} is not a roboport")
    ents = layout.entities
    standing = tuple(standing)
    for k in standing:
        if k not in ents or not A.is_roboport(cat, ents[k].name):
            raise Misuse(f"place_roboports: standing {k} is not a roboport of the layout")
    tkeys = _targets(layout, cat, mode, targets, exclude=standing)
    box = {k: A.entity_box(layout, ents[k], cat) for k in tkeys}
    cen = {k: A.entity_centre2(layout, ents[k], cat) for k in tkeys}
    idx = BoxIndex(32)
    for k in tkeys:
        idx.add(k, box[k])
    size = tuple(cat.size(roboport))
    lean = A.centre2_at(cat, roboport, (0, 0), 0)
    r = _radius(cat, roboport, mode)
    rl = _rates.logistic_radius(roboport, cat)
    r2 = int(round(2 * r))

    def c2_of(o):
        return (2 * o[0] + lean[0], 2 * o[1] + lean[1])

    def reached(c2):
        """The targets whose centre is in the area of a roboport at doubled centre ``c2``."""
        x0, y0, x1, y1 = c2[0] - r2, c2[1] - r2, c2[0] + r2, c2[1] + r2
        area = (math.floor(x0 / 2), math.floor(y0 / 2), math.ceil(x1 / 2), math.ceil(y1 / 2))
        return [k for k in idx.near(area)
                if x0 <= cen[k][0] <= x1 and y0 <= cen[k][1] <= y1]

    left = set(tkeys)
    nodes = []                                   # (key, doubled centre, logistic radius)
    own = {}                                     # roboport key -> the targets it serves
    for k in sorted(standing, key=A.natkey):
        e = ents[k]
        c2 = A.entity_centre2(layout, e, cat)
        nodes.append((k, c2, _rates.logistic_radius(e.name, cat)))
        own[k] = {t for t in reached_by(layout, cat, mode, e, tkeys, cen)}
        left -= own[k]

    spots = Spots(layout, cat, keep_off)
    new = []                                     # (key, origin)
    centre = centroid2(cen[k] for k in left)

    def gain(o):
        return sum(1 for k in reached(c2_of(o)) if k in left)

    def pick(o):
        key = f"+{name}/r{len(new)}"
        new.append((key, o))
        got = set(reached(c2_of(o)))
        own[key] = got
        left.difference_update(got)
        nodes.append((key, c2_of(o), rl))

    pad = int(math.ceil(r)) + max(size)
    cands = set()
    for k in sorted(left, key=A.natkey):
        b = box[k]
        cands.update((x, y) for y in range(b[1] - pad, b[3] + pad + 1)
                     for x in range(b[0] - pad, b[2] + pad + 1))
    lazy_greedy(spots, size, cands, gain, pick, c2_of, centre)

    # join the parts into one logistic network (Q7)
    for _round in range(4 * len(nodes) + 64):
        groups = _parts(nodes)
        if len(groups) < 2:
            break
        byk = {n[0]: n for n in nodes}

        def prank(g):
            return (not any(k in standing for k in g), -len(g), A.natkey(g[0]))
        groups.sort(key=prank)
        anchor, others = [byk[k] for k in groups[0]], [[byk[k] for k in g] for g in groups[1:]]

        def gap(c2, part):
            return min(max(abs(c2[0] - q2[0]), abs(c2[1] - q2[1])) - 2 * (rl + qr)
                       for _k, q2, qr in part)
        now = min(gap(p2, part) for _k, p2, _r in anchor for part in others)
        reach_c = 2 * math.ceil(2 * rl)
        x0 = min(p2[0] for _k, p2, _r in anchor) - reach_c
        x1 = max(p2[0] for _k, p2, _r in anchor) + reach_c
        y0 = min(p2[1] for _k, p2, _r in anchor) - reach_c
        y1 = max(p2[1] for _k, p2, _r in anchor) + reach_c
        cen_ = centroid2(n[1] for g in others for n in g)
        best = None
        for j in range(y0 // 2 - size[1] - 1, y1 // 2 + 2):
            for i in range(x0 // 2 - size[0] - 1, x1 // 2 + 2):
                if not spots.free((i, j), size):
                    continue
                c2 = c2_of((i, j))
                if not any(A.touch2(c2, rl, p2, pr) for _k, p2, pr in anchor):
                    continue
                joined = sum(1 for part in others
                             if any(A.touch2(c2, rl, q2, qr) for _k, q2, qr in part))
                score = (-joined, min(gap(c2, part) for part in others), rank(c2, (i, j), cen_))
                if best is None or score < best[0]:
                    best = (score, (i, j))
        if best is None or (best[0][0] == 0 and best[0][1] >= now):
            break
        o = best[1]
        spots.take(o, size)
        key = f"+{name}/r{len(new)}"
        new.append((key, o))
        own[key] = set(reached(c2_of(o)))
        left.difference_update(own[key])
        nodes.append((key, c2_of(o), rl))

    mine = [layout.entity(k, roboport, o[0], o[1], None) for k, o in new]
    cover_layout = Layout(name=name, node=layout.node, entities={e.key: e for e in mine},
                          covers=(name,))
    served = set().union(*own.values()) if own else set()
    findings = tuple(_findings(served, tkeys, nodes, own, mode, {k for k, _ in new}))
    nets = tuple(tuple(p) for p in _parts(nodes)) if nodes else ()
    lines = (f"robots ({mode}): {len(new)} roboports placed for {len(tkeys)} targets, "
             f"{len(served & set(tkeys))} served",)
    return Cover(name=name, layout=cover_layout, served=tuple(sorted(served, key=A.natkey)),
                 networks=nets, findings=findings, lines=lines)
    # TEST: Q5 a call with neither mode is an error that lists both
    # TEST: Q7 every roboport joins the others through logistic areas that touch
    # TEST: Q3 a standing roboport is counted as serving and worked around
    # TEST: Z5 no roboport stands on a cell to stay off


def reached_by(layout, cat, mode, port, tkeys, cen):
    """The keys among ``tkeys`` (doubled centres ``cen``) in the area of roboport ``port``."""
    c2 = A.entity_centre2(layout, port, cat)
    r2 = int(round(2 * _radius(cat, port.name, mode)))
    return [k for k in tkeys
            if abs(cen[k][0] - c2[0]) <= r2 and abs(cen[k][1] - c2[1]) <= r2]


def check_robots(layout, mode=None, targets=None, *, catalog=None) -> tuple:
    """The same findings from a layout as it stands (Q11). An entity with a condition on the
    logistic network is a target of the logistic mode (Y12)."""
    _mode(mode)
    cat = catalog or Catalog.load()
    ents = layout.entities
    tkeys = _targets(layout, cat, mode, targets)
    cen = {k: A.entity_centre2(layout, ents[k], cat) for k in tkeys}
    ports = {k: e for k, e in ents.items() if A.is_roboport(cat, e.name)}
    nodes = [(k, A.entity_centre2(layout, e, cat), _rates.logistic_radius(e.name, cat))
             for k, e in sorted(ports.items(), key=lambda kv: A.natkey(kv[0]))]
    own = {k: set(reached_by(layout, cat, mode, e, tkeys, cen)) for k, e in ports.items()}
    served = set().union(*own.values()) if own else set()
    out = _findings(served, tkeys, nodes, own, mode, set(ports))
    if mode == "logistic":
        out = [Finding(f.code, f.where, f.msg + ("; it reads the logistic network (Y12)"
                                                 if A.is_logistic(ents[f.where], cat)
                                                 and cat.kind(ents[f.where].name) != "logistic-container"
                                                 else ""),
                       step=f.step) if f.code == UNSERVED else f for f in out]
    # TEST: Y12 an entity with a logistic condition is reported as needing logistic cover
    return tuple(out)
