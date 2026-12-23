"""The connection test for each reach mode (N3, J1, C2).

- default: every driver reaches every consumer;
- ``reach belt``: every driver reaches every consumer's belt;
- ``reach lane``: every driver reaches both lanes of every consumer's belt;
- ``balance belt``: each driver's items come to every consumer's belt in one share;
- ``balance lane``: one share on every lane;
- ``any``: every consumer is reached by some driver, every driver reaches some consumer.

Balance is checked here, by the split matrix of the lane graph, and is not measured in the
oracle (C2).

The split follows one unit of a driver's items through the lane graph: an inserter or a drill
puts it where it drops, a lane hands it on along its belt (side-loads onto the near lane, as the
game does), and a splitter halves each lane over its two outputs (all of it to the preferred
output when it has one). Consumers do not take it off: a consumer's feed is the belt its
inserter picks from, and its share is what passes there, per lane. So two furnaces on one belt
have one share, and a furnace before a splitter sees all of a driver's items while those after
it see half. This is the steady state with no back-pressure. Loops are followed until what goes
round is below ``EPS``.
"""
from __future__ import annotations

import heapq

from ..design.model import CONSUMER, DRIVER
from . import lanes as lanesmod
from . import carriers as carriersmod

__all__ = ["connected", "split_matrix", "spread", "feeds", "MODES", "EPS"]

MODES = (None, "reach belt", "reach lane", "balance belt", "balance lane", "any")
EPS = 1e-9
_TOL = 1e-6
_CARRY = ("straight", "turn", "tunnel", "side", "ug_side")


# -- the split ---------------------------------------------------------------------------------
def _moves(lg, v, ok=None):
    """[(dst, share)]: where a unit at node ``v`` goes on."""
    n = lg.nodes[v]
    es = lg.out.get(v, ())
    if n.kind in ("lane", "splitter"):
        es = [e for e in es if e.via in _CARRY]
        if n.kind == "splitter" and any(e.first for e in es):
            es = [e for e in es if e.first]
    elif n.kind == "inserter":
        es = [e for e in es if e.via == "drop"]
    elif n.kind == "hold":
        es = [e for e in es if e.via == "pickup"]
    else:
        return []
    if ok is not None:
        # F1: a filtered splitter's outputs pass only the items its filter sends there
        its = getattr(ok, "items", None)
        es = [e for e in es if e.dst in ok and lanesmod.lets(e, its)]
    return [(e.dst, 1.0 / len(es)) for e in es]


def _order(lg):
    """({node: rank}, {node: component}): a topological order of the lane graph's strong
    components (Tarjan), cached on the graph."""
    cached = getattr(lg, "_balance_order", None)
    if cached is not None:
        return cached
    index, low, comp, stack, on = {}, {}, {}, [], set()
    comps = []
    counter = [0]
    for root in lg.nodes:
        if root in index:
            continue
        work = [(root, iter(_moves(lg, root)))]
        index[root] = low[root] = counter[0]
        counter[0] += 1
        stack.append(root)
        on.add(root)
        while work:
            v, it = work[-1]
            nxt = next(it, None)
            if nxt is not None:
                w = nxt[0]
                if w not in index:
                    index[w] = low[w] = counter[0]
                    counter[0] += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(_moves(lg, w))))
                elif w in on:
                    low[v] = min(low[v], index[w])
                continue
            work.pop()
            if work:
                u = work[-1][0]
                low[u] = min(low[u], low[v])
            if low[v] == index[v]:
                members = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp[w] = len(comps)
                    members.append(w)
                    if w == v:
                        break
                comps.append(members)
    rank = {v: len(comps) - 1 - comp[v] for v in comp}
    lg._balance_order = (rank, comp)
    return lg._balance_order


def _starts(lg, key):
    """{node: share}: where a driver ``key``'s items first are: its own node's moves (a
    crafter's output inserters, a drill's drop), or both lanes of a belt end."""
    if (key, "") in lg.nodes:
        es = [e for e in lg.out.get((key, ""), ()) if e.via in ("pickup", "mine", "drop")]
        return {e.dst: 1.0 / len(es) for e in es} if es else {}
    lanes = [(key, s) for s in "LR" if (key, s) in lg.nodes]
    return {v: 1.0 / len(lanes) for v in lanes}


def spread(lg, key, ok=None):
    """{node: what passes it} of one unit of driver ``key``'s items."""
    return _spread_from(lg, _starts(lg, key), ok)


def feeds(lg, key):
    """[(belt key, {lane: node})] of a consumer: the belts its inserters pick from (one feed a
    belt), or its own lanes for a belt end; [(hold key, {"": node})] for a chest it picks from."""
    if (key, "") not in lg.nodes:
        lanes = {s: (key, s) for s in "LR" if (key, s) in lg.nodes}
        return [(key, lanes)] if lanes else []
    out, seen = [], set()
    for e in lg.inn.get((key, ""), ()):
        ins = lg.nodes.get(e.src)
        if ins is None or ins.kind != "inserter":
            continue
        for p in lg.inn.get(e.src, ()):
            if p.via != "pickup":
                continue
            src = lg.nodes[p.src]
            if src.kind in ("lane", "splitter"):
                if src.key not in seen:
                    seen.add(src.key)
                    out.append((src.key, {s: (src.key, s) for s in "LR"
                                          if (src.key, s) in lg.nodes}))
            elif src.kind == "hold" and src.key not in seen:
                seen.add(src.key)
                out.append((src.key, {"": p.src}))
    return out


def _head(lg, belt):
    """The first belt of the stretch ``belt`` is on: back along its belts while each has one belt
    behind it, that belt goes on to it alone, and nothing side-loads it."""
    seen = {belt}
    while True:
        preds = {e.src[0] for s in "LR" for e in lg.inn.get((belt, s), ())
                 if e.via in _CARRY}
        if len(preds) != 1:
            return belt
        (prev,) = preds
        pn = lg.nodes.get((prev, "L"), lg.nodes.get((prev, "R")))
        if prev in seen or pn is None or pn.kind != "lane":
            return belt
        succ = {e.dst[0] for s in "LR" for e in lg.out.get((prev, s), ()) if e.via in _CARRY}
        if succ != {belt}:
            return belt
        seen.add(prev)
        belt = prev


def _judge(lg, drivers, consumers, mode, level, ok=None):
    """What each driver's items give each consumer: ``none`` [(driver, consumer)] that get
    nothing, ``one_lane`` [(driver, consumer, feed, lane)] where a lane mode's driver reaches one
    lane only, ``uneven`` [(driver, low, high, n)] where a balance mode's shares differ."""
    fd = {c: feeds(lg, c) for c in consumers}
    heads, on = {}, {}
    for c, fs in fd.items():
        for belt, lanes in fs:
            h = heads.setdefault(belt, _head(lg, belt) if "" not in lanes else belt)
            on.setdefault(h, set()).add(c)
    uneven, one_lane, none = [], [], []
    for d in drivers:
        got = spread(lg, d, ok)
        row, share = {}, {}
        for c, fs in fd.items():
            counted = set()
            for belt, lanes in fs:
                if "" in lanes:
                    left, right = got.get(lanes[""], 0.0), None
                else:
                    left = got.get(lanes.get("L"), 0.0)
                    right = got.get(lanes.get("R"), 0.0) if "R" in lanes else None
                row[(c, belt)] = (left, right)
                if heads[belt] in counted:
                    continue
                counted.add(heads[belt])
                n = len(on[heads[belt]])
                was = share.get(c, (0.0, None, belt, 0))
                share[c] = (was[0] + left / n,
                            None if right is None else (was[1] or 0.0) + right / n,
                            was[2], max(was[3], n))
        none += [(d, c) for c in consumers if c in share
                 and share[c][0] + (share[c][1] or 0.0) <= EPS]
        none += [(d, c) for c in consumers if c not in share]
        if level == "lane":
            told = set()
            for (c, belt), (left, right) in row.items():
                if right is not None and (left > EPS) != (right > EPS) and c not in told:
                    told.add(c)
                    one_lane.append((d, c, belt, "left" if left > EPS else "right"))
        if mode != "balance" or not share:
            continue
        if level == "lane":
            vals = [(v, c, belt, lane, n) for c, (lv, rv, belt, n) in share.items()
                    for lane, v in (("left", lv), ("right", rv)) if v is not None]
        else:
            vals = [(lv + (rv or 0.0), c, belt, None, n)
                    for c, (lv, rv, belt, n) in share.items()]
        vals.sort(key=lambda v: v[0])
        lo, hi = vals[0], vals[-1]
        if hi[0] - lo[0] > _TOL * max(1.0, hi[0]):
            uneven.append((d, lo, hi, len(vals)))
    return {"uneven": uneven, "one_lane": one_lane, "none": none, "feeds": fd}


def _spread_from(lg, start, ok=None, limit=4000):
    """{node: what passes it} of the units at ``start`` ({node: share}), node by node in the
    order of ``_order``, so what merges is handed on once; inside a loop, round after round until
    what goes round is below ``EPS``."""
    rank, _comp = _order(lg)
    pending = dict(start)
    heap = [(rank.get(v, 0), i, v) for i, v in enumerate(pending)]
    heapq.heapify(heap)
    tick, passed, visits = len(heap), {}, {}
    while heap:
        _r, _i, v = heapq.heappop(heap)
        m = pending.pop(v, 0.0)
        if m <= EPS:
            continue
        passed[v] = passed.get(v, 0.0) + m
        visits[v] = visits.get(v, 0) + 1
        if visits[v] > limit:
            continue
        for w, share in _moves(lg, v, ok):
            add = m * share
            if add <= EPS:
                continue
            was = pending.get(w, 0.0)
            pending[w] = was + add
            if was <= EPS:
                tick += 1
                heapq.heappush(heap, (rank.get(w, 0), tick, w))
    return passed


def split_matrix(lane_graph, flat_net) -> dict:
    """{(driver port, (consumer port, lane)): share}: how each driver's items spread over the
    lanes of each consumer's feed."""
    lg = lane_graph
    ok = lanesmod.usable(lg, flat_net.net)
    out = {}
    for d in (c for c in flat_net.connections if c.role == DRIVER and not c.fluid):
        dk = _key(lg, d)
        if dk is None:
            continue
        got = spread(lg, dk, ok)
        for c in (c for c in flat_net.connections if c.role == CONSUMER and not c.fluid):
            ck = _key(lg, c)
            if ck is None:
                continue
            for belt, lanes in feeds(lg, ck):
                for lane, node in lanes.items():
                    out[(d.port, (c.port, lane or belt))] = got.get(node, 0.0)
    return out


# -- the test ----------------------------------------------------------------------------------
def _key(lg, conn):
    """The entity a connection is read at: of several on a cell port, the first a hand meets."""
    nodes = lanesmod.nodes_of(lg, conn)
    meets = lg.out if conn.role == DRIVER else lg.inn
    return next((n[0] for n in nodes if meets.get(n)), nodes[0][0]) if nodes else None


def _where(conn):
    if conn.edge is not None:
        (x, y), side = conn.edge
        return f"the {side} edge of {x},{y}"
    if conn.cells:
        x, y = conn.cells[0]
        return f"{x},{y}"
    return "nowhere the layout shows"


def connected(lane_graph, flat_net) -> tuple:
    """(ok, [(driver port, consumer port, what is missing), ...]) for the net's reach mode."""
    # TEST: N3 each mode on a layout that meets it and one that does not
    # TEST: N10 a sushi net: a driver of gear not reaching a consumer of plate only is no fault;
    #       a driver of gear not reaching the buffer at the end is
    lg = lane_graph
    drivers = [c for c in flat_net.connections if c.role == DRIVER]
    consumers = [c for c in flat_net.connections if c.role == CONSUMER]
    if not drivers or not consumers:
        return True, []
    mode, level = _split_mode(flat_net.reach)
    missing = []
    if flat_net.fluid:
        got = _fluid_reach(lg, flat_net, drivers, consumers)
    else:
        got = _solid_reach(lg, flat_net, drivers, consumers)
    stands = {}
    for c in drivers + consumers:
        stands[c.port] = bool(_fluid_ends(lg, c) if flat_net.fluid else lanesmod.nodes_of(lg, c))
    if mode == "any":
        for c in consumers:
            if stands[c.port] and not any(got[(d.port, c.port)] for d in drivers):
                missing.append(("*", c.port, "no driver reaches it"))
        for d in drivers:
            if stands[d.port] and not any(got[(d.port, c.port)] for c in consumers):
                missing.append((d.port, "*", "it reaches no consumer"))
    elif flat_net.sushi:
        # N10, N13: each driver of an item reaches each consumer of that item (the buffer at
        # the belt's end takes every item, so every item reaching the end is in this too)
        for d in drivers:
            for c in consumers:
                common = set(d.items) & set(c.items)
                if common and not got[(d.port, c.port)]:
                    missing.append((d.port, c.port, f"no carrier joins them "
                                    f"({', '.join(sorted(common))})"))
            for item in d.items:            # every item reaches the end: somewhere it is taken
                if not any(item in c.items for c in consumers):
                    missing.append((d.port, "*", f"no consumer takes {item}"))
    else:
        # N3: every driver reaches every consumer. A net that is not sushi carries one item, so
        # every pair of its ends is owed; two nets on the two lanes of one belt (red circuits in
        # on one lane, units out on the other) are two nets, each owing only its own ends
        # TEST: N3 F1 tests/test_judge_pass18_pair_feed_take.py
        for d in drivers:
            for c in consumers:
                if not got[(d.port, c.port)]:
                    missing.append((d.port, c.port, "no carrier joins them"))
    for c in drivers + consumers:
        if not stands[c.port]:
            where = _where(c)
            missing = [m for m in missing if c.port not in m[:2]]
            missing.append((c.port if c.role == DRIVER else "*",
                            c.port if c.role == CONSUMER else "*",
                            f"nothing stands at {where}"))
    if not missing and mode in ("reach", "balance") and not flat_net.fluid:
        ok = lanesmod.usable(lg, flat_net.net)
        dk = {d.port: _key(lg, d) for d in drivers}
        ck = {c.port: _key(lg, c) for c in consumers}
        res = _judge(lg, [k for k in dk.values() if k], [k for k in ck.values() if k],
                     mode, level, ok)
        by_key_d = {k: p for p, k in dk.items()}
        by_key_c = {k: p for p, k in ck.items()}
        for d, c in res["none"]:
            missing.append((by_key_d.get(d, d), by_key_c.get(c, c),
                            f"{mode} {level}: its items reach no feed of the consumer"))
        for d, c, belt, side in res["one_lane"]:
            missing.append((by_key_d.get(d, d), by_key_c.get(c, c),
                            f"{mode} lane: only the {side} lane of {belt} gets its items"))
        for d, lo, hi, n in res["uneven"]:
            missing.append((by_key_d.get(d, d), by_key_c.get(hi[1], hi[1]),
                            f"balance {level}: shares differ, {_fmt(lo[0])} to {lo[1]} and "
                            f"{_fmt(hi[0])} to {hi[1]} (one of {n})"))
    return not missing, missing


def _fmt(v):
    for q in (1, 2, 3, 4, 6, 8, 12, 16):
        p = round(v * q)
        if p and abs(v - p / q) < 1e-6:
            return f"{p}/{q}" if q > 1 else "all"
    return f"{v:.3f}"


def _split_mode(reach):
    if not reach:
        return None, "belt"
    if reach == "any":
        return "any", "belt"
    word, _, level = reach.partition(" ")
    return word, level or "belt"


def _solid_reach(lg, flat_net, drivers, consumers):
    ok = lanesmod.usable(lg, flat_net.net)
    out = {}
    for d in drivers:
        starts = lanesmod.nodes_of(lg, d)
        got = lanesmod.reach(lg, starts, ok)
        sorted_ = flat_net.sushi and _sorting(lg, got)
        for c in consumers:
            nodes = lanesmod.nodes_of(lg, c)
            if sorted_:
                # N10, F1: on a sushi net a filtered splitter sorts by item, so each item the
                # two have in common is followed on its own
                common = (set(d.items) & set(c.items)) or set(d.items)
                out[(d.port, c.port)] = bool(nodes) and any(
                    n in lanesmod.reach(lg, starts, ok, items={i}) for i in common
                    for n in nodes)
                continue
            out[(d.port, c.port)] = bool(nodes) and any(n in got for n in nodes)
    return out


def _sorting(lg, nodes) -> bool:
    """Does a filtered splitter stand among ``nodes`` (an edge out of one sorts by item)?"""
    out = getattr(lg, "out", None) or {}
    return any(getattr(e, "items", None) is not None for v in nodes for e in out.get(v, ()))


def _fluid_ends(lg, conn):
    return lanesmod.boxes_of(lg, conn)


def _fluid_reach(lg, flat_net, drivers, consumers):
    canon = lg.canon
    g = lg.graph
    # M41: the fluid box of a machine that is one of the net's own ends passes its fluid on to
    # what its other pipe connections join (boilers side by side share their water; an engine
    # hands its steam to the engine behind it). The joins are one-way where the game's are, so
    # a box that only takes hands nothing on.
    # TEST: M41 tests/test_library_power.py a boiler's steam through one engine to the next;
    #       the water of a Stack of boilers through their boxes; the kit's plant in a game
    own = {nid for c in flat_net.connections for nid in _fluid_ends(lg, c)}

    def ok(nid):
        n = g.nodes[nid[0]]
        if not n.carrier:
            return nid in own
        return not n.nets or flat_net.net in {canon.get(x, x) for x in n.nets}
    out = {}
    for d in drivers:
        got = g.fluid_reach(_fluid_ends(lg, d), ok, lg.stops)
        for c in consumers:
            ends = _fluid_ends(lg, c)
            out[(d.port, c.port)] = bool(ends) and any(e in got for e in ends)
    return out


_ = (carriersmod,)
