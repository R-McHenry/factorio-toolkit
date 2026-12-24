"""Lane policy (F1, M20, N2, N3, H1, J2, S2): how a net's items are put on a belt's two lanes.

Every net is placed as itself, with its own name, items and asks (H1). Two nets the player put on
the two lanes of one belt (an edge of two lanes is two ports, G14) that both end at one machine
are placed by the search's pair job, ``A|B`` (``belt_pairs``); a net on one lane of a shared belt
is otherwise placed alone, held to its lane (``group_lane``); one-lane lines of one net whose sum
no lane holds are joined lane by lane (``_driver_lanes``, the net's two lanes ``g:L|g:R``); an
`any` net's width reckons the drivers that bring a whole belt (``_whole_belt_share``).
"""
from __future__ import annotations

import math

from ..design.model import DRIVER, EDGE
from .problem import NetSpec
from .ends import _reach


def group_lane(design, g):
    """The lane ("L" or "R") of the lane ports group ``g``'s nets name, at its ends or where its
    parts meet (G14: an edge of two lanes is two ports, a lane each); None where they name none,
    or both."""
    got = set()
    for p in g.parts:
        n = design.nets.get(p)
        for c in (n.connections if n is not None else ()):
            port = design.ports.get(c.port)
            if port is not None and port.kind == EDGE and port.lane in ("L", "R") \
                    and not port.fluid:
                got.add(port.lane)
    return got.pop() if len(got) == 1 else None


def _lane_edges(design, g, node):
    """{((edge cell, side), inside?): lane} of the lane ports group ``g``'s nets name. Pass 55:
    a port is a connector on its edge (M16), with a belt on each side of it: an edge is keyed
    with the side the net naming it is on (inside the port's module or outside it), so two nets
    share a belt only where they are on one side of the edge."""
    out = {}
    for p in g.parts:
        n = design.nets.get(p)
        for c in (n.connections if n is not None else ()):
            port = design.ports.get(c.port)
            if port is None or port.kind != EDGE or port.lane not in ("L", "R") or port.fluid:
                continue
            v = design.resolved(c.port)
            if v is not None:
                out[(v.in_(node).at(node), n.scope == port.instance)] = port.lane
    return out


def _outgrows(a, b, lane_rate) -> bool:
    """Is one belt too little for the two nets of a lane pair, where a belt each is not (N2, H1)?
    A pair's belt gives each net one lane from where the two meet, whatever it feeds. Two nets
    that share several belt ends, and start apart, bring each end a lane's worth when each has
    its own belt up to there: so where either asks more than a lane carries (``lane_rate``, a
    group's), they are placed alone."""
    ends = [{c.edge for c in g.conns if c.role != DRIVER and c.edge is not None
             and c.lane in ("L", "R")} for g in (a, b)]
    starts = [{c.edge for c in g.conns if c.role == DRIVER and c.edge is not None}
              for g in (a, b)]
    return len(ends[0] & ends[1]) > 1 and not starts[0] & starts[1] \
        and any((g.total or 0.0) > lane_rate(g) * (1 + 1e-6) for g in (a, b))


def belt_pairs(design, gs, node, lane_rate=None) -> dict:
    """{group name: (pair name, its lane, the other group)} for the groups placed as one lane pair
    (F1, H1; pass 37). Two nets whose lane ports stand on one edge, one on each lane, share the
    belt that crosses it: that is where the player put them (G14), not a contract of either.
    They go to the search's pair job, ``A|B`` with A on the left lane, when they are each other's
    only partners on every edge they share, keep their lanes there, and both end at one place, a
    machine port or an edge (both lanes arrive there together, as the pair job places them). Any other nets on shared
    belts are each placed alone, held to their lane (``pose``), and so are two whose flow one
    belt does not carry (``_outgrows``; ``lane_rate``: group -> items/s of one lane of the belt
    it is placed at)."""
    # TEST: F1 H1 two nets on the two lanes of a cell's belt that both feed its machine, or both
    #       end at its far edge, are placed as one pair job named A|B; a net on a lane that meets
    #       the other at no end is placed alone
    edges = {g.name: _lane_edges(design, g, node) for g in gs if not g.fluid}
    by_edge = {}
    for name, es in edges.items():
        for e, ln in es.items():
            by_edge.setdefault(e, []).append((name, ln))
    partners = {}
    for e, rows in by_edge.items():
        for name, ln in rows:
            for other, oln in rows:
                if other != name:
                    partners.setdefault(name, set()).add((other, ln, oln))
    unit = {g.name: g.unit for g in gs}
    by_name = {g.name: g for g in gs}
    # where a group ends: its machine ports and the edges of its ends
    cells = {g.name: {c.port for c in g.conns if c.cells} | {c.edge for c in g.conns
                                                             if c.edge is not None}
             for g in gs}
    out = {}
    for name, ps in partners.items():
        others = {o for o, _l, _ol in ps}
        if len(others) != 1:
            continue
        other = next(iter(others))
        if {o for o, _l, _ol in partners.get(other, ())} != {name}:
            continue
        lanes = {(ln, oln) for _o, ln, oln in ps}
        if len(lanes) != 1 or next(iter(lanes)) not in (("L", "R"), ("R", "L")):
            continue
        if unit.get(name) != unit.get(other) or not (cells[name] & cells[other]):
            continue
        if lane_rate is not None and _outgrows(by_name[name], by_name[other], lane_rate):
            # TEST: N2 H1 tests/test_router_end_lanes.py (one lane order: ore above a lane's rate)
            continue
        ln = next(iter(lanes))[0]
        left, right = (name, other) if ln == "L" else (other, name)
        out[name] = (f"{left}|{right}", ln, other)
    return out


def _lane_sources(lg, start, entries):
    """Who can put items onto lane node ``start`` of the judge's lane graph ``lg``: the machine
    keys and the nets of ``entries`` {lane node: {net}} (the belts of the player's a net's route
    will feed) met walking back along every edge, through carriers and inserters, never through
    a machine (what goes into a machine is not what comes out of it)."""
    seen, todo, machines, nets = {start}, [start], set(), set()
    while todo:
        v = todo.pop()
        nets |= entries.get(v, set())
        for e in lg.inn.get(v, ()):
            src = e.src
            if src in seen:
                continue
            seen.add(src)
            if lg.nodes[src].kind == "machine":
                machines.add(src[0])
                continue
            todo.append(src)
    return machines, nets


def _across(flat, graph, key):
    """The lane readings' key for end ``key`` (M16, pass 57). A connector's is what the part on
    the far side of it read of its own side and handed across: the module's own belt at the
    port, where the module's pieces carry that part (``ends._split``'s ``handed``: the inside
    part reads the module's line; nothing here looks into the module). Otherwise the key."""
    for port in sorted((flat.__dict__.get("_connector_ports", {}) if flat is not None
                        else {}).get(key, ())):
        k = (flat.__dict__.get("_handed") or {}).get(port)
        if k is not None and k in graph.nodes:
            return k
    return key


def lane_stops(design, posed, base_graph, cat, flat=None) -> dict:
    """{(net, belt end key): lane}: the nets that start on a belt of the player's whose other
    lane carries another net's items that go no further (F1, J1, H1; pass 38). ``posed``
    [(net name, group, ends)] for every net of the call (``ends.pose``'s ends).

    A cell line's belt can carry, on its other lane, what the line's own consumers did not take
    (a processing unit line's red circuits past its last assembler): that net's contract ends at
    the line's edge, and the net that starts there takes the belt on (the units). Read on the
    standing layout by the judge's lane graph: the net's own drivers reach one lane of its start
    belt only; machines of other nets reach the other lane; and no other net is placed from that
    belt. A net's route that will feed a belt of the player's (its consumer end there, on its
    lane where it is held to one) counts as putting its items on there. Such a start holds the net on its own lane alone, and its route stops the other lane
    (the search's lane stop: a side-load into an underground end, whose closed side blocks it)."""
    # TEST: F1 J1 tests/test_router_p38_lane_stop.py (a two-cell line's leftover lane stops at
    #       the side of an underground exit where the product's belt leaves the line)
    from ..judge import lanes as lanesmod
    starts, keys_of, entries, alias = {}, {}, {}, {}
    for name, g, ends in posed:
        mine = {c.machine for c in g.conns if c.role == DRIVER and c.machine}
        held = group_lane(design, g)
        for c, key0, _items in ends:
            key = _across(flat, base_graph, key0)
            alias[(name, key)] = key0
            keys_of.setdefault(key, set()).add(name)
            if c.role == DRIVER and mine:
                starts.setdefault((name, key), mine)
            elif c.role != DRIVER:
                for ln in ((held,) if held else ("L", "R")):
                    entries.setdefault((key, ln), set()).add(name)
    cand = {nk: mine for nk, mine in starts.items()
            if nk[1] in base_graph.nodes and base_graph.nodes[nk[1]].kind == "transport-belt"
            and keys_of.get(nk[1], set()) == {nk[0]}}
    if not cand:
        return {}
    try:
        lg = lanesmod.build(base_graph, cat)
    except Exception:                           # noqa: BLE001 - no force stated: no lane reading
        return {}
    out = {}
    for (name, key), mine in sorted(cand.items()):
        if not all((key, ln) in lg.nodes for ln in ("L", "R")):
            continue
        src = {ln: _lane_sources(lg, (key, ln), entries) for ln in ("L", "R")}
        own = [ln for ln in ("L", "R") if src[ln][0] & mine or name in src[ln][1]]
        if len(own) != 1:
            continue
        other = "R" if own[0] == "L" else "L"
        machines, nets = src[other]
        if (machines - mine or nets - {name}) and not machines & mine and name not in nets:
            out[(name, alias.get((name, key), key))] = own[0]
    return out


def connector_stops(design, posed, flat) -> dict:
    """{(net, connector key): lane}: the parts that start at a module's out port on one lane of
    an edge whose other lane is an out port of the same module that no net outside it takes from
    (F1, H1, J1; pass 57): the module hands that lane's items across the edge (a line's
    leftovers) and nothing on this side takes them, so this part holds its own lane and its route
    stops the other there. Read from the ports as declared: the part outside the module reads
    nothing inside it (M16)."""
    # TEST: F1 H1 tests/test_router_p38_lane_stop.py (out starts at the cells' pair port on its
    #       lane; the red circuits left on the other lane stop there)
    named_outside = {}
    for n in design.nets.values():
        for c in n.connections:
            named_outside.setdefault(c.port, set()).add(n.scope)
    out = {}
    for name, _g, ends in posed:
        for c, key, _items in ends:
            if key not in (getattr(flat, "connectors", None) or {}) or c.role != DRIVER \
                    or c.inner or c.lane not in ("L", "R"):
                continue
            port = design.ports.get(c.port)
            here = design.resolved(c.port) if port is not None else None
            if here is None:
                continue
            here = here.at(design.root)
            other = "R" if c.lane == "L" else "L"
            for q, qp in design.ports.items():
                if qp.instance != port.instance or qp.kind != EDGE or qp.lane != other \
                        or qp.way != "out" or q == c.port:
                    continue
                v = design.resolved(q)
                if v is None or v.at(design.root) != here:
                    continue
                if any(s != qp.instance for s in named_outside.get(q, ())):
                    continue                    # a net outside takes that lane on
                out[(name, key)] = c.lane
    return out


def end_lanes(posed, flat) -> dict:
    """{(net, end key): lane}: the lane each consumer end asks, for the nets whose lane ports
    name different lanes at different belts (F1, G14, H1): an ore net that ends on the left lane
    of one furnace belt and on the right lane of the next. No one lane is the net's
    (``group_lane``), so the lane is each end's own: the net's belt carries its items on any lane
    and each branch puts them on the lane its end names. An end the net names both lanes of
    asks nothing here."""
    # TEST: F1 H1 tests/test_router_end_lanes.py (ore and coal across two furnace belts whose
    #       lanes are mirrored; the ore alone)
    out = {}
    for name, _g, ends in posed:
        fn = flat.nets.get(name)
        if fn is None or name in flat.lane_of or fn.lane is not None:
            continue
        by_key = {}
        for c, key, _items in ends:
            if c.role != DRIVER and c.lane in ("L", "R"):
                by_key.setdefault(key, set()).add(c.lane)
        if len(set().union(*by_key.values())) < 2:
            continue
        out.update({(name, k): next(iter(ls)) for k, ls in by_key.items() if len(ls) == 1})
    return out


def shared_ends(posed, flat) -> set:
    """{(net, end key)}: the consumer ends of nets held to one lane (``NetSpec.lane``, or the
    end's own lane, ``end_lanes``) where
    another net ends too (F1, H1; pass 38): the belt end both meet, each on its own lane. Each is
    placed alone (it shares belts with more than one net, so it is no pair job, ``belt_pairs``),
    and its end there asks its own lane and leaves the other to the other net: empty or that
    net's, never its own (the search's ``NetJob.shared_goals``). A net that is the lane of two
    belts, each shared with a different net (two rail cells' stone, each beside its own steel),
    reaches each by its own route, whichever is placed first."""
    # TEST: F1 H1 tests/test_router_p38_two_partners.py (one lane net across two belts with two
    #       different partners, routed and judged complete)
    # pass 57: two lane nets ending at one belt end of a module are two connectors on one edge,
    # one key (``ends._connector``): nothing is read across the edge for it
    by_key = {}
    for name, _g, ends in posed:
        for c, key, _items in ends:
            by_key.setdefault(key, set()).add(name)
    out = set()
    for name, _g, ends in posed:
        fn = flat.nets.get(name)
        if fn is None or name in flat.lane_of:
            continue
        for c, key, _items in ends:
            if fn.lane not in ("L", "R") and (name, key) not in flat.end_lane:
                continue
            if c.role != DRIVER and by_key.get(key, set()) - {name}:
                out.add((name, key))
    return out


def _lane_targets(items, c, split):
    """[(item, lane, share of the connection's figure)]: where each item of end ``c`` goes in the
    carried netlist. A net placed as one has one net (lane None); a net joined lane by lane
    (``_driver_lanes``) puts each driver on its line's lane and asks each consumer on both lanes
    in proportion to what each lane brings."""
    if not split:
        return [(i, None, 1.0) for i in items]
    if c.role == DRIVER:
        return [(i, split[id(c)], 1.0) for i in items]
    return [(i, ln, split[ln]) for i in items for ln in ("L", "R")]


def _belt_end_loads(g, drivers, graph, cat, flat=None):
    """{id(driver conn): [rate, {"L", "R"}]}: for each belt-end driver of ``drivers`` ([(conn,
    carried key)]), what the net's machines that reach its belt bring onto it and on which
    lanes, read by the judge's lane graph on the standing layout (``graph``); a driver no
    machine reaches is left out. None where no lane graph can be built (no force stated)."""
    from ..judge import lanes as lanesmod
    try:
        lg = lanesmod.build(graph, cat)
    except Exception:                           # noqa: BLE001 - no force stated: no lane reading
        return None
    load = {}
    # M16 (pass 57): at a connector, the machines that load the belt across it are the far
    # part's, which it read on its own side and handed across (``ends._split``)
    handed = (flat.__dict__.get("_handed") or {}).get("@drivers", {}) if flat is not None else {}
    cports = flat.__dict__.get("_connector_ports", {}) if flat is not None else {}
    # every machine of this group's parts across its connectors: what reaches a connector's belt
    # is read on the lane graph (a stack's cells hand their line on from cell to cell)
    extra = [c for k in sorted(handed) for c in handed[k] if c.net == g.name] \
        if any(k in cports for _d, k in drivers) else []
    drivers = [(d, _across(flat, graph, k)) for d, k in drivers]
    seen = set()
    for c in list(g.conns) + extra:
        if c.role != DRIVER or c.figure <= 0 or not c.machine or id(c) in seen:
            continue
        seen.add(id(c))
        if (c.machine, "") not in lg.nodes:
            continue
        got = lanesmod.reach(lg, [(c.machine, "")])
        for d, k in drivers:
            hit = [ln for ln in ("L", "R") if (k, ln) in got]
            if hit:
                load.setdefault(id(d), [0.0, set()])
                load[id(d)][0] += c.figure
                load[id(d)][1].update(hit)
    return load


def _whole_belt_share(g, ends, belt_ends, graph, cat, flat=None):
    """The share (0 to 1) of an `any` net's drivers' figures that come from belt ends loaded on
    both lanes (N2, N3; router pass 25): the player's belt of a line whose hands fill both its
    lanes (read by the lane graph, ``_belt_end_loads``), or an edge port that states no lane.
    Such a driver brings a whole belt, which its own belt of the net carries on; a hand, or a
    belt loaded on one lane, drops onto one lane of the belt it joins."""
    drivers = [(c, k) for c, k, _its in ends if c.role == DRIVER]
    if not drivers or g.fluid:
        return 0.0
    ends_of = [(c, k) for c, k in drivers if id(c) in belt_ends]
    load = (_belt_end_loads(g, ends_of, graph, cat, flat) or {}) if ends_of else {}
    both = every = 0.0
    for c, _k in drivers:
        rate = max(float(c.figure or 0.0), 0.0)
        every += rate
        if id(c) not in belt_ends:
            continue
        if id(c) in load:
            if load[id(c)][1] == {"L", "R"}:
                both += rate
        elif c.edge is not None and c.machine is None and c.lane not in ("L", "R"):
            both += rate
    return both / every if every > 0 else 0.0


def _driver_lanes(design, g, ends, belt_ends, graph, layout, cat, options, lines=2, flat=None):
    """{id(driver conn): "L" | "R", "L": share, "R": share} for a net to be placed lane by lane, or
    None (F1, P2, decided here). The net's drivers are belts that each carry its one item on one
    lane only (a line of furnaces whose hands drop on the far lane of its belt), and their sum is
    more than one lane of the belt the script named (P2): joined by the search as one
    net, the lines are side-loaded onto one lane, which carries a lane's worth (bay-ldsbay's two
    copper lines: 27.8/s asked, 15/s on a fast lane). Placed as a lane pair of two nets of the same
    item instead, each line keeps a lane of its own to the consumers. Each driver goes to the
    lighter lane, largest first; every lane must hold what its lines bring. Only where choosing
    lanes is in the effort (P2), the item is one, and the net's ports state no lanes. ``lines=1``
    reads a single line too: its lane is its room; its result holds only "load"."""
    # TEST: F1 P2 tests/test_router_pass18_lane_merge.py
    eff = options.effort.of(g.name, g.scope)
    if not eff.lanes or g.fluid or getattr(g, "sushi", False):
        return None
    items = {i for _c, _k, its in ends for i in its}
    drivers = [(c, k) for c, k, _its in ends if c.role == DRIVER]
    if len(items) != 1 or len(drivers) < lines or any(id(c) not in belt_ends for c, _k in drivers):
        return None
    # P2 (card 0026): one lane of the belt the script named for the net
    top = low = named_rate(cat, eff) / 2.0
    total = g.total or 0.0
    if total <= low * (1 + 1e-6):
        return None                             # one lane of the named tier holds it all
    load = _belt_end_loads(g, drivers, graph, cat, flat)
    if load is None:
        return None
    for d, k in drivers:
        if id(d) not in load:
            if d.lane in ("L", "R") and d.figure > 0:
                load[id(d)] = [d.figure, {d.lane}]
            else:
                return None
        if len(load[id(d)][1]) != 1:
            return None                         # a line on both lanes: nothing to keep apart
        # a line brings at most what its own belt's lane carries (chain-puchain's green lines:
        # four cells make 34.6/s onto one express lane of 22.5/s); read as the machines' sum, two
        # such lines were refused a lane each and side-loaded onto one lane, half the ask (F1)
        # TEST: F1 P2 tests/test_router_pass25_pair_two_feeds.py
        own = layout.entities.get(_across(flat, graph, k)) if layout is not None else None
        if own is not None and cat.has_entity(own.name) and cat.entity(own.name).get("belt_speed"):
            load[id(d)][0] = min(load[id(d)][0], _lane_cap_of(cat, own.name))
    out, side = {}, {"L": 0.0, "R": 0.0}
    for d, _k in sorted(drivers, key=lambda dk: (-load[id(dk[0])][0], dk[0].port)):
        ln = min(("L", "R"), key=lambda x: (side[x], x))
        out[id(d)] = ln
        side[ln] += load[id(d)][0]
    if len(drivers) == 1:
        return {"load": {ln: min(v, total) for ln, v in side.items()}}
    if min(side.values()) <= 0 or max(min(v, total) for v in side.values()) > top * (1 + 1e-6):
        return None
    both = side["L"] + side["R"]
    out["L"], out["R"] = side["L"] / both, side["R"] / both
    out["load"] = {ln: min(v, total) for ln, v in side.items()}
    return out


def _belt_ends_apart(ends, belt_ends) -> bool:
    """Has the net more than one belt end among its drivers and more than one among its
    consumers (N3: belts a balancer joins)?"""
    drv = sum(1 for c, _k, _its in ends if c.role == DRIVER and id(c) in belt_ends)
    con = sum(1 for c, _k, _its in ends if c.role != DRIVER and id(c) in belt_ends)
    return drv > 1 and con > 1


def _patched(car, net):
    """Was group ``net`` handed to the search as a patch (its own, its lane pair's, or its split
    lanes')?"""
    return net in car.patch or any(k in car.patch for k, members in car.pair_groups.items()
                                   if net in members) \
        or any(c in car.patch for c in car.lane_names.get(net, {}) if "|" in c)


def pose(design, layout, cat, flat, out, options, g0, base, g, ends, belt_ends, carrier_ends,
         problems, chosen, is_joined, seeds, patch, out_stale, base_graph, rows, boost,
         pairs=None):
    """Group ``g``'s ends (``ends.pose``) put on the nets of ``flat``: one net, one lane of a
    lane pair (``belt_pairs``: two nets the player put on the two lanes of one belt, placed by the
    search's pair job ``A|B``), a net on one lane placed alone and held to it, or a net joined lane
    by lane, with its items, drivers and consumers, width, held lane, figures and the sizing
    table's ``rows``; a group that cannot be posed is failed on ``out``. Every net keeps its own
    name, items and asks whatever belt it shares (H1, pass 37)."""
    # pass 55: the lane pairs are read on the parts of a cut group (``belt_pairs``), each part
    # by its carried name: two inner parts on the two lanes of one connector are a pair too
    pair, my_lane, _other = (pairs or {}).get(base, (None, None, None))
    if problems:
        out.failed[g.name] = "; ".join(problems)
        return
    # F1, P2: one-lane lines whose sum no lane holds are joined lane by lane (``_driver_lanes``)
    split = None
    if pair is None and base == g0.name and g.name not in seeds and base not in seeds \
            and group_lane(design, g) is None:
        split = _driver_lanes(design, g, ends, belt_ends, base_graph, layout, cat, options,
                              flat=flat)
    if split:
        patch.pop(g.name, None)
        out_stale.pop(g.name, None)
    names = {"L": f"{g.name}:L", "R": f"{g.name}:R"} if split else {}
    fns = {ln: NetSpec(names[ln]) for ln in names} if split else {None: NetSpec(base)}
    for fn in fns.values():
        fn.scope, fn.hold = g.scope, g.hold
        _reach(fn, g.reach)
    for c, key, items in ends:
        role = "driver" if c.role == DRIVER else "consumer"
        m = flat.machines[key]
        weight = {i: 1.0 / max(1, len(items)) for i in items}
        for item, ln, part in _lane_targets(items, c, split):
            fn = fns[ln]
            if item not in fn.items:
                fn.items.append(item)
            (fn.drivers if role == "driver" else fn.consumers).append((key, item))
            # a consumer of a lane pair (or of a net placed lane by lane) is the pair's: both
            # lanes arrive at it together
            two = pair or (f"{names['L']}|{names['R']}" if split else None)
            held = two if two is not None and role != "driver" else fn.name
            if held == two and two is not None:
                # which of the two ends there: a belt end of one of them alone takes its items
                # only (``search.pairs._alone_ends``)
                flat.pair_ends.setdefault(two, {}).setdefault(key, {}).setdefault(
                    fn.name, set()).add(c.lane)
            hold = (flat._out_hold if role == "driver" else flat._in_hold).setdefault(
                (key, item), [])
            if held not in hold:
                hold.append(held)
            rate = c.figure * weight[item] * part
            book = m.makes if role == "driver" else m.needs
            book[item] = book.get(item, 0.0) + rate
            if c.intermittent:
                fn.intermittent.add((role, key, item))
            if c.figure > 0 and not c.intermittent:
                fn.stated[(role, key, item)] = rate
            if boost and c.role == DRIVER and c.port in boost:
                rate *= boost[c.port]       # the hands sized for the busy lane (F1)
            rows.append((fn.name, role, key, item, rate, c))
    if any(not fn.drivers or not fn.consumers for fn in fns.values()):
        if is_joined and pair is None:
            out.joined.add(g.name)
            return
        out.failed[g.name] = ("no " + ("driver" if not any(f.drivers for f in fns.values())
                                       else "consumer")
                              + " end of the net could be placed")
        return
    eff = options.effort.of(g.name, g.scope)
    # N2 P2 (card 0026): the width is the ask over one belt of the named tier
    lane_rate = named_rate(cat, eff) / 2.0
    lane = group_lane(design, g)
    if split:
        lane_names = {"L": g.name, "R": g.name}
        two = f"{names['L']}|{names['R']}"
        flat.pairs[two] = (names["L"], names["R"])
        flat.lane_of.update({names["L"]: two, names["R"]: two})
        out.lane_names.setdefault(g.name, {}).update(
            {names["L"]: lane_names["L"], names["R"]: lane_names["R"], two: g.name})
    elif pair is not None:
        # one lane of a lane pair: the pair job places both lanes of the belt (F1, H1)
        fn = fns[None]
        flat.pairs[pair] = tuple(pair.split("|"))
        flat.lane_of[fn.name] = pair
        out.pair_groups[pair] = tuple(pair.split("|"))
    else:
        fn = fns[None]
        # a sushi net (N7) goes to the search as one net of all its items, which it
        # places as one mixed belt (its ``sushi``); the carriers its rates would need are not
        # worked out (N10): its asks are 0, so it is one belt wide
        # TEST: N10 a sushi net of gear and plate is placed as one belt, whatever its drivers'
        #       rates, and every item rides it to the buffer at its end
        if eff.width and g.total > lane_rate * 2 and not getattr(g, "sushi", False) \
                and lane is None:
            fn.width = 2 * max(1, int(math.ceil(g.total / (2 * lane_rate) - 1e-9)))
            if getattr(fn, "any", False):
                # N2, N4, F1: an `any` net is placed as separate belts (``ribbons``), each
                # gathering its share of the drivers, whose hands drop from one side onto
                # the belt's far lane: each belt's hand drivers must fit one lane (16
                # drivers of 2/s on two fast belts put 16/s on a lane of 15, and the last
                # hand of each belt drops 1/s). A driver that is a belt end loaded on both
                # lanes brings a whole belt: only the one-lane drivers' share is reckoned
                # a lane a belt (N3: `any` keeps the belts apart; it does not halve them)
                # TEST: N2 N3 tests/test_router_pass25_any_belts.py
                whole = _whole_belt_share(g, ends, belt_ends, base_graph, cat, flat)
                one = g.total * (1.0 - whole)
                fn.width = 2 * max(1, int(math.ceil(g.total / (2 * lane_rate) - 1e-9)),
                                   int(math.ceil(one / lane_rate - 1e-9)))
        if eff.width and fn.mode == "balance" and fn.width <= 2 and lane is None \
                and not getattr(g, "sushi", False) and _belt_ends_apart(ends, belt_ends):
            # N3 (pass 61, decided here): a `balance` net with belt ends on both sides, more
            # than one on each, is joined by a balancer even where its flow fits one belt of
            # the named tier: two belts at least. On one belt there is no balancer, and the
            # search places a balance net no splitter of its own (``lanejob.build``), so it
            # could reach one consumer belt end only (bus-4-routed's bus at express: 45/s on
            # four belts in, four out, one express belt by N2: "nowhere to start from"; placed as
            # two belts at fast)
            # TEST: N3 P2 tests/test_router_p61_named_lane.py the bus at express is placed
            #       through a balancer and complete
            fn.width = 4
        if eff.lanes:
            lns = {c.lane for c in g.conns if c.lane}
            fn.lane = lns.pop() if len(lns) == 1 else None
        if lane is not None:
            # F1, H1: a net on one lane of a belt it shares with another net, placed alone: held
            # to its lane where it ends on that belt (a lane port, or the player's belt an end
            # was moved onto, ``_reduce``: the cells' belt goes on from there with both lanes),
            # else free (the search places its own belt, which carries it on any lane)
            # TEST: F1 H1 tests/test_router_pass25_pair_two_feeds.py
            held = any(c.role != DRIVER and id(c) in belt_ends
                       and (id(c) in carrier_ends or c.lane in ("L", "R"))
                       for c, _k, _its in ends)
            fn.lane = lane if held else None
    for fn in fns.values():
        # P2, N2 (pass 61): the lanes are counted at the tier the script named, the tier the
        # width was reckoned at and ``retier`` places: a wide net's belts are dealt out at it
        # (``ribbons``), and the search fills a belt's two lanes evenly up to it (the search
        # places the lowest tier's pieces, but its lanes hold what the named tier's hold)
        # TEST: N2 P2 tests/test_router_p61_named_lane.py sixteen hand drivers of 1.4/s on one
        #       fast belt go eight a lane, no lane over 15/s
        fn.lane_cap = lane_rate
        flat.nets[fn.name] = fn
    out.groups[g0.name] = g0
    out.chosen[g0.name] = out.chosen.get(g0.name, ()) + tuple(chosen)


# at the end: the tiers read the lane policy, and the lane policy reads the tiers
from .tiers import _lane_cap_of, named_rate  # noqa: E402
