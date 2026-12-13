# carried: partial, from prototype/fkcore/balance.py
"""The part of fkcore.balance the router uses (partial carry; the rest is not carried)."""
from __future__ import annotations


EPS = 1e-9


_TOL = 1e-6


_CARRY = ("straight", "turn", "tunnel", "side", "ug_side")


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


