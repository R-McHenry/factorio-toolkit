"""Nothing leaks (J1, F1).

A leak is an item of one net reaching another net's connection, or a lane its carrier names for
other nets. Leaks are judged net by net, never item by item: two nets on the two lanes of one belt
are two nets, and sushi is one net with several items in it (N7). An unfiltered inserter takes
whatever its target takes, whichever net brought it (F1): one taking from a belt with two nets
takes both unless it is filtered or its target takes only one net's items, and an item of the
other net reaching its connection is the leak. A net marked ``limited`` says the source limits
what each maker puts on it (M24): its items are traced like any other's.

The judge traces by physics, never by the labels a router wrote: each net's label starts where
its drivers put its items on (a machine's pick-up inserters, a belt end), and moves along every
edge of the lane graph as the lane physics says. What reaches a lane is then held against the
nets the lane's carrier names for it (a net on one lane of a pair port: that lane; ``a+b``: both
on one lane), and what reaches a machine against the nets the machine is a connection of. A lane
its carrier names no net for is the player's own belt: it can only be a leak where a connection
of another net ends on it.
"""
from __future__ import annotations

from ..design.model import CONSUMER, DRIVER
from . import lanes as lanesmod

__all__ = ["leaks", "trace"]


def _items_of(flat):
    out = {}
    for fn in flat.nets:
        s = set()
        for c in fn.connections:
            s |= set(c.items)
        out[fn.net] = frozenset(s)
    return out


def _machines(lg, flat):
    """{machine key: (consumer nets, driver nets, accepted items or None)} for every machine
    node a connection stands on."""
    rows = {}
    for fn in flat.nets:
        if fn.fluid:
            continue
        for c in fn.connections:
            for nid in lanesmod.nodes_of(lg, c):
                if nid[1] == "" and lg.nodes[nid].kind == "machine":
                    cons, drv, acc = rows.setdefault(nid[0], [set(), set(), set()])
                    if c.role == CONSUMER:
                        cons.add(fn.net)
                        acc |= set(c.items)
                    else:
                        drv.add(fn.net)
    # J1: a chest takes any item an inserter drops into it, whatever its port names: only a
    # machine that takes its own ingredients (a recipe, fuel) refuses the others
    def takes_any(key):
        n = lg.nodes.get((key, ""))
        name = getattr(n, "name", "") if n is not None else ""
        e = flat.layout.entities.get(key)
        name = name or (e.name if e is not None else "")
        try:
            return bool(name) and lg.catalog.kind(name) in lanesmod.PASS_THROUGH
        except Exception:
            return False
    return {k: (frozenset(c), frozenset(d),
                frozenset(a) if a and not takes_any(k) else None)
            for k, (c, d, a) in rows.items()}


def trace(lg, flat, also=()):
    """({node: labels}, passes): where each net's items can come to, by physics. ``also``: more
    places a net's items start from, ``(node, net)``."""
    items = _items_of(flat)
    canon = lg.canon
    machines = _machines(lg, flat)
    filters = lanesmod.filters_of(flat.layout)
    graph = lg.graph
    halt = lanesmod.stopped(lg)

    def passes(e, label):
        dst, src = lg.nodes[e.dst], lg.nodes[e.src]
        mine = items.get(label, frozenset())
        if mine and not lanesmod.lets(e, mine):
            return False                    # F1: a filtered splitter sends none of it there
        if e.src in halt:
            return False                    # F1: the lane its filter stops carries nothing on
        if dst.kind == "inserter":
            flt = filters.get(dst.key)
            if flt:
                return not mine or bool(mine & flt)
            if src.kind in ("machine", "hold") and dst.nets:
                return label in {canon.get(x, x) for x in dst.nets}
            return True
        if src.kind == "inserter" and dst.kind == "machine":
            row = machines.get(dst.key)
            if row is not None and row[2] is not None and mine and not (mine & row[2]):
                return False
        return True

    seeds = list(also)
    for fn in flat.nets:
        if fn.fluid:
            continue
        for c in fn.connections:
            if c.role != DRIVER:
                continue
            for nid in lanesmod.nodes_of(lg, c):
                seeds.append((nid, fn.net))
    return lanesmod.contents(lg, seeds, passes), passes, machines, graph


def leaks(lg, flat) -> dict:
    """{net: (text, ...)}: every leak, by the net whose items go astray."""
    # TEST: J1 an unfiltered inserter on a two-net belt is a leak; a filtered one is not
    have, _passes, machines, graph = trace(lg, flat)
    canon = lg.canon
    out: dict = {}

    def say(net, text):
        out.setdefault(net, []).append(text)

    for nid in sorted(lg.nodes):
        n = lg.nodes[nid]
        got = have.get(nid, frozenset())
        if not got:
            continue
        if n.kind in ("lane", "splitter") and n.nets is not None:
            declared = {canon.get(x, x) for x in n.nets}
            side = {"L": "left", "R": "right"}.get(n.lane, "")
            for x in sorted(got - declared):
                what = ", ".join(sorted(declared)) or "nothing"
                say(x, f"{x} reaches the {side} lane of {n.key}, which carries {what}")
        elif n.kind == "machine" and n.key in machines:
            cons, drv, _acc = machines[n.key]
            for x in sorted(got - cons - drv):
                owner = ", ".join(sorted(cons | drv))
                say(x, f"{x} is dropped into {n.key}, which is a connection of {owner} only")
    # what arrives at a belt connection against the nets that end there. At a consumer whatever
    # names the belt carries: a route's belt may name both nets of a lane pair up to where only
    # one of them ends. At a driver only where it names none: another net's items may pass there
    # on the other lane (H1), and the belt's names say so
    # TEST: J1 tests/test_judge_ports.py
    here = {}
    for fn in flat.nets:
        if fn.fluid:
            continue
        for c in fn.connections:
            for nid in lanesmod.nodes_of(lg, c):
                n = lg.nodes[nid]
                if n.kind in ("lane", "splitter") and (c.role == CONSUMER or n.nets is None):
                    here.setdefault(nid, []).append((fn.net, c))
    for nid, ends in here.items():
        n = lg.nodes[nid]
        for x in sorted(have.get(nid, frozenset()) - {net for net, _c in ends}):
            for net, c in ends:
                who = "owed" if c.role == CONSUMER else "put"
                lane = {"L": "left lane", "R": "right lane"}.get(n.lane, "")
                say(x, f"{x} reaches the {lane} of {n.key}, where {net} is {who} ({c.port})")
    _fluid_leaks(lg, flat, graph, out)
    return {k: tuple(dict.fromkeys(v)) for k, v in sorted(out.items())}


def _fluid_leaks(lg, flat, graph, out):
    """A join between a pipe of one fluid net and another net's pipe or machine box."""
    canon = lg.canon
    owners = {}
    for fn in flat.nets:
        if not fn.fluid:
            continue
        for c in fn.connections:
            for nid in lanesmod.boxes_of(lg, c):
                if not graph.nodes[nid[0]].carrier:
                    owners.setdefault(nid, fn.net)

    def net_of(nid):
        n = graph.nodes[nid[0]]
        if n.carrier:
            return {canon.get(x, x) for x in n.nets}
        o = owners.get(nid)
        return {o} if o else set()
    for a, b, via in graph.joins:
        if flat.inside(a[0], b[0]):
            continue                            # J10: inside a Literal behind ports
        na, nb = net_of(a), net_of(b)
        if not na or not nb or na & nb:
            continue
        verb = "pairs underground with" if via == "pipe_ug" else "joins"
        for x in sorted(na):
            out.setdefault(x, []).append(f"{a[0]} {verb} {b[0]} ({', '.join(sorted(nb))})")
