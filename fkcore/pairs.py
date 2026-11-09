"""fkcore.pairs: two nets that share a belt, laid as one pair (2.0, CORE-V2.md "The router in 2.0").

``lanes A | B`` (Rory, 2026-10-21: a net is one lane, so two nets can share a belt) puts A on the
left lane and B on the right of every belt they are on. ``fkcore.expand`` binds every consumer on
either net to the pair (``A|B``: one input belt of both lanes), so the router's job is to bring the
two nets together once and lay them on together from there. It lays the pair as one job, ``A|B``
(``merge``, from ``route.jobs``), as a lane goal (PLAN-LANES, 2.1.35): A on the left lane and B
on the right at every consumer, judged by the lane graph (``fkcore.lanes`` over
``fkcore.lanephys``'s rules), not by a construct.

Since PLAN-4.0 N3 the pair is **one lane-state job** (``lane_job`` -> ``fkcore.lanesearch``):
A and B are two nets of one job, each a tree whose moves (a stub, a side-load into the other
net's belt, a ride on its free lane, a drop onto it) have the effect ``fkcore.lanephys`` gives
them, routed in both orders; the first net's stem may be asked to pass a meet point (``Way``,
from ``joins``' ranking: the old join's root), and the cheapest result by the search's own
prices is laid. A wide net (``route._widen``) or a lane pin is the same job with one net. The
record is written from the lanes (``_laid``):

- **the trunk**: every belt holding a lane each, one lane only, or a stub's empty root
  (``~A|B/z*``) is ``~A|B/b*`` with ``net=A|B`` (a wide net's or a pin's by lane: ``X|X``,
  ``X|``, ``|X``); a tap inserter is the trunk's, ``net=A+B`` (it takes from both lanes what its
  machine accepts);
- **A and B**: a belt holding one net on both lanes is that net's own (``~A|B/lb*``,
  ``~A|B/rb*``), and so are its drop inserters.

So each net is one lane: at most 7.5/s on yellow, and the routed rates' ``too-thin`` says so where
a net brings more (a two-sided MinerRow's ore side-loaded onto one lane). Every carrier is keyed
under the pair, so a rebuild keeps or lays again the three parts together (``route --only
stale``: one signature). Whether the lanes come out right at every consumer is the lane graph's
call after the fact (``_lanes_hold``, the judge). A pair whose drivers are all single machines
and whose consumers are all single machines is laid as direct inserters where each fits, with no
belt and so no lanes at all. Pure, stdlib only.
"""
from __future__ import annotations


from . import fkp as fkpmod
from . import route as routemod
from . import steiner

__all__ = ["merge", "route", "route_lanes", "lane_job", "joins"]

_JOINS = 12          # root candidates ranked


def merge(flat, js):
    """Fold the jobs of every pair's two nets into the pair's own job, in place: A's and B's
    drivers, the pair's consumers, every anchor (one signature for the three parts)."""
    for key, (a, b) in flat.pairs.items():
        pair = js.pop(key, None) or routemod.NetJob(key)
        left = js.pop(a, None) or routemod.NetJob(a)
        right = js.pop(b, None) or routemod.NetJob(b)
        job = routemod.NetJob(key)
        for part in (left, right, pair):
            job.starts += part.starts
            job.sources += part.sources
            job.drops.update(part.drops)
            job.goals += part.goals
            job.taps += part.taps
            job.owners += part.owners
            job.anchors.update(part.anchors)
        job.parts = (left, right, pair)
        # 2.0.48: a pair that comes in paired (a stack cell's paired port drives the pair itself)
        # needs no driver of each lane's own
        missing = [] if pair.starts else [p.net for p in (left, right) if not p.drivers()]
        if missing:
            job.skip = (f"net {' and '.join(missing)} of the pair {key} has no driver role "
                        "placed")
        js[key] = job


def _step(t, h, k=1):
    return t[0] + routemod._DX[h] * k, t[1] + routemod._DY[h] * k


def _seeds(grid, job, side):
    """Where a part's walking distances start: its belt ends and the free tiles beside its
    machines (``side``: "drivers" or "consumers")."""
    if side == "drivers":
        return [[t] for t, _h in job.starts] + \
            [routemod._beside(grid, r) for _k, r in job.sources]
    return [[t] for t, _h in job.goals] + [routemod._beside(grid, r) for _k, r in job.taps]


def joins(grid, left, right, pair, ends=(), most=_JOINS):
    """[(H, h)] join candidates, best first: H and the tiles at its left (L), right (R), behind
    and ahead (F) free; ranked by the summed walking distance from every driver of A to L, of B to
    R, and from F to every consumer of the pair; a join within 2 tiles of an end of a part with
    several ends ranks last (as the router's hubs); picked 3 tiles apart."""
    da = [routemod._walk(grid, s) for s in _seeds(grid, left, "drivers") if s]
    db = [routemod._walk(grid, s) for s in _seeds(grid, right, "drivers") if s]
    dc = [routemod._walk(grid, s) for s in _seeds(grid, pair, "consumers") if s]
    # a lane pin's empty side (2.0.54) asks only that its tile be free, for the stub
    if (not da and left.drivers()) or (not db and right.drivers()) or not dc:
        return []
    ends = set(ends)
    rows = []
    for t in set.intersection(*(set(d) for d in dc)) - ends:
        if grid.blocked(t):
            continue
        for h in range(4):
            lt, rt = _step(t, (h + 3) % 4), _step(t, (h + 1) % 4)
            back, ahead = _step(t, (h + 2) % 4), _step(t, h)
            if any(grid.blocked(x) or x in ends for x in (lt, rt, back, ahead)):
                continue
            if any(lt not in d for d in da) or any(rt not in d for d in db) or \
                    any(ahead not in d for d in dc):
                continue
            a, b, c = [d[lt] for d in da], [d[rt] for d in db], [d[ahead] for d in dc]
            short = any(len(x) > 1 and min(x) < 3 for x in (a, b, c))
            rows.append((short, sum(a) + sum(b) + sum(c), t[1], t[0], h))
    rows.sort()
    out = []
    for _short, _score, y, x, h in rows:
        if any(abs(x - o[0]) + abs(y - o[1]) < 3 for o, _h in out):
            continue
        out.append(((x, y), h))
        if len(out) >= most:
            break
    return out


def _direct(cat, job, grid):
    """Machines only, each driver beside each consumer: one inserter each, or None."""
    left, right, pair = job.parts
    if left.starts or right.starts or pair.goals or not pair.taps:
        return None
    out, taken = [], set(job.ends())
    for _k, src in left.sources + right.sources:
        for _t, dst in pair.taps:
            got = routemod._direct_pair(src, dst, grid, taken)
            if got is None:
                return None
            taken.add((int(got["x"] // 1), int(got["y"] // 1)))
            out.append(got)
    return out


def route(cat, job, ents, frames, js, box, limit, terrain=(), avoid=(), spans=None,
          allow=frozenset()):
    """Lay a pair's job (``merge``) by the lane goal: -> (carriers, report text) or (None, the
    reason). PLAN-LANES phase 5 retired the join construct (a join tile, a stub, no_bend)."""
    return route_lanes(cat, job, ents, frames, js, box, limit, terrain, avoid, spans, allow)


# -- the pair as one lane-state job (PLAN-4.0 N3) --------------------------------------------------
#: Rory, 2026-11-08: "a more general system that relies entirely on the belt model instead of
#: leaning on rules like no bend and constructs like a two belt sideload merge tile". The pair is
#: one job of two nets for ``fkcore.lanesearch``: each net a tree whose moves (a stub, a side-load
#: into the other net's belt, a ride on its free lane, a drop) have the effect the physics table
#: gives them, routed in both orders. The first net's stem may be asked to pass a meet point
#: (``lanesearch.Way``: one of ``joins``' candidates, the three-terminal shortcut the old join
#: construct had), and the cheapest result by the search's own prices is laid; whether its lanes
#: come out right at every consumer is the lane graph's call (``_lanes_hold``, the judge).
_MEETS = 4           # meet points tried per order, from ``joins``
A_, B_ = 1, 2        # the ids of a pair's nets in its LaneJob (left, right)


def lane_job(job, cat=None):
    """A pairs NetJob (parts (left, right, pair)) as a ``lanesearch.LaneJob``: ids 1 (left) and 2
    (right), their belt ends carrying themselves on both lanes, their machine drivers, the pair's
    consumers as goals in lanes; a wide net or a lane pin is one id. -> (job, "") or (None, why)."""
    from . import lanesearch as ls
    left, right, pair = job.parts
    if left.drops or right.drops:
        return None, "its drivers are drills (DropSink): not a lane-state job yet"
    hands_of = {}
    long_rate = cap = None
    if cat is not None:
        from . import lanes as lanesmod
        long_rate = lanesmod.inserter_rate("long-handed-inserter", onto_belt=True, cat=cat)
        cap = lanesmod.lane_rate(cat, "transport-belt")

    def drops(part, net):
        # a source listed k times gets k drops: the hands the flow asks (``route._link_k``); a
        # source whose flow a long hand carries too may use one at once (else the short hands
        # first, as ``route._passes``: a long hand moves less than the sizing assumed)
        out = []
        for key, rect in part.sources:
            need = routemod._NEED.get((net, key, "out"))
            if need is not None and long_rate and need <= long_rate + 1e-9:
                hands_of[key] = routemod._HANDS[-1]
            out += [(key, rect)] * routemod._link_k(net, src=key)
        return out
    if job.wide or job.pin:
        starts = {A_: [(t, h, (A_, A_)) for t, h in left.starts + right.starts]}
        sources = {A_: drops(left, job.net) + drops(right, job.net)}
        need = (A_, A_) if job.wide else (A_, ls.EMPTY) if job.pin == "L" else (ls.EMPTY, A_)
        nets, ids = [job.net], {A_}
        k_of = {key: routemod._link_k(job.net, dst=key) for key, _r in pair.taps}
    else:
        starts = {A_: [(t, h, (A_, A_)) for t, h in left.starts],
                  B_: [(t, h, (B_, B_)) for t, h in right.starts]}
        sources = {A_: drops(left, left.net), B_: drops(right, right.net)}
        need = (A_ if left.drivers() else ls.EMPTY, B_ if right.drivers() else ls.EMPTY)
        nets = [left.net, right.net]
        ids = {i for i, n in ((A_, need[0]), (B_, need[1])) if n != ls.EMPTY}
        # one inserter picks both lanes: the tap's hands carry what both nets bring the machine
        k_of = {key: routemod._link_k(job.net, need=sum(
            routemod._NEED.get((n, key, "in"), 0.0) for n in nets) or None)
            for key, _r in pair.taps}
    goals = [ls.Fixed(f"g{i}", t, h, need) for i, (t, h) in enumerate(pair.goals)]
    goals += [ls.Tap(key, rect, ids, k_of[key], routemod._HANDS[-1], need=need)
              for key, rect in pair.taps]
    if not goals:
        return None, "no belt goal or tap"
    return ls.LaneJob(nets, starts, sources, goals, hands=routemod._HANDS[-1], hands_of=hands_of,
                      rates=dict(job.rates), cap=cap), ""


def route_lanes(cat, job, ents, frames, js, box, limit, terrain=(), avoid=(), spans=None,
                allow=frozenset()):
    """Lay a pair's job by the lane goal: -> (carriers, report text) or (None, the reason)."""
    from . import lanesearch as ls
    left, right, pair = job.parts
    net = job.net
    blocked = routemod._ground(cat, ents, frames, js, net, terrain) | \
        (set(avoid) - set(job.ends()))
    grid = routemod._Bounded(blocked, box, routemod._ug_spans(cat, ents) if spans is None
                             else spans)
    direct = _direct(cat, job, grid)
    if direct is not None:
        laid = routemod._carriers(job, direct, net)
        for e in laid:
            e.attrs["net"] = fkpmod.hand_net(net)
        return laid, f"{len(laid)} inserters (direct insertion), no belt"
    lj, why = lane_job(job, cat)
    if lj is None:
        return None, why
    one = job.wide or job.pin
    meets = [None]
    if not one and left.drivers() and right.drivers():
        meets += joins(grid, left, right, pair, job.ends())[:_MEETS]
    best, why = None, None
    for order in ([(A_,)] if one else [(A_, B_), (B_, A_)]):
        for hub in meets:
            goals = list(lj.goals)
            if hub is not None:
                goals.append(ls.Way("meet", hub[0], (A_, B_), nets={order[0]}, edir=hub[1]))
            res = ls.route(grid, lj.with_goals(goals),
                           limit=limit, orders=[order])
            if res.problems:
                why = why or "; ".join(res.problems)
                continue
            if best is None or res.cost < best[0].cost:
                best = (res, hub)
    if best is None:
        return None, why or "no order of the pair routes"
    res, hub = best
    laid, parts = _laid(cat, job, res)
    need = {"L": set(), "R": set()}
    if one:
        need["L"] = {"l"} if job.wide or job.pin == "L" else set()
        need["R"] = {"l"} if job.wide or job.pin == "R" else set()
        part_a = routemod.NetJob(net, starts=list(left.starts) + list(right.starts))
        ok, bad = _lanes_hold(cat, list(ents) + laid, parts["l"] + parts["r"], [], parts[""],
                              part_a, routemod.NetJob(net), need, pair.goals)
    else:
        need["L"] = {"l"} if left.drivers() else set()
        need["R"] = {"r"} if right.drivers() else set()
        ok, bad = _lanes_hold(cat, list(ents) + laid, parts["l"], parts["r"], parts[""], left,
                              right, need, pair.goals)
    if not ok:
        return None, f"lanes: {bad}"
    return laid, _text(job, res, hub, parts)


def _laid(cat, job, res):
    """The job's carriers, keyed under the pair as the record has them: a belt holding one net
    on both lanes is that net's own (``~A|B/l*`` for the left net, ``/r*`` for the right, with
    its drop inserters); a belt holding a lane each, one lane only, or the empty root of a stub
    (``/z*``) is the trunk (``/b*``, ``net=A|B``; a one-net job's trunk is written by lane, ``X|X``,
    ``X|`` or ``|X``), and a tap inserter the trunk's too. -> (carriers, {prefix: carriers})."""
    from . import lanesearch as ls
    left, right, _pair = job.parts
    net = job.net
    one = job.wide or job.pin
    final = {}
    for me in res.order:
        tree = res.trees[me]
        for s in tree.states():
            final[(s[0], s[1])] = tree.lanes.get(s, (ls.EMPTY, ls.EMPTY))
    plans = {"l": [], "r": [], "": [], "z": []}
    nets = {"l": [], "r": [], "": [], "z": []}

    def put(prefix, plan, on):
        plans[prefix].append(plan)
        nets[prefix].append(on)

    def trunk_net(lanes):
        if not one:
            return net
        return fkpmod.pair_net(net if lanes[0] else "", net if lanes[1] else "")
    for me in sorted(res.trees):
        tree = res.trees[me]
        side = "l" if me == A_ else "r"
        own = left.net if me == A_ else right.net
        if one:
            side, own = ("l" if job.pin != "R" else "r"), net
        for s in tree.own():
            x, y, d, ex = s
            mv = tree.succ.get(s)
            lanes = final.get((x, y), tree.lanes.get(s, (ls.EMPTY, ls.EMPTY)))
            if s in tree.roots and tree.roots[s][1][0] == "stub":
                put("z", steiner._ent("transport-belt", x, y, tree.out_heading(s), net), net)
                continue
            prefix, on = ("", trunk_net(lanes)) if (lanes != (me, me) or one and job.wide) \
                else (side, own)
            if mv is not None and mv[0] == "jump":
                put(prefix, steiner._ent("underground-belt", x, y, d, net, "input"), on)
                continue
            if mv is not None and mv[0] == "split":
                n, m = steiner.Tree.split_tiles(s, mv[1])
                put(prefix, {"name": "splitter", "x": (n[0] + m[0]) / 2 + 0.5,
                             "y": (n[1] + m[1]) / 2 + 0.5, "direction": steiner._fdir(d),
                             "role": "spine", "net": net}, on)
            if ex:
                put(prefix, steiner._ent("underground-belt", x, y, d, net, "output"), on)
            else:
                put(prefix, steiner._ent("transport-belt", x, y, tree.out_heading(s), net), on)
        for q, name, direction, sink, arm in tree.taps:
            put("", steiner._tap_ent(name, q, direction, arm, f"{net}~{sink}"), fkpmod.hand_net(net))
        for q, name, g, key, _tile in tree.drops:      # a driver's own, as the record has them
            put(side, steiner._tap_ent(name, q, steiner._fdir(g), None, f"{key}->{net}"), own)
    out, parts = [], {"l": [], "r": [], "": []}
    for prefix in ("", "l", "r", "z"):
        laid = routemod._carriers(job, plans[prefix], net)
        for e, on in zip(laid, nets[prefix]):
            local = e.key.rsplit("/", 1)[1]
            if prefix == "z":
                e.key = f"~{net}/z{local[1:]}"
            elif prefix:
                e.key = f"~{net}/{prefix}{local}"
            e.attrs["net"] = on
        out += laid
        parts["" if prefix == "z" else prefix] += laid
    return out, parts


def _text(job, res, hub, parts):
    left, right, _pair = job.parts
    first = res.order[0]

    def count(laid):
        n = {"transport-belt": 0, "underground-belt": 0, "splitter": 0}
        ins = 0
        for e in laid:
            if e.name in n:
                n[e.name] += 1
            else:
                ins += 1
        return (f"{n['transport-belt']} belts, {n['underground-belt']} underground ends, "
                f"{n['splitter']} splitters" + (f", {ins} inserters" if ins else ""))
    shared = sum(len(t.rides) for t in res.trees.values())
    meet = f", meeting at {hub[0][0]},{hub[0][1]} {'NESW'[hub[1]]}" if hub is not None else ""
    if job.wide or job.pin:
        what = "(every driver onto both lanes)" if job.wide else \
            f"(onto its {'left' if job.pin == 'L' else 'right'} lane, lane {job.pin})"
        return (f"trunk {count(parts[''])} {what}{meet}; the drivers' own: "
                f"{count(parts['l'] + parts['r'])}")
    return (f"trunk {count(parts[''])} ({left.net} on the left lane, {right.net} on the right), "
            f"{job.parts[first - 1].net} first{meet}; {left.net}: {count(parts['l'])}; "
            f"{right.net}: {count(parts['r'])}; {shared} belt tiles shared")


def _clip(ents, laid, cat, margin=4):
    """The entities near ``laid`` (the lane graph of the pair's neighbourhood)."""
    xs = [e.x for e in laid]
    ys = [e.y for e in laid]
    x0, x1, y0, y1 = min(xs) - margin, max(xs) + margin, min(ys) - margin, max(ys) + margin
    return [e for e in ents if x0 - 6 <= e.x <= x1 + 6 and y0 - 6 <= e.y <= y1 + 6]



def _lanes_hold(cat, ents, laid_a, laid_b, trunk, part_a, part_b, need, goals=()):
    """Does the lane graph put A's items on the left lane and B's on the right at every place the
    trunk hands to a consumer, losing none? -> (ok, reason)."""
    from . import lanes as lanesmod
    near = _clip(ents, trunk + laid_a + laid_b, cat)
    lg = lanesmod.build(near, cat)
    g = lg.graph
    seeds = []
    for label, laid, part in (("l", laid_a, part_a), ("r", laid_b, part_b)):
        for e in laid:
            if cat.has_entity(e.name) and cat.kind(e.name) == "inserter":
                seeds.append(((e.key, ""), label))
        for t, _h in part.starts:           # a belt end the part starts from: both its lanes
            key = g.at.get((int(t[0]), int(t[1])))
            if key is not None:
                seeds += [((key, "L"), label), ((key, "R"), label)]
    got = lanesmod.reach(lg, seeds)
    for node, _ug in lg.closed:
        if got.get(node, set()) & {"l", "r"}:
            return False, "a side-load into an underground drops a lane"
    mine = {e.key for e in trunk}
    ends = []
    for e in trunk:
        if cat.has_entity(e.name) and cat.kind(e.name) == "inserter":
            ends += [ed.src for ed in lg.inn.get((e.key, ""), ()) if ed.via == "pickup"
                     and ed.src[0] in mine]
    for t, _h in goals:
        key = g.at.get((int(t[0]), int(t[1])))
        if key in mine:
            ends += [(key, "L"), (key, "R")]
    if not ends:
        return False, "no consumer picks from the trunk"
    for node in set(ends):
        has = got.get(node, set()) & {"l", "r"}
        want = need["L"] if node[1] == "L" else need["R"]
        if has != want:
            return False, (f"{node[0]}'s {'left' if node[1] == 'L' else 'right'} lane holds "
                           f"{sorted(has) or 'nothing'}, not {sorted(want) or 'nothing'}")
    return True, ""



def _cost(cat, laid):
    """A layout's price, as the search prices it: belts, undergrounds by the pair, splitters."""
    from . import steiner
    k = steiner.COSTS
    n = {"transport-belt": 0, "underground-belt": 0, "splitter": 0}
    for e in laid:
        if e.name in n:
            n[e.name] += 1
    return (n["transport-belt"] * k["belt"] + n["underground-belt"] / 2 * k["ug"]
            + n["splitter"] * k["split"], len(laid))
