"""fkcore.flowcut: the unit judge (router 5.0): what a unit's nets ask and get as laid, where each
short one binds, and whether that is the design's or the router's.

- ``judge_unit(flat, lay, cat, ents, unit, ctx)`` -> ``UnitJudge``: the flow judge
  (``fkcore.routed``: ``lanes.build`` + ``throughput.solve``, the one judge there is) over one
  unit's own entities, its ports the boundary (an in-port a source of what the design asks
  through it, an out-port a sink of it; the ports of the units sealed inside it the other way
  round, their insides left out); unit "" is the top level. Behind a boundary the machines
  run at V1's nominal utilization at most; with no boundary (a top level with nothing sealed
  in it, or ``inner=True``) the judge is the whole layout's, machines at their duty. Its
  ``asks`` and ``got`` per (net, item), its ``rows`` (the classified shortfalls, as
  ``analyse`` always gave them) and its ``shorts`` (the same as ``Short``).
- ``cut(judge, net)`` -> the elements that bind a short net, worst ratio first: the judge's
  connectors at capacity on the way into its short consumers, then where the classifier found
  its items stop, then the max-flow cut of its carriers (``fkcore.maxflow``: only a pointer to
  where a route could be widened; the judge accepts or refuses every change).
- ``bounds(judge, net)`` -> {source, sink, corridor}: the most any route could deliver.
- ``analyse(flat, lay, cat, ...)``: the whole layout's rows (``tools/shortfall.py``, the bench,
  the tally): ``judge_unit`` of the whole layout.

The rest of this page is the classifier's own (it was ``tools/shortfall.py`` until 5.0):
is a rate shortfall the design's or the router's?

Rory's framing: a net that gets less than it asks points at the router unless the design itself
bounds the rate; more routing effort should find a dearer route at full throughput. So for every
row the judge (``fkcore.routed``) reports short or too-thin, three upper bounds on what any route
could deliver are worked out, and the row is classified:

- **source**: what the net's drivers make at V1's nominal rate (the design's rate model with no
  carriers, so a drill field or an upstream that starves them counts), each driver's output split
  over the nets it holds; a port or a source without a rate is unbounded;
- **sink**: per short consumer, the free tiles around it from which a hand could reach (the ring
  beside it for any hand, the ring past that for a long one) times the best hand the router lays
  (``fast-inserter``, ``long-handed-inserter``, at the judge's hand size), plus the design's own
  inserters into it at their rates; and the same for the drivers taking the item out, against all
  the net asks. Optimistic on purpose: every free tile counts for this item alone, so a design is
  called bound only where no arrangement of hands could do it;
- **corridor**: a cut estimate. The free tiles (no design entity on them; the router's own carriers
  count as free) inside the job's box (the router's own: the bounds the call gave, else the
  layout's frame and a 4-tile margin), and the most tile-disjoint belt paths from the drivers' reach to the
  short consumers' reach (4-neighbour steps, and an underground hop of up to 4 tiles over design
  entities), times one belt of the net's tier, both lanes. Only as many paths as the ask needs are
  looked for, so a corridor that is not binding reads ``>= X``. Each net is cut alone: other nets'
  belts are not charged against it.

Then **design-bound** (the lowest bound under what is asked, by name and number), also when the
connector that binds is one the design laid (a row's own belt or hand, not the router's ``~``),
or the row is a sealed module's port asked past its declared width; otherwise **router-bound**,
with the binding element the judge's flows name: the router's connector at capacity on the way
into the short consumer (lane, splitter half, hand) and its position, or the upstream net whose
shortfall starves the driver, or "nothing at capacity" (the flow goes elsewhere: a split, a lane
the item is not on). One more design reason, **upstream share** (``_share``): the supply is the
design's nominal total, so where a consumer ahead on the way takes more than the design asks of
it (the whole layout's judge runs a machine flat out) through a hand that is not at capacity, or
a machine's output stops at a connector that carries all the design asks of it while what it
feeds gets all it asks, the items went to a machine running above nominal and no route brings
them back. And **limited** (``limited_by``): a net the source writes ``limited "..."`` (a
circuit-gated sushi loop, a belt switch), or one fed only through such a net, is judged with
its gates open, since the flow judge has no gate model; what it gets there is not what the
design runs at, so a short row reads design-bound with the source's own reason, and a sink
without a rate asks nothing of it. Pure, stdlib only, read-only on what it is given.
"""
from __future__ import annotations

import math
import re
import time
from collections import deque
from dataclasses import dataclass
from typing import NamedTuple

from . import routed

INF = float("inf")
#: a row is short when it gets less than this share of what it asks (the bench's 1% slack)
SLACK = 0.99
BEST_HAND = "fast-inserter"
LONG_HAND = "long-handed-inserter"
#: an underground hop: tiles between its ends (yellow reaches 4; the slowest tier, so the cut is
#: not made narrower by a tier the router may not lay)
UG_GAP = 4
_STEPS = ((1, 0), (-1, 0), (0, 1), (0, -1))
_BELT_KINDS = ("transport-belt", "underground-belt", "splitter")


def _fmt(x):
    return "inf" if x == INF else f"{x:.2f}"


class _Ctx:
    def __init__(self, flat, lay, cat, rr, bounds=None, margin=4):
        from . import lanes
        self.flat, self.lay, self.cat, self.rr = flat, lay, cat, rr
        self.g = rr.lg.graph
        self.fast = lanes.inserter_rate(BEST_HAND, cat=cat) or 2.5
        self.long = lanes.inserter_rate(LONG_HAND, cat=cat) or 1.2
        g = self.g
        size = getattr(lay, "size", None)
        if bounds:                               # the router's box: route._route_layout's
            self.box = tuple(int(v) for v in bounds)
        elif size:
            self.box = (0, 0, int(size[0]) + margin, int(size[1]) + margin)
        else:
            ts = [t for k, n in g.nodes.items() if not k.startswith("~") for t in n.tiles]
            if not ts:
                ts = [t for n in g.nodes.values() for t in n.tiles] or [(0, 0)]
            xs, ys = [t[0] for t in ts], [t[1] for t in ts]
            self.box = (min(xs) - margin, min(ys) - margin, max(xs) + 1 + margin,
                        max(ys) + 1 + margin)
        self._paths = {}
        self._boxes = {}                         # unit -> its frame's box (``box_of``)
        self._capped = None                      # node -> its capped edges (``_full``)
        self.failed = {}                         # net -> why the router failed it

    # -- tiles ----------------------------------------------------------------------------------
    def inside(self, t):
        x0, y0, x1, y1 = self.box
        return x0 <= t[0] < x1 and y0 <= t[1] < y1

    def free(self, t, box=None):
        x0, y0, x1, y1 = box or self.box
        if not (x0 <= t[0] < x1 and y0 <= t[1] < y1):
            return False
        k = self.g.at.get(t)
        return k is None or k.startswith("~")

    def box_of(self, net):
        """The box the router lays ``net`` in: its sealed unit's frame (the router keeps a
        unit's carriers and hands inside it), the judge's own box for a net of the top level
        or where the frame cannot be read."""
        unit = unit_of(self.flat, net) if net is not None and net in self.flat.nets else ""
        if not unit:
            return self.box
        if unit not in self._boxes:
            try:
                from . import route
                b = tuple(int(v) for v in route.frame_shape_of(self.flat, self.lay, unit,
                                                               self.cat).box)
                x0, y0, x1, y1 = self.box
                b = (max(b[0], x0), max(b[1], y0), min(b[2], x1), min(b[3], y1))
            except Exception:                    # noqa: BLE001 - no frame: the judge's box
                b = self.box
            self._boxes[unit] = b
        return self._boxes[unit]

    @staticmethod
    def rings(fp):
        """(the ring beside a footprint, the ring past it), corners left out: where a short hand,
        and a long one, stand to reach it."""
        xs, ys = [t[0] for t in fp], [t[1] for t in fp]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        r1, r2 = [], []
        for d, ring in ((1, r1), (2, r2)):
            for x in range(x0, x1 + 1):
                ring += [(x, y0 - d), (x, y1 + d)]
            for y in range(y0, y1 + 1):
                ring += [(x0 - d, y), (x1 + d, y)]
        return r1, r2

    # -- the sink bound ---------------------------------------------------------------------------
    def _lands(self, t, peers, box=None):
        """May the far end of a hand rest on tile ``t``: a free tile (a belt can be laid
        there), a belt that stands, or a machine of ``peers`` (the net's other ends: a hand
        straight from one machine into the other)."""
        if self.free(t, box):
            return True
        k = self.g.at.get(t)
        n = self.g.nodes.get(k) if k is not None else None
        return n is not None and (n.kind in _BELT_KINDS or k in peers)

    def hands(self, key, side, net=None):
        """(items/s every hand that could reach ``key`` could move, why): ``side`` "in" for a
        consumer, "out" for a driver.

        The finish, W13: a tile counts only where a hand on it has somewhere to put down or
        pick up. A short hand on a near tile needs the tile behind it for its belt; where that
        holds another machine or lies outside the box, the tile takes a long hand at most (and
        that only where the machine is two tiles deep there, its belt three out), or none. A
        long hand on a far tile needs the tile two further out. Until this a chest whose free
        side faced another net's chest one tile away was bounded as if a hand could stand
        between them (the bench's ``alongside``: 6.20/s where 3.70 can stand), and the row
        read router-bound with no route that could meet it. ``net``: the net asked about (a
        hand between two machines of it rests on the other machine).

        The finish, target 2: one hand an edge tile. The short hand beside the hold takes
        from the tile behind it, which is where the long hand of that same line would stand,
        so a line out of an edge tile holds one of them, the better. A chest is four lines:
        10.00/s of fast hands, not 14.80 (red-chain's ``cu_ore`` asked 12). And the tiles
        count inside the frame of the net's own unit (``box_of``), as the router lays them."""
        g = self.g
        n = g.nodes.get(key)
        if n is None or not n.tiles:
            return INF, "no footprint (a port)"
        if n.kind == "mining-drill" and side == "out":
            return INF, "a drill drops on its own"
        if side == "in" and any(via == "mine" for _k, via in g.pred.get(key, ())):
            return INF, "a drill mines into it"
        fp = set(n.tiles)
        designed = 0.0
        own = 0
        for k, m in g.nodes.items():
            if m.kind != "inserter" or k.startswith("~"):
                continue
            ht = g.inserter_tiles(k)
            if ht is None:
                continue
            if (side == "in" and ht[1] in fp) or (side == "out" and ht[0] in fp):
                cap = self.rr.lg.nodes.get((k, ""))
                designed += cap.cap if cap is not None and cap.cap != INF else self.fast
                own += 1
        peers = set()
        if net is not None and net in self.flat.nets:
            fn = self.flat.nets[net]
            peers = {k for k, _i in (fn.consumers if side == "out" else fn.drivers)}
        xs, ys = [t[0] for t in fp], [t[1] for t in fp]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        edge = [((x, y0), (0, -1), y1 - y0) for x in range(x0, x1 + 1)] \
            + [((x, y1), (0, 1), y1 - y0) for x in range(x0, x1 + 1)] \
            + [((x0, y), (-1, 0), x1 - x0) for y in range(y0, y1 + 1)] \
            + [((x1, y), (1, 0), x1 - x0) for y in range(y0, y1 + 1)]
        box = self.box_of(net)
        short_first = self.fast >= self.long
        f1 = f2 = 0
        for (ex, ey), (dx, dy), deep in edge:
            def at(n, ex=ex, ey=ey, dx=dx, dy=dy):
                return (ex + n * dx, ey + n * dy)
            near = self.free(at(1), box)
            short = near and self._lands(at(2), peers, box)
            # a long hand: on the near tile two tiles into the machine, or on the far tile
            long_ = self.long > 0 and (
                (near and not short and deep >= 1 and self._lands(at(3), peers, box))
                or (self.free(at(2), box) and self._lands(at(4), peers, box)))
            if short and (short_first or not long_):
                f1 += 1
            elif long_:
                f2 += 1
        total = designed + f1 * self.fast + f2 * self.long
        why = f"{f1} tiles x {self.fast:.2f} + {f2} long x {self.long:.2f}" + (
            f" + {own} designed hands {designed:.2f}" if own else "") + \
            ", one hand an edge tile"
        return total, why

    # -- the corridor bound -----------------------------------------------------------------------
    def reach(self, key, forward):
        """The free tiles from which a route meets endpoint ``key``: around it and around the
        design's own carriers it feeds (``forward``) or is fed by, up to the next machine."""
        g = self.g
        if key not in g.nodes:
            pe = (getattr(self.flat, "_port_edges", None) or {}).get(key)
            if pe is None:
                return None
            out = set()
            for t in (tuple(pe.inside), tuple(getattr(pe, "outside", pe.inside))):
                for dx, dy in ((0, 0),) + _STEPS:
                    u = (t[0] + dx, t[1] + dy)
                    if self.free(u):
                        out.add(u)
            return out
        ents, todo = {key}, [key]
        adj = g.succ if forward else g.pred
        while todo and len(ents) < 400:
            for k, _via in adj.get(todo.pop(), ()):
                m = g.nodes[k]
                if k in ents or k.startswith("~") or not m.carrier:
                    continue
                ents.add(k)
                todo.append(k)
        out = set()
        for k in ents:
            r1, r2 = self.rings(g.nodes[k].tiles)
            out |= {t for t in r1 + r2 if self.free(t)}
        return out

    def _nbrs(self, t):
        for dx, dy in _STEPS:
            u = (t[0] + dx, t[1] + dy)
            if self.free(u):
                yield u
            elif self.inside(u):                  # an underground hop over the design's tiles
                for d in range(2, UG_GAP + 2):
                    w = (t[0] + dx * d, t[1] + dy * d)
                    if not self.inside(w):
                        break
                    if self.free(w):
                        yield w
                        break

    def paths(self, src, dst, need):
        """The most tile-disjoint paths from ``src`` to ``dst`` (free tiles), up to ``need``."""
        if src & dst:
            return INF
        flow = {}                                # (u, v) -> 1 where a path runs u -> v
        back = {}                                # v -> {u: a path runs u -> v}

        def cap(u, v):
            base = 0
            if u == "S":
                base = 1
            elif v == "T":
                base = 1
            elif u[1] == 0 and v == (u[0], 1):
                base = 1
            elif u[1] == 1 and v[1] == 0:
                base = 1
            return base - flow.get((u, v), 0) + flow.get((v, u), 0)

        def succ(u):
            if u == "S":
                yield from ((s, 0) for s in src)
                return
            t, side = u
            if side == 0:
                yield (t, 1)
            else:
                if t in dst:
                    yield "T"
                for w in self._nbrs(t):
                    yield (w, 0)
            yield from back.get(u, ())

        got = 0
        while got < need:
            prev, q = {"S": None}, deque(["S"])
            while q and "T" not in prev:
                u = q.popleft()
                for v in succ(u):
                    if v not in prev and cap(u, v) > 0:
                        prev[v] = u
                        q.append(v)
            if "T" not in prev:
                break
            v = "T"
            while prev[v] is not None:
                u = prev[v]
                if flow.get((v, u), 0):          # cancel a path that ran the other way
                    flow[(v, u)] -= 1
                    back.get(u, {}).pop(v, None)
                else:
                    flow[(u, v)] = flow.get((u, v), 0) + 1
                    back.setdefault(v, {})[u] = 1
                v = u
            got += 1
        return got


def _belt_rate(ctx, net):
    """Both lanes of one belt of the net's fastest tier (yellow when it has none)."""
    from . import lanes
    best = "transport-belt"
    for k, n in ctx.g.nodes.items():
        if n.kind in _BELT_KINDS and net in n.nets:
            if lanes.lane_rate(ctx.cat, n.name) > lanes.lane_rate(ctx.cat, best):
                best = n.name
    return 2 * lanes.lane_rate(ctx.cat, best), best


# -- rows -----------------------------------------------------------------------------------------
def design_asks(flat, rr, net, item, cat=None):
    """[(consumer, asked, got)] of a net's item: what the **design** asks of each consumer, from
    V1's nominal rate model (topology-free, so a starved or cut chain still asks its nominal; the
    solved model's ``res.demand`` falls to 0 there), and what it got as routed. A machine asks its
    need at its nominal utilization; a sink with a rate asks that rate; the sinks without one
    share what the model sends to sinks (as ``routed.required`` shares it), INF where that is
    unbounded. Left out: a fluid (``cat`` given: pipes are not judged), a port (judged on its own side) and an overflow chest (it takes what is
    left; the design asks nothing of the carriers into it)."""
    if cat is not None and cat.is_fluid(item):
        return []                            # pipes: the flow judge does not model them
    rows = routed.table_rows(rr.model)
    if rows is not None:
        # SPEC A3: the table's row is the ask; an end with no figure is owed no rate. An end
        # of several nets of one item is asked their rows together (the solve has one node)
        out = []
        for k, i in flat.nets[net].consumers:
            if i != item or flat.machines[k].extra.get("port"):
                continue
            rate = rows.get((net, k, "consumer", item))
            if rate is None:
                continue
            rate *= routed.table_scale(rr.model, net, item)
            got = routed._took(rr, k, item, False)
            mine = [v or 0.0 for (n, e, role, it), v in rows.items()
                    if (e, role, it) == (k, "consumer", item)]
            if len(mine) > 1 and sum(mine) > 0:
                got *= rate / sum(mine)
            out.append((k, rate, got))
        return out
    spill = routed.overflow(flat, net, item)
    cons = [k for k, i in flat.nets[net].consumers if i == item
            and not flat.machines[k].extra.get("port") and k not in spill]
    st = rr.model.nets.get((net, item))
    to_sinks = st.to_sinks if st is not None else INF
    out, open_ = [], []
    for k in cons:
        m = flat.machines[k]
        got = routed._took(rr, k, item, False)
        if m.sink:
            items = rr.res.demand.get((k, ""), {})
            rate = items.get(item, INF)
            if rate == INF:
                open_.append((k, got))
                continue
            out.append((k, rate, got))
        else:
            r = m.needs.get(item, 0.0)
            out.append((k, r * rr.model.util.get(k, m.duty), got))
    if open_:
        finite = sum(a for k, a, _g in out if flat.machines[k].sink)
        each = INF if to_sinks == INF else max(0.0, to_sinks - finite) / len(open_)
        out += [(k, each, g) for k, g in open_]
    return out


def short_of(flat, per):
    """The consumers of ``per`` (``design_asks``) that run short: the machines and sinks with a rate
    when together they get less than they ask (each that is short), and any of them that gets
    nothing at all; the sinks without a rate together (what one takes another would have), all
    of them when together they get less than they ask, or nothing at all of an unbounded ask."""
    rated = [(k, a, g) for k, a, g in per if not _open(flat, k)]
    out = []
    if rated:                                # machines and rated sinks: the net's total, or a
        asked = sum(a for _k, a, _g in rated)    # consumer that gets nothing at all (one that
        got = sum(g for _k, _a, g in rated)      # runs above nominal may take another's share:
        if is_short(asked, got):                 # no route stops that, so only the total counts)
            out = [k for k, a, g in rated if is_short(a, g)]
        zero = [k for k, a, g in rated if a > 1e-6 and g <= 1e-6 and k not in out]
        rest_a = sum(a for k, a, _g in rated if k not in zero)
        rest_g = sum(g for k, _a, g in rated if k not in zero)
        if zero and rest_g <= rest_a * (1 + 1e-3) + 1e-6:
            out += zero                       # nothing reached it, and nobody ate its share
    group = [(k, a, g) for k, a, g in per if _open(flat, k)]
    if group:
        asked, got = sum(a for _k, a, _g in group), sum(g for _k, _a, g in group)
        if is_short(asked, got):
            out += [k for k, a, g in group if a == INF or g < a * SLACK - 1e-6] or \
                [k for k, _a, _g in group]
    return out


def _open(flat, k):
    m = flat.machines[k]
    return bool(m.sink) and m.drain is None


def is_short(asked, got):
    """Short of what it asks (``SLACK``); an unbounded ask is short only of nothing at all."""
    if asked == INF:
        return got <= 1e-6
    return asked > 1e-9 and got < asked * SLACK - 1e-6


def limited_by(flat, net, item=None, _seen=()):
    """What the source says limits a net's flow, or None: -> (the net written ``limited``, its
    reason as written or None). The net itself, else the one it is fed through when **every**
    driver of ``item`` (of any item when None) is a port that only ``limited`` nets feed (a
    spoilage belt's end behind the loop's cells). The flow judge has no gate model (the rate
    model takes a gated net as always open), so what it reads on such a net is not what the
    design runs at: the source's word stands in for a bound.

    Not a ``Stack``'s own joints: the toolkit writes the net between two cells' paired ports
    ``limited`` to quiet CLOG (``elaborate``, 2.0.55: two items a lane each cannot clog), which
    is no word of the source and no gate: what a cell's nets get through one is judged as any
    flow (red-chain's `ga/1/cu` read "limited: it gives no reason" behind a hand at
    capacity)."""
    n = flat.nets.get(net)
    if n is None or net in _seen:
        return None
    if n.limited and getattr(flat.insts.get(n.scope), "kind", None) != "Stack":
        return net, n.why
    drivers = {k for k, i in n.drivers if item is None or i == item}
    if not drivers:
        return None
    first = None
    for k in sorted(drivers):
        if not flat.machines[k].extra.get("port"):
            return None
        feeds = [name for name, o in flat.nets.items() if name != net
                 and any(c == k and (item is None or i == item) for c, i in o.consumers)]
        if not feeds:
            return None
        for name in feeds:
            got = limited_by(flat, name, item, _seen + (net,))
            if got is None:
                return None
            first = first or got
    return first


def short_rows(flat, rr, checks, cat=None, nets=None):
    """[row] the judge reports short: a net's item whose consumers (a port's left out: judged on
    its own) get under ``SLACK`` of what they ask as routed, or a net a too-thin check names whose
    consumers get under their nominal; and every port a too-thin check names. ``nets``: only
    these (a unit's own). A sink without a rate on a net the source limits (``limited_by``) asks
    nothing: "whatever comes" of a flow the design holds back is no shortfall when none comes
    in the judge's flows."""
    rows, seen = [], set()

    def add(net, item, basis):
        cons = [k for k, i in flat.nets[net].consumers if i == item
                and not flat.machines[k].extra.get("port")]
        spill = routed.overflow(flat, net, item)
        cons = [k for k in cons if k not in spill]
        if not cons:
            return
        if basis == "design":
            per = design_asks(flat, rr, net, item, cat)
        else:
            per = [(k, (rr.need or {}).get((k, ""), {}).get(item, 0.0),
                    routed._took(rr, k, item, False)) for k in cons]
        if any(a == INF for _k, a, _g in per) and limited_by(flat, net, item):
            per = [(k, a, g) for k, a, g in per if a != INF]
        asked = sum(a for _k, a, _g in per)
        got = sum(g for _k, _a, g in per)
        short = short_of(flat, per)
        if not short:
            return
        seen.add((net, item))
        rows.append({"net": net, "item": item, "basis": basis, "asked": asked, "got": got,
                     "consumers": per, "short": short})

    for net in flat.nets:
        if nets is not None and net not in nets:
            continue
        for item in flat.nets[net].items:
            add(net, item, "design")
    for c in checks:
        if c.code != "too-thin":
            continue
        subj = str(c.where)
        if " port " in f" {subj}" and "net " not in subj:
            m = re.search(r"port (\S+)$", subj)
            if nets is not None and not (m and rr.ports and m.group(1) in rr.ports):
                continue                     # a unit's rows: its own ports only
            asked = re.search(r"([\d.]+)/s asked", c.msg)
            carries = re.search(r"carries ([\d.]+)/s", c.msg)
            rows.append({"net": f"port {m.group(1) if m else subj}", "item": "", "basis": "port",
                         "asked": float(asked.group(1)) if asked else 0.0,
                         "got": float(carries.group(1)) if carries else 0.0, "consumers": [],
                         "short": [], "port": c.msg})
            continue
        m = re.search(r"net (\S+)$", subj)
        net = m.group(1) if m else None
        if net in flat.nets and (nets is None or net in nets):
            for item in flat.nets[net].items:
                if (net, item) not in seen:
                    add(net, item, "nominal")
    return rows


# -- one row --------------------------------------------------------------------------------------
def _source(ctx, net, item):
    flat, rr = ctx.flat, ctx.rr
    if routed.table_rows(rr.model) is not None:
        # SPEC A3: what the table's driver rows of the net supply together
        tot = (getattr(rr.model, "_totals", None) or {}).get((net, item))
        n = sum(1 for _k, i in flat.nets[net].drivers if i == item)
        if tot is None or not n:
            return INF, "no driver"
        return tot[2], f"{n} driver{'s' if n != 1 else ''} by the ask table"
    total, parts = 0.0, []
    for k, i in flat.nets[net].drivers:
        if i != item:
            continue
        m = flat.machines.get(k)
        if m is None or m.extra.get("port") or m.makes.get(item, 0.0) == INF:
            total = INF                      # a port, a source without a rate: V1's model says
            parts.append(k)
            continue
        r = m.makes.get(item, 0.0)
        u = rr.model.util.get(k, 1.0)
        share = max(1, len(flat._out_hold.get((k, item), ()) or (net,)))
        total += r * u / share
        parts.append(k)
    why = f"{len(parts)} driver{'s' if len(parts) != 1 else ''} at nominal" if parts else ""
    if not parts:
        total = INF
    st = rr.model.nets.get((net, item))
    # a net between two ports (a bus tap into a sealed module's in-port, a sealed out-port
    # into a bus) has no end V1's model gives a rate: supply and demand both 0 there say
    # nothing about what its source can give (bus4ribs' ``r3`` read "source 0.00/s")
    silent = st is not None and total == INF and st.supply <= 1e-9 and st.demand <= 1e-9
    if st is not None and not silent and st.delivered != INF and st.delivered < total:
        total, why = st.delivered, "V1's rate model delivers it (no carriers)"
    return total, why or "no driver"


def _binding(ctx, row):
    """The connector at capacity on the way into the row's short consumers, the one asked the
    most of what it carries: its node id, or None."""
    found = _bindings(ctx, row)
    return found[0] if found else None


def _bindings(ctx, row):
    """Every connector at capacity on the way into the row's short consumers while the design
    asks more of it: [node id], the largest required ratio first."""
    rr, item = ctx.rr, row["item"]
    lg = rr.lg
    best = {}
    for k in row["short"]:
        start = (k, "")
        seen, todo = {start}, [start]
        while todo:
            v = todo.pop()
            for e in lg.inn.get(v, ()):
                u = e.src
                if u in seen:
                    continue
                seen.add(u)
                node = lg.nodes[u]
                if node.kind == "machine":
                    continue
                todo.append(u)
                carries = (rr.need or {}).get(u, {}).get(item, 0.0) > 1e-6 or \
                    rr.res.flow.get(u, {}).get(item, 0.0) > 1e-6
                if carries and rr.binds(u) and rr.asked(u) < 1e9 \
                        and (node.kind != "inserter" or _hand_row_binds(rr, u)):
                    best[u] = (rr.ratio(u), str(u))
    return sorted(best, key=lambda u: best[u], reverse=True)


def _hand_row_binds(rr, u):
    """Whether hand ``u`` binds as one of its row: the hands of its net that drop into the
    same machine or chest from further down the belt it picks from (what it leaves on the
    belt passes them). ``required`` puts a hold's whole ask on the first hand of such a row
    (plastic-cell's chest: 8.00/s required of one hand of four), so a hand at capacity ahead
    of one with room read as the element that binds while the belt brought the row too
    little (the full lane upstream is the element). The row binds where every hand of it is
    at capacity and together they are asked more than they carry; a hand with no such hand
    after it binds as any connector does."""
    lg, res = rr.lg, rr.res
    nets = set(rr.net_of.get(u, ()))
    # the same on the side it picks from: the hands of its net out of one machine or chest
    # share what it puts out by what each carries, and ``required`` asks an equal share of
    # each (greenb-stack's copper chest: a long hand and a fast one, 1.60/s required of the
    # long hand's 1.20 while the fast one has room). That set binds where every hand of it is
    # at capacity and together they are asked more than they carry.
    froms = {e.src for e in lg.inn.get(u, ()) if lg.nodes[e.src].kind in ("machine", "hold")}
    beside = {u} | {e.dst for h in froms for e in lg.out.get(h, ())
                    if lg.nodes[e.dst].kind == "inserter"
                    and nets & set(rr.net_of.get(e.dst, ()))}
    if len(beside) > 1:
        if any(res.load(s) < 1 - 1e-6 for s in beside):
            return False
        cap = sum(res.cap.get(s, INF) for s in beside)
        if cap == INF or sum(rr.asked(s) for s in beside) <= cap * (1 + 1e-6):
            return False
    holds = {e.dst for e in lg.out.get(u, ()) if lg.nodes[e.dst].kind in ("machine", "hold")}
    after = {s for h in holds for e in lg.inn.get(h, ())
             for s in [e.src] if s != u and lg.nodes[s].kind == "inserter"
             and nets & set(rr.net_of.get(s, ()))}
    if not after:
        return True
    # the lanes downstream of where it picks, the net's own carriers only
    seen = {e.src for e in lg.inn.get(u, ()) if lg.nodes[e.src].kind != "machine"}
    todo = list(seen)
    while todo and len(seen) < 4000:
        v = todo.pop()
        for e in lg.out.get(v, ()):
            w = e.dst
            if w not in seen and lg.nodes[w].kind not in ("machine", "hold", "inserter"):
                seen.add(w)
                todo.append(w)
    row = {u} | {s for s in after if any(e.src in seen for e in lg.inn.get(s, ()))}
    if len(row) == 1:
        return True
    if any(res.load(s) < 1 - 1e-6 for s in row):
        return False
    cap = sum(res.cap.get(s, INF) for s in row)
    return cap != INF and sum(rr.asked(s) for s in row) > cap * (1 + 1e-6)


def _hold_bound(ctx, nid, item):
    """A routed hand at capacity that picks from or drops into a hold: (the most all hands
    that could stand at the hold on that side carry, what the design asks through them, why)
    when that is under the ask (``SLACK``), else None. The hand may be another net's than the
    row's (a chest that feeds a bus port starves every consumer behind the port: bus4ribs'
    ``feed`` on the frame's edge, red-chain's ``cu_ore``); the hold's own net has no row where
    its consumers are ports, so the bound is found from the hand."""
    rr = ctx.rr
    lg = rr.lg
    hnet = nid[0][1:].rsplit("/", 1)[0] if nid[0].startswith("~") else None
    if hnet not in ctx.flat.nets:
        hnet = None
    for side, edges, end in (("out", lg.inn, "src"), ("in", lg.out, "dst")):
        for e in edges.get(nid, ()):
            m = getattr(e, end)
            if lg.nodes[m].kind != "machine" or m[0] not in ctx.g.nodes:
                continue
            cap, why = ctx.hands(m[0], side, hnet)
            if cap == INF:
                continue
            # what the design asks through the hold's hands on this side, of this item
            need, back, best = 0.0, (lg.out if side == "out" else lg.inn), 0.0
            for e2 in back.get(m, ()):
                h = e2.dst if side == "out" else e2.src
                if lg.nodes[h].kind == "inserter":
                    need += (rr.need or {}).get(h, {}).get(item, 0.0)
                    c = rr.res.cap.get(h, INF)
                    if h[0].startswith("~") and c != INF:
                        best = max(best, c)
            if best > max(ctx.fast, ctx.long) + 1e-6:
                continue                     # a hand laid here beats the bound's: no bound
            if need > 1e-9 and cap < need * SLACK - 1e-6:
                word = "gives" if side == "out" else "asks"
                return cap, need, f"hold {m[0]} {word} {need:.2f} through its hands: {why}"
    return None


def _taken(ctx, ups):
    """The (net, item) of ``ups`` that reach their consumers in full as a total: a driver
    short of them lost its share to machines running above nominal (no route changes that)."""
    out = []
    for n, it in ups:
        per = design_asks(ctx.flat, ctx.rr, n, it, ctx.cat)
        a, g = sum(x for _k, x, _g in per), sum(y for _k, _x, y in per)
        if per and not is_short(a, g):
            out.append((n, it))
    return out


def _feeds(ctx, key, item):
    return [(n, item) for n in ctx.flat._in_hold.get((key, item), ())]


def _other_input(ctx, row):
    """A short consumer held by another of its inputs: [(net, item)] feeding that input."""
    out = []
    for k in row["short"]:
        if (k, "") not in ctx.rr.machines:
            continue
        for side, it in ctx.rr.res.limits((k, "")):
            if side == "in" and it != row["item"]:
                out += [u for u in _feeds(ctx, k, it) if u not in out]
    return out


# -- the lane graph walked from a machine: where its items stop, where its inputs went -----------
_CARRIERS = ("lane", "splitter", "inserter")


def _takes(ctx, nid, item):
    m = ctx.rr.machines.get(nid)
    return (m is not None and item in m.needs) or item in ctx.rr.res.demand.get(nid, {})


def _gives(ctx, nid, item):
    m = ctx.rr.machines.get(nid)
    return (m is not None and item in m.makes) or item in ctx.rr.res.supply.get(nid, {})


def _accepts(ctx, nid, item):
    """``item`` can move into a node (as ``throughput._usable``): any belt; a machine that takes
    it; a hand that drops into one that does, or onto a belt."""
    lg = ctx.rr.lg
    kind = lg.nodes[nid].kind
    if kind == "inserter":
        return any(lg.nodes[e.dst].kind in ("lane", "splitter") or _takes(ctx, e.dst, item)
                   for e in lg.out.get(nid, ()))
    return True if kind in _CARRIERS else _takes(ctx, nid, item)


def _full(ctx, nid):
    """At capacity as routed: the node, or one of its capped edges (a splitter's half)."""
    res = ctx.rr.res
    if ctx._capped is None:
        ctx._capped = {}
        for k in res.edge_cap or {}:
            for end in k:
                ctx._capped.setdefault(end, []).append(k)
    c = res.cap.get(nid, INF)
    if c not in (0, INF) and res.total(nid) >= c * (1 - 1e-6):
        return True
    return any(sum(res.edge_flow.get(k, {}).values()) >= res.edge_cap[k] * (1 - 1e-6)
               for k in ctx._capped.get(nid, ()))


def _blocked(ctx, key, item, limit=6000):
    """Down the lane graph from machine ``key`` along every way ``item`` can move, up to the
    first thing on each way that refuses it: {"full": [(steps, node)] connectors at capacity,
    "held": [(steps, machine node, limits)] machines that take the item and stand for another
    reason, "served": [machine node] those that get all they ask, "ends": [node] carriers
    with no way on}. A machine short of this very item is no cause (it wants more) and is left
    out. Ports are no nodes here: the belts of two modules join as laid."""
    rr = ctx.rr
    lg, res = rr.lg, rr.res
    start = (key, "")
    out = {"full": [], "held": [], "served": [], "ends": []}
    if start not in lg.nodes:
        return out
    dist, q = {start: 0}, deque([start])
    while q and len(dist) < limit:
        v = q.popleft()
        moved = False
        for e in lg.out.get(v, ()):
            u = e.dst
            if not _accepts(ctx, u, item):
                continue
            moved = True
            if u in dist:
                continue
            dist[u] = dist[v] + 1
            if lg.nodes[u].kind not in _CARRIERS:
                lim = res.limits(u) if u in rr.machines else []
                if ("in", item) in lim:
                    continue
                if lim:
                    out["held"].append((dist[u], u, lim))
                else:
                    out["served"].append(u)
                continue
            if _full(ctx, u):
                out["full"].append((dist[u], u))
                continue
            q.append(u)
        if not moved and v != start:
            out["ends"].append(v)
    return out


def _backs_up(ctx, row):
    """The short consumers stand with their output backed up: -> (chain, ends, stop, item).
    ``chain``: [machine key (limits), ...] down the lane graph, machine to machine, while the
    nearest thing that refuses the output is a machine that stands itself. ``ends``: [(net,
    item)] feeding the input the last machine lacks. ``stop``: where the output stops when it
    is no such machine: ("full", node) the nearest connector at capacity, ("served", [node])
    everything past it takes all it asks, ("end", node) a carrier with no way on, ("none",
    machine node) nothing takes it out of the machine. ``item``: the output that stops."""
    rr = ctx.rr
    for k in row["short"]:
        if (k, "") not in rr.machines:
            continue
        lim = rr.res.limits((k, ""))
        if not any(side == "out" for side, _i in lim) or ("in", row["item"]) in lim:
            continue
        chain, cur, seen, ends, stop, item = [], k, {k}, [], None, None
        while len(chain) < 12:
            lim = rr.res.limits((cur, ""))
            chain.append(f"{cur} ({', '.join(f'{s} {i}' for s, i in lim) or 'free'})")
            outs = [i for side, i in lim if side == "out"]
            if not outs:
                for side, i in lim:            # the end: held by an input it lacks
                    if side == "in":
                        ends += _feeds(ctx, cur, i)
                break
            item = outs[0]
            b = _blocked(ctx, cur, item)
            near = sorted([(d, 0, u) for d, u in b["full"]]
                          + [(d, 1, u) for d, u, _l in b["held"] if u[0] not in seen],
                          key=lambda t: (t[0], t[1], str(t[2])))
            if near and near[0][1] == 1:
                cur = near[0][2][0]
                seen.add(cur)
                continue
            if near:
                stop = ("full", near[0][2])
            elif b["served"]:
                stop = ("served", sorted(b["served"]))
            elif b["ends"]:
                stop = ("end", sorted(b["ends"])[0])
            else:
                stop = ("none", (cur, ""))
            break
        return chain, ends, stop, item
    return [], [], None, None


def _surplus(ctx, u, item, but=None):
    """The way out of node ``u`` that takes more of ``item`` than the design asks of it (the
    most over), ``but`` left out: (edge, flow, asked) or None."""
    rr = ctx.rr
    best = None
    for e in rr.lg.out.get(u, ()):
        if e.dst == but:
            continue
        f = rr.res.edge_flow.get((u, e.dst), {}).get(item, 0.0)
        a = (rr.need_edge or {}).get((u, e.dst), {}).get(item, 0.0)
        if f - a > 1e-6 and (best is None or f - a > best[1] - best[2]):
            best = (e, f, a)
    return best


def _parts(ctx, u, sur):
    """The stop for items that leave node ``u`` by ``sur`` (``_surplus``): the hand that picks
    them, or the place the belt parts."""
    e, f, a = sur
    lg = ctx.rr.lg
    hand = lg.nodes[e.dst].kind == "inserter"
    into = next((x.dst[0] for x in lg.out.get(e.dst, ())), None) if hand else e.dst[0]
    return ("taken", e.dst if hand else u, {"rate": f, "asked": a, "into": into})


def _driver(ctx, u, item, toward, depth, seen):
    """Machine ``u`` puts out less of ``item`` than is asked of it: the stop behind that."""
    rr = ctx.rr
    lim = rr.res.limits(u) if u in rr.machines else []
    ins = [i for side, i in lim if side == "in"]
    outs = [i for side, i in lim if side == "out"]
    if ins and depth < 8 and u not in seen:
        deeper = _origin(ctx, u[0], ins[0], depth + 1, seen | {u})
        if deeper is not None:
            return deeper
    if outs:
        b = _blocked(ctx, u[0], outs[0])
        if b["full"]:
            return ("full", min(b["full"], key=lambda t: (t[0], str(t[1])))[1], None)
    sur = _surplus(ctx, u, item, toward)
    if sur is not None:
        return _parts(ctx, u, sur)
    return ("driver", u, {"limits": lim})


def _lost(ctx, key, item, depth=0, seen=frozenset()):
    """Up the lane graph from machine ``key`` along the way it is short of ``item`` (the edge the
    design asks the most more of than it carries, ``Routed.need_edge``), to where the items
    are: -> (kind, node, info) or None when the design's required flows ask no more here.
    "full": a connector at capacity; "taken": the hand that picks them ahead, or the node where
    the belt parts and they go the other way (info: rate, asked, into); "start": a carrier
    nothing feeds; "driver": a machine that puts out less with nothing holding it. A driver
    starved of an input is followed into that input, up to 8 machines."""
    rr = ctx.rr
    lg, res = rr.lg, rr.res
    ne, need = rr.need_edge or {}, rr.need or {}
    v, went = (key, ""), set()
    if v not in lg.nodes:
        return None
    while True:
        best = None
        for e in lg.inn.get(v, ()):
            d = ne.get((e.src, v), {}).get(item, 0.0) - \
                res.edge_flow.get((e.src, v), {}).get(item, 0.0)
            if d > 1e-6 and (best is None or (d, str(e.src)) > (best[0], str(best[1]))):
                best = (d, e.src)
        if best is None:
            if v == (key, ""):
                return None
            return ("start", v, None)
        d, u = best
        if u in went:
            return ("start", u, None)
        went.add(u)
        if lg.nodes[u].kind not in _CARRIERS:
            return _driver(ctx, u, item, v, depth, seen)
        if _full(ctx, u):
            return ("full", u, None)
        own = need.get(u, {}).get(item, 0.0) - res.flow.get(u, {}).get(item, 0.0)
        if d - own > max(own, 0.0) + 1e-6:       # most of it parts here, not further up
            sur = _surplus(ctx, u, item, v)
            if sur is not None:
                return _parts(ctx, u, sur)
        v = u


def _flow_up(ctx, key, item):
    """No edge is asked more than it carries (the required flows and the design's ask differ, or
    nothing is laid): by topology. Up from ``key`` over every way ``item`` could come, nearest
    first: -> (kind, node, info). A connector at capacity ("full"); the nearest node that holds
    the item while the way on from it does not ("taken", by where it goes instead); a driver of
    the item (``_driver``); a carrier nothing feeds ("start"); and "none" at the machine itself
    when no carrier leads into it."""
    rr = ctx.rr
    lg, res = rr.lg, rr.res
    start = (key, "")
    if start not in lg.nodes or not lg.inn.get(start):
        return ("none", start, None)
    child, q = {start: None}, deque([start])
    full = held = None
    drivers, roots = [], []
    while q and len(child) < 6000:
        v = q.popleft()
        for e in lg.inn.get(v, ()):
            u = e.src
            if u in child:
                continue
            child[u] = v
            if lg.nodes[u].kind not in _CARRIERS:
                if _gives(ctx, u, item):
                    drivers.append((u, v))
                continue
            if full is None and _full(ctx, u):
                full = u
            if held is None and res.flow.get(u, {}).get(item, 0.0) > 1e-6 and \
                    res.edge_flow.get((u, v), {}).get(item, 0.0) <= 1e-6:
                held = u
            if not lg.inn.get(u):
                roots.append(u)
            q.append(u)
    if full is not None:
        return ("full", full, None)
    if held is not None:
        outs = [(res.edge_flow.get((held, e.dst), {}).get(item, 0.0), str(e.dst), e)
                for e in lg.out.get(held, ())]
        f, _s, e = max(outs, key=lambda t: t[:2])
        if f > 1e-6:
            a = (rr.need_edge or {}).get((held, e.dst), {}).get(item, 0.0)
            return _parts(ctx, held, (e, f, a))
    for u, v in drivers:
        return _driver(ctx, u, item, v, 8, frozenset())
    if roots:
        return ("start", sorted(roots, key=str)[0], None)
    return ("none", start, None)


def _origin(ctx, key, item, depth=0, seen=frozenset()):
    """Where what machine ``key`` lacks of ``item`` is: ``_lost``, else ``_flow_up``."""
    return _lost(ctx, key, item, depth, seen) or (_flow_up(ctx, key, item) if depth == 0
                                                  else None)


def _named(ctx, stop, item=None, why=""):
    """A stop as the fields a row takes: binding (an element with its tile), reason, and
    verdict (design when the element is the design's own, or a design reason)."""
    kind, nid, info = (tuple(stop) + (None,))[:3]
    if kind == "served":
        names = ", ".join(n[0] for n in nid[:3]) + (" ..." if len(nid) > 3 else "")
        return {"verdict": "design", "binding": None, "stop": kind,
                "reason": f"what takes {item} past it gets all it asks ({names}); the net's "
                          "other drivers put on more than their nominal share"}
    el = _element(ctx, nid)
    holds = _holds(ctx, nid)
    if holds:
        el["holds"] = holds
    own = not nid[0].startswith("~") and el["kind"] in ("lane", "splitter", "hand")
    out = {"binding": el, "stop": kind, "verdict": "design" if own else "router"}
    if kind == "full":
        out["reason"] = "at capacity"
    elif kind == "taken":
        el["takes"] = {"item": item, "rate": round(info["rate"], 3),
                       "asked": round(info["asked"], 3), "into": info["into"]}
        out["reason"] = (f"takes {info['rate']:.2f}/s of {item} where {info['asked']:.2f} is "
                         f"asked" + (f", into {info['into']}" if info["into"] else ""))
    elif kind == "start":
        out["reason"] = "nothing feeds the route there"
    elif kind == "end":
        out["reason"] = f"the way on for {item} ends there"
    elif kind == "driver":
        lim = (info or {}).get("limits") or []
        out["reason"] = "the driver puts out less than is asked" + (
            " (" + ", ".join(f"{s} {i}" for s, i in lim) + ")" if lim else ", nothing holds it")
    else:                                     # none
        out["reason"] = why or (f"nothing takes {item} out of it" if item else
                                "no carrier leads into it")
    return out


def _fed(ctx, nid, item, limit=6000):
    """The machines ``item`` reaches on from connector ``nid`` (the lane graph, as far as the
    first machine on each way), when each takes all the design asks of it there: [node], else
    [] (one of them is short of it, or the item reaches none)."""
    rr = ctx.rr
    lg, res, need = rr.lg, rr.res, rr.need or {}
    seen, q, out = {nid}, deque([nid]), []
    while q and len(seen) < limit:
        v = q.popleft()
        for e in lg.out.get(v, ()):
            u = e.dst
            if u in seen or not _accepts(ctx, u, item):
                continue
            seen.add(u)
            if lg.nodes[u].kind in _CARRIERS:
                q.append(u)
                continue
            ask = need.get(u, {}).get(item, 0.0)
            if is_short(ask, res.delivered.get(u, {}).get(item, 0.0)):
                return []
            out.append(u)
    return sorted(out, key=str)


def _share(ctx, row, stop, item):
    """A stop that no route changes, in words (else None): the supply is the design's nominal
    total, and what stands ahead of the row's consumers runs above nominal and takes their
    share (the whole layout's judge runs a machine flat out; a chest without a rate takes all
    that comes).

    - "taken": the hand that picks the items ahead is not at capacity and drops them into a
      machine or sink that takes more than the design asks of it, by at least what the row
      lacks (a taker that explains only a part of it leaves the row as it was);
    - "full" (where a machine's output stops): the connector at capacity carries all the
      design asks of it (its required ratio is 1 or under) and every machine the item
      reaches past it takes all the design asks of it there (``_fed``), so it is full only
      of what was made above nominal. One that is full because the item backs up from
      further on (a consumer past it is short) is no such stop."""
    kind, nid, info = (tuple(stop) + (None,))[:3]
    rr = ctx.rr
    if nid is None or nid not in rr.lg.nodes:
        return None
    where = _el_text(_element(ctx, nid))
    if kind == "full":
        if rr.ratio(nid) > 1 + 1e-6:
            return None
        fed = _fed(ctx, nid, item)
        if not fed:
            return None
        req, cap = rr.at(nid)
        names = ", ".join(n[0] for n in fed[:3]) + (" ..." if len(fed) > 3 else "")
        return (f"{where} is at capacity, yet carries all the design asks of it ({req:.2f}/s "
                f"of {cap:.2f}) and what takes {item} past it gets all it asks ({names}): "
                "what feeds it runs above nominal and takes this net's share")
    if kind != "taken" or rr.lg.nodes[nid].kind != "inserter" or _full(ctx, nid) \
            or not (info or {}).get("into"):
        return None
    m = (info["into"], "")
    if m not in rr.lg.nodes or rr.lg.nodes[m].kind in _CARRIERS:
        return None
    took = rr.res.delivered.get(m, {}).get(item, 0.0)
    ask = (rr.need or {}).get(m, {}).get(item, 0.0)
    lack = _fin(row["asked"]) * SLACK - row["got"]
    if took - ask <= 1e-6 or took - ask < lack - 1e-6:
        return None
    return (f"{where} takes {info['rate']:.2f}/s of {item} where {info['asked']:.2f} is asked, "
            f"into {info['into']} ({took:.2f}/s of {ask:.2f} asked): it is ahead on the way, "
            "runs above nominal and takes this net's share")


def _unplaced(ctx, row):
    """The ends of a row the layout does not hold: (drivers, short consumers). No route feeds a
    machine that is not placed, or carries from one. Placed is what the layout holds (the
    graph's entities), whatever its lanes are: a literal piece's belt is a machine of the net."""
    flat, g = ctx.flat, ctx.g

    def gone(k):
        m = flat.machines.get(k)
        return m is not None and not m.extra.get("port") and k not in g.nodes
    drv = [k for k, i in flat.nets[row["net"]].drivers if i == row["item"]]
    return ([k for k in drv if gone(k)] if drv and all(gone(k) for k in drv) else [],
            [k for k in row["short"] if gone(k)])


def _holds(ctx, nid):
    flow = ctx.rr.res.flow.get(nid, {})
    return {i: round(x, 2) for i, x in sorted(flow.items(), key=lambda kv: -kv[1]) if x > 1e-6}


def _where(ctx, nid):
    n = ctx.g.nodes.get(nid[0])
    if n is None:                             # a unit's port: the tile inside its edge
        pe = (getattr(ctx.flat, "_port_edges", None) or {}).get(nid[0])
        return [pe.inside[0] + 0.5, pe.inside[1] + 0.5] if pe is not None else None
    return [round(n.x, 1), round(n.y, 1)]


def _element(ctx, nid):
    rr = ctx.rr
    node = rr.lg.nodes[nid]
    kind = {"lane": "lane", "splitter": "splitter", "inserter": "hand"}.get(node.kind, node.kind)
    req, cap = rr.at(nid)
    return {"kind": kind, "key": nid[0], "lane": nid[1], "name": node.name,
            "pos": _where(ctx, nid), "required": round(req, 3), "carries": round(cap, 3)}


def _upstream(ctx, row):
    """[(net, item)] whose shortfall starves a driver of the row's net."""
    flat, rr = ctx.flat, ctx.rr
    out = []
    for k, i in flat.nets[row["net"]].drivers:
        if i != row["item"] or (k, "") not in rr.machines:
            continue
        u, nominal = rr.util(k), rr.model.util.get(k, 1.0)
        if u is None or u >= nominal - 1e-3:
            continue
        for side, it in rr.res.limits((k, "")):
            if side == "in":
                for n in flat._in_hold.get((k, it), ()):
                    if (n, it) not in out:
                        out.append((n, it))
    return out


def classify(ctx, row, lane_nets):
    """Fill in a row's bounds and verdict. An unbounded ask (a sink without a rate fed without
    end) that got nothing counts as a token 0.001/s: any route that carries at all clears it."""
    if row["basis"] == "port":
        row.update(bounds={"port": row["got"]}, verdict="design", by="port",
                   number=row["got"], binding=None,
                   note="a sealed module's port asked past its declared width")
        return row
    bounds, ratios = _bounds(ctx, row)
    low = min(ratios, key=lambda k: ratios[k])
    if ratios[low] < SLACK:
        row.update(verdict="design", by=low, number=round(bounds[low], 3), binding=None)
        return row
    return _bind(ctx, row, lane_nets)


def _fin(a):
    return 1e-3 if a == INF else a


def _bounds(ctx, row):
    """The three bounds of a row (the module's doc), written into it (``bounds``, ``why``,
    ``corridor_full``, ``sink_of``): -> ({source, sink, corridor} items/s, {the same: the bound
    over what it bounds}). The source and the drivers' hands bound the whole ask, a consumer's
    hands its own ask, the corridor what the short consumers ask."""
    fin = _fin
    asked = fin(row["asked"])
    cons = [(k, fin(a), g) for k, a, g in row.get("consumers", ())]
    net, item = row["net"], row["item"]
    src, src_why = _source(ctx, net, item)
    # sink: the short consumers each, then the drivers together against the whole ask
    sink, sink_why, worst, sink_of = INF, "", INF, asked
    for k, a, _g in cons:
        if k not in row["short"] or a <= 1e-9:
            continue
        h, why = ctx.hands(k, "in", net)
        if h / a < worst:                    # the tightest short consumer, against its own ask
            worst, sink, sink_of = h / a, h, a
            sink_why = f"consumer {k} asks {a:.2f}: {why}"
    drv = 0.0
    for k, i in ctx.flat.nets[net].drivers:
        if i != item:
            continue
        h, _why = ctx.hands(k, "out", net)
        drv += h
    if drv / max(asked, 1e-9) < worst:
        worst, sink, sink_of = drv / max(asked, 1e-9), drv, asked
        sink_why = f"the drivers' hands {drv:.2f}"
    # corridor: from the drivers' reach to the short consumers'
    rate, tier = _belt_rate(ctx, net)
    want = asked                             # the whole ask may have to cross the line
    need = max(1, math.ceil(want / rate - 1e-9))
    srcs, dsts = set(), set()
    known = True
    for k, i in ctx.flat.nets[net].drivers:
        if i == item:
            t = ctx.reach(k, True)
            known &= t is not None
            srcs |= t or set()
    for k in row["short"]:
        t = ctx.reach(k, False)
        known &= t is not None
        dsts |= t or set()
    if not known or not srcs or not dsts:
        corridor, cor_why, cor_full = INF, "n/a: an end has no tiles to cut by", False
    else:
        p = ctx.paths(srcs, dsts, need)
        corridor = INF if p == INF else p * rate
        cor_full = p == INF or p >= need
        cor_why = "next to each other" if p == INF else \
            f"{p} free belt paths x {rate:.1f} ({tier})" + (" (enough; not cut further)"
                                                         if cor_full else "")
    bounds = {"source": src, "sink": sink, "corridor": corridor}
    row["bounds"] = {k: (None if v == INF else round(v, 3)) for k, v in bounds.items()}
    row["why"] = {"source": src_why, "sink": sink_why, "corridor": cor_why}
    row["corridor_full"] = cor_full
    row["sink_of"] = round(sink_of, 3)
    ratios = {"source": src / max(asked, 1e-9), "sink": worst,
              "corridor": INF if cor_full else corridor / max(want, 1e-9)}
    return bounds, ratios


def _bind(ctx, row, lane_nets):
    """A row no bound explains: what binds it as laid (``classify``)."""
    net, item = row["net"], row["item"]
    gone_d, gone_c = _unplaced(ctx, row)
    if gone_d or gone_c:
        what = ("its drivers " + ", ".join(gone_d[:3]) if gone_d else
                "its consumers " + ", ".join(gone_c[:3]))
        row.update(verdict="design", by="not placed", number=None, binding=None,
                   reason=f"{what} stand nowhere in the layout: no route can reach them")
        return row
    if net in ctx.failed:
        row.update(verdict="router", by="not routed", number=None, binding=None,
                   reason=f"the router failed the net: {str(ctx.failed[net])[:140]}")
        return row
    lim = limited_by(ctx.flat, net, item) if net in ctx.flat.nets else None
    if lim and all(limited_by(ctx.flat, n, i) for n, i in _upstream(ctx, row)):
        # the judge's flows take the gates as open: the lane or hand it would name is full of
        # what the design holds back. The source's own reason is the bound. Not where a driver
        # is starved by a net the source does not limit: that row follows the other, as ever
        said = f'"{lim[1]}"' if lim[1] else "it gives no reason"
        row.update(verdict="design", by="limited", number=None, binding=None, limited=lim[0],
                   reason=(f"the source limits the net: {said}" if lim[0] == net else
                           f"fed only through net {lim[0]}, which the source limits: {said}")
                   + " (the flow judge has no gate model)")
        return row
    nid = _binding(ctx, row)
    if nid is not None:
        el = _element(ctx, nid)
        if not nid[0].startswith("~"):
            row.update(verdict="design", by="designed carrier", number=el["carries"],
                       binding=el)
            return row
        held = _hold_bound(ctx, nid, item) if el["kind"] == "hand" else None
        if held:
            # the hand at capacity stands at a hold whose every hand together cannot move what
            # the design asks through it: no route of the hand's net meets it (the router's
            # own line: "no set of the force's hands meets it on the machine's perimeter")
            cap, need, why = held
            row["bounds"]["sink"], row["why"]["sink"] = round(cap, 3), why
            row["sink_of"] = round(need, 3)
            row.update(verdict="design", by="sink", number=round(cap, 3), binding=None,
                       hold=el)
            return row
        row.update(verdict="router", by=el["kind"], number=el["carries"], binding=el)
        return row
    ups = _upstream(ctx, row)
    if ups:
        row.update(verdict="router", by="upstream", number=None, binding=None,
                   upstream=[list(u) for u in ups], taken=_taken(ctx, ups))
        return row
    if net in lane_nets:
        row.update(verdict="router", by="wrong lane", number=None, binding=None,
                   note=lane_nets[net])
        return row
    chain, ends, stop, out_item = _backs_up(ctx, row)
    if chain and ends:
        row.update(verdict="router", by="output backs up", number=None, binding=None,
                   chain=chain, upstream=[list(u) for u in ends], taken=_taken(ctx, ends),
                   note="its consumers stand because their output has nowhere to go; the end "
                   "of the chain is the last machine named")
        return row
    if chain:
        # the chain ends where the output stops, not at a machine short of an input: that
        # place is the root (an element with its tile, or the design's reason)
        last = chain[-1].split(" (")[0]
        via = _share(ctx, row, stop, out_item) if stop and stop[0] == "full" else None
        if via:
            row.update(verdict="design", by="upstream share", number=None, binding=None,
                       via=via, chain=chain, stop=stop[0])
            return row
        named = _named(ctx, stop or ("none", (last, "")), out_item)
        row.update(verdict=named["verdict"], by="output stops", number=None,
                   binding=named["binding"], stop=named["stop"], reason=named["reason"],
                   chain=chain, note="its consumers stand because their output has nowhere "
                   "to go; the binding is where that output stops")
        return row
    other = _other_input(ctx, row)
    if other:
        row.update(verdict="router", by="held by another input", number=None, binding=None,
                   upstream=[list(u) for u in other], taken=_taken(ctx, other),
                   note="its consumer waits on another input, so it takes none of this one")
        return row
    # nothing binds on the way in: where the item is (the lane graph walked up from each short
    # consumer); a connector at capacity is the first choice among them
    stops = []
    for k in row["short"]:
        st = _origin(ctx, k, item)
        if st is not None:
            stops.append(st)
    order = {"full": 0, "taken": 1, "driver": 2, "start": 3, "none": 4}
    stops.sort(key=lambda t: (order.get(t[0], 9), str(t[1])))
    stop = stops[0] if stops else ("none", (row["short"][0], "") if row["short"] else None)
    if stop[1] is None or stop[1] not in ctx.rr.lg.nodes:
        row.update(verdict="router", by="nothing at capacity", number=None, binding=None,
                   note="no connector into it is full and the lane graph holds no end of it")
        return row
    via = _share(ctx, row, stop, item) if stop[0] == "taken" else None
    if via:
        row.update(verdict="design", by="upstream share", number=None, binding=None, via=via,
                   stop=stop[0])
        return row
    named = _named(ctx, stop, item)
    by = {"full": "full of other items", "taken": "taken upstream", "start": "no feed",
          "driver": "driver short", "none": "no way in"}[stop[0]]
    row.update(verdict=named["verdict"], by=by, binding=named["binding"], stop=named["stop"],
               reason=named["reason"],
               number=named["binding"]["carries"] if stop[0] == "full" else None)
    return row


def _resolve(rows, among=None):
    """A row starved upstream takes the verdict of the upstream row it names, when that row is
    here (a design bound upstream is a design bound here). ``among``: the rows it may name
    (default: ``rows`` themselves)."""
    by = {(r["net"], r["item"]): r for r in (rows if among is None else among)}
    for _ in range(4):
        for r in rows:
            _same_element(r, by)
            if r.get("by") not in ("upstream", "output backs up", "held by another input") or \
                    r.get("via"):
                continue
            for u in r.get("upstream", ()):
                if tuple(u) in {tuple(t) for t in r.get("taken", ())}:
                    r["verdict"], r["by"] = "design", "upstream share"
                    r["via"] = (f"{u[0]}:{u[1]} reaches its consumers in full, but those ahead "
                                "run above nominal and take this driver's share")
                    break
                up = by.get(tuple(u))
                if up is None or up is r or (up.get("by") in (
                        "upstream", "output backs up", "held by another input")
                        and not up.get("via")):
                    continue
                r["verdict"] = up["verdict"]
                r["via"] = f"{u[0]}:{u[1]} ({up['verdict']}-bound by {up['by']})"
                if up.get("binding"):
                    r["binding"] = up["binding"]
                break


#: what a row bound by one of the route's own elements is ``by``
_ELEMENT = ("hand", "lane", "splitter", "belt")


def _same_element(r, by):
    """A row that stops at a connector at capacity which is another row's own binding follows
    that row (the finish, target 2). "output stops" (its consumers' output has nowhere to go
    past the connector) becomes "output backs up", and "full of other items" (the first full
    connector upstream of a consumer short of this item holds another net's) "upstream": both
    name the row whose net laid the connector and whose item it holds, where that row is bound
    by an element of its own. One hand at capacity is then one root, not one for every net
    that waits behind it (red-chain: the three hands between a cable and a circuit assembler
    were the root of five rows)."""
    if r.get("by") not in ("output stops", "full of other items") or r.get("stop") != "full" \
            or r.get("verdict") != "router":
        return
    b = r.get("binding") or {}
    key = str(b.get("key") or "")
    if not key.startswith("~") or "/" not in key:
        return
    owner = key[1:].rsplit("/", 1)[0].split("|")
    for item in b.get("holds") or ():
        for n in owner:
            up = by.get((n, item))
            if up is None or up is r or up.get("by") not in _ELEMENT or not up.get("binding"):
                continue
            r["was"] = r["by"]
            r["by"] = "output backs up" if r["by"] == "output stops" else "upstream"
            r["verdict"], r["binding"], r["number"] = up["verdict"], up["binding"], None
            r["via"] = f"{n}:{item} ({up['verdict']}-bound by {up['by']})"
            r.pop("reason", None)
            return


# -- the unit judge -------------------------------------------------------------------------------
class CutEl(NamedTuple):
    """One element of a cut: ``node`` its lane-graph id ((key, lane); (key, "") for a hand, a
    whole belt or a port), ``kind`` hand | lane | splitter | belt | machine, ``tile``, what the
    design asks of it and what it carries (items/s); ``why`` it is named (at capacity, the
    classifier's reason, max-flow cut) and whose it is (router | design)."""
    node: tuple
    kind: str
    tile: tuple
    asked: float
    carries: float
    why: str = ""
    own: str = "router"

    @property
    def ratio(self):
        return INF if not self.carries else self.asked / self.carries


@dataclass
class Short:
    """One shortfall of a unit: a net's item that gets less than the design asks.
    ``reason``: design (a bound under the ask, or an element the design laid), router (an
    element the router laid, or nothing it laid at all), accepted (the ladder's: the setting
    that would fix it is ``accept``). ``by``: the bound or the kind of element. ``element``: the
    ``CutEl`` that binds, ``at`` its tile. ``rung`` and ``would`` are the ladder's to fill (the
    rung it gave up at; what a setting that is off would do)."""
    net: str
    item: str
    asked: float
    got: float
    reason: str
    by: str
    element: CutEl = None
    at: tuple = None
    rung: int = None
    would: str = None
    follows: bool = False         # it follows from another row (``via``): no root of its own
    via: str = None
    unit: str = ""                # the innermost sealed unit of the net
    port: str = None              # a boundary row: the unit's out-port that gets too little
    row: dict = None              # the row as ``analyse`` gives it (``line(row)`` is its text)
    #: the finish, W13 (``fkcore.ladder.climb``): why the climb stopped at this row, in words
    #: (what each rung tried and what the judge said of it); None: no climb looked at it
    why: str = None

    @property
    def text(self):
        return line(self.row)

    @property
    def stop(self):
        """The ladder's words for the row (``reason``, ``rung``, ``would``, ``why``), or ""
        where no climb looked at it."""
        if self.why is None and self.rung is None and self.would is None:
            return ""
        head = {"design": "design", "accepted": "accepted", "router": "router"}[self.reason]
        if self.would:
            # the ladder's words name the rung: "design: rung 5 (width) is off"
            head += f": {self.would}"
        elif self.rung is not None:
            head += (" at" if self.reason != "router" else ": gave up at") + f" rung {self.rung}"
        return head + (f": {self.why}" if self.why else "")

    def stopped(self):
        """The row with the ladder's fields (``ladder``: reason, rung, would, why; the verdict
        the reason where the climb changed it): what the bench and the tally count."""
        row = dict(self.row or {})
        if self.stop:
            row["ladder"] = {"reason": self.reason, "rung": self.rung, "would": self.would,
                             "why": self.why, "text": self.stop}
        return row


class Bounds(dict):
    """{source, sink, corridor}: the most of a net's ask any route could deliver, items/s (INF:
    no bound). ``raw`` the bounds' own numbers and ``why`` their words (a consumer's hands bound
    that consumer's ask, ``sink_of``), ``asked`` the ask, ``binding`` the lowest bound's name
    when it is under the ask, else None."""
    asked = 0.0
    item = None
    raw = None
    why = None
    binding = None


def unit_of(flat, net):
    """The innermost sealed unit a net is inside, "" for none (``route._unit``)."""
    parts = net.split("|")[0].split("+")[0].split("/")[:-1]
    best = ""
    for i in range(1, len(parts) + 1):
        pre = "/".join(parts[:i])
        if pre in flat.sealed:
            best = pre
    return best


def _tile(pos):
    return (int(math.floor(pos[0])), int(math.floor(pos[1]))) if pos else None


def _public(row):
    return {k: (round(v, 3) if isinstance(v, float) and v != INF else v)
            for k, v in row.items() if k != "consumers"}


class UnitJudge:
    """What ``judge_unit`` found. ``asks`` / ``got``: {(net, item): items/s} of every net of the
    unit with a consumer that is no port; ``ports``: {port key: {item: (way, asked, got)}} at
    the boundary; ``rr`` the solve (``routed.Routed``). ``rows`` and ``shorts`` classify on
    first use (the bounds and the walk are not paid for by a caller that only reads the rates);
    ``port_rows``: an out-port of the unit that gets too little, as rows of their own (the
    whole-layout judge has no such row: there the net beyond the port shows it)."""

    def __init__(self, flat, cat, rr, unit, nets, ctx, checks):
        self.flat, self.cat, self.rr, self.unit, self.nets = flat, cat, rr, unit, nets
        self.ctx, self.checks = ctx, checks
        self.asks, self.got, self.ports = {}, {}, {}
        self.secs = 0.0
        self._raw = self._edge = self._shorts = None

    # -- the cheap part -------------------------------------------------------------------------
    def short_nets(self):
        """[(net, item)] that get under what they ask (``SLACK``), no classification."""
        return [k for k, a in self.asks.items() if is_short(a, self.got[k])]

    def _port_short(self, key, item, asked, got):
        """An out-port of the boundary that gets too little. Against the ask table
        (``routed.table_rows``) a port is one consumer of its net, and the net is short only
        when its consumers together carry less than its total (SPEC A4; P1 has no split, so
        another consumer of the net may take what the port was owed)."""
        if not is_short(asked, got):
            return False
        if routed.table_rows(self.rr.model) is None:
            return True
        mine = [n for n in (self.nets or self.flat.nets)
                if (key, item) in self.flat.nets[n].consumers and (n, item) in self.asks]
        return not mine or any(is_short(self.asks[(n, item)], self.got[(n, item)])
                               for n in mine)

    @property
    def met(self):
        return not self.short_nets() and not any(
            way == "out" and self._port_short(key, item, a, g)
            for key, items in self.ports.items() for item, (way, a, g) in items.items())

    # -- classified -----------------------------------------------------------------------------
    def _classify(self):
        if self._raw is not None:
            return
        ctx, flat, rr = self.ctx, self.flat, self.rr
        lane_nets = {}
        for c in self.checks:
            if c.code == "WRONG-LANE":
                m = re.search(r"net (\S+)$", str(c.where))
                if m:
                    lane_nets.setdefault(m.group(1), c.msg[:140])
        raw = short_rows(flat, rr, self.checks, self.cat, self.nets)
        for row in raw:
            classify(ctx, row, lane_nets)
        _resolve(raw)
        edge = []
        for key, items in self.ports.items():
            for item, (way, asked, got) in items.items():
                if way != "out" or not self._port_short(key, item, asked, got):
                    continue
                net = next((n for n in (self.nets or flat.nets)
                            if (key, item) in flat.nets[n].consumers), None)
                if net is None:
                    continue
                edge.append({"net": net, "item": item, "basis": "boundary", "asked": asked,
                             "got": got, "consumers": [(key, asked, got)], "short": [key],
                             "port": key})
        for row in edge:
            classify(ctx, row, lane_nets)
        _resolve(edge, raw + edge)
        self._raw, self._edge = raw, edge

    @property
    def rows(self):
        """The unit's shortfalls as ``analyse`` gives them (dicts; ``line`` is their text)."""
        self._classify()
        return [_public(r) for r in self._raw]

    @property
    def port_rows(self):
        self._classify()
        return [_public(r) for r in self._edge]

    @property
    def shorts(self):
        """[Short] of the unit: its rows, then its boundary rows."""
        if self._shorts is None:
            self._classify()
            self._shorts = [self._short(r) for r in self._raw + self._edge]
        return self._shorts

    def short(self, net):
        return [s for s in self.shorts if s.net == net]

    def roots(self):
        """The shorts that follow from no other row, the worst (got over asked) first."""
        out = [s for s in self.shorts if not s.follows and not s.via]
        return sorted(out, key=lambda s: (s.got / s.asked if s.asked not in (0, INF) else 0.0,
                                          s.net, s.item))

    def _short(self, row):
        b = row.get("binding")
        el = None
        if b:
            nid = (b["key"], b["lane"])
            el = CutEl(nid, b["kind"], _tile(b.get("pos")), b["required"], b["carries"],
                       row.get("reason") or row.get("by") or "",
                       "router" if b["key"].startswith("~") else "design")
        return Short(row["net"], row["item"], row["asked"], row["got"], row["verdict"],
                     row["by"], el, el.tile if el else None, None, None,
                     follows(row), row.get("via"),
                     unit_of(self.flat, row["net"]) if row["net"] in self.flat.nets else "",
                     row.get("port") if row["basis"] == "boundary" else None, _public(row))


def judge_unit(flat, lay, cat, ents=None, unit="", ctx=None, *, inner=False, bounds=None,
               margin=None, failed=None, name=None, rr=None, checks=None, model=None, hand=1,
               bulk_hand=1):
    """The flow judge over one unit (the module's doc) -> ``UnitJudge``.

    ``unit``: a sealed module's path, "" the top level, None the whole layout exactly as
    ``routed.solve(flat, lay, cat)`` (``analyse``). A unit is judged over its own entities: the
    sealed units inside it are left out, their ports part of its boundary (a nested unit's
    in-port takes what the design asks through it, its out-port brings it), so the judge costs
    what the unit itself holds. ``inner=True`` judges it with everything sealed inside it (unit
    "" is then every entity and no boundary: the whole layout's flows). ``ents``: entities
    laid over the layout's by key (the carriers of a route not written to ``lay`` yet).
    ``ctx``: the build's ``RouteCtx`` (kept on the judge for the ladder; the judge reads no
    setting from it: one judge for every setting). ``bounds``: the box the corridor bound cuts
    in (x0, y0, x1, y1); default the unit's frame, or the layout's frame and ``margin`` (4).
    ``failed``: {net: why} the router failed. ``rr`` / ``checks``: a solve and its report
    already made (the bench has them)."""
    t0 = time.perf_counter()
    if rr is None:
        if unit is None and ents is None:
            rr = routed.solve(flat, lay, cat, model, hand=hand, bulk_hand=bulk_hand)
        else:
            rr = routed.solve(flat, lay, cat, model, hand=hand, bulk_hand=bulk_hand,
                              unit=unit or "", ents=ents, inner=inner)
    if checks is None:
        _lines, checks = routed.report(rr, name)
    if bounds is None and unit:
        try:
            from . import route
            bounds = tuple(route.frame_shape_of(flat, lay, unit, cat).box)
        except Exception:                      # noqa: BLE001 - no frame: the entities' own box
            bounds = None
    cx = _Ctx(flat, rr.lay, cat, rr, bounds, 4 if margin is None else margin)
    cx.failed = dict(failed or {})
    if ctx is not None and hasattr(ctx, "ladder_of"):
        # the finish, W13: the hands bound counts the hands this build may lay (the router's
        # context: the hand the design pinned, the types its ladder turns off, the far row
        # off), not the catalog's best: a chest asked for more than its four tiles carry in
        # plain inserters is the design's row, not the router's
        from . import route
        allowed = ctx.ladder_of(unit or None).hands.allowed
        near, far = [0.0], [0.0]
        for n, r in route._hand_rates(cat, ctx=ctx).items():
            if allowed(n):
                (far if route._REACH.get(n, 1) == 2 else near).append(r)
        if max(near) > 0:
            cx.fast, cx.long = max(near), max(far)
    pre = tuple(c + "/" for c in (rr.skip or ()))
    nets = None if unit is None else [n for n in flat.nets if routed.in_unit(n, unit)
                                      and not (pre and n.startswith(pre))]
    j = UnitJudge(flat, cat, rr, unit, nets, cx, checks)
    j.route_ctx = ctx
    for key, items in (rr.ports or {}).items():
        nids = [(key, t) for t in ("", "L", "R") if (key, t) in rr.lg.nodes]
        for item, (way, asked) in items.items():
            table = rr.res.supplied if way == "in" else rr.res.delivered
            j.ports.setdefault(key, {})[item] = (
                way, asked, sum(table.get(n, {}).get(item, 0.0) for n in nids))
    for net in (flat.nets if nets is None else nets):
        for item in flat.nets[net].items:
            per = design_asks(flat, rr, net, item, cat)
            # a port of the boundary that takes the net's items is one of its consumers here,
            # asked what the design asks through it (a module's output net, a feed into a nested
            # unit): the net's rate is the same row the climb and the boundary row read
            rows = routed.table_rows(rr.model)
            if rows is None:
                per += [(k, a, g) for k, i in flat.nets[net].consumers if i == item
                        for way, a, g in [j.ports.get(k, {}).get(item, (None, INF, 0.0))]
                        if way == "out" and a != INF]
            else:
                # the port's row on this net is its ask here (a pair port's two nets each
                # have a row of their own for an item; one with no figure is owed no rate)
                scale = routed.table_scale(rr.model, net, item)
                for k, i in flat.nets[net].consumers:
                    way, _a, g = j.ports.get(k, {}).get(item, (None, INF, 0.0))
                    a = routed.table_port_ask(rr.model, flat, net, k, item)
                    if i == item and way == "out" and a is not None:
                        per.append((k, a * scale, min(g, a)))
            if per:
                j.asks[(net, item)] = sum(a for _k, a, _g in per)
                j.got[(net, item)] = sum(g for _k, _a, g in per)
    j.secs = time.perf_counter() - t0
    return j


def _raw_rows(judge, net, item=None):
    judge._classify()
    return [r for r in judge._raw + judge._edge
            if r["net"] == net and r["basis"] != "port" and (item is None or r["item"] == item)]


def cut(judge, net, item=None, flow=True):
    """The elements that bind short net ``net`` -> [CutEl], the first the one to act on.

    1. The judge's connectors at capacity on the way into the net's short consumers while the
       design asks more of them, worst ratio (asked over carries) first, and of several as bad
       (every lane tile of one full run) the one the net's row names; both lanes of one belt
       binding are one ``belt`` element.
    2. Where the classifier found the net's items stop (a row's ``binding``: a lane full of
       another net's items, a hand that takes them upstream, a carrier nothing feeds), when no
       connector of 1 is that element.
    3. ``flow``: when the net's own carriers cannot pass what is asked even with nothing else
       on them (``maxflow``, on lanes), the carriers on that cut, narrowest first. Max-flow
       only points at where a route could be widened: a splitter divides evenly and a
       side-load blocks a lane, so whether a change helps is the judge's to say.

    [] for a net that is not short, or is bound by the design alone."""
    ctx, rr = judge.ctx, judge.rr
    rows = _raw_rows(judge, net, item)
    out, seen = [], set()

    def add(el):
        if el.node not in seen:
            seen.add(el.node)
            out.append(el)

    binding = []
    for row in rows:
        for nid in _bindings(ctx, row):
            if nid not in binding:
                binding.append(nid)
    els = {}
    for nid in binding:
        node = rr.lg.nodes[nid]
        req, cap = rr.at(nid)
        kind = {"inserter": "hand"}.get(node.kind, node.kind)
        els[nid] = CutEl(nid, kind, _tile(_where(ctx, nid)), req, cap, "at capacity",
                         "router" if nid[0].startswith("~") else "design")
    for nid in list(els):
        other = (nid[0], "R" if nid[1] == "L" else "L")
        if nid[1] == "L" and els[nid].kind == "lane" and other in els:
            a, b = els.pop(nid), els.pop(other)
            els[(nid[0], "")] = CutEl((nid[0], ""), "belt", a.tile, a.asked + b.asked,
                                      a.carries + b.carries, "at capacity", a.own)
            seen |= {nid, other}
    # of several as bad (every lane tile of one full run), the one the row itself names first
    named_ = {(r["binding"]["key"], r["binding"]["lane"]) for r in rows if r.get("binding")}
    for el in sorted(els.values(), key=lambda e: (-e.ratio, e.node not in named_, str(e.node))):
        add(el)
    for row in rows:
        b = row.get("binding")
        if b:
            add(CutEl((b["key"], b["lane"]), b["kind"], _tile(b.get("pos")), b["required"],
                      b["carries"], row.get("reason") or row.get("by") or "",
                      "router" if b["key"].startswith("~") else "design"))
    if flow and rows:
        for el in _flow_cut(judge, net, sum(_fin(r["asked"]) for r in rows)):
            add(el)
    return out


def _flow_cut(judge, net, asked):
    """The max-flow cut of ``net``'s carriers alone (``cut`` 3): [] when they pass ``asked``."""
    from . import fkp, maxflow
    flat, rr = judge.flat, judge.rr
    lay, g = rr.lay, rr.lg.graph
    supply, take = maxflow.rates_of(flat, net)
    ents = {}
    for k, e in lay.entities.items():
        tag = e.attrs.get("net")
        if tag and net in fkp.net_names(tag):
            ents[k] = e
    edges = getattr(flat, "_port_edges", None) or {}
    for table, driver in ((supply, True), (take, False)):
        for k in list(table):
            if k in lay.entities:
                ents[k] = lay.entities[k]
                continue
            rate = table.pop(k)
            pe = edges.get(k)
            if pe is None or k not in flat.ports:
                continue
            tile = pe.inside if routed.in_unit(net, flat.ports[k].scope) else pe.outside
            ek = g.at.get(tuple(tile))
            if ek in ents:                    # a port: the belt end at its edge stands for it
                table[ek] = INF if driver else rate
    if not supply or not take:
        return []
    fl = maxflow.solve(list(ents.values()), judge.cat, supply, take, demand=asked, lanes=True)
    if fl.value >= asked * SLACK - 1e-6:
        return []
    out = [CutEl((k, lane), kind, tile, asked, cap, "max-flow cut",
                 "router" if k.startswith("~") else "design")
           for k, lane, kind, tile, cap in fl.elements]
    return sorted(out, key=lambda e: (e.carries, str(e.node)))


def bounds(judge, net, item=None):
    """The three bounds of a net (the module's doc) -> ``Bounds``: per bound the most of the
    net's ask any route could deliver (a bound that is not binding may read higher than the
    ask, or INF; the corridor is only cut as far as the ask needs). Of a net with several
    items, the item bound the tightest. A net that is not short is bounded as if every one of
    its consumers were."""
    judge._classify()
    ctx, flat = judge.ctx, judge.flat
    rows = [dict(r) for r in _raw_rows(judge, net, item) if r["basis"] != "boundary"]
    if not rows and net in flat.nets:
        for it in flat.nets[net].items:
            if item is not None and it != item:
                continue
            per = design_asks(flat, judge.rr, net, it, judge.cat)
            if per:
                rows.append({"net": net, "item": it, "basis": "design",
                             "asked": sum(a for _k, a, _g in per),
                             "got": sum(g for _k, _a, g in per), "consumers": per,
                             "short": [k for k, _a, _g in per]})
    best = None
    for row in rows:
        _b, ratios = _bounds(ctx, row)
        low = min(ratios, key=lambda k: ratios[k])
        if best is None or ratios[low] < best[0]:
            best = (ratios[low], low, row, ratios)
    out = Bounds(source=INF, sink=INF, corridor=INF)
    if best is None:
        return out
    ratio, low, row, ratios = best
    asked = _fin(row["asked"])
    out.update({k: (INF if v == INF else v * asked) for k, v in ratios.items()})
    out.asked, out.item, out.raw, out.why = asked, row["item"], row["bounds"], row["why"]
    out.binding = low if ratio < SLACK else None
    return out


def analyse(flat, lay, cat, rr=None, checks=None, bounds=None, name=None, margin=4, failed=None):
    """-> [row] of every shortfall of a routed layout, classified (see the module's doc): the
    rows of ``judge_unit`` over the whole layout. ``failed``: {net: why} the router failed
    (``RouteResult.failed``); a short row of such a net says so."""
    return judge_unit(flat, lay, cat, None, None, bounds=bounds, margin=margin, failed=failed,
                      name=name, rr=rr, checks=checks).rows


# -- text -----------------------------------------------------------------------------------------
def _el_text(b):
    pos = f" @({b['pos'][0]:g},{b['pos'][1]:g})" if b.get("pos") else ""
    return f"{b['kind']} {b['key']}{'.' + b['lane'] if b['lane'] else ''}{pos}"


def _holds_text(b):
    h = b.get("holds")
    return " (holds " + ", ".join(f"{i} {x:g}" for i, x in h.items()) + ")" if h else ""


def named(row):
    """A row says what binds it: a bound with its number, an element with its tile, the row it
    follows, or a reason in words. The gate counts the router-bound roots that do not."""
    if row.get("binding") or row.get("reason") or row.get("via") or row.get("upstream"):
        return True
    return row.get("verdict") == "design" and (row.get("number") is not None
                                               or row.get("by") == "port")


def line(row):
    """One row as text."""
    what = f"{row['net']}:{row['item']}" if row["item"] else row["net"]
    head = f"{what} {row['got']:.2f}/{row['asked']:.2f}"
    if row["basis"] == "nominal":
        head += " (nominal)"
    if row["verdict"] == "design":
        if row["by"] == "designed carrier":
            b = row["binding"]
            tail = (f"design-bound: designed {b['kind']} {b['key']}{'.' + b['lane'] if b['lane'] else ''}"
                    f" carries {b['carries']:.2f}/s of {b['required']:.2f}")
        elif row["by"] == "port":
            tail = f"design-bound: port width {row['number']:.2f}/s"
        elif row.get("reason"):
            b = row.get("binding")
            tail = f"design-bound: {row['by']}: " + (
                f"designed {_el_text(b)} {row['reason']}" + _holds_text(b) if b else row["reason"])
            if row.get("chain"):
                tail += ": " + " -> ".join(row["chain"][:5]) + (" ..." if len(row["chain"]) > 5
                                                                else "")
        elif row["by"] == "upstream" or row.get("number") is None:
            # starved upstream of a row that is design-bound (``_resolve``): no number of its own
            tail = f"design-bound: {row['by']}" + (f", via {row['via']}" if row.get("via") else "")
        else:
            tail = f"design-bound: {row['by']} {row['number']:.2f}/s ({row['why'][row['by']]})"
    else:
        b = row.get("binding")
        if row.get("reason") and b:
            tail = f"router-bound: {row['by']}: {_el_text(b)} {row['reason']}" + _holds_text(b)
        elif row.get("reason"):
            tail = f"router-bound: {row['by']}: {row['reason']}"
        elif b:
            pos = f" @({b['pos'][0]:g},{b['pos'][1]:g})" if b.get("pos") else ""
            el = f"{b['kind']} {b['key']}{'.' + b['lane'] if b['lane'] else ''}{pos}"
            if row["by"] == "full of other items":
                tail = (f"router-bound: {el} full at {b['carries']:.2f}/s of "
                        + ", ".join(f"{i} {x:g}" for i, x in b["holds"].items()))
            elif row["by"] == "used up upstream":
                tail = (f"router-bound: used up upstream, last seen on {el} ("
                        + ", ".join(f"{i} {x:g}" for i, x in b["holds"].items()) + ")")
            else:
                tail = (f"router-bound: {el} carries {b['carries']:.2f}/s of "
                        f"{b['required']:.2f} required")
        else:
            tail = f"router-bound: {row['by']}"
        if row.get("chain"):
            tail += ": " + " -> ".join(row["chain"][:5]) + (" ..." if len(row["chain"]) > 5
                                                            else "")
        if row.get("via"):
            tail += f" via {row['via']}"
        elif row.get("upstream"):
            tail += " (" + ", ".join(f"{n}:{i}" for n, i in row["upstream"]) + ")"
    if row.get("bounds") and row["basis"] != "port":
        bd = row["bounds"]
        cor = bd["corridor"]
        cw = row["why"]["corridor"]
        cor = ("n/a" if cw.startswith("n/a") else "adjacent" if cw.startswith("next") else
               "inf") if cor is None else (f">={cor:.1f}" if row.get("corridor_full") else
                                         f"{cor:.1f}")
        tail += (f"; bounds source {_fmt(bd['source'] if bd['source'] is not None else INF)}, "
                 f"sink {_fmt(bd['sink'] if bd['sink'] is not None else INF)}"
                 + (f" (of {row['sink_of']:.2f})" if bd["sink"] is not None else "")
                 + f", corridor {cor}")
    if row.get("ladder"):
        tail += f"; ladder: {row['ladder']['text']}"
    return f"{head}  {tail}"


def laddered(rows, shorts):
    """``rows`` (``analyse``'s) with the ladder's words on each row a climb stopped at
    (``shorts``: ``route.Routed.shorts``, by net and item): ``row["ladder"]`` = {reason, rung,
    would, why, text}. The verdict stays the judge's; ``headline`` counts a root by the
    ladder's reason where there is one."""
    by = {(s.net, s.item): s for s in shorts or ()}
    out = []
    for r in rows:
        s = by.get((r.get("net"), r.get("item"))) if "error" not in r else None
        if s is not None and not follows(r) and not s.follows and not s.via \
                and (s.stop or s.reason != r["verdict"]):
            # no climb, and the router's judge (under the build's settings: a pinned hand)
            # read the row otherwise than this one: the router's reason, with its row
            text = s.stop or f"{s.reason}: {line(s.row).split('  ', 1)[-1].split('; bounds')[0]}"
            r = dict(r, ladder={"reason": s.reason, "rung": s.rung, "would": s.would,
                                "why": s.why, "text": text})
        out.append(r)
    return out


def reason_of(row):
    """A row's reason: the ladder's where a climb stopped at it (design, accepted, router),
    else the judge's verdict."""
    return (row.get("ladder") or {}).get("reason") or row.get("verdict")


#: a row that follows from another row (a chain behind a root shortfall), counted apart
FOLLOW = ("upstream", "upstream share", "output backs up", "held by another input")


def follows(row):
    return row.get("by") in FOLLOW


def headline(groups):
    """Over [rows] per job: {full, of, design, router, design_follow, router_follow}: the jobs
    at full rate, and the root shortfalls (a bound, or the element at capacity) apart from the
    rows that only follow from another (a chain starved or backed up behind a root)."""
    out = {"full": sum(1 for rows in groups if not rows), "of": len(groups), "design": 0,
           "router": 0, "design_follow": 0, "router_follow": 0, "unnamed": 0, "accepted": 0,
           "stopped": 0}
    for rows in groups:
        for r in rows:
            if follows(r):
                out[r["verdict"] + "_follow"] += 1
                continue
            why = reason_of(r)                    # the ladder's reason where a climb stopped
            out[why] += 1
            if why == "router" and r.get("ladder"):
                out["stopped"] += 1               # a router root with the ladder's line
            if why == "router" and not named(r):
                out["unnamed"] += 1               # a router-bound root that names nothing
    return out


def headline_text(h, what="jobs"):
    return (f"{h['full']}/{h['of']} {what} at full rate; root shortfalls: {h['design']} "
            f"design-bound, {h['router']} router-bound; following from them: "
            f"{h['design_follow']} design, {h['router_follow']} router; router-bound roots "
            f"that name no element: {h.get('unnamed', 0)}"
            + (f"; accepted: {h['accepted']}" if h.get("accepted") else "")
            + (f"; router-bound roots with the ladder's line: {h['stopped']}"
               if h.get("stopped") else ""))
