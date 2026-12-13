# carried: partial, from prototype/fkcore/routed.py
"""The part of fkcore.routed the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations

import dataclasses
from . import centres as fkpmod
from . import lanes as lanesmod
from . import rates as ratesmod
from . import throughput as tp

INF = float("inf")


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


