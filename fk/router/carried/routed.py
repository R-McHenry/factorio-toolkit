# carried: partial, from prototype/fkcore/routed.py
"""The part of fkcore.routed the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations

import dataclasses
from . import centres as fkpmod
from . import lanes as lanesmod
from . import rates as ratesmod
from . import throughput as tp

INF = float("inf")


def _fluid_bound(model, key, cat):
    b = model.binding.get(key)
    return b is not None and b[0] in ("in", "out") and b[1] is not None and cat.is_fluid(b[1])


def table_rows(model):
    """{(net, end, role, item): items/s | None} of the ask table a model stands for
    (``route._table_model``: SPEC A3, the router's judge grades against the table), or None
    for a rate model."""
    return getattr(model, "_rows", None)


def _table_ends(flat, lay, cat, rows, lg):
    """``_ends`` against the ask table (SPEC A1, A4): each net by itself. Every holder offers
    the figure of its driver rows and takes up to the figure of its consumer rows; no machine
    ties one net to another (a machine short of one input is still asked its figure of the
    others, and what it makes is on offer whatever reaches it). An end with no figure offers
    and takes nothing. -> (machines {}, supply, demand, base)."""
    supply, demand, base = {}, {}, {}
    for (_net, key, role, item), rate in rows.items():
        nid = (key, "")
        if key not in lay.entities or nid not in lg.nodes or cat.is_fluid(item):
            continue
        tab = supply if role == "driver" else demand
        t = tab.setdefault(nid, {})
        t[item] = t.get(item, 0.0) + (rate or 0.0)
        base[key] = 1.0
    return {}, supply, demand, base


def _ends(flat, lay, cat, model, lg, nominal=False):
    """(machines, supply, demand, base) of the netlist's machines the layout holds. ``nominal``
    (a unit behind its ports): a machine runs at V1's nominal utilization at most, as the ports
    bring and take the nominal flows; without it, at its duty (flat out). A model that stands
    for the ask table (``table_rows``): ``_table_ends``."""
    rows = table_rows(model)
    if rows is not None:
        return _table_ends(flat, lay, cat, rows, lg)
    machines, supply, demand, base = {}, {}, {}, {}
    fed = {}
    for (key, item), nets in flat._in_hold.items():
        fed.setdefault(key, set()).add(item)
    for key, m in flat.machines.items():
        nid = (key, "")
        if key not in lay.entities or nid not in lg.nodes:
            continue
        solid_needs = {i: r for i, r in m.needs.items() if not cat.is_fluid(i)}
        solid_makes = {i: r for i, r in m.makes.items() if not cat.is_fluid(i)}
        if m.sink:
            items = sorted(i for i in fed.get(key, ()) if not cat.is_fluid(i))
            # an item a buffer is fed and passes on (a consumer of one net, a driver of the
            # next): it carries what arrives, an end of neither (12-08: as an unlimited sink and
            # source the chest took its own supply and puchain's chips read 0/s where the game
            # carried 2.25/s through it)
            # (the solver moves an item into a chest only where it takes it and out only where
            # it gives it: a figure of 0 each way lets it through and keeps none)
            through = set(items) & set(solid_makes) if m.source else set()
            items = [i for i in items if i not in through]
            if items:
                each = INF if m.drain is None else (
                    m.drain if m.extra.get("each") else m.drain / len(items))
                demand[nid] = {i: each for i in items}
            made = {i for i in solid_makes if i not in through}
            if m.source and made:                   # 2.1: a buffer drains as it fills
                supply[nid] = {i: INF for i in made}
            for i in sorted(through):
                demand.setdefault(nid, {})[i] = 0.0
                supply.setdefault(nid, {})[i] = 0.0
            continue
        if m.source:
            if solid_makes:
                supply[nid] = {i: INF for i in solid_makes}
            continue
        if m.extra.get("role") == "requester":
            if solid_makes:
                supply[nid] = dict(solid_makes)
                base[key] = 1.0
            continue
        share = m.duty
        if nominal or _fluid_bound(model, key, cat):
            share = min(share, model.util.get(key, share))
        base[key] = share
        machines[nid] = tp.Machine({i: r * share for i, r in solid_needs.items()},
                                   {i: r * share for i, r in solid_makes.items()})
    return machines, supply, demand, base


def in_unit(key, unit):
    """An entity key (a machine's, or a carrier's ``~net/b0``, a pair's ``~a|b/b0``) lies in
    sealed unit ``unit``: its path, or its net's, starts there. Every key is in unit ""."""
    return not unit or key.lstrip("~").startswith(unit + "/")


def port_flows(flat, model):
    """{(port key, item): items/s} through every sealed module's port at V1's nominal rates,
    from the netlist alone (so the figure is the same whatever is laid, inside or out): each
    net's item is conserved (what its drivers put on is what its consumers take), a machine
    makes and takes at its nominal utilization, and a port is the one unknown two nets share,
    so the ports are found from the nets that have one unknown left. INF where no net pins a
    port (an unbounded source on one side and a sink without a rate on the other). A port with
    nets on one side only passes nothing (sides, not nets, are counted: a pair port's two nets
    inside one cell are one side, and their balances one balance). Kept on the model."""
    got = getattr(model, "_port_flows", None)
    if got is not None and got[0] is flat:
        return got[1]
    val, eqs = {}, []
    group = {}                                   # (port, item, inside?) -> the eq that holds it
    for net, fn in flat.nets.items():
        for item in fn.items:
            eq = {"in": 0.0, "out": 0.0, "vin": [], "vout": [], "free": False, "at": set()}
            for side, ends, hold in (("in", fn.drivers, flat._out_hold),
                                     ("out", fn.consumers, flat._in_hold)):
                for k, i in ends:
                    if i != item:
                        continue
                    m = flat.machines[k]
                    if k in flat.ports:
                        if (k, item) not in eq["v" + side]:
                            eq["v" + side].append((k, item))
                        eq["at"].add((k, item, in_unit(net, flat.ports[k].scope)))
                    elif m.extra.get("port") or m.extra.get("buffer"):
                        eq["free"] = True                     # a bus port, a buffer: no rate here
                    elif side == "in":
                        if m.source:
                            eq["free"] = True
                        else:
                            # a requester too at what the design asks of it (V1's nominal): its
                            # rate is what it could put on, not what a port past it is asked
                            share = model.util.get(k, m.duty)
                            eq["in"] += m.makes.get(item, 0.0) * share / max(
                                1, len(hold.get((k, item), ())))
                    elif m.sink:
                        cap = model.sink_share.get((k, net, item), INF if m.drain is None
                                                   else m.drain)
                        if cap == INF:
                            eq["free"] = True
                        else:
                            eq["out"] += cap
                    else:
                        eq["out"] += m.needs.get(item, 0.0) * model.util.get(k, m.duty) / max(
                            1, len(hold.get((k, item), ())))
            if not (eq["vin"] or eq["vout"]):
                continue
            # nets on one side of a port share its flow between them (a pair port's two nets
            # in one cell): their balances are one balance, the port in it once
            for at in list(eq["at"]):
                other = group.get(at)
                if other is not None and other is not eq and not other.get("gone"):
                    other["gone"] = True
                    eq["in"] += other["in"]
                    eq["out"] += other["out"]
                    eq["free"] = eq["free"] or other["free"]
                    for s in ("vin", "vout"):
                        eq[s] += [v for v in other[s] if v not in eq[s]]
                    eq["at"] |= other["at"]
            for at in eq["at"]:
                group[at] = eq
            eqs.append(eq)
    eqs = [eq for eq in eqs if not eq.get("gone")]
    sides = {}
    for eq in eqs:
        for k, item, inside in eq["at"]:
            sides.setdefault((k, item), set()).add(inside)
    for v, s in sides.items():
        if len(s) < 2:
            val[v] = 0.0                                      # nothing on its other side

    def settle(eq, force):
        """One net's unknown ports from its balance; -> something was found."""
        if any(val.get(v) == INF for v in eq["vin"] + eq["vout"]):
            eq["free"] = True
        ui = [v for v in eq["vin"] if v not in val]
        uo = [v for v in eq["vout"] if v not in val]
        if not ui and not uo:
            return False
        if eq["free"] or (ui and uo):
            if not force:
                return False
            for v in ui + uo:
                val[v] = INF
            return True
        if len(ui) + len(uo) > 1 and not force:
            return False
        total_in = eq["in"] + sum(val[v] for v in eq["vin"] if v in val)
        total_out = eq["out"] + sum(val[v] for v in eq["vout"] if v in val)
        rest = (total_in - total_out) if uo else (total_out - total_in)
        for v in ui or uo:
            val[v] = max(0.0, rest) / len(ui or uo)
        return True

    while True:
        if any([settle(eq, False) for eq in eqs]):
            continue
        # stuck: the net with the fewest unknowns shares its balance evenly, or has no bound
        open_ = [eq for eq in eqs if any(v not in val for v in eq["vin"] + eq["vout"])]
        if not open_:
            break
        open_.sort(key=lambda eq: (eq["free"], sum(v not in val for v in eq["vin"] + eq["vout"])))
        settle(open_[0], True)
    try:
        model._port_flows = (flat, val)
    except AttributeError:
        pass
    return val


def lane_nets(lay, lg):
    """{node id: (net, ...)} of every connector the layout gives a net: a belt's lane the nets
    its ``net=`` puts there (``A|B``: A the left lane), both lanes for a V1 ``net=A``; an
    inserter every net it names."""
    out = {}
    for nid in lg.nodes:
        e = lay.entities.get(nid[0])
        net = e.attrs.get("net") if e is not None else None
        if not net:
            continue
        lanes = fkpmod.net_lanes(net)
        nets = lanes[nid[1]] if lanes is not None and nid[1] in lanes else fkpmod.net_names(net)
        if nets:
            out[nid] = tuple(nets)
    return out


def overflow(flat, net, item):
    """The overflow chests of a net's item: chests without a rate (provider, storage, buffer) on a
    net where something else consumes the item too. They take what the others leave, while they
    have room: the design asks nothing of the carriers into them, and nothing runs short when
    they get less. A chest that is the item's only kind of consumer is where the net goes."""
    cons = [k for k, i in flat.nets[net].consumers if i == item]
    chests = {k for k in cons if flat.machines[k].sink and flat.machines[k].drain is None
              and flat.machines[k].extra.get("role") in _OVERFLOW}
    return chests if len(chests) < len(cons) else set()


_OVERFLOW = ("provider", "storage", "buffer")


def sizing_model(flat, model=None):
    """The rates model a hand is sized by (``fkcore.hands``): every net's supply unlimited
    (``rates.solve``'s ``unbounded``), so each machine runs at what its consumers take, whatever
    its inputs get in the model. A shortage upstream never shrinks a hand; only what the consumers
    take downstream does. 3.0 (the live run, ~7820k): the model saw no plastic out of a hand-piped
    Literal, so all of B5 stood at 0 and its cable hand was left plain at 1.7/s against 3/s.
    Each machine's utilization and each net's delivered and to-sinks is the higher of that solve's
    and the build's, so a hand is never sized below the build's model. Where that solve has no end
    to a net's flow (an unbounded net), what its drivers that make at a rate put on it stands in,
    or the build's figure if that is higher (a source without a rate). Solved once per model
    (``model``, the build's own, keys the cache)."""
    model = model or ratesmod.solve(flat)
    cache = getattr(flat, "_sizing", None)
    if cache is not None and cache[0] is model:
        return cache[1]
    free = ratesmod.solve(flat, unbounded=tuple(flat.nets))
    util = dict(model.util)
    for key, u in free.util.items():
        util[key] = max(util.get(key, 0.0), u)
    def made(ni):
        """What the net's drivers that make at a rate put on it, at the utilizations above."""
        net, item = ni
        if net not in flat.nets:
            return 0.0
        rates_ = [flat.machines[k].makes.get(item, 0.0) * util.get(k, 1.0)
                  for k, i in flat.nets[net].drivers if i == item and k in flat.machines]
        return sum(r for r in rates_ if r != INF)

    def higher(a, b, ni):
        return max(made(ni), b) if a == INF else max(a, b)
    nets = dict(model.nets)
    for ni, st in free.nets.items():
        own = model.nets.get(ni)
        if own is not None:
            nets[ni] = dataclasses.replace(own, delivered=higher(st.delivered, own.delivered, ni),
                                           to_sinks=higher(st.to_sinks, own.to_sinks, ni))
    got = dataclasses.replace(model, util=util, nets=nets)
    flat._sizing = (model, got)
    return got


def _open_sinks(flat, net, item):
    """A net's sinks without a rate that are no overflow chest: where its item goes."""
    over = overflow(flat, net, item)
    return [k for k, i in flat.nets[net].consumers
            if i == item and k not in over and flat.machines[k].sink
            and flat.machines[k].drain is None and not flat.machines[k].extra.get("port")]


def _sink_asks(flat, model, demand, flows=False):
    """What the sinks without a rate ask, written into ``demand`` ({node: {item: items/s}}, INF
    where ``_ends`` found no rate): an overflow chest (``overflow``) nothing, any other one (a
    lab, a turret) its share of what its nets leave for sinks at V1's nominal rates. A net
    whose model has no figure for its sinks (an unbounded source) leaves them without end. A
    net that stands for a pool (``rates``: the nets a module's ports join are one pool, its
    figures kept under one of them) shares the pool's figure among all the pool's sinks
    without a rate, as the model does for the nets it absorbed (power-shed's first lab asked
    the whole field's red packs).

    ``flows``: for the flows as laid, not the design's ask. An overflow chest is left as it
    is (it takes what the others leave: ``solve``'s ``last``), and so is a sink that shares its
    item with no other (it takes what comes: with an end to it, machines that run above
    nominal would stop one another at their outputs). Sinks that share are held to their
    shares: the first lab on a belt would take every lab's packs."""
    pools = getattr(model, "pools", None) or {}
    count = {}                                   # pool -> its sinks without a rate
    for ni, pk in pools.items():
        if pk != ni and ni[0] in flat.nets and pk[0] in flat.nets:
            if pk not in count:
                count[pk] = len(_open_sinks(flat, *pk))
            count[pk] += len(_open_sinks(flat, *ni))
    for (net, item), st in model.nets.items():
        if net not in flat.nets:
            continue
        over = overflow(flat, net, item)
        sinks = [k for k, i in flat.nets[net].consumers
                 if i == item and demand.get((k, ""), {}).get(item) == INF]
        if not flows:
            for k in sinks:
                if k in over:
                    demand[(k, "")][item] = 0.0
        sinks = [k for k in sinks if k not in over]
        if not sinks or st.to_sinks == INF:
            continue
        pk = pools.get((net, item), (net, item))
        own = len(_open_sinks(flat, net, item))
        shared = count.get(pk, own)
        if flows and shared < 2:
            continue
        finite = sum(demand.get((k, ""), {}).get(item, 0.0) for k, i in flat.nets[net].consumers
                     if i == item and flat.machines[k].sink and k not in sinks
                     and k not in over)
        each = max(0.0, st.to_sinks - finite) / len(sinks)
        if pk == (net, item) and shared > own:
            each = st.to_sinks / shared
        for k in sinks:
            demand[(k, "")][item] = each


def required(flat, lay, cat, model=None, hand=1, bulk_hand=1, lg=None, boundary=None,
             lean=False):
    """What the design asks of every connector: the flows with every machine at V1's nominal rate
    and no capacities (the solver's ``required``), so a lane that binds today still shows what it
    would carry. An unbounded requester chest puts on what its nets deliver nominally; an overflow
    chest (``overflow``) asks nothing, and any other sink without a rate (a lab, a turret) its
    share of what its nets leave for sinks (the first one on a belt would otherwise ask it all).
    ``boundary``: a unit's ports as (supply, demand) (``_boundary``), already nominal.
    ``lean``: the caller reads only ``required`` and ``required_edge`` of the result.
    -> (lane graph, throughput.Result)."""
    model = model or ratesmod.solve(flat)
    lg = lg or lanesmod.build(lay, cat, hand=hand, bulk_hand=bulk_hand)
    machines, supply, demand, _base = _ends(flat, lay, cat, model, lg)
    port_supply = {}
    if boundary:
        port_supply = {nid: dict(t) for nid, t in boundary[0].items()}
        demand.update({nid: dict(t) for nid, t in boundary[1].items()})
    if table_rows(model) is not None:
        # the table's figures are the asks: every end at its row, no capacities
        supply.update(port_supply)
        return lg, tp.solve(lg, supply=supply, demand=demand, required_only=lean)
    _sink_asks(flat, model, demand)
    for nid, items in supply.items():
        if nid[0] in _base and nid not in machines:      # a requester: at its nominal rate
            u = model.util.get(nid[0], 1.0)
            for i in items:
                items[i] *= u
    for nid in machines:
        m, u = flat.machines[nid[0]], model.util.get(nid[0], 1.0)
        for i, r in m.needs.items():
            if not cat.is_fluid(i):
                demand.setdefault(nid, {})[i] = r * u
        for i, r in m.makes.items():
            if not cat.is_fluid(i) and r != INF:
                supply.setdefault(nid, {})[i] = r * u
    for nid, items in supply.items():
        for i, v in list(items.items()):
            if v != INF:
                continue
            total = 0.0
            for n in flat._out_hold.get((nid[0], i), ()):
                st = model.nets.get((n, i))
                if st is not None and st.delivered != INF:
                    drivers = sum(1 for _k, it in flat.nets[n].drivers if it == i)
                    total += st.delivered / max(1, drivers)
            items[i] = total
    supply.update(port_supply)                # an unbounded in-port stays unbounded (BIG)
    return lg, tp.solve(lg, supply=supply, demand=demand, required_only=lean)


