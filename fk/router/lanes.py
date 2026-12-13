"""Lane policy (F1, M20, N2, N3, H1, J2, S2): how a net's items are put on a belt's two lanes.

A net whose ports state its lanes is laid as a lane pair (``_lane_group``); a pair whose lanes
meet at no end is two one-lane nets; one-lane lines whose sum no lane holds are joined lane by
lane (``_driver_lanes``); a belt end's dead lane is taken off (``_live_lanes``); an `any` net's
width reckons the drivers that bring a whole belt (``_whole_belt_share``). A lane pair's lane
nets carry the layout's names (``_lane_names``, ``_pair_names``).
"""
from __future__ import annotations

import dataclasses
import math

from ..design.model import DRIVER
from ..layout.record import owner_kind
from ..judge import flat as flatmod
from .problem import NetSpec
from .ends import _Carrier, _flat, _reach, _reduce


def _lane_group(design, g):
    """(plan, clash) for a group laid as a lane pair: the plan of ``flat.lane_plan`` when the
    drivers put items on both of its lanes and no item of the net is outside it; else None."""
    # TEST: F1 M20 a net whose ports state `in a | b` is laid as a lane pair: every belt of it
    #       holds a on the left lane and b on the right, and the judge finds no lane fault
    # TEST: S2 N6 a lane pair whose asks grow is grown over what stands (GROWN), kept when it
    #       still serves (KEPT), laid again only when growth fails
    lanes, clash = flatmod.lane_plan(design, g.parts)
    if not lanes:
        return None, clash
    every, drive = set(), set()
    for p in g.parts:
        n = design.nets.get(p)
        for c in (n.connections if n is not None else ()):
            its = set(_flat(c.items))
            every |= its
            if c.role == DRIVER:
                drive |= its
    inside = lanes["L"] | lanes["R"]
    if not every <= inside or not (drive & lanes["L"]) or not (drive & lanes["R"]):
        return None, clash
    return lanes, clash


def _lane_apart(design, g, lanes):
    """A text where a lane pair's one lane joins nets that meet only through its other lane, or
    "" (J2, F1, found with chain-purchain). Nets are joined where they meet at a port (J7), and at
    a pair port the two lanes' nets meet too: two sealed rail lines whose steel comes in on the
    right lane of each line's own rail maker, beside the stone of one net on the left, are one
    group, and laid as one pair each line's steel is owed to every rail maker of the group, the
    other line's included. Read lane by lane (a net carries a lane where its drivers put that
    lane's items on, else where its connections name them), the steel is two nets. The router
    still lays the group as the language joins it; this says why it may find no way."""
    # TEST: J2 F1 tests/test_router_pass18_stone_reason.py
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    carries, at = {}, {}
    for p in g.parts:
        n = design.nets.get(p)
        if n is None:
            continue
        drv = {i for c in n.connections if c.role == DRIVER for i in _flat(c.items)}
        every = {i for c in n.connections for i in _flat(c.items)}
        mine = set()
        for ln in ("L", "R"):
            if drv & lanes[ln] or (not drv & (lanes["L"] | lanes["R"]) and every & lanes[ln]):
                mine.add(ln)
                find((p, ln))
        carries[p] = mine
        for c in n.connections:
            at.setdefault(c.port, []).append(p)
    for port, ps in at.items():
        for ln in ("L", "R"):
            on = [p for p in ps if ln in carries.get(p, ())]
            for p in on[1:]:
                parent[find((p, ln))] = find((on[0], ln))
    side = {"L": "left", "R": "right"}
    for ln in ("L", "R"):
        comps = {}
        for p, mine in carries.items():
            if ln in mine:
                comps.setdefault(find((p, ln)), []).append(p)
        if len(comps) < 2:
            continue
        named = [min(ps, key=lambda x: (x.count("/"), x)) for ps in comps.values()]
        return (f"the {side[ln]} lane ({', '.join(sorted(lanes[ln]))}) joins {len(comps)} nets "
                f"that meet only through the {side['R' if ln == 'L' else 'L']} lane's nets at the "
                f"pair ports ({', '.join(sorted(named)[:4])}): laid as one lane pair, each of them "
                f"is owed to every consumer of the pair, the others' included")
    return ""


def _lane_targets(items, c, paired, split, item_lane):
    """[(item, lane, share of the connection's figure)]: where each item of end ``c`` goes in the
    carried netlist. A net that is no pair has one net (lane None); a lane pair of the design puts
    each item on its lane (F1); a net joined lane by lane (``_driver_lanes``) puts each driver on
    its line's lane and asks each consumer on both lanes in proportion to what each lane brings."""
    if not paired:
        return [(i, None, 1.0) for i in items]
    if not split:
        return [(i, item_lane.get(i), 1.0) for i in items]
    if c.role == DRIVER:
        return [(i, split[id(c)], 1.0) for i in items]
    return [(i, ln, split[ln]) for i in items for ln in ("L", "R")]


def _belt_end_loads(g, drivers, graph, cat):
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
    for c in g.conns:
        if c.role != DRIVER or c.figure <= 0 or not c.machine:
            continue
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


def _whole_belt_share(g, ends, belt_ends, graph, cat):
    """The share (0 to 1) of an `any` net's drivers' figures that come from belt ends loaded on
    both lanes (N2, N3; router pass 25): the player's belt of a line whose hands fill both its
    lanes (read by the lane graph, ``_belt_end_loads``), or an edge port that states no lane.
    Such a driver brings a whole belt, which its own belt of the net carries on; a hand, or a
    belt loaded on one lane, drops onto one lane of the belt it joins."""
    drivers = [(c, k) for c, k, _its in ends if c.role == DRIVER]
    if not drivers or g.fluid:
        return 0.0
    ends_of = [(c, k) for c, k in drivers if id(c) in belt_ends]
    load = (_belt_end_loads(g, ends_of, graph, cat) or {}) if ends_of else {}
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


def _driver_lanes(design, g, ends, belt_ends, graph, layout, cat, options, lines=2):
    """{id(driver conn): "L" | "R", "L": share, "R": share} for a net to be laid lane by lane, or
    None (F1, P2, decided here). The net's drivers are belts that each carry its one item on one
    lane only (a line of furnaces whose hands drop on the far lane of its belt), and their sum is
    more than one lane of the fastest belt the effort allows: joined by the carried router as one
    net, the lines are side-loaded onto one lane, which carries a lane's worth (bay-ldsbay's two
    copper lines: 27.8/s asked, 15/s on a fast lane). Laid as a lane pair of two nets of the same
    item instead, each line keeps a lane of its own to the consumers. Each driver goes to the
    lighter lane, largest first; every lane must hold what its lines bring. Only where choosing
    lanes is in the effort (P2), the item is one, and the net's ports state no lanes. ``lines=1``
    (``retier``) reads a single line too: its lane is its room; its result holds only "load"."""
    # TEST: F1 P2 tests/test_router_pass18_lane_merge.py
    eff = options.effort.of(g.name, g.scope)
    if not eff.lanes or g.fluid or getattr(g, "sushi", False):
        return None
    items = {i for _c, _k, its in ends for i in its}
    drivers = [(c, k) for c, k, _its in ends if c.role == DRIVER]
    if len(items) != 1 or len(drivers) < lines or any(id(c) not in belt_ends for c, _k in drivers):
        return None
    top = _top_rate(cat, eff) / 2.0
    low = cat.belt_throughput(_tiers(cat, eff)[0]) / 2.0
    total = g.total or 0.0
    if total <= low * (1 + 1e-6):
        return None                             # one lane of the lowest tier holds it all
    load = _belt_end_loads(g, drivers, graph, cat)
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
        own = layout.entities.get(k) if layout is not None else None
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


def _lines_lane_need(design, layout, g, options, cat):
    """What the fuller lane must carry where group ``g`` is laid lane by lane
    (``_driver_lanes``, read again from the laid layout for ``retier``), or None: the most a
    lane's lines bring, at most the net's total (P2, F1). Each line keeps its own lane, so the
    lane, not the belt, is its room: two rail makers of 9.5/s each on one belt asked 14.4/s in all
    need a fast belt, not a yellow one."""
    from ..judge import carriers as carriersmod
    if design is None or _lane_group(design, g)[0] is not None:
        return None
    eff = options.effort.of(g.name, g.scope)
    if not eff.lanes:
        return None
    base = layout.with_entities(remove=[k for k, e in layout.entities.items()
                                        if owner_kind(e.owner) == "net"
                                        and e.owned_by != "player"])
    graph = carriersmod.graph(base, cat)
    cellsets = {}
    for e in base.entities.values():
        for c in base.cells(cat, e):
            cellsets.setdefault(c, e)
    reduced, _j = _reduce(g, graph, base, cat, cellsets)
    ends, belt_ends = [], set()
    for c in reduced:
        if isinstance(c, _Carrier):
            ends.append((c.conn, c.entity.key, c.items))
            belt_ends.add(id(c.conn))
        else:
            ends.append((c, None, tuple(_flat(c.items))))
            if c.edge is not None and not (c.fluid or g.fluid):
                belt_ends.add(id(c))
    split = _driver_lanes(design, g, ends, belt_ends, graph, base, cat, options, lines=1)
    return max(split["load"].values()) if split else None


def _live_lanes(design, ends, belt_ends, plan):
    """(ends, free): ``ends`` [(conn, key, items)] with the items of a dead lane taken off the
    belt ends (F1, H1). A pair port's two lanes may belong to two nets that flow the same way
    along the belt (the PU cell: red circuits in on the left lane to the machine's hand, units
    out on the right from its other hand). Where a part of the group has a lane whose items only
    one role of the part names (a belt end at the head of the cells, whose right lane nothing
    upstream fills; the belt end at their tail, whose left lane is what the machines left over),
    that lane is no flow of the part: a belt end there passes it on and is not its end, so the
    part is laid on its live lane alone. A machine's end keeps its items (a consumer of an item no
    driver brings stays short).

    ``free`` is True where a lane was taken off and no consumer end of the part is a port that
    states two lanes: the live lane's items already ride their lane on the driver's belt and
    nothing downstream asks for a lane, so the part is not held to one (a held lane makes the
    carried router side-load the belt onto it, pouring the dead lane's leftovers onto it)."""
    # TEST: F1 H1 tests/test_router_pass18_pair_feed_take.py
    if not plan or not belt_ends:
        return ends, False
    lane = {i: ln for ln in ("L", "R") for i in plan[ln]}
    drive = {lane[i] for c, _k, its in ends if c.role == DRIVER for i in its if i in lane}
    take = {lane[i] for c, _k, its in ends if c.role != DRIVER for i in its if i in lane}
    live = drive & take
    if not live or live == {"L", "R"}:
        return ends, False
    out = []
    for c, key, its in ends:
        if id(c) in belt_ends:
            keep = tuple(i for i in its if i not in lane or lane[i] in live)
            if not keep:
                continue
            its = keep
        out.append((c, key, its))

    def two_lanes(c):
        port = design.ports.get(c.port)
        return port is not None and len(port.items or ()) == 2
    free = not any(c.role != DRIVER and id(c) in belt_ends and two_lanes(c) for c, _k, _i in out)
    return out, free


def _lane_names(design, g, names, lanes):
    """The layout's name for each lane of a lane pair (F1): a net of the group whose drivers put
    only that lane's items on (the group's own name when it is one), else the group's name. The
    pair's owner names the group, so the group's route is found by its name (``route_of``)."""
    out = {}
    for ln in ("L", "R"):
        cands = []
        for p in g.parts:
            n = design.nets.get(p)
            drv = {i for c in (n.connections if n is not None else ()) if c.role == DRIVER
                   for i in _flat(c.items)}
            if drv and drv <= lanes[ln]:
                cands.append(p)
        out[ln] = g.name if g.name in cands else (sorted(cands)[0] if cands else g.name)
    if g.name not in out.values():
        out["R"] = g.name
    return out


def _pair_names(design, g, lanes):
    """(the carried pair net of lane group ``g``, {the layout's lane name: the carried lane
    net}) (F1, S2): the inverse of ``_lane_names``."""
    names = {"L": f"{g.name}:L", "R": f"{g.name}:R"}
    ln = _lane_names(design, g, names, lanes)
    return f"{names['L']}|{names['R']}", {ln["L"]: names["L"], ln["R"]: names["R"]}


def _pair_entity(e, back):
    """A standing piece of a lane pair with its owner and ``net`` called by the carried lane
    nets (``back``), so the carried router reads it as the pair's own."""
    def fix(v):
        return "|".join(back.get(n, n) for n in v.split("|"))
    key = e.key
    if key.startswith("~") and "/" in key:
        owner, rest = key.split("/", 1)
        key = "~" + fix(owner[1:]) + "/" + rest
    attrs = dict(e.attrs)
    if isinstance(attrs.get("net"), str):
        attrs["net"] = fix(attrs["net"])
    return dataclasses.replace(e, key=key, attrs=attrs)


def _patched(car, net):
    """Was group ``net`` handed to the carried router as a patch (its own or its lane pair's)?"""
    return net in car.patch or any(c in car.patch for c in car.lane_names.get(net, {})
                                   if "|" in c)


def pose(design, layout, cat, flat, out, options, g0, base, g, ends, belt_ends, carrier_ends,
         problems, chosen, is_joined, seeds, patch, out_stale, base_graph, rows, boost):
    """Group ``g``'s ends (``ends.pose``) put on the nets of ``flat``: one net, a lane pair, two
    one-lane nets or a net joined lane by lane, with their items, drivers and consumers, widths,
    held lanes, figures and the sizing table's ``rows``; a group that cannot be posed is failed
    on ``out`` (``problem.pose``'s lane, width and pair block, as it was: a ``return``
    where it went on to the next group)."""
    # the lanes the ports of the net state (F1, M20): `in a | b` puts a on the left lane and
    # b on the right all the way, so the net is laid as a lane pair (the carried `A|B`)
    lanes, clash = _lane_group(design, g)
    if clash:
        problems.append("the ports of the net state its lanes two ways: " + "; ".join(clash))
    item_lane = {i: ln for ln in ("L", "R") for i in lanes[ln]} if lanes else {}
    ends, lane_free = _live_lanes(design, ends, belt_ends,
                                  flatmod.lane_plan(design, g.parts)[0])
    used = {item_lane[i] for _c, _k, its in ends for i in its if i in item_lane}
    paired = bool(lanes) and len(used) == 2 and all(
        i in item_lane for _c, _k, its in ends for i in its) and base == g0.name
    if problems:
        out.failed[g.name] = "; ".join(problems)
        return
    # F1, P2: one-lane lines whose sum no lane holds are joined lane by lane (``_driver_lanes``)
    split = None
    if not paired and base == g0.name and g.name not in seeds:
        split = _driver_lanes(design, g, ends, belt_ends, base_graph, layout, cat, options)
    if split:
        paired = True
        patch.pop(g.name, None)
        out_stale.pop(g.name, None)
    # F1, H1: a lane pair whose two lanes meet at no end (no end holds items of both: the PU
    # line's red circuits come in to the head and its units leave from the tail, on one
    # belt the player laid) is two one-lane nets: each laid alone onto its lane, never one
    # pair job asked to bring both lanes to every consumer
    # TEST: F1 H1 chain-puchain's group: two one-lane nets, each laid onto its lane
    apart = paired and not split and not any(
        len({item_lane[i] for i in its if i in item_lane}) == 2 for _c, _k, its in ends)
    if apart:
        patch.pop(g.name, None)
        out_stale.pop(g.name, None)
    names = {"L": f"{g.name}:L", "R": f"{g.name}:R"} if paired else {}
    fns = {ln: NetSpec(names[ln]) for ln in names} if paired else {None: NetSpec(base)}
    for fn in fns.values():
        fn.scope, fn.hold = g.scope, g.hold
        _reach(fn, g.reach)
    # what each item is asked of the net's drivers: a connection's figure is shared among
    # its items by what the drivers bring of each (equal where that is not known)
    brought = {}
    for c, key, items in ends:
        if c.role == DRIVER:
            for i in items:
                brought[i] = brought.get(i, 0.0) + c.figure / max(1, len(items))
    for c, key, items in ends:
        role = "driver" if c.role == DRIVER else "consumer"
        m = flat.machines[key]
        weight = {i: 1.0 / max(1, len(items)) for i in items}
        if paired and not split and c.role != DRIVER \
                and all(brought.get(i, 0.0) > 0 for i in items):
            tot = sum(brought[i] for i in items)
            weight = {i: brought[i] / tot for i in items}
        for item, ln, part in _lane_targets(items, c, paired, split, item_lane):
            fn = fns[ln]
            if item not in fn.items:
                fn.items.append(item)
            (fn.drivers if role == "driver" else fn.consumers).append((key, item))
            # a consumer of a lane pair is the pair's: both lanes arrive at it together
            held = f"{names['L']}|{names['R']}" if paired and not apart \
                and role != "driver" else fn.name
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
        if is_joined and not paired:
            out.joined.add(g.name)
            return
        out.failed[g.name] = ("no " + ("driver" if not any(f.drivers for f in fns.values())
                                       else "consumer")
                              + " end of the net could be placed")
        return
    eff = options.effort.of(g.name, g.scope)
    lane_rate = _top_rate(cat, eff) / 2.0
    if not paired:
        fn = fns[None]
        # a sushi net (N7) goes to the carried router as one net of all its items, which it
        # lays as one mixed belt (its ``sushi``); the carriers its rates would need are not
        # worked out (N10): its asks are 0, so it is one belt wide
        # TEST: N10 a sushi net of gear and plate is laid as one belt, whatever its drivers'
        #       rates, and every item rides it to the buffer at its end
        if eff.width and g.total > lane_rate * 2 and not getattr(g, "sushi", False):
            fn.width = 2 * max(1, int(math.ceil(g.total / (2 * lane_rate) - 1e-9)))
            if getattr(fn, "any", False):
                # N2, N4, F1: an `any` net is laid as separate belts (``ribbons``), each
                # gathering its share of the drivers, whose hands drop from one side onto
                # the belt's far lane: each belt's hand drivers must fit one lane (16
                # drivers of 2/s on two fast belts put 16/s on a lane of 15, and the last
                # hand of each belt drops 1/s). A driver that is a belt end loaded on both
                # lanes brings a whole belt: only the one-lane drivers' share is reckoned
                # a lane a belt (N3: `any` keeps the belts apart; it does not halve them)
                # TEST: N2 N3 tests/test_router_pass25_any_belts.py
                whole = _whole_belt_share(g, ends, belt_ends, base_graph, cat)
                one = g.total * (1.0 - whole)
                fn.width = 2 * max(1, int(math.ceil(g.total / (2 * lane_rate) - 1e-9)),
                                   int(math.ceil(one / lane_rate - 1e-9)))
            # P2: the belts are dealt out at the lane of the fastest tier the effort allows,
            # the tier the width was reckoned at (``retier`` lays it); the carried router's
            # own lane is the lowest tier's
            fn.lane_cap = lane_rate
        if eff.lanes:
            lns = {c.lane for c in g.conns if c.lane}
            fn.lane = lns.pop() if len(lns) == 1 else None
        only = flatmod.lane_plan(design, g.parts)[0]
        il = {i: ln for ln in ("L", "R") for i in only[ln]} if only else {}
        one = {il[i] for _c, _k, its in ends for i in its if i in il}
        if len(one) == 1 and all(i in il for _c, _k, its in ends for i in its) \
                and not lane_free:
            fn.lane = next(iter(one))       # a net of one lane's items rides that lane (F1)
    elif apart:
        # each lane a net of its own, held to its lane where it ends on a belt (the pair's
        # belt goes on from there with both lanes), else free (the units' part to a port that
        # states one item, as ``_live_lanes`` reads it). A consumer end moved onto the
        # player's belt (``_reduce``: the machines that belt feeds) names the machine's port,
        # not the pair port, but it is the pair's belt all the same: the head part of a line
        # fed by two red-circuit lines is held to the left lane, or the carried router
        # side-loads the second line onto the right one, where the units go (F1, H1)
        # TEST: F1 H1 tests/test_router_pass25_pair_two_feeds.py
        for ln, fn in fns.items():
            held = any(c.role != DRIVER and id(c) in belt_ends
                       and (id(c) in carrier_ends or len(getattr(
                           design.ports.get(c.port), "items", None) or ()) != 1)
                       and any(item_lane.get(i) == ln for i in its)
                       for c, _k, its in ends)
            fn.lane = ln if held else None
            # the other lane's items ride the same belt of the player's to this net's ends
            # (the units' part takes the PU line's tail, red circuits left over on its left
            # lane): passed on there, not put there by this net (F1, H1; as the judge reads
            # a pair port's lane, ``leaks.lane_faults``)
            # TEST: F1 H1 tests/test_router_pass25_pair_two_feeds.py
            flat.leftovers[fn.name] = tuple(sorted(lanes["R" if ln == "L" else "L"]))
        out.lane_names.setdefault(g.name, {}).update(
            {names["L"]: g.name, names["R"]: g.name})
    else:
        if not split:
            note = _lane_apart(design, g, lanes)
            if note:
                out.notes[g.name] = note
        lane_names = {"L": g.name, "R": g.name} if split else \
            _lane_names(design, g, names, lanes)
        pair = f"{names['L']}|{names['R']}"
        flat.pairs[pair] = (names["L"], names["R"])
        flat.lane_of.update({names["L"]: pair, names["R"]: pair})
        out.lane_names.setdefault(g.name, {}).update(
            {names["L"]: lane_names["L"], names["R"]: lane_names["R"], pair: g.name})
    for fn in fns.values():
        flat.nets[fn.name] = fn
    out.groups[g0.name] = g0
    out.chosen[g0.name] = out.chosen.get(g0.name, ()) + tuple(chosen)


# at the end: the tiers read the lane policy, and the lane policy reads the tiers
from .tiers import _lane_cap_of, _tiers, _top_rate  # noqa: E402
