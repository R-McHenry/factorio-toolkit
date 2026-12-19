"""``place_poles``: poles (Q1, Q4, Q6, Q12, Q13, M31, Y13).

A power cover is one electric network for each power net id it is given (M26). Every pole of one
id joins the others of that id through poles of the cover or through standing poles the player
passes in; poles of different ids are never joined, and the layout's copper wires say so (Y13).
A power port of a switch is served by a copper wire from a pole of that port's power net to that
side of the switch; the poles of a switch's two sides are not joined to each other and may stand
within reach of each other (Q12, Y14).

How a cover is made, for each id in turn: the targets of the id that no standing pole supplies
get their coverage from poles placed one at a time, each on the free spot (not a cell to stay
off, not a cell of an entity, and with no machine of another id in its supply area) whose
supply area holds most of them; then the parts of the network are joined by the shortest chain of poles that
can be placed (a breadth-first search over free spots, one pole a step); then a pole is placed for
each switch side that has none in reach. The wires listed are a spanning forest: the shortest
pairs first, a pair listed only when it joins two parts, and only pairs with a pole of the cover
in them (standing poles keep the wires they have).

With several pole kinds (Q13) the first named is the one placed. A later kind is placed only for
what the kinds before it cannot do: a target none of them has a free spot to supply, a gap no
chain of one of them bridges (the whole chain is then of the later kind), a switch side none of
them reaches. Poles of two kinds join within the lesser of their two wire reaches (Q6).
"""
from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass

from ..facts import rates as _rates
from ..facts.catalog import Catalog
from ..geom import reach as R
from ..layout.record import Layout, WireRec, owner_kind
from ..report import Finding, Misuse
from . import areas as A
from .result import Cover, UNSERVED, IDLE, SPLIT
from .spots import Spots, BoxIndex, centroid2, rank, lazy_greedy

__all__ = ["place_poles", "check_power"]

DEFAULT_ID = "0"
_CAP = 400000                      # nodes one bridge search may visit


@dataclass(frozen=True)
class _P:
    """A pole as the tool sees it."""
    key: str
    name: str
    cell: tuple
    d: object
    c2: tuple
    reach: float
    pid: str
    new: bool


def _mk(cat, key, name, cell, d, pid, new):
    return _P(key, name, (int(cell[0]), int(cell[1])), d, A.centre2_at(cat, name, cell, d),
              A.pole_reach(cat, name), str(pid), new)


@dataclass(frozen=True)
class _K:
    """A pole kind as the tool places it: its size, the supply box and the doubled centre of one
    at origin (0, 0), how far from a target's box a spot of it may stand, and its wire reach."""
    name: str
    size: tuple
    rel: tuple
    lean: tuple
    pad: int
    reach: float

    def area(self, o):
        r = self.rel
        return (r[0] + o[0], r[1] + o[1], r[2] + o[0], r[3] + o[1])

    def c2(self, o):
        return (2 * o[0] + self.lean[0], 2 * o[1] + self.lean[1])


def _kinds(cat, pole):
    """The pole kinds a call names, in order of preference (Q13): one name, or several."""
    names = (pole,) if isinstance(pole, str) else tuple(dict.fromkeys(pole or ()))
    if not names:
        raise Misuse("place_poles: pole= names no pole kind: write one or several of "
                     + ", ".join(sorted(r["name"] for r in cat.electric_poles())))
    out = []
    for n in names:
        if not isinstance(n, str) or not A.is_pole(cat, n):
            raise Misuse(f"place_poles: {n} is not an electric pole")
        size = tuple(cat.size(n))
        out.append(_K(n, size, A.supply_box_at(cat, n, (0, 0), 0), A.centre2_at(cat, n, (0, 0), 0),
                      math.ceil(_rates.supply_area(n, cat)) + max(size), A.pole_reach(cat, n)))
    return tuple(out)


def _short(keys, n=6):
    keys = list(keys)
    return ", ".join(keys[:n]) + (f", ... ({len(keys)})" if len(keys) > n else "")


# -- connection ------------------------------------------------------------------------------

def _components(poles, pairs, reach_keys):
    """The parts of a set of poles: wired pairs ``pairs`` {(a, b)} join, and poles whose keys
    are in ``reach_keys`` join when within reach (Q6). [[key]], each sorted, in order of first."""
    parent = {p.key: p.key for p in poles}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            if A.natkey(ra) < A.natkey(rb):
                parent[rb] = ra
            else:
                parent[ra] = rb

    for a, b in pairs:
        if a in parent and b in parent:
            union(a, b)
    rp = sorted((p for p in poles if p.key in reach_keys), key=lambda p: p.c2)
    if rp:
        far = 2 * max(p.reach for p in rp)
        for i, a in enumerate(rp):
            for b in rp[i + 1:]:
                if b.c2[0] - a.c2[0] > far:
                    break
                if R.within_wire(a.c2, b.c2, a.reach, b.reach):
                    union(a.key, b.key)
    groups = {}
    for p in poles:
        groups.setdefault(find(p.key), []).append(p.key)
    out = [sorted(g, key=A.natkey) for g in groups.values()]
    return sorted(out, key=lambda g: A.natkey(g[0]))


def _bfs(cat, spots, pole, size, srcs, goal, ok, bounds, centre):
    """The shortest chain of origins (nearest the source first) of new poles, each joined to the
    one before and the first to one of ``srcs`` [(doubled centre, reach)], whose last satisfies
    ``goal(doubled centre)``. ``ok(origin)``: may a pole stand there. None when there is none."""
    rn = A.pole_reach(cat, pole)
    lean = A.centre2_at(cat, pole, (0, 0), 0)
    parent, bad = {}, set()
    layer = [(c2, r, None) for c2, r in srcs]
    while layer:
        nxt = []
        for c2s, rs, par in layer:
            r = min(rs, rn)
            cx, cy = c2s[0] / 2, c2s[1] / 2
            for oy in range(math.floor(cy - r) - size[1], math.ceil(cy + r) + size[1] + 1):
                for ox in range(math.floor(cx - r) - size[0], math.ceil(cx + r) + size[0] + 1):
                    o = (ox, oy)
                    if o in parent or o in bad:
                        continue
                    c2 = (2 * ox + lean[0], 2 * oy + lean[1])
                    if not R.within_wire(c2, c2s, rs, rn):
                        continue
                    if not (bounds[0] <= ox <= bounds[2] and bounds[1] <= oy <= bounds[3]) \
                            or not ok(o):
                        bad.add(o)
                        continue
                    parent[o] = par
                    if goal(c2):
                        path, n = [], o
                        while n is not None:
                            path.append(n)
                            n = parent[n]
                        return path[::-1]
                    nxt.append((c2, rn, o))
        if len(parent) > _CAP:
            return None
        layer = sorted(nxt, key=lambda t: rank(t[0], t[2], centre))
    return None


# -- the cover ---------------------------------------------------------------------------------

def _idmap(ids):
    return {k: str(v) for k, v in (ids or {}).items()}


def place_poles(layout, targets=None, *, ids=None, pole="small-electric-pole", standing=(),
                switches=(), keep_off=frozenset(), name="power", catalog=None) -> Cover:
    """Place poles so every target on the grid is in a pole's supply area (Q4): what runs on
    electricity and what feeds it (a generator, a solar panel, an accumulator, an energy
    interface: ``areas.on_the_grid``), so a factory's source stands on its network.

    ``targets``: entity keys to serve (default: every entity of ``layout`` on the grid). ``ids``: {entity key: power net id} (``Design.power`` through
    ``fk.design.power.id_of_entity``; default: one id; a target the map leaves out is of id 0).
    ``pole``: the pole kind to place, or several in order of preference (Q13): a later kind is
    placed only where the kinds before it have no free spot that supplies a target, or no chain
    of them bridges a gap or reaches a switch side.
    ``standing``: keys of poles in ``layout`` that are worked around and counted as serving,
    never moved or removed (Q3, S3). ``switches``: ((switch key, connector, power net id), ...)
    for Q12. ``keep_off``: cells to place nothing on (Z5).
    """
    cat = catalog or Catalog.load()
    kinds = _kinds(cat, pole)
    ents = layout.entities
    standing = tuple(standing)
    for k in standing:
        if k not in ents or not A.is_pole(cat, ents[k].name):
            raise Misuse(f"place_poles: standing {k} is not a pole of the layout")
    for sk, conn, _sid in switches:
        if sk not in ents:
            raise Misuse(f"place_poles: switch {sk} is not in the layout")
    idm = _idmap(ids)

    def id_of(key):
        return idm.get(key, DEFAULT_ID)

    # what is on the grid (draws or feeds), and which of it is a target
    elec = {k: e for k, e in ents.items()
            if not A.is_pole(cat, e.name) and A.on_the_grid(e, cat)}
    if targets is None:
        tkeys = [k for k in sorted(elec, key=A.natkey) if k not in standing]
    else:
        tkeys = []
        for k in targets:
            if k not in ents:
                raise Misuse(f"place_poles: target {k} is not in the layout")
            if k in elec and k not in standing and k not in tkeys:
                tkeys.append(k)
        tkeys.sort(key=A.natkey)
    box = {k: A.entity_box(layout, e, cat) for k, e in elec.items()}
    cen = {k: A.entity_centre2(layout, e, cat) for k, e in elec.items()}
    eidx = BoxIndex()
    for k, b in box.items():
        eidx.add(k, b)
    eid = {k: id_of(k) for k in elec}
    multi = len(set(eid.values()) | {str(s[2]) for s in switches}) > 1

    spots = Spots(layout, cat, keep_off)

    # standing poles by id
    poles = {}                                   # id -> [_P]
    for k in sorted(standing, key=A.natkey):
        e = ents[k]
        pid = e.attr("power") or idm.get(k, DEFAULT_ID)
        poles.setdefault(str(pid), []).append(
            _mk(cat, k, e.name, layout.xy(e), layout.dir(e), pid, False))
    wire_pairs = {}                              # id -> {(a, b)} of the layout's own copper wires
    for w in layout.wires:
        if w.colour == "copper":
            wire_pairs.setdefault(str(w.net), set()).add((w.a, w.b))

    all_ids = sorted({eid[k] for k in tkeys} | set(poles) | {str(s[2]) for s in switches},
                     key=A.natkey)
    new_poles = []                               # [_P], in order placed
    counter = [0]
    unreachable = []                             # (id, [part keys]) when a bridge could not be placed

    def lay(o, pid, kind):
        key = f"+{name}/p{counter[0]}"
        counter[0] += 1
        p = _mk(cat, key, kind.name, o, 0, pid, True)
        new_poles.append(p)
        poles.setdefault(pid, []).append(p)
        return p

    for pid in all_ids:
        mine = [k for k in tkeys if eid[k] == pid]
        unserved = set(mine)
        for p in poles.get(pid, []):
            area = A.supply_box_at(cat, p.name, p.cell, p.d)
            for k in eidx.near(area):
                if k in unserved and R.cells_in_area(box[k], area):
                    unserved.discard(k)
        centre = centroid2(cen[k] for k in mine)

        def denied(o, kind):
            if not multi:
                return False
            area = kind.area(o)
            return any(eid[k] != pid and R.cells_in_area(box[k], area) for k in eidx.near(area))

        # the first kind serves what it has a free spot for; what is left goes to the next (Q13)
        for kind in kinds:
            def gain(o, unserved=unserved, kind=kind):
                area = kind.area(o)
                n = 0
                for k in eidx.near(area):
                    if R.cells_in_area(box[k], area):
                        if eid[k] != pid and multi:
                            return 0
                        if k in unserved:
                            n += 1
                return n

            def pick(o, unserved=unserved, pid=pid, kind=kind):
                area = kind.area(o)
                lay(o, pid, kind)
                for k in eidx.near(area):
                    if k in unserved and R.cells_in_area(box[k], area):
                        unserved.discard(k)

            cands, pad = [], kind.pad
            for k in sorted(unserved, key=A.natkey):
                b = box[k]
                cands.extend((x, y) for y in range(b[1] - pad, b[3] + pad + 1)
                             for x in range(b[0] - pad, b[2] + pad + 1))
            lazy_greedy(spots, kind.size, cands, gain, pick, kind.c2, centre)
            if not unserved:
                break

        # join the parts of the network (Q6)
        def parts():
            ps = poles.get(pid, [])
            return _components(ps, wire_pairs.get(pid, ()), {p.key for p in ps if not p.new} |
                               {p.key for p in ps if p.new})

        def free_ok(o, kind):
            return spots.free(o, kind.size) and not denied(o, kind)

        # a chain of the first kind where one joins a part; of a later kind only where none of
        # the kinds before it joins any part (Q13)
        failed = set()                           # (kind, first key of a part) no chain joins
        while True:
            comps = parts()
            if len(comps) < 2:
                break
            ps = {p.key: p for p in poles[pid]}
            done = False
            for kind in kinds:
                size, rn = kind.size, kind.reach
                for comp in sorted(comps, key=lambda c: (len(c), A.natkey(c[0]))):
                    if (kind.name, comp[0]) in failed:
                        continue
                    others = [ps[k] for c in comps if c is not comp for k in c]
                    far = 2 * math.ceil(max(p.reach for p in others))
                    gidx = {}
                    for g in others:
                        gidx.setdefault((g.c2[0] // far, g.c2[1] // far), []).append(g)

                    def goal(c2, gidx=gidx, far=far, rn=rn):
                        bx, by = c2[0] // far, c2[1] // far
                        return any(R.within_wire(c2, g.c2, rn, g.reach)
                                   for j in (by - 1, by, by + 1) for i in (bx - 1, bx, bx + 1)
                                   for g in gidx.get((i, j), ()))

                    allp = poles[pid]
                    m = math.ceil(rn) * 2 + max(size)
                    bounds = (min(p.cell[0] for p in allp) - m, min(p.cell[1] for p in allp) - m,
                              max(p.cell[0] for p in allp) + m, max(p.cell[1] for p in allp) + m)
                    srcs = [(ps[k].c2, ps[k].reach) for k in comp]
                    path = _bfs(cat, spots, kind.name, size, srcs, goal,
                                lambda o, kind=kind: free_ok(o, kind), bounds,
                                centroid2(p.c2 for p in allp))
                    if path is None:
                        failed.add((kind.name, comp[0]))
                        continue
                    for o in path:
                        spots.take(o, size)
                        lay(o, pid, kind)
                    done = True
                    break
                if done:
                    break
            if not done:
                unreachable.append((pid, comps))
                break

        # the switch sides (Q12)
        for sk, conn, sid in switches:
            if str(sid) != pid:
                continue
            se = ents[sk]
            sc2 = A.entity_centre2(layout, se, cat)
            sreach = A.pole_reach(cat, se.name)
            if any(R.within_wire(p.c2, sc2, p.reach, sreach) for p in poles.get(pid, [])):
                continue
            sb = A.entity_box(layout, se, cat)
            allp = poles.get(pid, [])
            xs = [sb[0], sb[2]] + [p.cell[0] for p in allp]
            ys = [sb[1], sb[3]] + [p.cell[1] for p in allp]
            srcs = [(p.c2, p.reach) for p in allp]
            for kind in kinds:                     # the first kind that reaches the side (Q13)
                size, rn = kind.size, kind.reach

                def sgoal(c2, sc2=sc2, sreach=sreach, rn=rn):
                    return R.within_wire(c2, sc2, rn, sreach)
                m = math.ceil(max(rn, sreach)) * 2 + max(size)
                bounds = (min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m)
                if srcs:
                    path = _bfs(cat, spots, kind.name, size, srcs, sgoal,
                                lambda o, kind=kind: free_ok(o, kind), bounds, (sc2[0], sc2[1]))
                else:                              # no pole of the id yet: the nearest free spot
                    path = None
                    best = None
                    for oy in range(bounds[1], bounds[3] + 1):
                        for ox in range(bounds[0], bounds[2] + 1):
                            c2 = kind.c2((ox, oy))
                            if sgoal(c2) and free_ok((ox, oy), kind):
                                sc = rank(c2, (ox, oy), sc2)
                                if best is None or sc < best[0]:
                                    best = (sc, (ox, oy))
                    path = [best[1]] if best else None
                if path:
                    for o in path:
                        spots.take(o, size)
                        lay(o, pid, kind)
                    break

    # a pole placed for the chain that a later one made needless goes (the search is greedy)
    for pid in sorted(poles, key=A.natkey):
        _prune(cat, pid, poles, new_poles, wire_pairs.get(pid, ()), box, eidx, eid, multi,
               [(layout, ents[sk]) for sk, _c, sid in switches if str(sid) == pid
                for sk in [sk]])
    # keys follow the order placed, with no gap
    renum = {p.key: f"+{name}/p{i}" for i, p in enumerate(new_poles)}
    new_poles = [dataclasses.replace(p, key=renum[p.key]) for p in new_poles]
    for pid in poles:
        poles[pid] = [dataclasses.replace(p, key=renum[p.key]) if p.new else p for p in poles[pid]]

    # the wires: a spanning forest (shortest pairs first) over every id
    wires = []
    for pid in sorted(poles, key=A.natkey):
        ps = poles[pid]
        parent = {p.key: p.key for p in ps}

        def find(a, parent=parent):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for a, b in wire_pairs.get(pid, ()):
            if a in parent and b in parent:
                parent[find(a)] = find(b)
        old = [p for p in ps if not p.new]
        for i, a in enumerate(old):                # standing poles within reach are joined already
            for b in old[i + 1:]:
                if R.within_wire(a.c2, b.c2, a.reach, b.reach):
                    parent[find(a.key)] = find(b.key)
        edges = []
        for i, a in enumerate(ps):
            for b in ps[i + 1:]:
                if (a.new or b.new) and R.within_wire(a.c2, b.c2, a.reach, b.reach):
                    edges.append((R.dist2_sq(a.c2, b.c2), A.natkey(a.key), A.natkey(b.key),
                                  a.key, b.key))
        for _d, _ka, _kb, a, b in sorted(edges):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
                wires.append(WireRec(pid, "copper", *sorted((a, b), key=A.natkey)))
    for sk, conn, sid in switches:
        pid = str(sid)
        se = ents[sk]
        sc2 = A.entity_centre2(layout, se, cat)
        sreach = A.pole_reach(cat, se.name)
        near = [p for p in poles.get(pid, []) if R.within_wire(p.c2, sc2, p.reach, sreach)]
        if near:
            p = min(near, key=lambda p: (R.dist2_sq(p.c2, sc2), A.natkey(p.key)))
            end = f"{sk}.{conn}"
            wires.append(WireRec(pid, "copper", *sorted((p.key, end), key=A.natkey)))
    wires.sort(key=lambda w: (A.natkey(w.net), A.natkey(w.a), A.natkey(w.b)))

    # the cover as a layout of its own (Q1)
    mine = [layout.entity(p.key, p.name, p.cell[0], p.cell[1], None, {"power": p.pid})
            for p in new_poles]
    cover_layout = Layout(name=name, node=layout.node, entities={e.key: e for e in mine},
                          covers=(name,), wires=tuple(wires))

    # the findings come from the same reading as a check (Q11)
    merged = layout.with_entities(add=mine)._replace(
        wires=tuple(layout.wires) + tuple(wires), covers=tuple(layout.covers) + (name,))
    judged = _judge(merged, cat, tkeys, {k: id_of(k) for k in tkeys}, switches,
                    reach_keys={p.key for p in poles_all(poles) if not p.new},
                    idle_of={p.key for p in new_poles},
                    pole_keys={p.key for p in poles_all(poles)},
                    pids={p.key: p.pid for p in poles_all(poles)})
    findings = list(judged.findings)
    nets = tuple(tuple(c) for c in judged.networks)
    by_kind = ""
    if len(kinds) > 1:                           # which kinds the cover came to use (Q13)
        by_kind = " (" + ", ".join(
            f"{sum(1 for p in new_poles if p.name == k.name)} {k.name}" for k in kinds) + ")"
    lines = (f"power: {len(new_poles)} poles placed{by_kind} for {len(tkeys)} targets, "
             f"{len(judged.served)} served, {len(nets)} network{'s' if len(nets) != 1 else ''}",)
    return Cover(name=name, layout=cover_layout, served=tuple(sorted(judged.served, key=A.natkey)),
                 networks=nets, findings=tuple(findings), lines=lines)
    # TEST: Q13 tests/test_power_kinds_budget.py a gap the first kind cannot bridge is joined
    #       by the second, the first used wherever it serves; one name gives the same cover
    # TEST: Q1 the result holds only its own entities; the input layout is unchanged
    # TEST: Q6 one network per id; poles of different ids are not joined
    # TEST: Q12 a switch's two sides are served and not joined
    # TEST: M31 the cover takes the power net ids as input
    # TEST: Q3 a standing pole is worked around, counted as serving, never moved or removed
    # TEST: Z5 no pole stands on a cell to stay off


def _prune(cat, pid, poles, new_poles, pairs, box, eidx, eid, multi, switch_ents):
    """Take out the poles of the cover that serve no target no other pole serves, join nothing
    that would fall apart, and are no switch side's only pole, the last placed first."""
    ps = poles.get(pid, [])
    area = {p.key: A.supply_box_at(cat, p.name, p.cell, p.d) for p in ps}
    serves = {}
    for p in ps:
        serves[p.key] = {k for k in eidx.near(area[p.key])
                         if R.cells_in_area(box[k], area[p.key]) and (not multi or eid[k] == pid)}
    count = {}
    for v in serves.values():
        for k in v:
            count[k] = count.get(k, 0) + 1
    sw = [(A.centre2_at(cat, e.name, lay.xy(e), lay.dir(e)), A.pole_reach(cat, e.name))
          for lay, e in switch_ents]
    for p in reversed([q for q in ps if q.new]):
        if any(count[k] == 1 for k in serves[p.key]):
            continue
        rest = [q for q in poles[pid] if q.key != p.key]
        if any(R.within_wire(p.c2, c2, p.reach, r)
               and not any(R.within_wire(q.c2, c2, q.reach, r) for q in rest) for c2, r in sw):
            continue
        keys = {q.key for q in rest}
        before = len(_components(poles[pid], pairs, {q.key for q in poles[pid]}))
        if rest and len(_components(rest, pairs, keys)) > before:
            continue
        poles[pid] = rest
        new_poles[:] = [q for q in new_poles if q.key != p.key]
        for k in serves[p.key]:
            count[k] -= 1


def poles_all(poles):
    return [p for ps in poles.values() for p in ps]


# -- the reading of a layout ----------------------------------------------------------------------

@dataclass(frozen=True)
class _Judged:
    findings: tuple
    served: frozenset
    networks: tuple


def _judge(layout, cat, tkeys, tid, switches, reach_keys=frozenset(), idle_of=None,
           pole_keys=None, pids=None):
    """Judge a layout as it stands: ``tkeys`` the targets, ``tid`` {target key: id} for those
    whose id is known, ``switches`` the switch sides; poles are every electric pole of the
    layout, of the id in their ``power`` attribute (else 0). Poles are joined by the layout's
    copper wires, and by reach among ``reach_keys``. ``idle_of``: the keys of poles to report
    when they serve nothing (None: every pole). ``pole_keys``: the poles to read (None: every
    pole of the layout); ``pids``: {pole key: id} where the attribute does not say."""
    ents = layout.entities
    poles = {}
    for k, e in ents.items():
        if A.is_pole(cat, e.name) and (pole_keys is None or k in pole_keys):
            poles[k] = _mk(cat, k, e.name, layout.xy(e), layout.dir(e),
                           e.attr("power") or (pids or {}).get(k, DEFAULT_ID), False)
    pairs, wired_to = {}, {}

    def end_of(text):
        if text in ents or "." not in text:
            return text, ""
        k, c = text.rsplit(".", 1)
        return (k, c) if k in ents else (text, "")

    for w in layout.wires:
        if w.colour != "copper":
            continue
        (a, ca), (b, cb) = end_of(w.a), end_of(w.b)
        pairs.setdefault(str(w.net), set()).add((a, b))
        for x, y, c in ((a, b, cb), (b, a, ca)):
            if x in poles and y not in poles:
                wired_to.setdefault(y, set()).add((x, c))
    ids = sorted({p.pid for p in poles.values()}, key=A.natkey)
    findings = []

    # what each pole supplies
    idx = BoxIndex()
    tbox = {}
    for k in tkeys:
        tbox[k] = A.entity_box(layout, ents[k], cat)
        idx.add(k, tbox[k])
    serves = {k: [] for k in poles}
    served = set()
    for k, p in poles.items():
        area = A.supply_box_at(cat, p.name, p.cell, p.d)
        for t in idx.near(area):
            if R.cells_in_area(tbox[t], area) and (t not in tid or tid[t] == p.pid):
                serves[k].append(t)
                served.add(t)
    for t in sorted(tkeys, key=A.natkey):
        if t not in served:
            want = f" of power net {tid[t]}" if t in tid else ""
            src = (": a source of power that is on no network"
                   if A.feeds_electricity(ents[t], cat) else "")
            findings.append(Finding(UNSERVED, t, f"not in the supply area of a pole{want}{src}",
                                    step="place_poles"))

    # networks (Q6): one for each id
    networks = []
    for pid in ids:
        ps = [p for p in poles.values() if p.pid == pid]
        pr = pairs.get(pid, set())
        rk = {p.key for p in ps if p.key in reach_keys}
        comps = _components(ps, pr, rk)
        networks.extend(comps)
        if len(comps) > 1:
            findings.append(Finding(SPLIT, f"power {pid}",
                                    f"{len(comps)} parts: " + "; ".join(
                                        "{" + _short(c) + "}" for c in comps),
                                    step="place_poles"))
        # a pole that serves nothing and joins nothing that serves
        for p in ps:
            if serves[p.key] or (idle_of is not None and p.key not in idle_of) \
                    or any(x == p.key for ws in wired_to.values() for x, _c in ws):
                continue
            rest = [q for q in ps if q.key != p.key]
            after = len(_components(rest, pr, rk)) if rest else 0
            if not after > len(comps):
                findings.append(Finding(IDLE, p.key, f"serves no target (power net {pid})",
                                        step="place_poles"))

    # the switch sides (Q12): a copper wire from a pole of the id to the connector
    for sk, conn, sid in switches:
        ok = any(x in poles and poles[x].pid == str(sid) and c == conn
                 for x, c in wired_to.get(sk, ()))
        if not ok:
            findings.append(Finding(UNSERVED, f"{sk}.{conn}",
                                    f"no copper wire from a pole of power net {sid}",
                                    step="place_poles"))
    return _Judged(tuple(findings), frozenset(served), tuple(tuple(c) for c in networks))


def check_power(layout, targets=None, *, ids=None, switches=(), catalog=None) -> tuple:
    """The same findings from a layout as it stands, whatever placed it (Q11, B10).

    The targets (default) are every entity on the grid: what draws power and what feeds it, so
    a source no pole supplies is reported unserved (Q4, Q10). The poles are every electric pole
    of ``layout`` (the id of one is its ``power`` attribute) but those a wire owns (owner
    ``=<wire path>``: the poles ``place_wires`` places to carry a circuit wire, with no copper, Y13),
    joined by the layout's copper wires; a layout with no copper wire at all is read as joined by
    reach. ``ids``, when given, makes a target served only by a pole of its own id."""
    cat = catalog or Catalog.load()
    ents = layout.entities
    idm = _idmap(ids)
    elec = {k: e for k, e in ents.items()
            if not A.is_pole(cat, e.name) and A.on_the_grid(e, cat)}
    if targets is None:
        tkeys = sorted(elec, key=A.natkey)
    else:
        tkeys = []
        for k in targets:
            if k not in ents:
                raise Misuse(f"check power: target {k} is not in the layout")
            if k in elec and k not in tkeys:
                tkeys.append(k)
    # a pole a wire owns (``=<wire path>``, placed by ``circuits.lay`` to carry a circuit wire)
    # carries no copper (Y13): it is no power pole, and the check reads it as no pole at all
    poles = frozenset(k for k, e in ents.items()
                      if A.is_pole(cat, e.name) and owner_kind(e.owner) != "wire")
    coppered = any(w.colour == "copper" for w in layout.wires)
    reach_keys = frozenset() if coppered else poles
    # TEST: Q10 Q11 an unserved target, a pole that serves nothing, a split network with its parts
    # TEST: Q11 Y13 a pole a wire owns is neither a part of a power network nor a pole serving nothing
    return _judge(layout, cat, tkeys, {k: idm[k] for k in tkeys if k in idm}, tuple(switches),
                  reach_keys=reach_keys, pole_keys=poles).findings
