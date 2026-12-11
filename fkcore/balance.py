"""fkcore.balance: how a net's items spread over its consumers' belts, and the Balancer piece
(4.0.35, Rory 2026-11-25: "belt balanced or belt connected vs lane balanced").

**The modes.** A net may ask, after its ``width`` and ``lane`` words (``fkcore.lang``)::

    net ore width 8 reach lane: ...      # every driver's items reach both lanes of every consumer
    net ore width 8 balance: ...         # = balance belt
    net ore width 8 balance lane: ...

- ``reach belt``: every driver reaches every consumer. This is what a plain net asks already; on
  a wide net (``width`` above 2) it turns the relaxed reach of a ribbon (``connect.Dealt``) back
  into all of it.
- ``reach lane``: every driver's items reach both lanes of every consumer's belt. Splitters keep
  left on left, so this needs a side-load somewhere (a mixer).
- ``balance belt``: each driver's items reach every consumer's belt in the same share.
- ``balance lane``: the same, per lane: each lane of every consumer's belt gets the same share.

Inserters take from both lanes, so belt balance covers most uses; a row of them drains the near
lane first, which is what the lane modes are for (Rory).

**The judge** (:func:`spread`) follows one unit of a driver's items through the lane graph
(``fkcore.lanes``) the way the balancer judge does (assessment-20261125\\balancers): an inserter or
a drill puts it where it drops, a lane hands it on along its belt (side-loads onto the near lane,
as the game does), and a splitter halves each lane over its two outputs (all of it to the
preferred output when it has one). Consumers do not take it off: a consumer's **feed** is the belt
its inserter picks from, and its share is what passes there, per lane. So two furnaces on one belt
have one share, and a furnace before a splitter sees all of a driver's items while those after it
see half. This is the steady state with no back-pressure: a balancer's split. Loops (a balancer's
spare outputs fed back) are followed until what goes round is below ``EPS``.

:func:`checks` gives the check lines: ``unbalanced`` (a ``balance`` net whose shares differ) and
``one-lane`` (a ``reach lane`` or ``balance lane`` net where a driver's items reach only one lane of
some consumer's belt). Checks warn, never gate.

**The Balancer piece.** ``bal = Balancer<belts=4> @(x, y)`` is a Literal from a template the
router laid (``tools/make_balancers.py``, ``fkcore/data/balancers``): columns of splitters on
pairs of belts, a perfect shuffle between columns, each wire a net the router routed with its own
crossings (the omega network), and with ``mix`` a lane mixer on each output (a splitter whose two
outputs side-load one belt from opposite sides). Its belts come in on its west edge heading east,
``bal.i0`` the northmost, and leave on its east edge, ``bal.o0`` northmost; ``@(x, y, rot r)`` turns
it as any Literal. Parameters:

- ``belts=N``: 2, 4 or 8 (:data:`SIZES`);
- ``mix``: a lane mixer on each output, so ``balance lane`` holds;
- ``small``: log2(N) columns, the fewest that balance (each input's items reach every output in
  the same share). Without it, 2 log2(N) - 1 columns, which are throughput-unlimited as well: any
  k inputs can fill any k outputs (measured by max-flow over every pair of equal-size subsets);
- ``tier=yellow|red|blue|turbo``: its belts' tier (the template is yellow; a faster tier's
  undergrounds reach at least as far).

A wide net goes through one in its chain: ``net ore width 8 balance: drills -> bal -> furnaces``
is two nets, ``ore`` (the drills to ``bal.i0 .. bal.i3``) and ``ore@bal`` (``bal.o0 .. bal.o3``
to the furnaces), each a ribbon dealt as a wide net is, and the mode is judged from the drills to
the furnaces across the piece. Pure, stdlib only (the template maker is the tool).
"""
from __future__ import annotations

import math
import os
import tempfile
from collections import deque

__all__ = ["MODES", "SIZES", "spread", "feeds", "judge", "checks", "split_matrix", "maxflow",
           "unlimited", "template_path", "template_name", "BalancerError", "EPS"]

#: (mode, level) a net may ask for
MODES = (("reach", "belt"), ("reach", "lane"), ("balance", "belt"), ("balance", "lane"))
#: the Balancer piece's sizes (belts in = belts out)
SIZES = (2, 4, 8)
EPS = 1e-9
_TOL = 1e-6
_CARRY = ("straight", "turn", "tunnel", "side", "ug_side")
_TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "balancers")
_TIER_NAMES = {
    "yellow": ("transport-belt", "underground-belt", "splitter"),
    "red": ("fast-transport-belt", "fast-underground-belt", "fast-splitter"),
    "blue": ("express-transport-belt", "express-underground-belt", "express-splitter"),
    "turbo": ("turbo-transport-belt", "turbo-underground-belt", "turbo-splitter"),
}


class BalancerError(ValueError):
    pass


# -- the judge ------------------------------------------------------------------------------------
def _moves(lg, v):
    """[(dst, share)]: where a unit at node ``v`` goes on (not from a machine: a machine that is
    no driver takes what reaches it)."""
    n = lg.nodes[v]
    es = lg.out.get(v, ())
    if n.kind in ("lane", "splitter"):
        es = [e for e in es if e.via in _CARRY]
        if n.kind == "splitter" and any(e.first for e in es):
            es = [e for e in es if e.first]
    elif n.kind == "inserter":
        es = [e for e in es if e.via == "drop"]
    elif n.kind == "hold":
        es = [e for e in es if e.via == "pickup"]
    else:
        return []
    return [(e.dst, 1.0 / len(es)) for e in es]


def _order(lg):
    """{node: rank} in a topological order of the lane graph's strong components (Tarjan, by the
    moves of :func:`_moves`), and {node: component}; cached on the graph."""
    cached = getattr(lg, "_balance_order", None)
    if cached is not None:
        return cached
    index, low, comp, stack, on = {}, {}, {}, [], set()
    comps = []
    counter = [0]
    for root in lg.nodes:
        if root in index:
            continue
        work = [(root, iter(_moves(lg, root)))]
        index[root] = low[root] = counter[0]
        counter[0] += 1
        stack.append(root)
        on.add(root)
        while work:
            v, it = work[-1]
            nxt = next(it, None)
            if nxt is not None:
                w = nxt[0]
                if w not in index:
                    index[w] = low[w] = counter[0]
                    counter[0] += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(_moves(lg, w))))
                elif w in on:
                    low[v] = min(low[v], index[w])
                continue
            work.pop()
            if work:
                u = work[-1][0]
                low[u] = min(low[u], low[v])
            if low[v] == index[v]:
                members = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp[w] = len(comps)
                    members.append(w)
                    if w == v:
                        break
                comps.append(members)
    # Tarjan emits components in reverse topological order
    rank = {v: len(comps) - 1 - comp[v] for v in comp}
    lg._balance_order = (rank, comp)
    return lg._balance_order


def _starts(lg, key):
    """{node: share}: where a driver ``key``'s items first are: its own node's moves (a crafter's
    output inserters, a drill's drop), or both lanes of a belt end."""
    if (key, "") in lg.nodes:
        es = [e for e in lg.out.get((key, ""), ()) if e.via in ("pickup", "mine", "drop")]
        return {e.dst: 1.0 / len(es) for e in es} if es else {}
    lanes = [(key, s) for s in "LR" if (key, s) in lg.nodes]
    return {v: 1.0 / len(lanes) for v in lanes}


def spread(lg, key):
    """{node: what passes it} of one unit of driver ``key``'s items (module docstring)."""
    return _spread_from(lg, _starts(lg, key))


def feeds(lg, key):
    """[(belt key, {lane: node})] of a consumer: the belts its inserters pick from (one feed a
    belt), or its own lanes for a belt end; [(hold key, {"": node})] for a chest it picks from."""
    if (key, "") not in lg.nodes:
        lanes = {s: (key, s) for s in "LR" if (key, s) in lg.nodes}
        return [(key, lanes)] if lanes else []
    out, seen = [], set()
    for e in lg.inn.get((key, ""), ()):
        ins = lg.nodes.get(e.src)
        if ins is None or ins.kind != "inserter":
            continue
        for p in lg.inn.get(e.src, ()):
            if p.via != "pickup":
                continue
            src = lg.nodes[p.src]
            if src.kind in ("lane", "splitter"):
                if src.key not in seen:
                    seen.add(src.key)
                    out.append((src.key, {s: (src.key, s) for s in "LR"
                                          if (src.key, s) in lg.nodes}))
            elif src.kind == "hold" and src.key not in seen:
                seen.add(src.key)
                out.append((src.key, {"": p.src}))
    return out


def _head(lg, belt):
    """The first belt of the stretch ``belt`` is on: back along its belts while each has one belt
    behind it, that belt goes on to it alone, and nothing side-loads it (no splitter between).
    What passes one tile of a stretch passes every tile of it."""
    seen = {belt}
    while True:
        preds = {e.src[0] for s in "LR" for e in lg.inn.get((belt, s), ())
                 if e.via in _CARRY}
        if len(preds) != 1:
            return belt
        (prev,) = preds
        if prev in seen or lg.nodes.get((prev, "L"), lg.nodes.get((prev, "R"))) is None or \
                lg.nodes.get((prev, "L"), lg.nodes.get((prev, "R"))).kind != "lane":
            return belt
        succ = {e.dst[0] for s in "LR" for e in lg.out.get((prev, s), ()) if e.via in _CARRY}
        if succ != {belt}:
            return belt
        seen.add(prev)
        belt = prev


def judge(lg, drivers, consumers, mode="balance", level="belt"):
    """What each driver's items give each consumer, over the lane graph ``lg``:

    - ``rows``: {driver: {(consumer, feed belt): (left, right)}}, what passes the feed;
    - ``share``: {driver: {consumer: (left, right)}}: the feed's flow over the consumers that
      draw from its stretch of belt (two furnaces on one belt share what passes it);
    - ``uneven``: [(driver, low, high, consumers)] where a ``balance`` net's shares differ, low
      and high as (share, consumer, feed, lane or None, consumers on its stretch);
    - ``one_lane``: [(driver, consumer, feed, lane)] where a lane mode's driver reaches one lane
      of a feed only; ``none``: [(driver, consumer)] that get nothing."""
    fd = {c: feeds(lg, c) for c in consumers}
    heads, on = {}, {}
    for c, fs in fd.items():
        for belt, lanes in fs:
            h = heads.setdefault(belt, _head(lg, belt) if "" not in lanes else belt)
            on.setdefault(h, set()).add(c)
    rows, shares, uneven, one_lane, none = {}, {}, [], [], []
    for d in drivers:
        got = spread(lg, d)
        row, share = {}, {}
        for c, fs in fd.items():
            counted = set()
            for belt, lanes in fs:
                if "" in lanes:
                    left, right = got.get(lanes[""], 0.0), None
                else:
                    left = got.get(lanes.get("L"), 0.0)
                    right = got.get(lanes.get("R"), 0.0) if "R" in lanes else None
                row[(c, belt)] = (left, right)
                if heads[belt] in counted:
                    continue            # two inserters on one stretch draw the same items
                counted.add(heads[belt])
                n = len(on[heads[belt]])
                was = share.get(c, (0.0, None, belt, 0))
                share[c] = (was[0] + left / n,
                            None if right is None else (was[1] or 0.0) + right / n,
                            was[2], max(was[3], n))
        rows[d], shares[d] = row, share
        none += [(d, c) for c in consumers if c in share
                 and share[c][0] + (share[c][1] or 0.0) <= EPS]
        none += [(d, c) for c in consumers if c not in share]
        if level == "lane":
            told = set()
            for (c, belt), (left, right) in row.items():
                if right is not None and (left > EPS) != (right > EPS) and c not in told:
                    told.add(c)
                    one_lane.append((d, c, belt, "left" if left > EPS else "right"))
        if mode != "balance" or not share:
            continue
        if level == "lane":
            vals = [(v, c, belt, lane, n) for c, (lv, rv, belt, n) in share.items()
                    for lane, v in (("left", lv), ("right", rv)) if v is not None]
        else:
            vals = [(lv + (rv or 0.0), c, belt, None, n)
                    for c, (lv, rv, belt, n) in share.items()]
        vals.sort(key=lambda v: v[0])
        lo, hi = vals[0], vals[-1]
        if hi[0] - lo[0] > _TOL * max(1.0, hi[0]):
            uneven.append((d, lo, hi, len(vals)))
    return {"rows": rows, "share": shares, "uneven": uneven, "one_lane": one_lane,
            "none": none, "feeds": fd}


def _share(v):
    if v <= EPS:
        return "none"
    for q in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 64):
        p = round(v * q)                # scan: a share
        if p and abs(v - p / q) < 1e-6:
            return f"{p}/{q}" if q > 1 else "all"
    return f"{v:.3f}"


def _where(v):
    share, c, belt, lane, n = v
    text = f"{_share(share)} to {c} ({'its ' + lane + ' lane, ' if lane else ''}from {belt}"
    return text + (f", one of {n} on that belt)" if n > 1 else ")")


def checks(name, mode, level, drivers, consumers, lg, Check, show=4, reach=False):
    """Check lines of net ``name`` asking ``mode level`` (:data:`MODES`) on lane graph ``lg``.
    ``reach``: say which drivers reach no part of some consumer (``unreached``), where nothing
    else judges it (a wide net's ribbon reaches one belt's consumers; a chain, across its
    pieces)."""
    if mode == "reach" and level == "belt" and not reach:
        return []
    drivers = [d for d in drivers if (d, "") in lg.nodes or (d, "L") in lg.nodes]
    consumers = [c for c in consumers if (c, "") in lg.nodes or (c, "L") in lg.nodes]
    if not drivers or not consumers:
        return []
    r = judge(lg, drivers, consumers, mode, level)
    out = []
    if reach and r["none"]:
        shown = ", ".join(f"{d} -> {c}" for d, c in r["none"][:show])
        more = len(r["none"]) - show
        out.append(Check(
            "unreached", f"net {name}",
            f"{mode} {level} asks every driver's items at every consumer, and "
            f"{len(r['none'])} of {len(drivers) * len(consumers)} pairs get none: {shown}"
            + (f" ... {more} more" if more > 0 else "")
            + (". A wide net's ribbon deals its drivers out, one belt each: a Balancer piece in "
               "its chain joins every belt to every belt (drivers -> bal -> consumers)"
               if mode == "reach" else "")))
    if r["uneven"]:
        worst = sorted(r["uneven"], key=lambda u: u[1][0] / max(u[2][0], EPS))
        shown = []
        for d, lo, hi, n in worst[:show]:
            shown.append(f"{d}: {_where(lo)}, {_where(hi)}")
        more = len(worst) - show
        out.append(Check(
            "unbalanced", f"net {name}",
            f"balance {level} asks each driver's items to every consumer in one share (what "
            f"passes its {'lane' if level == 'lane' else 'belt'}, over the consumers drawing "
            f"from that stretch), and "
            f"{len(worst)} of {len(drivers)} drivers spread unevenly: " + "; ".join(shown)
            + (f" ... {more} more" if more > 0 else "")
            + ". A Balancer piece in its chain lays an even split (net " + name
            + " width N balance: drivers -> bal -> consumers, bal = Balancer<belts=N/2>)"))
    if r["one_lane"]:
        shown = [f"{d} -> {c} ({belt}): {s} lane only" for d, c, belt, s in r["one_lane"][:show]]
        more = len(r["one_lane"]) - show
        out.append(Check(
            "one-lane", f"net {name}",
            f"{mode} lane asks each driver's items on both lanes of every consumer's belt, and "
            f"{len(r['one_lane'])} driver-consumer pairs get one lane only: " + "; ".join(shown)
            + (f" ... {more} more" if more > 0 else "")
            + ". Splitters keep left on left: a lane mixer (a splitter whose two outputs "
              "side-load one belt from opposite sides; Balancer<..., mix>) puts both on both"))
    return out


# -- a balancer's own numbers (the template maker and the tests) ----------------------------------
def split_matrix(lg, ins, outs):
    """{(in belt, lane): {(out belt, lane): share}} of a balancer whose input belts are ``ins``."""
    res = {}
    for k in ins:
        for lane in "LR":
            if (k, lane) not in lg.nodes:
                continue
            got = _spread_from(lg, {(k, lane): 1.0})
            res[(k, lane)] = {(o, s): got.get((o, s), 0.0) for o in outs for s in "LR"}
    return res


def _spread_from(lg, start, limit=4000):
    """{node: what passes it} of the units at ``start`` ({node: share}), node by node in the
    order of :func:`_order`, so what merges is handed on once; inside a loop, round after round
    until what goes round is below ``EPS`` (a ring that never lets go stops after ``limit``
    visits a node)."""
    import heapq
    rank, _comp = _order(lg)
    pending = dict(start)
    heap = [(rank.get(v, 0), i, v) for i, v in enumerate(pending)]
    heapq.heapify(heap)
    tick, passed, visits = len(heap), {}, {}
    while heap:
        _r, _i, v = heapq.heappop(heap)
        m = pending.pop(v, 0.0)
        if m <= EPS:
            continue
        passed[v] = passed.get(v, 0.0) + m
        visits[v] = visits.get(v, 0) + 1
        if visits[v] > limit:
            continue
        for w, share in _moves(lg, v):
            add = m * share
            if add <= EPS:
                continue
            was = pending.get(w, 0.0)
            pending[w] = was + add
            if was <= EPS:
                tick += 1
                heapq.heappush(heap, (rank.get(w, 0), tick, w))
    return passed


def maxflow(lg, srcs, snks):
    """Max-flow from lane nodes ``srcs`` (each at its lane's capacity) to ``snks``, with node and
    edge capacities (Edmonds-Karp)."""
    cap, adj = {}, {}

    def link(u, v, c):
        if (u, v) not in cap:
            adj.setdefault(u, []).append(v)
            adj.setdefault(v, []).append(u)
            cap[(u, v)] = 0.0
            cap.setdefault((v, u), 0.0)
        cap[(u, v)] += c
    for nid, n in lg.nodes.items():
        if n.kind in ("lane", "splitter"):
            link((nid, 0), (nid, 1), n.cap)
    for e in lg.edges():
        if e.via in _CARRY and lg.nodes[e.src].kind in ("lane", "splitter"):
            link((e.src, 1), (e.dst, 0), e.cap)
    S, T = ("S",), ("T",)
    for v in srcs:
        link(S, (v, 0), lg.nodes[v].cap)
    for v in snks:
        link((v, 1), T, lg.nodes[v].cap)
    flow = 0.0
    while True:
        prev = {S: None}
        q = deque([S])
        while q and T not in prev:
            u = q.popleft()
            for w in adj.get(u, ()):
                if w not in prev and cap[(u, w)] > EPS:
                    prev[w] = u
                    q.append(w)
        if T not in prev:
            return flow
        f, w = math.inf, T
        while prev[w] is not None:
            f = min(f, cap[(prev[w], w)])
            w = prev[w]
        w = T
        while prev[w] is not None:
            cap[(prev[w], w)] -= f
            cap[(w, prev[w])] += f
            w = prev[w]
        flow += f


def unlimited(lg, ins, outs):
    """(throughput-unlimited?, [(S, T, flow, want)] short): for every pair of equal-size subsets
    of input and output belts, the max-flow is that many belts (a larger output set never
    carries less, so equal sizes are enough)."""
    import itertools
    short = []
    belt = {k: sum(lg.nodes[(k, s)].cap for s in "LR") for k in ins}
    for a in range(1, min(len(ins), len(outs)) + 1):
        for S in itertools.combinations(ins, a):
            want = sum(belt[k] for k in S)
            for T in itertools.combinations(outs, a):
                got = maxflow(lg, [(k, s) for k in S for s in "LR"],
                              [(k, s) for k in T for s in "LR"])
                if got < want - 1e-6:
                    short.append((S, T, got, want))
    return not short, short


# -- the Balancer piece ---------------------------------------------------------------------------
def template_name(n, mix=False, small=False):
    return f"b{n}{'-mix' if mix else ''}{'-small' if small and n > 2 else ''}.txt"


def template_path(n, mix=False, small=False, tier="yellow"):
    """The hand file of a Balancer piece (module docstring); a tier above yellow is the yellow
    template with its belts renamed, written once to a cache folder."""
    if n not in SIZES:
        raise BalancerError(f"belts={n}: a Balancer comes in {', '.join(map(str, SIZES))} belts")
    if tier not in _TIER_NAMES:
        raise BalancerError(f"tier={tier}: a Balancer's tier is {', '.join(_TIER_NAMES)}")
    path = os.path.join(_TEMPLATES, template_name(n, mix, small))
    if not os.path.exists(path):
        raise BalancerError(f"no template {os.path.basename(path)} in {_TEMPLATES} "
                            "(tools/make_balancers.py writes them)")
    if tier == "yellow":
        return path
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    names = dict(zip(_TIER_NAMES["yellow"], _TIER_NAMES[tier]))
    lines = []
    for line in text.splitlines():
        word, sep, rest = line.partition(" ")
        lines.append(names.get(word, word) + sep + rest)
    text = "\n".join(lines) + "\n"
    folder = os.path.join(tempfile.gettempdir(), "fk-balancers")
    os.makedirs(folder, exist_ok=True)
    out = os.path.join(folder, f"{tier}-{os.path.basename(path)}")
    old = None
    if os.path.exists(out):
        with open(out, encoding="utf-8") as fh:
            old = fh.read()
    if old != text:
        tmp = out + f".{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(text)
        os.replace(tmp, out)
    return out


def piece(params):
    """(n, mix, small, tier) of a Balancer instance's parameters, or BalancerError."""
    extra = sorted(set(params) - {"belts", "mix", "small", "tier", "duty", "dnp"})
    if extra:
        raise BalancerError(f"a Balancer takes belts=, mix, small and tier=, not "
                            f"{', '.join(extra)}")
    n = params.get("belts")
    if not isinstance(n, (int, float)) or n != int(n):
        raise BalancerError("a Balancer needs belts=N (2, 4 or 8): belts in, the same out")
    flag = lambda k: bool(params.get(k)) and params.get(k) not in (0, "no", "false")  # noqa: E731
    tier = str(params.get("tier", "yellow"))
    return int(n), flag("mix"), flag("small"), tier
