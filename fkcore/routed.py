"""fkcore.routed: a factory's netlist on its routed layout, through the V2 flow solver (CORE-V2.md).

``solve(flat, lay, cat)`` builds the lane graph of the layout (``fkcore.lanes``) and puts every
netlist machine whose entity the layout holds on it (``fkcore.throughput``):

- a crafter or a drill is a ``Machine``: its needs and products at full speed, times its duty, or
  times its nominal utilization where V1's rate model has it bound by a fluid (pipes are not
  modeled: 2.0's pipes are tanks, Rory), the fluids themselves left out;
- a requester chest puts its items on at its rate, each on its own (no recipe ties them); one
  without a rate puts on as much as the carriers take (the solver's ``BIG``: "unbounded");
- a sink (a provider or storage chest, a lab, a turret) takes what reaches it of the items of the
  nets that feed it, up to its rate split over them, without end when it has none. Two kinds
  of those are held (5.0): sinks without a rate that share an item (a field of labs) take
  each its share of what their nets leave for sinks (``_sink_asks``: the first lab on a belt
  would take every lab's packs), and an overflow chest (``overflow``) takes what the others
  leave: the ways into it are served last (``throughput.solve``'s ``last``).

``report(routed)`` -> (lines, []). The report is a prediction of flow (SPEC A1: an ask is a
capacity, graded by ``steps.judge`` alone), so it has no findings of its own. The lines: per
instance its nominal utilization (V1) and its routed one (mean, and the lowest machine), and what
limits it; per net and item what its consumers asked and got, and its critical connector (the
largest required ratio); then the prediction's notes (``notes``): ``too-thin`` per net and kind
of connector that binds (it runs at capacity while more is required through it): the required
flow, what the connector carries, the ratio and the consumers it starves; per **port** its
declared width (one lane 7.5/s, an ``X | X`` port both, 15/s); ``WRONG-LANE`` per lane the
prediction puts another net's items on. A note is text: nothing grades, stops or reaches a
verdict on it. Pure, stdlib only.

A net is one lane (2.0): a belt written ``net=A|B`` gives its left lane to A and its right to B
(``fkcore.fkp``), so each net's critical connector and ``too-thin`` note count only its own lane,
7.5/s on yellow; a V1 ``net=A`` gives A both lanes, and an inserter ``A+B`` counts for both nets
(they share its one hand). A ``WRONG-LANE`` note is the lane-level ``SPILL``: what the design asks of
a lane carries an item none of its nets carries (a pair's lanes swapped), a lane holds nets that go
to different sinks, or a net's items reach the closed side of a side-loaded underground, where they
stop (only the lane on its open side gets through: Rory; ``connect``'s 1.x ``UG_SIDELOAD`` line is
gone for this one).

A bus (``Bus<...>``) is its belts and splitters here, as laid: no pool, the lanes carry what they
carry (a yellow belt 15/s across its two lanes, 7.5 a lane), and its staircases' splitters keep
their priorities. A bus port is no machine: a net's row counts what crosses its belt, and the
consumers a net starves are those beyond the bus too (a load's net, the bus, its taps' nets).
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from . import centres as fkpmod
from . import lanes as lanesmod
from . import rates as ratesmod
from . import throughput as tp

__all__ = ["Routed", "Note", "solve", "required", "report", "notes", "critical", "word",
           "TIER_WORD"]

INF = float("inf")
#: what a belt tier is called in a report line
TIER_WORD = {"transport-belt": "yellow", "underground-belt": "yellow", "splitter": "yellow",
             "fast-transport-belt": "red", "fast-underground-belt": "red", "fast-splitter": "red",
             "express-transport-belt": "blue", "express-underground-belt": "blue",
             "express-splitter": "blue", "turbo-transport-belt": "turbo",
             "turbo-underground-belt": "turbo", "turbo-splitter": "turbo"}
_SHOW = 4


@dataclass(frozen=True)
class Note:
    """One note of the rate prediction (``notes``): ``code`` (``too-thin``, ``WRONG-LANE``),
    ``where`` and ``msg``, read as text. It is no finding: no step grades or stops on it."""
    code: str
    where: str
    msg: str

    def __str__(self):
        return f"{self.code} {self.where}: {self.msg}"


@dataclass
class Routed:
    flat: object
    lay: object
    lg: object                    # fkcore.lanes.LaneGraph
    res: object                   # fkcore.throughput.Result: the routed flows
    model: object                 # V1's nominal rates.Model
    machines: dict                # node id -> throughput.Machine
    base: dict                    # machine key -> the share of full speed it was given (duty, fluid)
    net_of: dict                  # node id -> (net, ...) it carries (the layout's net=, by lane)
    need: dict = None             # node id -> {item: items/s} the design asks (``required``)
    need_edge: dict = None        # (src, dst) -> {item: items/s} the design asks of an edge
    unit: str = None              # the sealed unit this is the solve of (``solve(unit=)``), ""
    #                               the top level with every entity, None the whole layout
    ports: dict = None            # a unit's boundary: port key -> {item: ("in" | "out", items/s
    #                               the design asks through it)}; its node is (port key, "").
    #                               "in": items come into the solve by it
    skip: tuple = ()              # the sealed units inside it that were left out (``inner``)

    def nodes_of(self, net):
        """The connectors that carry ``net``: its lanes (one of a pair's belts, both of a V1
        one), its inserters."""
        return [nid for nid, nets in self.net_of.items() if net in nets]

    def util(self, key):
        """A machine's routed utilization (absolute, duty included)."""
        nid = (key, "")
        if nid in self.res.util:
            return self.res.util[nid] * self.base.get(key, 1.0)
        if key in self.base and self.res.supply.get(nid):     # a requester at its rate
            return min(self.res.supplied.get(nid, {}).get(i, 0.0) / x
                       for i, x in self.res.supply[nid].items() if x > 0)                 if any(x > 0 for x in self.res.supply[nid].values()) else 0.0
        return None

    def asked(self, nid):
        """What the design asks of a node, items/s (every item)."""
        return sum((self.need or {}).get(nid, {}).values())

    def ratio(self, nid):
        """Required ratio: what the design asks of a node over its capacity, or of the fullest
        of its capped edges (one half of a splitter's lane)."""
        cap = self.res.cap.get(nid, INF)
        v = 0.0 if cap in (0, INF) else self.asked(nid) / cap
        for k in self.res._capped(nid):
            v = max(v, sum((self.need_edge or {}).get(k, {}).values()) / self.res.edge_cap[k])
        return v

    def at(self, nid):
        """(what the design asks, what it carries) where a node binds: a splitter's fullest half
        (one lane per side), anything else itself."""
        capped = self.res._capped(nid)
        if self.lg.nodes[nid].kind == "splitter" and capped:
            k = max(capped, key=lambda k: sum((self.need_edge or {}).get(k, {}).values())
                    / self.res.edge_cap[k])
            return sum((self.need_edge or {}).get(k, {}).values()), self.res.edge_cap[k]
        return self.asked(nid), self.res.cap.get(nid, INF)

    def binds(self, nid):
        """At capacity as routed, while the design asks more of it than it carries."""
        return self.res.load(nid) >= 1 - 1e-6 and self.ratio(nid) > 1 + 1e-6


def _fluid_bound(model, key, cat):
    b = model.binding.get(key)
    return b is not None and b[0] in ("in", "out") and b[1] is not None and cat.is_fluid(b[1])


def table_rows(model):
    """{(net, end, role, item): items/s | None} of the ask table a model stands for
    (``route._table_model``: SPEC A3, the router's judge grades against the table), or None
    for a rate model."""
    return getattr(model, "_rows", None)


def table_scale(model, net, item):
    """The share of its figure each consumer end of ``net``'s ``item`` is asked when all of
    them draw at once: 1.0, or the net's total over the sum of their figures where that sum is
    more (SPEC P1 has no split: two consumers may each be owed the whole supply, and together
    they are owed the net's total, A4). The one solve of the router's judge is the "together"
    half of A4; an end alone against the whole net is not run here."""
    tot = (getattr(model, "_totals", None) or {}).get((net, item))
    if not tot or tot[0] is None or tot[1] <= tot[0] * (1 + 1e-9) or tot[1] <= 0:
        return 1.0
    return tot[0] / tot[1]


def table_port_ask(model, flat, net, key, item):
    """What port ``key`` is asked of ``item`` as a consumer of ``net`` in the one solve of the
    router's judge: its row's figure, less what the holders of the other nets that the same
    driving port feeds are asked of the item (a pair port's two nets both list the port's
    items: ``ts: t_in -> machines, t_out`` and ``tp: t_in, machines -> t_out`` pass one flow of
    sulfur, and the table grades each net by itself; here they draw from one belt at once).
    None where the row has no figure."""
    rows = table_rows(model)
    a = rows.get((net, key, "consumer", item))
    if a is None:
        return None
    ports = getattr(flat, "ports", None) or {}
    mine = [k for k, i in flat.nets[net].drivers if i == item and k in ports]
    taken = 0.0
    for other, fn in flat.nets.items():
        if other == net or not any((k, item) in fn.drivers for k in mine):
            continue
        taken += sum(rows.get((other, k, "consumer", item)) or 0.0
                     for k, i in fn.consumers if i == item and k not in ports)
    return max(0.0, a - taken)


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


class Part:
    """A layout seen as some of its entities (5.0, the unit judge): ``entities`` is the subset,
    everything else (``insts``, ``size``) is the layout's own."""

    def __init__(self, lay, entities):
        self._lay = lay
        self.entities = entities

    def __getattr__(self, name):
        return getattr(self._lay, name)


def in_unit(key, unit):
    """An entity key (a machine's, or a carrier's ``~net/b0``, a pair's ``~a|b/b0``) lies in
    sealed unit ``unit``: its path, or its net's, starts there. Every key is in unit ""."""
    return not unit or key.lstrip("~").startswith(unit + "/")


def children(flat, unit):
    """The sealed units directly inside ``unit`` ("" the top level): the ones no other sealed
    unit inside it holds."""
    inside = [s for s in flat.sealed if s != unit and in_unit(s + "/", unit)]
    return sorted(s for s in inside
                  if not any(t != s and s.startswith(t + "/") for t in inside))


def unit_entities(lay, unit, ents=None, skip=()):
    """{key: entity} of sealed unit ``unit``: the layout's entities inside it, with ``ents`` (an
    iterable of entities, or {key: entity}: carriers the layout does not hold yet, or holds
    otherwise) laid over them by key. ``skip``: sealed units inside it whose entities are left
    out (``children``: the unit's own entities alone)."""
    pre = tuple(c + "/" for c in skip)

    def mine(k):
        return in_unit(k, unit) and not (pre and k.lstrip("~").startswith(pre))

    out = {k: e for k, e in lay.entities.items() if mine(k)}
    if ents is not None:
        rows = ents.values() if hasattr(ents, "values") else ents
        for e in rows:
            if mine(e.key):
                out[e.key] = e
    return out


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


def port_asks(flat, model, unit, cat=None, skip=()):
    """({port key: {item: ("in" | "out", items/s)}}, the keys among them that are a nested
    unit's) for the boundary of sealed unit ``unit``: what the design asks through each port
    (``port_flows``), and which way seen from the unit's own entities. The unit's own in-port
    brings items in and its out-port takes them; a port of a nested unit left out (``skip``)
    is the other way round: its in-port takes, its out-port brings. Fluids are left out (pipes
    are not judged)."""
    out, outer = {}, set()
    flows = None
    for key in sorted(flat.ports):
        port = flat.ports[key]
        own = bool(unit) and port.scope == unit
        if not own and port.scope not in skip:
            continue
        for item in dict.fromkeys(port.all_items):
            if cat is not None and cat.is_fluid(item):
                continue
            if flows is None:
                flows = port_flows(flat, model)
            if (key, item) not in flows:
                continue
            drives = bool(flat._out_hold.get((key, item)))     # it drives the net past it
            inward = (port.dir == "in") if port.dir in ("in", "out") else drives
            way = ("in" if inward else "out") if own else ("out" if inward else "in")
            out.setdefault(key, {})[item] = (way, flows[(key, item)])
            if not own:
                outer.add(key)
    return out, outer


def _through_lanes(flat, lay, lg, asks, outer, unit):
    """{in-port key: (lane,)} for the own in-ports of ``unit`` whose belt runs through the unit
    to an out-port of it and takes the unit's own machines' drops on the way (a stack cell's
    through belt, ``net p: p_in, plant -> p_out``), where those drops reach the out-port on
    one lane only. The cells of a stack are twins: the cell before this one drops on the same
    lane, so what comes in by the port lies on that lane, not spread over both (eight furnace
    cells put every plate on one lane of the belt they share, and the cell at the foot is
    asked all of it on that lane)."""
    edges = getattr(flat, "_port_edges", None) or {}
    out = {}
    for key, items in asks.items():
        port = flat.ports[key]
        if key in outer or port.lane or (port.right is not None and not port.both):
            continue
        if next(iter(items.values()))[0] != "in":
            continue
        for net, fn in flat.nets.items():
            if not in_unit(net, unit):
                continue
            for item in items:
                if (key, item) not in fn.drivers:
                    continue
                own = [k for k, i in fn.drivers if i == item and k not in flat.ports]
                ends = [k for k, i in fn.consumers if i == item and k in asks
                        and k not in outer and asks[k].get(item, ("",))[0] == "out"]
                if not own or len(ends) != 1 or edges.get(ends[0]) is None:
                    continue
                last = lg.graph.at.get(tuple(edges[ends[0]].inside))
                pre = f"~{net}/"
                seen = {nid for nid, n in lg.nodes.items()
                        if n.kind == "inserter" and nid[0].startswith(pre)}
                todo = list(seen)
                while todo:
                    v = todo.pop()
                    for e in lg.out.get(v, ()):
                        if e.dst not in seen and e.dst[0].startswith(pre):
                            seen.add(e.dst)
                            todo.append(e.dst)
                lanes_ = {lane for k, lane in seen if k == last and lane in ("L", "R")}
                if len(lanes_) == 1:
                    out[key] = tuple(lanes_)
    return out


def _boundary(flat, lay, lg, asks, outer=(), lanes_of=None):
    """A unit's ports as ends of its lane graph: per port a node ``(port key, "")`` joined to
    the lanes of the belt on the tile just inside its edge (a nested unit's port, ``outer``:
    the tile just outside it; a pinned port its one lane; a pair ``A | B`` each item its lane;
    else both, the node's flow spread as the lanes take it), and what it supplies (items come
    in by it) or takes. -> (supply, demand). A pair whose lanes differ is two nodes,
    ``(port key, "L")`` and ``(port key, "R")``. A port with no belt at its edge gets a node
    and no edge (nothing is laid to it), unless the port that takes its items stands on the
    other side of the same edge (two cells of a stack, a nested unit flush with this unit's
    edge): those two are joined, one to the other."""
    supply, demand = {}, {}
    edges = getattr(flat, "_port_edges", None) or {}
    g = lg.graph
    bare = {"in": {}, "out": {}}                 # way -> {(tile the belt would be on): [node]}
    for key, items in asks.items():
        port, pe = flat.ports[key], edges.get(key)
        tile = None if pe is None else tuple(pe.outside if key in outer else pe.inside)
        ent = g.at.get(tile) if tile is not None else None
        way = next(iter(items.values()))[0]
        if port.right is not None and not port.both:
            groups = [("L", ("L",), [i for i in items if i in port.items]),
                      ("R", ("R",), [i for i in items if i in port.right])]
        else:
            groups = [("", (port.lane,) if port.lane else (lanes_of or {}).get(key, ("L", "R")),
                       list(items))]
        for tag, lanes_, mine in groups:
            if not mine:
                continue
            nid = (key, tag)
            lg.nodes[nid] = lanesmod.Node(nid, "machine", key, tag, INF, "port")
            if ent is not None and (ent, "L") in lg.nodes:
                for lane in lanes_:
                    if way == "in":
                        lg.add(nid, (ent, lane), "straight", 0)
                    else:
                        lg.add((ent, lane), nid, "straight", 0)
            elif pe is not None:
                # no belt: the tile on each side of the edge names where its partner would be
                bare[way].setdefault((tuple(pe.inside), tuple(pe.outside)), []).append(
                    (nid, key in outer))
            table = supply if way == "in" else demand
            table[nid] = {i: items[i][1] for i in mine}
    for (a, b), rows in bare["in"].items():
        for nid, nested in rows:
            # its partner: across the same edge (two nested units that meet), or on the same
            # tiles (a nested unit flush with the unit's own edge)
            for there in ((b, a), (a, b)):
                for other, nested2 in bare["out"].get(there, ()):
                    if (there == (b, a)) == (nested == nested2) and other[1] == nid[1]:
                        lg.add(nid, other, "straight", 0)
    return supply, demand


def solve(flat, lay, cat, model=None, hand=1, bulk_hand=1, unit=None, ents=None,
          inner=True) -> Routed:
    """The netlist ``flat`` on its layout ``lay`` through the flow solver. ``hand``/``bulk_hand``:
    the force's inserter hand sizes (1 = no research).

    ``unit`` (5.0, the unit judge): the solve of one sealed unit alone, over its own entities
    (``unit_entities``; ``ents`` laid over the layout's) with its ports as the boundary: an
    in-port a source of what the design asks through it, an out-port a sink of it
    (``port_asks``). Nothing outside the unit is read, so two units with the same inside solve
    the same. Behind a boundary the machines run at V1's nominal utilization at most (the ports
    carry the nominal flows, so a machine that ran flat out would only take what the design
    gives another, or make what no port takes); a solve with no boundary runs them at their
    duty, as the whole layout's does. ``unit=""`` is the top level: every entity, no boundary, the same flows as
    ``unit=None`` (``ents`` still laid over the layout's).

    ``inner=False``: the unit's own entities alone. The sealed units inside it (``children``)
    are left out and their ports join the boundary the other way round (a nested unit's in-port
    takes what the design asks through it, its out-port brings it), so a unit's solve costs
    what the unit itself holds, however much is sealed inside it."""
    model = model or ratesmod.solve(flat)
    skip = () if inner or unit is None else tuple(children(flat, unit))
    if unit is not None or ents is not None:
        lay = Part(lay, unit_entities(lay, unit or "", ents, skip))
    if flat.ports:
        from .expand import port_edges
        flat._port_edges = port_edges(flat, lay, cat)       # 2.0.48: ports are edges
    lg = lanesmod.build(list(lay.entities.values()) if isinstance(lay, Part) else lay, cat,
                        hand=hand, bulk_hand=bulk_hand)
    asks, outer = port_asks(flat, model, unit, cat, skip) if (unit or skip) else ({}, set())
    machines, supply, demand, base = _ends(flat, lay, cat, model, lg, nominal=bool(asks))
    if table_rows(model) is None:
        _sink_asks(flat, model, demand, flows=True)
    edge = None
    if asks:
        through = None
        if unit and table_rows(model) is not None:
            through = _through_lanes(flat, lay, lg, asks, outer, unit)
        edge = _boundary(flat, lay, lg, asks, outer, through)
        supply.update(edge[0])
        demand.update(edge[1])
    last = {((k, ""), item) for net, fn in flat.nets.items() for item in fn.items
            for k in overflow(flat, net, item)}
    res = tp.solve(lg, supply=supply, demand=demand, machines=machines, last=last)
    _lg, need = required(flat, lay, cat, model, lg=lg, boundary=edge, lean=True)
    return Routed(flat, lay, lg, res, model, machines, base, lane_nets(lay, lg), need.required,
                  need.required_edge, unit, asks or None, skip)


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


# -- report ---------------------------------------------------------------------------------------
def word(lg, nid):
    """What a connector is called in a report line: ``yellow lanes``, ``fast-inserters``."""
    n = lg.nodes[nid]
    if n.kind == "inserter":
        return f"{n.name}s"
    tier = TIER_WORD.get(n.name, n.name)
    return f"{tier} splitters (a lane a side)" if n.kind == "splitter" else f"{tier} lanes"


def _keys(nids):
    names = []
    for key, lane in nids:
        name = f"{key}{'.' + lane if lane else ''}"
        if name not in names:
            names.append(name)
    shown = ", ".join(names[:_SHOW])
    return shown + (f" and {len(names) - _SHOW} more" if len(names) > _SHOW else "")


def _consumers(flat, net):
    return [(key, item) for key, item in flat.nets[net].consumers]


def report(r: Routed, factory=None, asks=None, cat=None):
    """-> (report lines, []): the prediction's lines, its ``notes`` among them as text; the
    second item is always empty (a prediction has no findings). ``asks``: the factory's ask
    table (``steps.asks``) and ``cat``, with which a module port's row reads the belt at its
    edge (``_port_nodes``) and a net whose consumers ask nothing as routed (starved upstream)
    shows the table's figure, marked ``*`` (5.0.26)."""
    flat, res, lg = r.flat, r.res, r.lg
    head = (f"routed {factory or flat.name} (the lanes and inserters as laid): "
            f"{len(lg.nodes)} connectors and machines; ")
    if not r.machines:
        head += "no machines"
    elif res.settled:
        head += f"the machines settled in {res.outer} round{'s' if res.outer != 1 else ''}"
    else:
        head += (f"the machines did NOT settle in {res.outer} rounds (a utilization still moves "
                 f"by {res.moved:.4f} a round): the routed rates are approximate")
    lines = [head]
    lines.append(f"  {'instance':<18} {'nominal':>7} {'routed':>7} {'lowest':>7}  limited by")
    starved = res.starved()
    for nid in r.machines:              # a machine: what holds it at its utilization
        starved.pop(nid, None)
        for side, item in res.limits(nid):
            if side == "in":
                starved.setdefault(nid, {})[item] = None
    for path, inst in flat.insts.items():
        if inst.module is not None or not inst.machines:
            continue
        us = [(k, r.util(k)) for k in inst.machines if r.util(k) is not None]
        if not us:
            continue
        nominal = min(r.model.util[k] for k in inst.machines)
        mean = sum(u for _k, u in us) / len(us)
        low = min(u for _k, u in us)
        why = []
        hungry = sorted({item for k, _u in us for item in starved.get((k, ""), {})})
        if hungry:
            n = sum(1 for k, _u in us if (k, "") in starved)
            why.append(f"{n} of {len(us)} starved of {', '.join(hungry)}")
        blocked = [k for k, _u in us if any(s == "out" for s, _i in res.limits((k, ""))) or (
            (k, "") not in r.machines and any(
                res.supplied.get((k, ""), {}).get(i, 0.0) < x - 1e-6
                for i, x in res.supply.get((k, ""), {}).items()))]
        if blocked:
            why.append(f"{len(blocked)} of {len(us)} blocked (output backs up)")
        lines.append(f"  {path:<18} {nominal:>7.3f} {mean:>7.3f} {low:>7.3f}  "
                     + ("; ".join(why) if why else ("as nominal" if mean >= nominal - 1e-6
                                                    else "")))
    lines += ["", f"  {'net':<16} {'item':<26} {'asked/s':>8} {'got/s':>8}  critical connector"]
    ends = _port_nodes(r, asks, cat)
    starred = 0
    for net in flat.nets:
        mine = r.nodes_of(net)
        if not mine:
            continue
        cons = _consumers(flat, net)
        for item in flat.nets[net].items:
            asked = sum(_took(r, k, i, True, ends.get((net, k, i))) for k, i in cons if i == item)
            got = sum(_took(r, k, i, False, ends.get((net, k, i))) for k, i in cons if i == item)
            ask = "unbounded" if asked == INF else f"{asked:.3f}"
            row = asks.nets.get(net) if asks is not None else None
            table = row.items.get(item, (None, None))[1] if row is not None else None
            if asked <= 1e-9 and table:
                # nothing asked as routed: its consumers are starved upstream; the design's ask
                ask, starred = f"{table:.3f}*", starred + 1
            lines.append(f"  {net:<16} {item:<26} {ask:>8} {got:>8.3f}  "
                         + _critical(r, mine))
    if starred:
        lines.append(f"  * the ask table's figure: {starred} net{'s' if starred != 1 else ''} "
                     "whose consumers ask nothing in the routed solve (a consumer starved "
                     "upstream, or held by another input, asks nothing there)")
    said = notes(r, factory)
    if said:
        lines += ["", "  prediction notes (no findings: steps.judge grades the asks):"]
        lines += [f"    {n}" for n in said]
    return lines, []


def notes(r: Routed, factory=None):
    """[Note] of the prediction ``r``: ``too-thin`` per net and kind of connector that binds,
    ``WRONG-LANE`` per lane carrying items none of its nets carries (``lane_notes``),
    ``too-thin`` per port asked more than its width (``port_notes``). Read by the report's lines
    and by tools; no step grades on them."""
    where = f"{factory} " if factory else ""
    out = []
    for net in r.flat.nets:
        mine = r.nodes_of(net)
        if mine:
            out += _capacity(r, net, mine, where)
    return out + lane_notes(r, where) + port_notes(r, where)


def _port_nodes(r, asks, cat):
    """{(net, port key, item): [lane-graph node]} where each consumer row of a module port
    meets the layout, read as the judge reads it (``steps._connection_nodes``: the belt before the
    frame's edge, ``expand.port_edges``), or the hand standing there. {} without ``asks``."""
    if asks is None or cat is None or not r.flat.ports:
        return {}
    from . import steps as stepsmod
    rows = [x for x in asks.rows if x.kind == "port" and x.role == "consumer"]
    if not rows:
        return {}
    found = stepsmod._connection_nodes(r.flat, r.lay, cat, r.lg,
                                stepsmod.AskTable(rows, {}, asks.basis))
    edges = getattr(r.flat, "_port_edges", None) or {}
    at = None
    out = {}
    for x in rows:
        nodes = found.get((x.net, x.connection, x.role, x.item))
        if not nodes and x.connection in edges and not edges[x.connection].fluid:
            # a hand on the tile before the edge (fe_c1: an inserter, no belt): its own node
            if at is None:
                at = {(int(float(e.x) // 1), int(float(e.y) // 1)): e.key
                      for e in r.lay.entities.values()}
            ent = at.get(tuple(edges[x.connection].src))
            nodes = [(ent, "")] if (ent, "") in r.lg.nodes else None
        if nodes:
            out[(x.net, x.connection, x.item)] = nodes
    return out


def _took(r, key, item, asked, at=None):
    """What a consumer asked of an item (``asked``), or got, as routed. A bus port, or a literal
    piece's belt, is no machine (the graph holds it as lanes): what crosses its belt, both
    lanes (what the design asks of it, or the flow). ``at``: a module port's nodes
    (``_port_nodes``): what crosses them."""
    if at:
        table = (r.need or {}) if asked else r.res.flow
        return sum(table.get(n, {}).get(item, 0.0) for n in at)
    if r.flat.machines[key].extra.get("port") or (key, "") not in r.lg.nodes:
        table = (r.need or {}) if asked else r.res.flow
        return sum(table.get((key, lane), {}).get(item, 0.0) for lane in ("L", "R"))
    table = r.res.demand if asked else r.res.delivered
    return table.get((key, ""), {}).get(item, 0.0)


def through(flat, net, item):
    """The net and every net its ``item`` goes on to through bus ports: a load's bus, the bus's
    taps' nets, and on (what one net brings to a bus, the bus's taps hand on)."""
    out, todo = [], [net]
    while todo:
        n = todo.pop(0)
        if n in out:
            continue
        out.append(n)
        for key, it in flat.nets[n].consumers:
            m = flat.machines[key]
            if it != item or not m.extra.get("port"):
                continue
            if m.extra["port"] == "load":
                todo.append(m.inst)
            else:
                todo += [x for x in flat._out_hold.get((key, item), ()) if x != m.inst]
    return out


def critical(r, nids):
    """The critical connector among ``nids`` (a net's), the one asked the most of what it
    carries: -> (node id, required, carries, ratio), None when none of them has a capacity."""
    finite = [nid for nid in nids if r.res.cap.get(nid, INF) not in (0, INF)]
    if not finite:
        return None
    nid = max(finite, key=lambda v: (r.ratio(v), str(v)))
    req, cap = r.at(nid)
    return nid, req, cap, r.ratio(nid)


def _critical(r, mine):
    found = critical(r, mine)
    if found is None:
        return "-"
    nid, req, cap, ratio = found
    if req >= tp.BIG / 2:
        return f"{nid[0]} ({word(r.lg, nid)}): unbounded"
    return (f"{nid[0]}{'.' + nid[1] if nid[1] else ''} ({word(r.lg, nid)}): "
            f"{req:.3f}/s required of {cap:.3f}/s, ratio {ratio:.2f}")


def _short(r, net):
    """Who runs short of the net's items -> [text] per item: what the net delivers to its
    consumers against the nominal model, then each consumer short of the item: a machine the item
    holds below its nominal utilization, a sink with a rate that gets less than it asks, the
    labs and turrets (sinks without a rate) when together they get less than their nominal share.
    Left out: overflow chests (they take what is left), and a machine held by something else
    (another input, its output backing up), which asks less."""
    res, flat, model = r.res, r.flat, r.model
    need = r.need or {}
    out = []

    def got_(k, item):
        return res.delivered.get((k, ""), {}).get(item, 0.0)

    def need_(k, item):
        return need.get((k, ""), {}).get(item, 0.0)

    for item in flat.nets[net].items:
        spill, cons = set(), []
        for n in through(flat, net, item):          # past a bus: who the taps feed
            spill |= overflow(flat, n, item)
            cons += [k for k, i in flat.nets[n].consumers
                     if i == item and not flat.machines[k].extra.get("port")]
        cons = [k for k in cons if k not in spill]
        victims, open_ = [], []
        for k in cons:
            nid = (k, "")
            if nid in r.machines:
                u, nominal = r.util(k), model.util.get(k, 1.0)
                if u is not None and u < nominal - 1e-3 and ("in", item) in res.limits(nid):
                    victims.append(f"{k} runs at {u:.2f}, {nominal:.2f} nominal")
            elif res.demand.get(nid, {}).get(item) == INF:
                open_.append(k)
            elif got_(k, item) < need_(k, item) * (1 - 1e-3) - 1e-6:
                victims.append(f"{k} gets {got_(k, item):.2f}/s, {need_(k, item):.2f}/s nominal")
        if sum(got_(k, item) for k in open_) < sum(need_(k, item) for k in open_) * (1 - 1e-3) \
                - 1e-6:
            victims += [f"{k} gets {got_(k, item):.2f}/s, {need_(k, item):.2f}/s nominal"
                        for k in open_ if got_(k, item) < need_(k, item) * (1 - 1e-3) - 1e-6]
        if not victims:
            continue
        got = sum(got_(k, item) for k in cons)
        want = sum(need_(k, item) for k in cons)
        out.append(f"it delivers {got:.2f}/s of {item} to its consumers, {want:.2f}/s nominal")
        out += victims
    return out


def _capacity(r, net, mine, where):
    """``too-thin`` notes of one net: one per kind of connector that binds on it, when the net
    leaves something short of its nominal rate."""
    res, lg = r.res, r.lg
    short = _short(r, net)
    if not short:
        return []
    binding = [nid for nid in mine if r.binds(nid) and r.asked(nid) < tp.BIG / 2]
    groups = {}
    for nid in binding:
        groups.setdefault(word(lg, nid), []).append(nid)
    out = []
    for what, nids in sorted(groups.items()):
        nids.sort(key=lambda v: (-r.ratio(v), str(v)))
        top = nids[0]
        req, cap = r.at(top)
        msg = (f"{req:.2f}/s required where its {what} carry "
               f"{cap:.2f}/s (ratio {r.ratio(top):.2f}): {_keys(nids)}; "
               + "; ".join(short[:_SHOW + 1])
               + (f" and {len(short) - _SHOW - 1} more" if len(short) > _SHOW + 1 else ""))
        out.append(Note("too-thin", f"{where}net {net}", msg))
    return out


_SIDE = {"L": "left", "R": "right"}


def lane_notes(r, where=""):
    """``WRONG-LANE`` notes (the lane-level SPILL, as predicted): per item and lane what the
    design asks of a lane that none of its nets carries; a lane given to nets that go to
    different sinks; the items that reach the closed side of a side-loaded underground. The
    judge grades a lane's items itself (``steps.judge``: a leak)."""
    flat, lg, lay, need = r.flat, r.lg, r.lay, r.need or {}
    items_of = {n: set(net.items) for n, net in flat.nets.items()}
    sinks_of = {n: {k for k, _i in net.consumers} for n, net in flat.nets.items()}
    wrong, mixed = {}, {}
    for nid, node in lg.nodes.items():
        if node.kind not in ("lane", "splitter"):
            continue
        e = lay.entities.get(nid[0])
        lanes = fkpmod.net_lanes(e.attrs.get("net")) if e is not None else None
        if lanes is None:
            continue                                     # V1: the net has both lanes
        nets = tuple(lanes[nid[1]])
        allowed = set().union(*(items_of.get(n, set()) for n in nets)) if nets else set()
        for item, x in need.get(nid, {}).items():
            if x > 1e-6 and item not in allowed:
                whose = [n for n in fkpmod.net_names(e.attrs["net"]) if item in items_of.get(n, ())]
                wrong.setdefault((whose[0] if whose else None, item, nid[1], nets), []).append(nid)
        known = [n for n in nets if n in sinks_of]
        if len(known) > 1 and len({frozenset(sinks_of[n]) for n in known}) > 1:
            mixed.setdefault((nets, nid[1]), []).append(nid)
    out = []
    for (net, item, lane, nets), nids in sorted(wrong.items(), key=str):
        there = f"which the layout gives net {' and '.join(nets)}" if nets else \
            "which the layout gives no net"
        who = net or (nets[0] if nets else "-")
        out.append(Note("WRONG-LANE", f"{where}net {who}",
                         f"its {item} reaches the {_SIDE[lane]} lane of {_keys(nids)}, {there}: "
                         "a lane carries its own nets' items only"))
    for (nets, lane), nids in sorted(mixed.items(), key=str):
        out.append(Note("WRONG-LANE", f"{where}net {nets[0]}",
                         f"nets {' and '.join(nets)} share the {_SIDE[lane]} lane of "
                         f"{_keys(nids)} but go to different sinks: one lane reaches the same "
                         "sinks for every net on it"))
    for lane_nid, ug in getattr(lg, "closed", ()):
        items = sorted(_reaching(r, lane_nid))
        if not items:
            continue
        e = lay.entities.get(lane_nid[0])
        net = (e.attrs.get("net") if e is not None else None) or "no net"
        other = "R" if lane_nid[1] == "L" else "L"
        out.append(Note("WRONG-LANE", f"{where}net {net}",
                         f"{', '.join(items)} on the {_SIDE[lane_nid[1]]} lane of {lane_nid[0]} "
                         f"reach underground {ug} from its closed side and stop there: only the "
                         f"{_SIDE[other]} lane of a belt side-loaded onto an underground gets "
                         "through"))
    return out


def port_notes(r, where=""):
    """``too-thin`` notes for a sealed module's **ports** (2.0.41, PLAN-GLOBAL phase A): what the
    design asks through a port against the width the declaration gives it. A one-lane port
    (``@e4L``) is one lane of its belt end, 7.5/s on yellow; an ``X | X`` port is the whole belt
    end, both lanes, 15/s, and its carrier says so (``net=A|A``). A crossing net that asks more
    than its port's width is short **at the port**, whatever the route behind it carries: the fix
    is a second lane (``item | item``) or a second port.

    2.0.48: a port is an edge and lays no belt, so its lanes are those of the belt on the tile
    just inside its edge (the module's own route, where every item through the port passes).

    2.0.54: a port is as wide as that belt carries its item: both lanes there make it a
    both-lane port, written ``item | item`` or not (the width comes from the layout). A port
    pinned to a lane (``@e4L``) stays that one lane: the pin is the promise."""
    flat, lg, need = r.flat, r.lg, r.need or {}
    out = []
    edges = getattr(flat, "_port_edges", None) or {}
    at = {}
    for e in r.lay.entities.values():
        at.setdefault((int(float(e.x) // 1), int(float(e.y) // 1)), e.key)
    for key in sorted(flat.ports):
        port = flat.ports[key]
        pe = edges.get(key)
        ent = at.get(tuple(pe.inside)) if pe is not None else None
        if ent is None:
            continue
        lanes = [nid for nid in ((ent, "L"), (ent, "R")) if nid in lg.nodes]
        if not lanes:
            continue
        unit = lg.nodes[lanes[0]].cap
        what = TIER_WORD.get(lg.nodes[lanes[0]].name, lg.nodes[lanes[0]].name)
        for item in dict.fromkeys(port.all_items):
            on = [nid for nid in lanes if (need.get(nid) or {}).get(item, 0.0) > 1e-6]
            width = port.width_of(item) if port.lane else max(port.width_of(item), len(on))
            cap = unit * width
            req = sum((need.get(nid) or {}).get(item, 0.0) for nid in lanes)
            if req <= cap + 1e-6:
                continue
            if width == 1:
                msg = (f"{req:.2f}/s asked through it, and a one-lane port carries {cap:.2f}/s "
                       f"(one {what} lane of its belt end): declare it both lanes (item | item) "
                       f"or give it a second port")
            else:
                msg = (f"{req:.2f}/s asked through it, and a both-lane port carries {cap:.2f}/s "
                       f"(both {what} lanes of its belt end): give it a wider belt or a second "
                       f"port")
            out.append(Note("too-thin", f"{where}port {key}", msg))
    return out


def _reaching(r, nid):
    """The items the machines and sources upstream of node ``nid`` put on (a machine is an end:
    what goes into it is not what comes out)."""
    lg, res = r.lg, r.res
    seen, todo, items = {nid}, [nid], set()
    while todo:
        v = todo.pop()
        for e in lg.inn.get(v, ()):
            u = e.src
            if u in seen:
                continue
            seen.add(u)
            if lg.nodes[u].kind == "machine":
                items |= set(res.supply.get(u, {})) | set(getattr(r.machines.get(u), "makes", {}))
                continue
            todo.append(u)
    return items
