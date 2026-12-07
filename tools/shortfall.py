"""shortfall: is a rate shortfall the design's or the router's? (5.0, the bench's ``--short``).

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
the item is not on). Pure, stdlib only, read-only on what it is given.
"""
from __future__ import annotations

import math
import re
from collections import deque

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
        from fkcore import lanes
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

    # -- tiles ----------------------------------------------------------------------------------
    def inside(self, t):
        x0, y0, x1, y1 = self.box
        return x0 <= t[0] < x1 and y0 <= t[1] < y1

    def free(self, t):
        if not self.inside(t):
            return False
        k = self.g.at.get(t)
        return k is None or k.startswith("~")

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
    def hands(self, key, side):
        """(items/s every hand that could reach ``key`` could move, why): ``side`` "in" for a
        consumer, "out" for a driver."""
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
        r1, r2 = self.rings(fp)
        f1 = sum(1 for t in r1 if self.free(t))
        f2 = sum(1 for t in r2 if self.free(t))
        total = designed + f1 * self.fast + f2 * self.long
        why = f"{f1} tiles x {self.fast:.2f} + {f2} long x {self.long:.2f}" + (
            f" + {own} designed hands {designed:.2f}" if own else "")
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
    from fkcore import lanes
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
    from fkcore import routed
    if cat is not None and cat.is_fluid(item):
        return []                            # pipes: the flow judge does not model them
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


def short_rows(flat, rr, checks, cat=None):
    """[row] the judge reports short: a net's item whose consumers (a port's left out: judged on
    its own) get under ``SLACK`` of what they ask as routed, or a net a too-thin check names whose
    consumers get under their nominal; and every port a too-thin check names."""
    from fkcore import routed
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
        asked = sum(a for _k, a, _g in per)
        got = sum(g for _k, _a, g in per)
        short = short_of(flat, per)
        if not short:
            return
        seen.add((net, item))
        rows.append({"net": net, "item": item, "basis": basis, "asked": asked, "got": got,
                     "consumers": per, "short": short})

    for net in flat.nets:
        for item in flat.nets[net].items:
            add(net, item, "design")
    for c in checks:
        if c.code != "too-thin":
            continue
        subj = str(c.where)
        if " port " in f" {subj}" and "net " not in subj:
            m = re.search(r"port (\S+)$", subj)
            asked = re.search(r"([\d.]+)/s asked", c.msg)
            carries = re.search(r"carries ([\d.]+)/s", c.msg)
            rows.append({"net": f"port {m.group(1) if m else subj}", "item": "", "basis": "port",
                         "asked": float(asked.group(1)) if asked else 0.0,
                         "got": float(carries.group(1)) if carries else 0.0, "consumers": [],
                         "short": [], "port": c.msg})
            continue
        m = re.search(r"net (\S+)$", subj)
        net = m.group(1) if m else None
        if net in flat.nets:
            for item in flat.nets[net].items:
                if (net, item) not in seen:
                    add(net, item, "nominal")
    return rows


# -- one row --------------------------------------------------------------------------------------
def _source(ctx, net, item):
    flat, rr = ctx.flat, ctx.rr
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
    if st is not None and st.delivered != INF and st.delivered < total:
        total, why = st.delivered, "V1's rate model delivers it (no carriers)"
    return total, why or "no driver"


def _binding(ctx, row):
    """The connector at capacity on the way into the row's short consumers: (node id, ratio)."""
    rr, item = ctx.rr, row["item"]
    lg = rr.lg
    best = None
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
                if carries and rr.binds(u) and rr.asked(u) < 1e9:
                    key = (rr.ratio(u), str(u))
                    if best is None or key > best[0]:
                        best = (key, u)
    return best[1] if best else None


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


def _backs_up(ctx, row):
    """The short consumers stand with their output backed up: [machine key (limit), ...] down
    the chain to the first machine held by something else (an input it lacks), or []."""
    flat, rr = ctx.flat, ctx.rr
    for k in row["short"]:
        if (k, "") not in rr.machines:
            continue
        lim = rr.res.limits((k, ""))
        if not any(side == "out" for side, _i in lim) or ("in", row["item"]) in lim:
            continue
        chain, cur, seen, ends = [], k, {k}, []
        while len(chain) < 12:
            lim = rr.res.limits((cur, ""))
            chain.append(f"{cur} ({', '.join(f'{s} {i}' for s, i in lim) or 'free'})")
            outs = [i for side, i in lim if side == "out"]
            if not outs:
                for side, i in lim:            # the end: held by an input it lacks
                    if side == "in":
                        ends += _feeds(ctx, cur, i)
                break
            nxt = None
            for n in flat._out_hold.get((cur, outs[0]), ()):
                for c, it in flat.nets[n].consumers:
                    if it == outs[0] and c not in seen and (c, "") in rr.machines:
                        nxt = c
                        break
                if nxt:
                    break
            if nxt is None:
                chain.append(f"(no machine takes {outs[0]})")
                break
            seen.add(nxt)
            cur = nxt
        return chain, ends
    return [], []


def _trace(ctx, row):
    """Nothing binds: (the nearest full connector on the way into a short consumer, the
    nearest one upstream that still carries the item), either None."""
    rr, item, lg = ctx.rr, row["item"], ctx.rr.lg
    full = seen = None
    for k in row["short"]:
        start = (k, "")
        dist, q = {start: 0}, deque([start])
        while q:
            v = q.popleft()
            for e in lg.inn.get(v, ()):
                u = e.src
                if u in dist or lg.nodes[u].kind == "machine":
                    continue
                dist[u] = dist[v] + 1
                q.append(u)
                if full is None and rr.res.load(u) >= 1 - 1e-6 and \
                        rr.res.cap.get(u, INF) not in (0, INF):
                    full = u
                if seen is None and rr.res.flow.get(u, {}).get(item, 0.0) > 1e-6:
                    seen = u
        if full is not None:
            break
    return full, seen


def _holds(ctx, nid):
    flow = ctx.rr.res.flow.get(nid, {})
    return {i: round(x, 2) for i, x in sorted(flow.items(), key=lambda kv: -kv[1]) if x > 1e-6}


def _where(ctx, nid):
    n = ctx.g.nodes.get(nid[0])
    return [round(n.x, 1), round(n.y, 1)] if n is not None else None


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
    def fin(a):
        return 1e-3 if a == INF else a
    asked = fin(row["asked"])
    cons = [(k, fin(a), g) for k, a, g in row.get("consumers", ())]
    if row["basis"] == "port":
        row.update(bounds={"port": row["got"]}, verdict="design", by="port",
                   number=row["got"], binding=None,
                   note="a sealed module's port asked past its declared width")
        return row
    net, item = row["net"], row["item"]
    src, src_why = _source(ctx, net, item)
    # sink: the short consumers each, then the drivers together against the whole ask
    sink, sink_why, worst, sink_of = INF, "", INF, asked
    for k, a, _g in cons:
        if k not in row["short"] or a <= 1e-9:
            continue
        h, why = ctx.hands(k, "in")
        if h / a < worst:                    # the tightest short consumer, against its own ask
            worst, sink, sink_of = h / a, h, a
            sink_why = f"consumer {k} asks {a:.2f}: {why}"
    drv = 0.0
    for k, i in ctx.flat.nets[net].drivers:
        if i != item:
            continue
        h, _why = ctx.hands(k, "out")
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
    # each bound against what it bounds: the source and the drivers' hands the whole ask, a
    # consumer's hands its own ask, the corridor what the short consumers ask
    ratios = {"source": src / max(asked, 1e-9), "sink": worst,
              "corridor": INF if cor_full else corridor / max(want, 1e-9)}
    low = min(ratios, key=lambda k: ratios[k])
    if ratios[low] < SLACK:
        row.update(verdict="design", by=low, number=round(bounds[low], 3), binding=None)
        return row
    nid = _binding(ctx, row)
    if nid is not None:
        el = _element(ctx, nid)
        if not nid[0].startswith("~"):
            row.update(verdict="design", by="designed carrier", number=el["carries"],
                       binding=el)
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
    chain, ends = _backs_up(ctx, row)
    if chain:
        row.update(verdict="router", by="output backs up", number=None, binding=None,
                   chain=chain, upstream=[list(u) for u in ends], taken=_taken(ctx, ends),
                   note="its consumers stand because their output has nowhere to go; the end "
                   "of the chain is the last machine named")
        return row
    other = _other_input(ctx, row)
    if other:
        row.update(verdict="router", by="held by another input", number=None, binding=None,
                   upstream=[list(u) for u in other], taken=_taken(ctx, other),
                   note="its consumer waits on another input, so it takes none of this one")
        return row
    full, seen = _trace(ctx, row)
    if full is not None:
        el = _element(ctx, full)
        el["holds"] = _holds(ctx, full)
        row.update(verdict="router", by="full of other items", number=el["carries"],
                   binding=el, note="a connector on the way in runs full of items the "
                   "design asks less of there; the item does not get on")
        return row
    if seen is not None:
        el = _element(ctx, seen)
        el["holds"] = _holds(ctx, seen)
        row.update(verdict="router", by="used up upstream", number=None, binding=el,
                   note="nothing on the way in is full: the item is taken before it gets "
                        "here; the binding is where it was last seen")
        return row
    row.update(verdict="router", by="nothing at capacity", number=None, binding=None,
               note="no connector into it is full: the flow goes elsewhere (a split, a lane "
                    "the item is not on) or does not reach it")
    return row


def _resolve(rows):
    """A row starved upstream takes the verdict of the upstream row it names, when that row is
    here (a design bound upstream is a design bound here)."""
    by = {(r["net"], r["item"]): r for r in rows}
    for _ in range(4):
        for r in rows:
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


def analyse(flat, lay, cat, rr=None, checks=None, bounds=None, name=None, margin=4):
    """-> [row] of every shortfall of a routed layout, classified (see the module's doc)."""
    from fkcore import routed
    if rr is None:
        rr = routed.solve(flat, lay, cat)
    if checks is None:
        _lines, checks = routed.report(rr, name)
    ctx = _Ctx(flat, lay, cat, rr, bounds, margin)
    lane_nets = {}
    for c in checks:
        if c.code == "WRONG-LANE":
            m = re.search(r"net (\S+)$", str(c.where))
            if m:
                lane_nets.setdefault(m.group(1), c.msg[:140])
    rows = short_rows(flat, rr, checks, cat)
    for row in rows:
        classify(ctx, row, lane_nets)
    _resolve(rows)
    out = []
    for r in rows:
        out.append({k: (round(v, 3) if isinstance(v, float) and v != INF else v)
                    for k, v in r.items() if k != "consumers"})
    return out


# -- text -----------------------------------------------------------------------------------------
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
        elif row["by"] == "upstream" or row.get("number") is None:
            # starved upstream of a row that is design-bound (``_resolve``): no number of its own
            tail = f"design-bound: {row['by']}" + (f", via {row['via']}" if row.get("via") else "")
        else:
            tail = f"design-bound: {row['by']} {row['number']:.2f}/s ({row['why'][row['by']]})"
    else:
        b = row.get("binding")
        if b:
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
    return f"{head}  {tail}"


#: a row that follows from another row (a chain behind a root shortfall), counted apart
FOLLOW = ("upstream", "upstream share", "output backs up", "held by another input")


def follows(row):
    return row.get("by") in FOLLOW


def headline(groups):
    """Over [rows] per job: {full, of, design, router, design_follow, router_follow}: the jobs
    at full rate, and the root shortfalls (a bound, or the element at capacity) apart from the
    rows that only follow from another (a chain starved or backed up behind a root)."""
    out = {"full": sum(1 for rows in groups if not rows), "of": len(groups), "design": 0,
           "router": 0, "design_follow": 0, "router_follow": 0}
    for rows in groups:
        for r in rows:
            out[r["verdict"] + ("_follow" if follows(r) else "")] += 1
    return out


def headline_text(h, what="jobs"):
    return (f"{h['full']}/{h['of']} {what} at full rate; root shortfalls: {h['design']} "
            f"design-bound, {h['router']} router-bound; following from them: "
            f"{h['design_follow']} design, {h['router_follow']} router")
