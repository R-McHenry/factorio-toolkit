"""Nothing leaks (J1, F1).

Two things are a leak: an item of one net reaching another net's connection, and a lane
carrying items the player did not put together. An inserter taking from a belt with two nets
merges them unless it is filtered or its target takes only one net's items (F1). A net marked
``limited`` says the source limits what each maker puts on it (M24): its items are traced like
any other's.

The judge traces by physics, never by the labels a router wrote: each net's items start where
its drivers put them on (a machine's pick-up inserters, a belt end), and move along every edge
of the lane graph as the lane physics says. What reaches a lane is then held against what the
lane's carrier names for it (``a|b``: a on the left lane, b on the right; ``a+b``: both on one
lane), and what reaches a machine against the nets the machine is a connection of. A lane its
carrier names no net for is the player's own belt: it can only be a leak where a connection of
another net ends on it.
"""
from __future__ import annotations

from ..design.model import CONSUMER, DRIVER
from . import lanes as lanesmod

__all__ = ["leaks", "trace", "trace_items", "lane_faults", "lane_gate"]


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


def trace(lg, flat):
    """({node: labels}, passes): where each net's items can come to, by physics."""
    items = _items_of(flat)
    canon = lg.canon
    machines = _machines(lg, flat)
    filters = lanesmod.filters_of(flat.layout)
    graph = lg.graph

    def passes(e, label):
        dst, src = lg.nodes[e.dst], lg.nodes[e.src]
        mine = items.get(label, frozenset())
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

    seeds = []
    for fn in flat.nets:
        if fn.fluid:
            continue
        for c in fn.connections:
            if c.role != DRIVER:
                continue
            for nid in lanesmod.nodes_of(lg, c):
                seeds.append((nid, fn.net))
    return lanesmod.contents(lg, seeds, passes), passes, machines, graph


def trace_items(lg, flat):
    """{node: items}: where each item of every net's drivers can come to, by physics, whatever
    net it belongs to: the trace the lanes a port states are held against (F1)."""
    machines = _machines(lg, flat)
    filters = lanesmod.filters_of(flat.layout)

    def passes(e, item):
        dst, src = lg.nodes[e.dst], lg.nodes[e.src]
        if dst.kind == "inserter":
            flt = filters.get(dst.key)
            return not flt or item in flt
        if src.kind == "inserter" and dst.kind == "machine":
            row = machines.get(dst.key)
            if row is not None and row[2] is not None and item not in row[2]:
                return False
        return True
    seeds = []
    for fn in flat.nets:
        if fn.fluid:
            continue
        # J1/F1: a driver that stands on a belt's lane (an edge port written `in a | b`) puts
        # each item on the lane the net's ports give it, not on both
        plan = {i: ln for ln in ("L", "R") for i in (fn.lanes or {}).get(ln, ())}
        for c in fn.connections:
            if c.role == DRIVER:
                for nid in lanesmod.nodes_of(lg, c):
                    lane = nid[1] if isinstance(nid, tuple) and len(nid) > 1 else ""
                    seeds += [(nid, i) for i in c.items
                              if lane not in ("L", "R") or plan.get(i, lane) == lane]
    return lanesmod.contents(lg, seeds, passes)


def lane_faults(lg, flat) -> dict:
    """{net: (text, ...)}: a lane a port states that does not hold what the port says (F1, J1).
    A port written ``in a | b`` says its belt's left lane holds a and its right lane b. Held
    against what the drivers' items physically bring to the belt at the port: an item the port
    puts on the other lane, or on neither, that reaches a lane is a fault (the lane carries
    items the player did not put together); an item the net's drivers bring that never reaches
    the lane the port gives it starves it."""
    # TEST: F1 J1 an ore belt with ore on both lanes into a port `in ore | coal` is a leak; the
    #       same belt with coal on the right lane is not; a route that never puts coal on it is
    out: dict = {}
    nets = [fn for fn in flat.nets if not fn.fluid and fn.lanes and fn.lane_ports]
    if not nets:
        return out
    have = trace_items(lg, flat)
    layout, cat = flat.layout, lg.catalog
    side = {"L": "left", "R": "right"}
    for fn in nets:
        brings = {i for c in fn.connections if c.role == DRIVER for i in c.items}
        # F1, H1: an item is owed at a port's lane only where a driver of it stands upstream of
        # the port: a pair port's two lanes may be two nets flowing the same way, one lane taken
        # in by a machine and the other filled by it (red circuits in, units out), and at the
        # head of the cells the second lane holds nothing yet
        upstream = {}
        for i in brings:
            start = [nid for c in fn.connections if c.role == DRIVER and i in c.items
                     for nid in lanesmod.nodes_of(lg, c)]
            upstream[i] = lanesmod.reach(lg, start)
        for port, _way, inner, outer in fn.lane_ports:
            for cell in (outer, inner):
                e = layout.at(cat, cell)
                if e is None or (e.key, "L") not in lg.nodes:
                    continue
                here = {(e.key, "L"), (e.key, "R")}
                for ln in ("L", "R"):
                    got = have.get((e.key, ln), frozenset())
                    want = fn.lanes[ln]
                    mine = want
                    for item in sorted(got - mine):
                        out.setdefault(fn.net, []).append(
                            f"{item} reaches the {side[ln]} lane of {e.key} at {port}, which says "
                            f"the {side[ln]} lane holds {', '.join(sorted(mine))}")
                    for item in sorted(i for i in (mine & brings) - got
                                       if upstream[i] & here):
                        out.setdefault(fn.net, []).append(
                            f"{item} never reaches the {side[ln]} lane of {e.key} at {port}, "
                            f"which says the {side[ln]} lane holds it")
    return {k: tuple(dict.fromkeys(v)) for k, v in out.items()}


def lane_gate(lg, flat, fn, have=None) -> set:
    """The ports of net ``fn`` a lane that does not hold what its ports state keeps from being
    served (F1): a consumer whose item cannot come from a driver of that item along lane nodes
    no item of the other lane's class reaches. A net whose ports state no lanes gates nothing.
    The lane graph's flow counts items alone, so this is what makes a belt with ore on both
    lanes carry no coal to its furnaces."""
    if fn.fluid or not fn.lanes:
        return set()
    have = trace_items(lg, flat) if have is None else have
    plan = {i: ln for ln in ("L", "R") for i in fn.lanes[ln]}
    every = frozenset(plan)

    def clean(nid, item):
        n = lg.nodes[nid]
        if n.kind not in ("lane", "splitter"):
            return True
        mine = frozenset(i for i, ln in plan.items() if ln == plan[item])
        return not ((have.get(nid, frozenset()) & every) - mine)
    out = set()
    drivers = [c for c in fn.connections if c.role == DRIVER]
    for c in fn.connections:
        if c.role == DRIVER or c.fluid or c.figure <= 0:
            continue
        mine = set(lanesmod.nodes_of(lg, c))
        for item in c.items:
            if item not in plan:
                continue
            start = [nid for d in drivers if item in d.items for nid in lanesmod.nodes_of(lg, d)]
            got = lanesmod.reach(lg, start, lambda nid, item=item: clean(nid, item))
            if not (mine & got):
                out.add(c.port)
                break
    return out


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
    # a connection of another net ending on a lane its belt names no net for
    for fn in flat.nets:
        if fn.fluid:
            continue
        for c in fn.connections:
            for nid in lanesmod.nodes_of(lg, c):
                n = lg.nodes[nid]
                if n.kind in ("lane", "splitter") and n.nets is None:
                    for x in sorted(have.get(nid, frozenset()) - {fn.net}):
                        who = "owed" if c.role == CONSUMER else "put"
                        say(x, f"{x} reaches {n.key}, where {fn.net} is {who} ({c.port})")
    _fluid_leaks(lg, flat, graph, out)
    for net, texts in lane_faults(lg, flat).items():
        out.setdefault(net, []).extend(texts)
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
        na, nb = net_of(a), net_of(b)
        if not na or not nb or na & nb:
            continue
        verb = "pairs underground with" if via == "pipe_ug" else "joins"
        for x in sorted(na):
            out.setdefault(x, []).append(f"{a[0]} {verb} {b[0]} ({', '.join(sorted(nb))})")
