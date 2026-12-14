"""What one net's reading takes in: its own pieces and the pieces they meet (J7, pass 46).

The judge reads a net (``calls.judge_net``, ``net_met``, ``net_carried``) on the part of the
layout that net can come to, never on the whole layout: the rest is never built into the carrier
graph, the lane graph or the flow network. The answer is the one the whole layout gives, by
construction (below), and the debug switch ``FK_JUDGE_SCOPE_CHECK=1`` makes every scoped reading
also read the whole layout and stop where the two differ.

**The scope.** ``K`` is the set of entities the reading *passes through*: the net's own pieces
(every entity whose ``net`` attribute or ``~`` owner names one of its parts), the entities its
connections stand on, and everything a traversal of the judge reaches from them and goes on from:

- the trace of its items (``leaks``): forward along every edge from its drivers, a machine
  reached and not passed (unless it is a driver's own);
- the nodes it may ride (``lanes.usable``) forward and backward from every connection, through
  machines too (the first-come order, ``flow._hops``, passes machines);
- each consumer's feeds two steps back (``reach.feeds``) and the head of each feed belt
  (``reach._head``);
- for a fluid net, every fluid box joined to its boxes through pipes, tanks and pumps (the reach,
  the joins its leaks read, and its pipe runs whole, ``carriers.long_pipes``).

The sub-layout read is ``K`` and its margin: every entity that can have an edge to or from a
``K`` entity (the cells around it, the inserters whose hands are on it, the drills dropping on
it, the undergrounds and pipes-to-ground on its axis within reach, both ways), the cells around
those (a belt edge's kind, curve or side-load, and a drop's lane read the target's feeders), their
hands' cells (an inserter's rate reads what it picks from and drops on), the entities every
connection touching them stands on, and every entity sharing a cell with any of these (the
graph's first claim of a cell). Built on that sub-layout, every node of ``K`` has the edges and
the capacities it has on the whole layout; the traversals are then made again on it, and where
they reach past ``K`` the scope grows and is built again, until they stay in ``K`` (the fixed
point). At the fixed point every traversal from the net's ends goes through the same nodes along
the same edges as on the whole layout, so every figure the judge makes for the net from them is
the same.

**What is not a traversal.** The busy-lane pass (``flow.solve``) reads every inserter the net may
ride that drops onto a lane it may ride, anywhere: one far from the net, which no flow reaches,
can still keep the pass from settling in its first round, where its rate onto an empty lane is
above the lane's (an "eager" drop: an unnamed inserter onto an unnamed belt). Those far drops are
handed to the reading as constants (``LaneGraph.ghosts``: each one's rate and what it can put on
its empty lane), so the pass runs as it runs on the whole layout. Every node outside the scope is
otherwise only a blocked cell: nothing of it is read.
"""
from __future__ import annotations

import os

from ..facts import arms as armsmod
from ..facts import rates
from . import carriers as carriersmod
from . import lanes as lanesmod

__all__ = ["scoped", "Scope", "check_on", "eager_drops"]

_BELTS = frozenset({"transport-belt", "underground-belt", "splitter"})
_RUN = frozenset({"pipe", "pipe-to-ground", "storage-tank", "pump"})
_STEPS = {0: (0, -1), 4: (1, 0), 8: (0, 1), 12: (-1, 0)}
_CARRY = ("straight", "turn", "tunnel", "side", "ug_side")
_ROUNDS = 64


def check_on() -> bool:
    """The debug switch: every scoped reading is also read on the whole layout and the two must
    be the same (``FK_JUDGE_SCOPE_CHECK=1``)."""
    return os.environ.get("FK_JUDGE_SCOPE_CHECK", "") not in ("", "0")


# -- the index of a layout ------------------------------------------------------------------------
#: the cells of an entity object, by its key and the object (``_cells_of``): an entity is a value
#: shared by the layouts made from one another, so a layout's index reads most cells from here
_CELLS: dict = {}
_CELLS_MAX = 400_000


class _Index:
    """What the scope reads of a whole layout: where each entity stands, by cell; the inserters'
    hands and the drills' drops by the cell they reach; the entities each net name labels. Made
    once per layout value (kept on it, as ``Layout.at``'s index is)."""

    def __init__(self, layout, cat):
        self.layout = layout
        self.cat = cat
        node = layout.node
        self.cells = {}                     # key -> tuple of cells ((), where it has none)
        self.at = {}                        # cell -> [key, ...] in the layout's own order
        self.kind = {}                      # key -> prototype type ("" unknown)
        self.names = {}                     # net word -> {key}
        self.hand = {}                      # inserter key -> (pick cell, drop cell)
        self.hand_at = {}                   # cell -> [inserter key]
        self.drop_at = {}                   # cell -> [key] of what drops there itself (a drill)
        self.drop = {}                      # key -> its own drop cell
        at, names, hand_at, drop_at = self.at, self.names, self.hand_at, self.drop_at
        for k, e in layout.entities.items():
            kind, cells, words, h, dc = _record(layout, cat, e, node)
            self.kind[k] = kind
            self.cells[k] = cells
            for c in cells:
                at.setdefault(c, []).append(k)
            for w in words:
                names.setdefault(w, set()).add(k)
            if h is not None:
                self.hand[k] = h
                for c in h:
                    hand_at.setdefault(c, []).append(k)
            if dc is not None:
                self.drop[k] = dc
                drop_at.setdefault(dc, []).append(k)
        self._eager = None

    def on(self, cells):
        """Every key standing on any of ``cells``."""
        out = set()
        for c in cells:
            out.update(self.at.get(c, ()))
        return out

    def ring(self, key, r=1):
        """Every key on a cell within ``r`` (both axes) of entity ``key``'s cells."""
        out = set()
        at = self.at
        for x, y in self.cells.get(key, ()):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    out.update(at.get((x + dx, y + dy), ()))
        return out

    def eager(self):
        """[(inserter key, its rate, what it can put on its empty lane, the belt key)]: every
        unnamed inserter of the layout dropping onto an unnamed belt lane whose rate is above
        what the empty lane takes (``flow.solve``'s busy-lane pass, F1)."""
        if self._eager is None:
            self._eager = eager_drops(self)
        return self._eager


def _drop_cell(cat, name, cell, d):
    try:
        got = cat.drop_cell(name, cell, d)
    except (KeyError, ValueError):
        return None
    return None if got is None else (int(got[0]), int(got[1]))


def _record(layout, cat, e, node):
    """(type, cells, net words, hand cells or None, own drop cell or None) of an entity: read
    once per entity object, node and catalog (an entity is an immutable value; the record is a
    function of it, its node and the catalog alone, so it cannot go stale)."""
    got = _CELLS.get(e.key)
    if got is not None and got[0] is e and got[1] is node and got[2] is cat:
        return got[3]
    try:
        kind = cat.kind(e.name)
    except KeyError:
        kind = ""
    try:
        cells = tuple(sorted(layout.cells(cat, e)))
    except (ValueError, KeyError):
        cells = ()
    words = frozenset(_words(e))
    h = dc = None
    if kind:
        d = int(layout.dir(e) or 0) % 16
        if kind == "inserter":
            arms = {a: e.attr(a) for a in ("pick", "drop") if e.attr(a)}
            t = armsmod.tiles(e.name, d, arms, tuple(layout.xy(e)))
            if t is not None:
                h = (tuple(t[0]), tuple(t[1]))
        elif d in _STEPS and e.name not in carriersmod._FLUID_DRILLS \
                and hasattr(cat, "drop_cell"):
            memo_drop = cat.__dict__.setdefault("_scope_has_drop", {})
            has = memo_drop.get((e.name, d))
            if has is None:
                has = memo_drop[(e.name, d)] = _drop_cell(cat, e.name, (0, 0), d) is not None
            if has:
                dc = _drop_cell(cat, e.name, tuple(layout.xy(e)), d)
    rec = (kind, cells, words, h, dc)
    if len(_CELLS) > _CELLS_MAX:
        _CELLS.clear()
    _CELLS[e.key] = (e, node, cat, rec)
    return rec


def _words(e) -> set:
    """Every net name an entity is labelled with: its ``net`` attribute's names and its ``~``
    owner's, each also without a part suffix (``c0:p3`` -> ``c0``, as the judge's underground
    ends read them)."""
    out = set(carriersmod.net_names(e.attr("net") or ""))
    o = e.owner
    if o.startswith("~"):
        out.add(o[1:])
        out.update(x for x in o[1:].replace("+", "|").split("|") if x)
    return out | {x.split(":", 1)[0] for x in out}


def index_of(layout, cat) -> _Index:
    idx = layout.__dict__.get("_scope_index")
    if idx is None or idx.cat is not cat:
        idx = _Index(layout, cat)
        object.__setattr__(layout, "_scope_index", idx)     # a cache of this value, not a field
    return idx


def eager_drops(idx) -> tuple:
    """The eager drops of a whole layout (``_Index.eager``), as the lane graph rates them: the
    inserter's rate onto its belt (``lanes.build``: the belt it drops on, whether it picks from
    a belt, its swing) against the belt's lane rate."""
    from .. import force as _force
    cat, layout = idx.cat, idx.layout
    out = []
    force_key = _force.stated()
    for k, h in sorted(idx.hand.items()):
        e = layout.entities[k]
        if e.attr("net"):
            continue
        dst = _first(idx, h[1])
        src0 = _first(idx, h[0])
        # one inserter's reading is a function of it, the entities it picks from and drops on,
        # the node, the catalog and the stated force: read again only where one of them differs
        memo = (e, layout.entities.get(dst) if dst else None,
                layout.entities.get(src0) if src0 else None, layout.node, cat, force_key)
        got = _EAGER.get(k)
        if got is not None and len(got[0]) == len(memo) and all(
                a is b or a == b for a, b in zip(got[0], memo)):
            if got[1] is not None:
                out.append(got[1])
            continue
        row = _eager_one(idx, k, e, h, dst, src0)
        if len(_EAGER) > _CELLS_MAX:
            _EAGER.clear()
        _EAGER[k] = (memo, row)
        if row is not None:
            out.append(row)
    return tuple(out)


#: one inserter's eager reading (``eager_drops``), by its key, with what it was read from
_EAGER: dict = {}


def _eager_one(idx, k, e, h, dst, src):
    """``eager_drops``' reading of one unnamed inserter: (key, rate, put, belt) or None."""
    from .. import force as _force
    cat, layout = idx.cat, idx.layout
    if dst is None or idx.kind.get(dst) not in ("transport-belt", "underground-belt"):
        return None
    de = layout.entities[dst]
    if de.attr("net") or not cat.entity(de.name).get("belt_speed"):
        return None
    from_belt = False
    if src is not None:
        sk = idx.kind.get(src)
        if sk in _BELTS:
            se = layout.entities[src]
            from_belt = sk != "underground-belt" or se.attr("ug") in ("in", "out")
    hand, bulk = _force.hands()
    d = int(layout.dir(e) or 0) % 16
    arms = {a: e.attr(a) for a in ("pick", "drop") if e.attr(a)}
    node = carriersmod.Node(k, e.name, "inserter", None, tuple(layout.xy(e)), d, (),
                            arms=arms or None)
    base = rates.inserter_rate(e.name, hand, bulk, onto_belt=de.name, cat=cat,
                               turn=lanesmod._turn_of(node), from_belt=from_belt)
    base = lanesmod.INF if base is None else base
    lane = rates.belt_lane_rate(de.name, cat)
    put = rates.onto_busy_lane(base, lane, 0.0)
    if put is not None and put < base - 1e-9:
        return (k, base, put, dst)
    return None


def _first(idx, cell):
    """The key the carrier graph gives a cell: the first in key order of those standing on it
    (``carriers._add_node``)."""
    ks = [k for k in idx.at.get(cell, ()) if idx.kind.get(k)]
    return min(ks) if ks else None


# -- the scope ------------------------------------------------------------------------------------
class Scope:
    """A net's scope on a layout: the sub-layout read (``layout``), the keys passed through
    (``inside``), and the eager drops outside it (``ghosts``)."""

    def __init__(self, layout, inside, ghosts, rounds):
        self.layout = layout
        self.inside = inside
        self.ghosts = ghosts
        self.rounds = rounds


def _conn_cells(fc, node_cells=None) -> set:
    """Every cell a connection's end is read from: its edge's two cells, its cells."""
    from .flat import across
    out = set(fc.cells)
    if fc.edge is not None:
        out.add(tuple(fc.edge[0]))
        out.add(across(fc.edge))
    return out


def _rings2(fc) -> set:
    """The cells the shortfall's bounds read around a cell connection (its two rings)."""
    cells = set(fc.cells)
    out = set()
    for x, y in cells:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            out.add((x + dx, y + dy))
            out.add((x + 2 * dx, y + 2 * dy))
    return out


class _Conns:
    """Every connection of the flat design by the cells it is read from (a margin entity's
    connections are resolved as on the whole layout)."""

    def __init__(self, flat):
        self.by_cell = {}
        for fn in flat.nets:
            for c in fn.connections:
                cs = _conn_cells(c)
                for x in cs:
                    self.by_cell.setdefault(x, []).append(cs)


def _sorts(layout) -> bool:
    """Does a splitter of ``layout`` carry a ``filter`` (cached on the layout)?"""
    got = layout.__dict__.get("_fk_sorts")
    if got is None:
        got = any("splitter" in e.name and e.attr("filter") for e in layout.entities.values())
        try:
            layout.__dict__["_fk_sorts"] = got
        except (AttributeError, TypeError):
            pass
    return got


def scoped(flat, layout, cat, fns, extra=()) -> Scope:
    """The scope of the flat nets ``fns`` on ``layout`` (see the module docstring)."""
    # TEST: J7 tests/test_judge_p46_scope.py a scoped reading equals the whole reading; a piece of
    #       another net's belt the net side-loads onto is in its scope; a far copy is not
    if _sorts(layout):
        # F1 (pass 62): a filtered splitter stops a lane where its filter's side takes its item
        # to no consumer of it (``lanes.stopped``): that reads the item's consumers wherever they
        # stand, so a layout with one is read whole
        return None
    idx = index_of(layout, cat)
    home = flat.__dict__.get("_base", flat)          # the flattening this flat design shares
    conns = home.__dict__.get("_scope_conns")
    if conns is None:
        conns = _Conns(flat)
        object.__setattr__(home, "_scope_conns", conns)
    names = set()
    for fn in fns:
        names.update(fn.parts)
        names.add(fn.net)
    seeds = set()
    for w in names:
        seeds |= idx.names.get(w, set())
    for fn in fns:
        for c in fn.connections:
            seeds |= idx.on(_conn_cells(c))
            if c.machine and c.machine in idx.cells:
                seeds.add(c.machine)
    extra_keys = set()
    for fn in fns:
        for c in fn.connections:
            extra_keys |= idx.on(_rings2(c))
    extra_keys |= set(extra)
    inside = set(seeds)
    rounds = 0
    while True:
        rounds += 1
        keep, near = _margin(idx, conns, inside)
        keep |= extra_keys
        sub = _sub(layout, keep)
        sub_flat = _with_layout(flat, sub)
        g = carriersmod.graph(sub, cat)
        lg = lanesmod.build(g, cat, sub_flat)
        reached = _passed(lg, g, sub_flat, fns)
        if reached <= inside or rounds >= _ROUNDS:
            break
        inside |= reached
    if not reached <= inside:
        return None                            # no fixed point in reach: read the whole layout
    # the busy-lane pass reads the drops of the inserters next to the scope from the graph (their
    # hands' cells are in it, so their rates are the whole layout's); every other eager drop is a
    # constant (the module docstring)
    ghosts = tuple(((k, ""), base, put) for k, base, put, _dst in idx.eager() if k not in near)
    sc = Scope(sub, frozenset(inside), ghosts, rounds)
    lg.scope_near = frozenset(near)
    lg.ghosts = ghosts
    sc.graph, sc.lanes = g, lg
    return sc


def _sub(layout, keep):
    """The layout of the entities ``keep`` only, in the layout's own order (``Layout.
    with_entities`` with every other key removed, made in one pass)."""
    import dataclasses
    return dataclasses.replace(layout, entities={k: e for k, e in layout.entities.items()
                                                 if k in keep})


def _with_layout(flat, layout):
    import dataclasses
    return dataclasses.replace(flat, layout=layout)


def _margin(idx, conns, inside) -> tuple:
    """(``inside`` and its margin, the entities next to ``inside``: the module docstring)."""
    near = set(inside)
    for k in inside:
        near |= _neighbours(idx, k)
    keep = set(near)
    for k in near:
        keep |= idx.ring(k, 1)
        h = idx.hand.get(k)
        if h is not None:
            keep |= idx.on(h)
        for cs in _conns_on(idx, conns, k):
            keep |= idx.on(cs)
    # the graph's first claim of a cell: every entity on a cell of a kept one
    for k in list(keep):
        for c in idx.cells.get(k, ()):
            keep.update(idx.at.get(c, ()))
    return keep, near


def _conns_on(idx, conns, k):
    out = []
    for c in idx.cells.get(k, ()):
        out.extend(conns.by_cell.get(c, ()))
    return out


def _neighbours(idx, k) -> set:
    """Every entity that can have an edge to or from entity ``k`` on the whole layout."""
    out = idx.ring(k, 1)
    cells = idx.cells.get(k, ())
    for c in cells:
        out.update(idx.hand_at.get(c, ()))
        out.update(idx.drop_at.get(c, ()))
    h = idx.hand.get(k)
    if h is not None:
        out |= idx.on(h)
    dc = idx.drop.get(k)
    if dc is not None:
        out.update(idx.at.get(dc, ()))
    kind = idx.kind.get(k)
    e = idx.layout.entities[k]
    if kind == "underground-belt":
        reach = int(idx.cat.entity(e.name).get("max_distance") or carriersmod._UG_REACH)
        out |= _axis(idx, k, reach)
    if kind and idx.cat.has_fluid_boxes(e.name):
        layout = idx.layout
        d = int(layout.dir(e) or 0) % 16
        try:
            boxes = idx.cat.fluid_boxes(e.name, cell=tuple(layout.xy(e)), d=d,
                                        recipe=e.attr("recipe"), resource=e.attr("resource"))
        except (KeyError, ValueError):
            boxes = ()
        for b in boxes:
            for c in b.conns:
                if c.target is not None:
                    out.update(idx.at.get(tuple(c.target), ()))
                step = _STEPS.get(c.dir)
                if c.type != "normal" and step:
                    t = tuple(c.tile)
                    for n in range(1, int(c.reach or 0) + 1):
                        out.update(idx.at.get((t[0] + n * step[0], t[1] + n * step[1]), ()))
    return out


def _axis(idx, k, reach) -> set:
    """Every entity on the axis of underground end ``k`` within ``reach`` cells, both ways."""
    e = idx.layout.entities[k]
    d = int(idx.layout.dir(e) or 0) % 16
    if d not in _STEPS:
        return set()
    x, y = tuple(idx.layout.xy(e))
    out = set()
    for s in (1, -1):
        dx, dy = _STEPS[d]
        for n in range(1, reach + 1):
            out.update(idx.at.get((x + s * n * dx, y + s * n * dy), ()))
    return out


def _passed(lg, g, flat, fns) -> set:
    """The keys of every node a traversal of the judge goes on from, for the nets ``fns`` (the
    module docstring), on the lane graph ``lg`` of a sub-layout."""
    out = set()
    nodes = lg.nodes
    outs, inn = lg.out, lg.inn
    for fn in fns:
        if fn.fluid:
            out |= _fluid_passed(lg, g, fn)
            continue
        ends = []
        drivers = []
        consumers = []
        for c in fn.connections:
            if c.fluid:
                continue
            ns = lanesmod.nodes_of(lg, c)
            ends.extend(ns)
            (consumers if c.role == "consumer" else drivers).extend(ns)
        origin = set(drivers)
        # the trace of its items: forward along every edge, a machine reached and not passed
        seen = set(drivers)
        todo = list(drivers)
        while todo:
            v = todo.pop()
            if nodes[v].kind == "machine" and v not in origin:
                continue
            out.add(v[0])
            for e in outs.get(v, ()):
                if e.dst not in seen:
                    seen.add(e.dst)
                    todo.append(e.dst)
        ok = lanesmod.usable(lg, fn.net) | set(ends)
        # what it may ride, forward and backward from every end, through machines
        for adj, pick in ((outs, "dst"), (inn, "src")):
            seen = set(ends)
            todo = list(ends)
            while todo:
                v = todo.pop()
                out.add(v[0])
                for e in adj.get(v, ()):
                    w = getattr(e, pick)
                    if w in ok and w not in seen:
                        seen.add(w)
                        todo.append(w)
        # each consumer's feeds two steps back, and the head of each feed belt
        from .reach import feeds
        for v in consumers:
            key = v[0]
            out.add(key)
            for e in inn.get((key, ""), ()):
                out.add(e.src[0])
            for belt, lanes in feeds(lg, key):
                out.add(belt)
                if "" not in lanes:
                    out |= _head_walk(lg, belt)
    return out


def _head_walk(lg, belt) -> set:
    """The belts ``reach._head`` reads walking back from ``belt``, and the ones it looks at."""
    seen = {belt}
    out = {belt}
    while True:
        preds = {e.src[0] for s in "LR" for e in lg.inn.get((belt, s), ()) if e.via in _CARRY}
        out |= preds
        if len(preds) != 1:
            return out
        (prev,) = preds
        pn = lg.nodes.get((prev, "L"), lg.nodes.get((prev, "R")))
        if prev in seen or pn is None or pn.kind != "lane":
            return out
        succ = {e.dst[0] for s in "LR" for e in lg.out.get((prev, s), ()) if e.via in _CARRY}
        out |= succ
        if succ != {belt}:
            return out
        seen.add(prev)
        belt = prev


def _fluid_passed(lg, g, fn) -> set:
    """A fluid net: every fluid box joined to its ends' boxes and its own pipes' boxes through
    pipes, tanks and pumps (any net's), both ways; the machines' boxes reached, not passed."""
    starts = set()
    for c in fn.connections:
        starts.update(lanesmod.boxes_of(lg, c))
    names = set(fn.parts) | {fn.net}
    for nid in g.boxes:
        if names & set(g.nodes[nid[0]].nets):
            starts.add(nid)
    adj = {}
    for a, b, _via in g.joins:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    for a, rows in g.fluid.items():
        for b, _via in rows:
            adj.setdefault(a, []).append(b)
            adj.setdefault(b, []).append(a)
    by_key = {}
    for x in g.boxes:
        by_key.setdefault(x[0], []).append(x)
    for a, b in g.fluid_pairs.items():
        for x in by_key.get(a, ()):
            adj.setdefault(x, []).extend(by_key.get(b, ()))
    out = set()
    seen = set(starts)
    todo = list(starts)
    while todo:
        v = todo.pop()
        out.add(v[0])
        n = g.nodes[v[0]]
        if not (n.carrier or n.kind in _RUN) and v not in starts:
            continue
        for w in adj.get(v, ()):
            if w not in seen:
                seen.add(w)
                todo.append(w)
    return out
