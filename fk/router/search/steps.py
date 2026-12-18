# carried: partial, from prototype/fkcore/steps.py
"""The part of fkcore.steps the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from fk.geom import cells
from . import rows as rowsmod
from . import connect
from . import expand
from . import fkp
from . import rates
from . import lanes as lanesmod
from . import throughput as tp
from . import route as routemod
from .elaborate import Check


#: decimals a figure of the table is rounded to (items a second)
ASK_DIGITS = 9


@dataclass(frozen=True)
class AskRow:
    """One connection of a net, one item, and what the connection must be able to carry.

    ``connection`` is the netlist's connection key: a chest's or machine's entity key
    (``c3/c0``), a port's ``flat.ports`` key (``bay_redbay/out_a``); ``kind`` says which (``holder`` | ``port``).
    ``role`` is ``driver`` or ``consumer``. ``rate`` is items per second, what the connection
    must be able to carry; None exactly where ``intermittent`` is set. ``own`` is the connection's own figure
    before the net capped it (None: no bound of its own, or intermittent); ``rate < own`` says
    the net's other side is the smaller. ``stated`` is true where the designer wrote the figure
    or the word, false where it is derived. ``intermittent``: the connection is joined and owed no
    rate, the other connections' figures worked as if it does not draw (``basis`` says whether the
    designer wrote it or a policy did). ``lane`` is the lane the connection's net must arrive on
    (``L`` | ``R``), None where either will do."""
    net: str
    connection: str
    role: str
    item: str
    rate: float | None
    stated: bool = False
    intermittent: bool = False
    lane: str | None = None
    basis: str = "recipe"
    kind: str = "holder"
    why: str = ""
    own: float | None = None


@dataclass(frozen=True)
class AskNet:
    """A net's total: what its drivers put on it (``supply``), what its consumers take
    (``demand``), each the sum of its connections' figures or None with none known, and ``total``, the
    lesser of the known ones (None with neither). ``items``: {item: (supply, demand)}, the same
    sums for each item the net carries (a net of two items: a driver of one is graded against
    its own item's demand, never the other's)."""
    net: str
    supply: float | None
    demand: float | None
    total: float | None
    items: dict = field(default_factory=dict)


@dataclass
class AskTable:
    """``asks``' result: a row for each connection and a total for each net (SPEC A3's shape).
    ``basis`` names the computation the figures come from."""
    rows: list
    nets: dict
    basis: str
    lines: list = field(default_factory=list)
    checks: list = field(default_factory=list)



# -- helpers (their compile context is an argument) ----------------------------------------------


#: what ``AskTable.basis`` says of the figures ``asks`` returns
ASKS_BASIS = ("SPEC part 5: a connection's own figure is its rate= (on the connection, the port or the chest) "
              "or the machine's need or make at full speed with its modules and beacons, times "
              "duty=; P1 caps a consumer at what the net's drivers supply and a driver at what "
              "the net's consumers need; a connection marked intermittent and an unrated consumer that "
              "shares its net are owed connection only")


def _own_figure(flat, net, role, key, item, roles=None):
    """One connection's own figure before the net caps it. -> (rate, basis, stated, why):
    ``rate`` a number, ``INF`` for a connection with no bound of its own (an unrated source, port
    or chest), or None for a connection owed connection only (``basis`` then says why:
    ``ASK_IDLE``)."""
    inf = routemod.INF_RATE
    m = flat.machines.get(key)
    port = flat.ports.get(key)
    if (role, key, item) in net.intermittent:
        return None, "intermittent", True, "written on the connection"
    if (role, key, item) in net.stated:
        return net.stated[(role, key, item)], "stated", True, ""
    if m is None:
        return None, "idle", False, "no machine of that key"
    if port is not None:
        if getattr(port, "intermittent", False):
            return None, "intermittent", True, "written on the port"
        if getattr(port, "rate", None) is not None:
            return port.rate, "stated", True, ""
        # a port of an instance inside another with no net on its outer side joins nothing:
        # nothing comes in by it and nothing is owed out of it. A top-level instance's is the
        # factory's boundary, with no bound of its own.
        outer = {"in": "consumer", "out": "driver"}.get(port.dir)
        if (roles is not None and outer and "/" in port.scope
                and outer not in roles.get(key, ())):
            return 0.0, "net", False, ""
        return inf, "net", False, ""
    if role == "consumer":
        if m.drain is not None:
            return m.drain, "stated", True, ""
        r = m.needs.get(item, 0.0)
        if 0 < r < inf:
            if m.duty <= 0:
                return None, "idle", False, "duty 0: not built"
            return r * m.duty, "recipe", False, ""
        return inf, "net", False, ""
    r = m.makes.get(item, 0.0)
    if m.source or r >= inf or r <= 0:
        return inf, "net", False, ""
    if m.duty <= 0:
        return None, "idle", False, "duty 0: not built"
    stated = bool(m.extra.get("role"))               # a chest's rate= (a requester's, a buffer's)
    return r * m.duty, "stated" if stated else "recipe", stated, ""


def asks(flat, cat, model=None) -> AskTable:
    """One factory's ask table (SPEC part 5): a row for each connection of each net and each item it
    carries there, and a total for each net. Port connections and fluid connections are rows like any other.
    ``model`` is not read: the figures are at nominal speed, so no solved rate model enters
    (the argument is the one the 5.0 router's sizing passes).

    There is no mall rule (Rory 12-07): a mall's chest is a chest, and a designer who wants its
    links owed no rate writes ``intermittent`` on them.

    **A connection's own figure** (``AskRow.own``): what the designer wrote, ``REF rate=`` on the
    net's line, else ``rate=`` on the port, else the chest's, lab's or pump's ``rate=``
    (``basis`` ``stated``); else the machine's need or make of the item at full speed with its
    modules and beacons, times ``duty=`` (``recipe``, SPEC A2: no utilisation, so a machine
    whose supply is short or missing is asked as if it ran). A connection with neither (a chest or a
    source with no rate, a port with none) has no bound of its own.

    **P1** then gives ``rate``: a consumer's is the lesser of its own figure and what the net's
    drivers supply; a driver's the lesser of its own and what the net's consumers need. A connection
    with no bound of its own takes the net's figure (``basis`` ``net``): a consumer alone on its
    net is owed the supply, a source supplies the need. The net's total is the lesser of supply
    and need. There is no split between consumers or between drivers.

    **Owed connection only** (``intermittent`` true, ``rate`` None; ``basis`` says which):
    ``intermittent`` the designer wrote the word on the connection; ``unrated`` a consumer with no figure that shares its net with
    other consumers (SPEC A9, found as ``unrated-connection``); ``idle`` a connection with nothing to be owed
    (duty 0, or every connection across the net from it is owed connection only, or neither side of the
    net has a bound: ``unrated-net``). The other connections' figures are worked with it not drawing.

    Findings: ``unrated-connection`` (A9), ``unrated-net``."""
    inf = routemod.INF_RATE
    connections, found = [], []      # a connection: [net, role, key, item, own, basis, stated, why]
    roles = {}
    for net in flat.nets.values():
        for role, keys in (("driver", net.drivers), ("consumer", net.consumers)):
            for key, _item in keys:
                roles.setdefault(key, set()).add(role)
    for name, net in flat.nets.items():
        for role, keys in (("driver", net.drivers), ("consumer", net.consumers)):
            for key, item in keys:
                connections.append([name, role, key, item,
                             *_own_figure(flat, net, role, key, item, roles)])
    # a conduit: a connection with no bound of its own whose holder takes the item on one net and
    # puts it on another (a port, a Buffer, a bus piece). What it can put on is what its other
    # net supplies it, and what it needs is what its other net needs of it.
    sides = {}
    for e in connections:
        if e[5] == "net":
            sides.setdefault((e[2], e[3]), {}).setdefault(e[1], []).append(e)
    conduits = {k: v for k, v in sides.items() if len(v) == 2}

    def totals():
        """{(net, item): [supply, need]} over the connections that are owed a rate."""
        got = {}
        for name, role, _key, item, own, *_rest in connections:
            t = got.setdefault((name, item), [0.0, 0.0])
            if own is not None:
                k = 0 if role == "driver" else 1
                t[k] = inf if own >= inf or t[k] >= inf else t[k] + own
        return got

    def settle():
        for v in conduits.values():
            for e in v["driver"] + v["consumer"]:
                if e[5] == "net":
                    e[4] = inf
        for _turn in range(len(conduits) + 2):
            tot, moved = totals(), False
            for v in conduits.values():
                live = [e for e in v["driver"] + v["consumer"] if e[5] == "net"]
                if len(live) < len(v["driver"]) + len(v["consumer"]):
                    continue                              # a connection of it is owed connection only
                up = [tot[(e[0], e[3])][0] for e in v["consumer"]]
                down = [tot[(e[0], e[3])][1] for e in v["driver"]]
                up = inf if any(x >= inf for x in up) else sum(up)
                down = inf if any(x >= inf for x in down) else sum(down)
                for e, val in [(e, up) for e in v["driver"]] + [(e, down) for e in v["consumer"]]:
                    if e[4] != val:
                        e[4], moved = val, True
            if not moved:
                break
        return totals()

    while True:
        tot = settle()
        # A9: an unrated consumer that shares its net is reported and owed connection only;
        # the connections that pass nothing on first, since a conduit's need may come from them
        shared = [e for e in connections if e[1] == "consumer" and e[4] is not None and e[4] >= inf
                  and sum(1 for o in connections if (o[0], o[1], o[3]) == (e[0], e[1], e[3])
                          and o[4] is not None) > 1]
        last = [e for e in shared if (e[2], e[3]) not in conduits]
        for e in last or shared:
            e[4:] = [None, "unrated", False, "no rate, and it shares the net with other consumers"]
            found.append(Check(
                "unrated-connection", f"net {e[0]}",
                f"{e[2]} takes {e[3]} with no rate and shares the net with other consumers: "
                f"write rate= or intermittent on it (treated as intermittent)",
                flat.nets[e[0]].line))
        if not shared:
            break
    rows = []
    for name, net in flat.nets.items():
        for item in dict.fromkeys(e[3] for e in connections if e[0] == name):
            supply, need = tot[(name, item)]
            mine = [e for e in connections if (e[0], e[3]) == (name, item)]
            why = ""
            if supply >= inf and need >= inf:
                why = "neither side of the net states a rate"
                found.append(Check(
                    "unrated-net", f"net {name}",
                    f"{item}: no driver and no consumer has a rate, so no connection has a figure: "
                    f"write rate= on a connection (its connections are treated as intermittent)", net.line))
            elif not supply or not need:
                why = ("no driver of the net is owed a rate" if not supply else
                       "no consumer of the net is owed a rate")
            for _n, role, key, _i, own, basis, stated, w in mine:
                port = flat.ports.get(key)
                kind = "port" if port is not None else "holder"
                lane = net.lane or (port.lane if port is not None else None)
                if own is not None and (why or not own):
                    own, basis, stated = None, "idle", False
                    w = why or ("nothing reaches it" if role == "driver" else
                                "nothing beyond it is owed a rate")
                if own is None:
                    rows.append(AskRow(name, key, role, item, None, stated, True, lane, basis,
                                       kind, w, None))
                    continue
                # P1 is the policy for a connection with no stated rate; a stated figure stands
                rate = own if stated else min(own, supply if role == "consumer" else need)
                # figures are rounded at the table's edge: a conduit's is a sum of float shares
                # (10.00000000003638), and reports, hashes and comparisons read the table
                rows.append(AskRow(name, key, role, item, round(rate, ASK_DIGITS), stated, False,  # scan: a rate
                                   lane, basis, kind, w,
                                   None if own >= inf else round(own, ASK_DIGITS)))  # scan: a rate
    found += _port_figures(flat, rows, tot, conduits)
    nets, by_net = {}, {}
    for r in rows:
        by_net.setdefault(r.net, []).append(r)
    for name in flat.nets:
        put = [r.rate for r in rows if r.net == name and r.role == "driver"
               and r.rate is not None]
        take = [r.rate for r in rows if r.net == name and r.role == "consumer"
                and r.rate is not None]
        supply = round(sum(put), ASK_DIGITS) if put else None  # scan: a rate
        demand = round(sum(take), ASK_DIGITS) if take else None  # scan: a rate
        known = [v for v in (supply, demand) if v is not None]
        per = {}
        for r in by_net.get(name, ()):
            s = per.setdefault(r.item, [None, None])
            if r.rate is not None:
                i = 0 if r.role == "driver" else 1
                s[i] = (s[i] or 0.0) + r.rate
        per = {item: tuple(None if v is None else round(v, ASK_DIGITS) for v in s)  # scan: a rate
               for item, s in per.items()}
        nets[name] = AskNet(name, supply, demand, min(known) if known else None, per)
    lines = [f"{len(rows)} connections on {len(nets)} nets; "
             f"{sum(1 for r in rows if r.intermittent)} owed connection only"]
    for name, t in nets.items():
        lines.append(f"  net {name}: total "
                     + ("connection only" if t.total is None else f"{t.total:g}/s"))
        lines += [f"    {r.role:<8} {r.connection} {r.item}: "
                  + (f"connection only ({r.why})" if r.rate is None else f"{r.rate:g}/s")
                  + f" ({r.basis})" + (f" lane {r.lane}" if r.lane else "")
                  for r in rows if r.net == name]
    return AskTable(rows, nets, ASKS_BASIS, lines, found)


def _port_figures(flat, rows, tot, conduits):
    """SPEC A8: ``unrated-port`` findings. An unrated port's figure has one derivation, P1 over
    both its nets: alone (its module the top level, nothing beyond the port) the outer side has
    no bound and the figure is what the module's own net needs of it (an ``in`` port) or
    supplies through it (an ``out`` port); in place the outer net's supply (or need) caps it
    too. Where the outer side is the smaller, the two figures differ, and the finding advises
    writing ``rate=`` on the port so the module is graded on one figure alone and in place."""
    inf = routemod.INF_RATE
    out = []
    for key in sorted(flat.ports, key=fkp.natural_key):
        port = flat.ports[key]
        inner = {"in": "driver", "out": "consumer"}.get(port.dir)
        if inner is None or getattr(port, "rate", None) is not None \
                or getattr(port, "intermittent", False):
            continue
        for item in dict.fromkeys(r.item for r in rows if r.connection == key):
            if (key, item) not in conduits:
                continue
            mine = [r for r in rows if r.connection == key and r.item == item and r.role == inner]
            if not mine or any(r.rate is None or r.stated for r in mine):
                continue
            k = 1 if inner == "driver" else 0
            alone = [tot[(r.net, item)][k] for r in mine]
            if any(a >= inf for a in alone):
                continue
            alone, here = sum(alone), sum(r.rate for r in mine)
            if abs(alone - here) <= 1e-6 * max(1.0, alone):
                continue
            side = "supplies" if port.dir == "in" else "takes"
            out.append(Check(
                "unrated-port", f"port {key}",
                f"{item}: no rate=, so its figure is {here:g}/s in place (what the net outside "
                f"{side}) and {alone:g}/s with its module judged alone (what the net inside "
                f"{'needs' if port.dir == 'in' else 'supplies'}): write rate= on the port so "
                "both are graded on one figure (SPEC A8)", getattr(port, "line", None)))
    return out


def need_of(table):
    """An ask table as the router's sizing reads it: {(net, connection, "in" | "out"): items/s}, a
    connection's items summed, the rows with no figure left out."""
    need = {}
    for r in table.rows:
        if r.rate is not None:
            k = (r.net, r.connection, "out" if r.role == "driver" else "in")
            need[k] = need.get(k, 0.0) + r.rate
    return {k: round(v, ASK_DIGITS) for k, v in need.items()}  # scan: a rate



#: the key of the sink ``_ask_run`` adds for a consumer row on more than one lane node
_JOINT = "~ask"


