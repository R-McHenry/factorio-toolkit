"""fkcore.pairs: two nets that share a belt, placed as one pair (2.0, CORE-V2.md "The router in 2.0").

``lanes A | B`` (Rory, 2026-10-21: a net is one lane, so two nets can share a belt) puts A on the
left lane and B on the right of every belt they are on. ``fkcore.expand`` binds every consumer on
either net to the pair (``A|B``: one input belt of both lanes), so the router's job is to bring the
two nets together once and place them on together from there. It places the pair as one job, ``A|B``
(``merge``, from ``route.jobs``), as a lane goal (PLAN-LANES, 2.1.35): A on the left lane and B
on the right at every consumer, judged by the lane graph (``fkcore.lanes`` over
``fkcore.lanephys``'s rules), not by a construct.

Since PLAN-4.0 N3 the pair is **one lane-state job** (``fkcore.lanejob.build`` ->
``fkcore.lanesearch``; 5.0, the finish: the one builder every lane job comes from): A and B
are two nets of one job, each a tree whose moves (a stub, a side-load into the other net's
belt, a ride on its free lane, a drop onto it) have the effect ``fkcore.lanephys`` gives
them, routed in both orders; the first net's stem may be asked to pass a meet point (``Way``,
from ``joins``' ranking: the old join's root), and the cheapest result by the search's own
prices that the lane graph takes is placed. A wide net or a lane pin is the same job with one
net (``NetJob.wide``, ``NetJob.pin``: its ends' lane needs). This module keeps the pair's
job (``merge``), the meet points (``joins``) and the record, written from the lanes
(``write``, ``_placed``):

- **the trunk**: every belt holding a lane each, one lane only, or a stub's empty root
  (``~A|B/z*``) is ``~A|B/b*`` with ``net=A|B`` (a wide net's or a pin's by lane: ``X|X``,
  ``X|``, ``|X``); a tap inserter is the trunk's, ``net=A+B`` (it takes from both lanes what its
  machine accepts);
- **A and B**: a belt holding one net on both lanes is that net's own (``~A|B/lb*``,
  ``~A|B/rb*``), and so are its drop inserters.

So each net is one lane: at most 7.5/s on yellow, and the routed rates' ``too-thin`` says so where
a net brings more (a two-sided MinerRow's ore side-loaded onto one lane). Every carrier is keyed
under the pair, so a recompile keeps or places again the three parts together (``route --only
stale``: one signature). Whether the lanes come out right at every consumer is the lane graph's
call after the fact (``_lanes_hold``, the judge). A pair whose drivers are all single machines
and whose consumers are all single machines is placed as direct inserters where each fits
(``lanejob.links``), with no belt and so no lanes at all. Pure, stdlib only.
"""
from __future__ import annotations


from . import rows as fkpmod
from . import route as routemod
from . import steiner

__all__ = ["merge", "joins", "write"]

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
        job.alone, job.alone_lane = _alone_ends(flat, pair, a, b)
        # 2.0.48: a pair that comes in paired (a stack cell's paired port drives the pair itself)
        # needs no driver of each lane's own
        missing = [] if pair.starts else [p.net for p in (left, right) if not p.drivers()]
        if missing:
            job.skip = (f"net {' and '.join(missing)} of the pair {key} has no driver role "
                        "placed")
        js[key] = job


def _alone_ends(flat, pair, a, b):
    """({(goal tile, heading): "l" | "r"} the pair's belt ends that take one net's item alone (a
    column's one-item pass-through ``b_out`` beside the cells' paired port: 3.2.4's pair-leak),
    {(goal tile, heading): "L" | "R"} those of them that are one lane of their belt).
    The pair's consumers come to its job under the pair's name, so the net each end was posed
    for says which (``flat.pair_ends``), or the port."""
    # TEST: F1 H1 tests/test_router_end_lanes.py (a pair with an end of one net alone)
    out, lane = {}, {}
    for goal, key in pair.goal_key.items():
        nets = (getattr(flat, "pair_ends", None) or {}).get(pair.net, {}).get(key, {})
        if len(nets) == 1 and next(iter(nets)) in (a, b):
            net, lanes = next(iter(nets.items()))
            out[goal] = "l" if net == a else "r"
            if len(lanes) == 1 and next(iter(lanes)) in ("L", "R"):
                lane[goal] = next(iter(lanes))
    items = {"l": set(flat.nets[a].items) if a in flat.nets else set(),
             "r": set(flat.nets[b].items) if b in flat.nets else set()}
    for name, rows in pair.anchors.items():
        path, _dot, role = name.rpartition(".")
        port = flat.ports.get(f"{path}/{role.rstrip('!')}")
        if port is None or port.right is not None or len(port.items) != 1:
            continue
        side = [s for s, its in items.items() if port.items[0] in its]
        if len(side) != 1:
            continue
        for row in rows:
            if row[0] == "in" and len(row) == 2:          # a belt end: (side, (tile, heading))
                out[(tuple(row[1][0]), row[1][1])] = side[0]
    return out, lane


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


# -- the pair's record, written from the lanes ----------------------------------------------------
#: Rory, 2026-11-08: "a more general system that relies entirely on the belt model instead of
#: leaning on rules like no bend and constructs like a two belt sideload merge tile". The pair is
#: one job of two nets for ``fkcore.lanesearch``, built by ``fkcore.lanejob`` like every other
#: lane job: each net a tree whose moves (a stub, a side-load into the other net's belt, a ride
#: on its free lane, a drop) have the effect the physics table gives them, routed in both
#: orders. The first net's stem may be asked to pass a meet point (``lanesearch.Way``: one of
#: ``joins``' candidates, the three-terminal shortcut the old join construct had), and the
#: cheapest result the lane graph takes is placed (``write``: ``_placed``, then ``_lanes_hold``).
A_, B_ = 1, 2        # the ids of a pair's nets in its LaneJob (left, right)


def _sides(job):
    """(the left net's job, the right net's, the consumers') of a pair; a wide net or a pin
    has no parts and is all three itself."""
    return job.parts if job.parts else (job, job, job)


def write(cat, job, v, res, ents):
    """What a routed variant of ``job`` (``lanejob.Variant`` ``v``, its ``lanesearch.Result``
    ``res``; a pair, a wide net or a pin) places, as the record has it, once the lane graph
    takes it: -> ((carriers, report text), "") or (None, why). ``ents``: what stands. The
    variant's machine-to-machine hands (``v.links``) are the trunk's, ``net=A+B``; with no
    result they are the whole route."""
    net = job.net
    hands = routemod._carriers(cat, job, v.links, net)
    for e in hands:
        e.attrs["net"] = fkpmod.hand_net(net)
    n = routemod._direct_how(v.links, v.ridden, job.shared) if v.ridden else \
        f"{len(hands)} inserters (direct insertion)"
    if res is None:
        return (hands, f"{n}, no belt" if v.links or not v.ridden else n), ""
    sub = v.sub
    left, right, pair = _sides(sub)
    for p in (left, right):
        if not p.items:
            p.items = job.items
    placed, parts = _placed(cat, sub, res)
    one = not sub.parts
    need = {"L": set(), "R": set()}
    stands = list(ents) + hands + placed
    if one:
        need["L"] = {"l"} if sub.wide or sub.pin == "L" else set()
        need["R"] = {"l"} if sub.wide or sub.pin == "R" else set()
        ok, bad = _lanes_hold(cat, stands, parts["l"] + parts["r"], [], parts[""], sub, sub,
                              need, sub.goals)
    else:
        need["L"] = {"l"} if left.drivers() else set()
        need["R"] = {"r"} if right.drivers() else set()
        ok, bad = _lanes_hold(cat, stands, parts["l"], parts["r"], parts[""], left, right,
                              need, pair.goals, port_lanes=getattr(v, "port_lanes", True))
    if not ok:
        return None, f"lanes: {bad}"
    text = _text(sub, res, v.meet, parts)
    if v.links or v.ridden:
        return (placed + routemod._fresh_keys(hands, net, {e.key for e in placed}),
                f"{n}, then {text}"), ""
    return (placed, text), ""


def _placed(cat, job, res):
    """The job's carriers, keyed under the pair as the record has them: a belt holding one net's
    items alone, on one lane or both, is that net's own (``~A|B/l*`` for the left net, ``/r*``
    for the right, with its drop inserters); a belt holding a lane each is the trunk (``/b*``,
    ``net=A|B``), and a tap inserter the trunk's too; the empty root of a stub (``/z*``) is
    written as the belt it feeds. A wide net's trunk is ``X|X`` where it holds both lanes and
    ``X`` elsewhere (as 2.0.54 wrote it), a pin's by lane (``X|``, ``|X``).
    -> (carriers, {prefix: carriers})."""
    from . import lanesearch as ls
    left, right, _pair = _sides(job)
    net = job.net
    one = not job.parts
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
        if job.wide:
            # a wide net is written as 2.0.54 wrote it: ``X|X`` where it holds both lanes, its
            # own ``X`` elsewhere (the lane trace says what each lane carries)
            return fkpmod.pair_net(net, net) if lanes[0] and lanes[1] else net
        return fkpmod.pair_net(net if lanes[0] else "", net if lanes[1] else "")
    for me in sorted(res.trees):
        tree = res.trees[me]
        side = "l" if me == A_ else "r"
        own = left.net if me == A_ else right.net
        if one:
            side, own = ("l" if job.pin != "R" else "r"), net
        def label(s):
            lanes = final.get((s[0], s[1]), tree.lanes.get(s, (ls.EMPTY, ls.EMPTY)))
            # a belt carrying the net's items alone (on one lane or both) is the net's own: the
            # pair's ``A|B`` would say the other net holds the other lane
            alone = not one and set(lanes) - {ls.EMPTY} == {me}
            return (side, own) if alone or (one and lanes == (me, me) and not job.wide) \
                else ("", trunk_net(lanes))
        for s in tree.own():
            x, y, d, ex = s
            mv = tree.succ.get(s)
            if s in tree.roots and tree.roots[s][1][0] == "stub":
                # the empty root carries nothing: a pair's is written as the belt it feeds is
                on = label(mv[1])[1] if not one and mv is not None else net
                put("z", steiner._ent("transport-belt", x, y, tree.out_heading(s), net), on)
                continue
            prefix, on = label(s)
            if mv is not None and mv[0] == "jump":
                put(prefix, steiner._ent("underground-belt", x, y, d, net, "input"), on)
                continue
            if mv is not None and mv[0] == "split":
                n, m = steiner.split_tiles(s, mv[1])
                put(prefix, {"name": "splitter", "cell": steiner.split_cell(n, m, d),
                             "direction": steiner._fdir(d), "role": "spine", "net": net}, on)
            if ex:
                put(prefix, steiner._ent("underground-belt", x, y, d, net, "output"), on)
            else:
                put(prefix, steiner._ent("transport-belt", x, y, tree.out_heading(s), net), on)
        for q, name, direction, sink, arm in tree.taps:
            put("", steiner._tap_ent(name, q, direction, arm, f"{net}~{sink}"), fkpmod.hand_net(net))
        for q, name, g, key, _tile in tree.drops:      # a driver's own, as the record has them
            put(side, steiner._tap_ent(name, q, steiner._fdir(g), None, f"{key}->{net}"), own)
        for q, name, g, arm, sk, tk in tree.links:     # a machine straight into a machine
            put("", ls.hand_plan((q, name, g, arm), f"{sk}->{tk}"), fkpmod.hand_net(net))
    out, parts = [], {"l": [], "r": [], "": []}
    for prefix in ("", "l", "r", "z"):
        placed = routemod._carriers(cat, job, plans[prefix], net)
        for e, on in zip(placed, nets[prefix]):
            local = e.key.rsplit("/", 1)[1]
            if prefix == "z":
                e.key = f"~{net}/z{local[1:]}"
            elif prefix:
                e.key = f"~{net}/{prefix}{local}"
            e.attrs["net"] = on
        out += placed
        parts["" if prefix == "z" else prefix] += placed
    return out, parts


def _text(job, res, hub, parts):
    left, right, _pair = _sides(job)
    first = res.order[0]

    def count(placed):
        n = {"transport-belt": 0, "underground-belt": 0, "splitter": 0}
        ins = 0
        for e in placed:
            if e.name in n:
                n[e.name] += 1
            else:
                ins += 1
        return (f"{n['transport-belt']} belts, {n['underground-belt']} underground ends, "
                f"{n['splitter']} splitters" + (f", {ins} inserters" if ins else ""))
    shared = sum(len(t.rides) for t in res.trees.values())
    meet = f", meeting at {hub[0][0]},{hub[0][1]} {'NESW'[hub[1]]}" if hub is not None else ""
    if not job.parts:
        what = "(every driver onto both lanes)" if job.wide else \
            f"(onto its {'left' if job.pin == 'L' else 'right'} lane, lane {job.pin})"
        return (f"trunk {count(parts[''])} {what}{meet}; the drivers' own: "
                f"{count(parts['l'] + parts['r'])}")
    return (f"trunk {count(parts[''])} ({left.net} on the left lane, {right.net} on the right), "
            f"{job.parts[first - 1].net} first{meet}; {left.net}: {count(parts['l'])}; "
            f"{right.net}: {count(parts['r'])}; {shared} belt tiles shared")


def _clip(ents, placed, cat, margin=4):
    """The entities near ``placed`` (the lane graph of the pair's neighbourhood)."""
    xs = [fkpmod.centre_key(cat, e)[0] for e in placed]
    ys = [fkpmod.centre_key(cat, e)[1] for e in placed]
    x0, x1, y0, y1 = min(xs) - margin, max(xs) + margin, min(ys) - margin, max(ys) + margin
    return [e for e in ents for x, y in (fkpmod.centre_key(cat, e),)
            if x0 - 6 <= x <= x1 + 6 and y0 - 6 <= y <= y1 + 6]


def _lanes_hold(cat, ents, placed_a, placed_b, trunk, part_a, part_b, need, goals=(),
                port_lanes=True):
    """Does the lane trace put A's items, and only A's, on the left lane and B's on the right at
    every place the trunk hands to a consumer? -> (ok, reason).

    53-lanetrace (Rory 11-10: the lane model has "one way to know what nets are on lanes and it's
    by tracing all of it"): items are traced from where they are made (``lanes.contents``) over
    the pair's neighbourhood, and never stamped on a part's belt end as its own. A part that
    starts at a sealed unit's out-port gets what the unit's own trace puts there
    (``NetJob.feeds``): a paired pass-through's leftovers ride on and the side-load puts them on
    its lane, and the layout fails. The pair's own loading inserters move only their part's items
    (the router filters them after routing). Only a part that starts at a port no unit traced is
    taken at its net's items (the route judge, ``route._judge``, traces the whole layout once it is
    placed and refuses a route that puts an item on another net's lane)."""
    from . import lanes as lanesmod
    near = _clip(ents, trunk + placed_a + placed_b, cat)
    new = {e.key for e in trunk + placed_a + placed_b}
    # pass 43: a standing piece keyed as one just placed is another piece (a balancer placing's
    # belts each key their pieces from ``~net/b0``, ``widebal``): the lane graph is built by key,
    # so it is read under a key of its own, else two pieces read as one and a lane goes missing
    # TEST: N3 tests/test_router_p43_widebal.py hourglass-32to32's gathering belts keep both lanes
    # (the pieces just placed and their hands come last in ``ents``: an earlier piece of a key
    # that comes again is the standing one)
    ids = {id(e) for e in trunk + placed_a + placed_b}
    last = {e.key: i for i, e in enumerate(near)}
    near = [e if id(e) in ids or (e.key not in new and last[e.key] == i) else
            fkpmod.Entity(f"{e.key}#standing{i}", e.name, e.cell, int(e.dir), dict(e.attrs))
            for i, e in enumerate(near)]
    lg = lanesmod.build(near, cat)
    g = lg.graph
    filters0 = lanesmod.filters_of(near)

    def trace(what):
        """The lane trace with ``what(part)`` as each part's items: its drivers make them, its
        loading inserters move only them, a port it starts at puts them on (or what the unit
        behind the port was traced to put there)."""
        seeds, makes, filters = [], {}, dict(filters0)
        for part in (part_a, part_b):
            mine = frozenset(what(part))
            for t, h in part.starts:        # the belt end that feeds the part's first tile
                back = (int(t[0]) - routemod._DX[h], int(t[1]) - routemod._DY[h])
                feed = getattr(part, "feeds", {}).get(back)
                key = g.at.get(back)
                if (key, "L") not in lg.nodes:  # no belt behind it: seed its own first belt
                    key = g.at.get((int(t[0]), int(t[1])))
                if key is None:
                    continue
                one = (getattr(part, "start_lane", None) or {}).get((tuple(t), h)) \
                    if port_lanes else None
                if feed and mine == frozenset(part.items):
                    # a sealed unit's out-port, as traced in its frame
                    seeds += [((key, "L"), feed["L"]), ((key, "R"), feed["R"])]
                elif one in ("L", "R"):
                    # an in-port of one item on its own lane (``route._shared_port_lane``)
                    seeds += [((key, one), mine)]
                else:                       # a port no unit traced: its net's items
                    seeds += [((key, "L"), mine), ((key, "R"), mine)]
            # a part's driver machines make its items (the netlist says so: a stand-in chest has
            # no recipe the trace could read); one chest that drives both parts makes both
            for key, _r in part.sources:
                makes.setdefault(key, set()).update(mine)
        for placed, part in ((placed_a, part_a), (placed_b, part_b)):
            for e in placed:
                if "inserter" in e.name and e.key not in filters0:
                    filters[e.key] = frozenset(what(part))
        return lanesmod.contents(lg, cat, makes=makes, seeds=seeds, filters=filters)
    got = trace(lambda part: part.items)
    for node, _ug in lg.closed:
        if got.get(node) and node[0] in new:
            return False, (f"{', '.join(sorted(got[node]))} side-load into an underground from "
                           "its closed side and stop")
    mine = {e.key for e in trunk}
    # a tap may pick off one part's own belt where the search placed no shared trunk to it (each
    # net reaches the consumer on its own belt): that belt is judged as its part's, both lanes
    own = {e.key: part_a for e in placed_a}
    own.update({e.key: part_b for e in placed_b})
    ends = []
    for e in trunk:
        if cat.has_entity(e.name) and cat.kind(e.name) == "inserter":
            ends += [ed.src for ed in lg.inn.get((e.key, ""), ()) if ed.via == "pickup"
                     and (ed.src[0] in mine or ed.src[0] in own)]
    for t, _h in goals:
        key = g.at.get((int(t[0]), int(t[1])))
        if key in mine:
            ends += [(key, "L"), (key, "R")]
    if not ends:
        return False, "no consumer picks from the trunk"
    # parts of one item (a wide net's two groups, a pinned net): the items can't tell them apart,
    # so each part's own drivers are traced too, as a token of their own
    same = part_a is not part_b and bool(set(part_a.items) & set(part_b.items))
    tok = {part_a.net: "#" + part_a.net, part_b.net: "#" + part_b.net}
    toks = trace(lambda part: (tok[part.net],)) if same else {}
    starved = {}                            # a part's own belt: does either lane get its items
    for node in sorted(set(ends)):
        side, part = ("left", part_a) if node[1] == "L" else ("right", part_b)
        driven = need["L"] if node[1] == "L" else need["R"]
        if node[0] in own and node[0] not in mine and part_a is not part_b:
            # a part's own belt: both its lanes are the part's, and a drop fills only one of them
            part = own[node[0]]
            driven = need["L"] if part is part_a else need["R"]
            has = set(got.get(node, ()))
            if has - set(part.items):
                return False, (f"{node[0]}'s {side} lane holds {', '.join(sorted(has - set(part.items)))}"
                               f", which {part.net} does not carry")
            if driven:
                fed = starved.setdefault(node[0], [False, part])
                fed[0] = fed[0] or bool(has & set(part.items))
            continue
        other = part_b if part is part_a else part_a
        has = set(got.get(node, ()))
        want = set(part.items) if driven else set()
        if has - want:
            return False, (f"{node[0]}'s {side} lane holds {', '.join(sorted(has - want))}, "
                           + (f"which {part.net} does not carry" if driven else
                              f"and nothing of {part.net} drives it"))
        if same and tok[other.net] in toks.get(node, ()):
            return False, f"{node[0]}'s {side} lane gets {other.net}'s drivers too"
        if driven and not (has & want if not same else tok[part.net] in toks.get(node, ())):
            return False, (f"{node[0]}'s {side} lane gets nothing of {part.net} "
                           f"({', '.join(sorted(part.items)) or 'no items'})")
    for key, (fed, part) in sorted(starved.items()):
        if not fed:
            return False, (f"{key} gets nothing of {part.net} "
                           f"({', '.join(sorted(part.items)) or 'no items'})")
    return True, ""
