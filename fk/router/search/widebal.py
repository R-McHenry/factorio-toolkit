"""fk: a wide net under the default reach, placed as gathered belts, a balancer, dealt belts (N2, N3).

A net too big for one belt is several belts (N2). Under ``any`` each belt may join its own share
of the drivers to its own share of the consumers (``ribbons``). Under the default reach every
driver reaches every consumer (N3), so the belts are joined: the drivers are gathered in groups,
one belt per group, into the inputs of a balancer from the measured facts
(``fk/facts/data/balancers``: b2, b4, b8, the small ones first, card 0031), and the
balancer's outputs are dealt out, one belt per group of consumers. Every input reaches every output
through its splitters, so every driver reaches every consumer, and the judge's lane graph sees it
so (splitters are carriers like belts).

The balancer sizes (2, 4, 8) are tried from the smallest that holds the net's belts, and the
first size that places is returned (N2, card 0019, pass 43); where the judge finds that placing short
of an ask, ``unit._search`` asks for the next size (``Problem._bal_min``). A balancer is set down whole
inside the search's bounds (the net's box), in any of four turns, where its tiles, the tile behind
each input and the tile ahead of each output are free and it keeps two tiles off the net's own
machines (their hands and the belts that pass them). Places are ranked by how far the driver groups
walk to the inputs and the outputs to the consumer groups, and tried in that order: the gathering
belts first, then the dealing belts, each a plain route (``route._route_one``). The first place
where every belt places is kept. Each place is placed with the groups nearest their balancer end
first; the two other orders (as the groups stand, reversed) are tried only where no place of any
balancer placed that way, at the places tried (on the corpus they never placed a place the first
order had not). A balancer whose first ``_GIVE_UP`` places place nothing is left for the next, and
one search spends at most ``_ROUTES`` belt routes (the router's time).

Where no balancer holds the belts (more than 8) or none of the sizes fits with its belts placed, the
net is short and the reason says which width, which balancers were tried and what stopped them.

Placed in yellow names; ``fk.router.tiers.retier`` gives every piece of the net the tier its belts
need. Pure, stdlib only.
"""
from __future__ import annotations

import os

from . import rows as fkpmod
from .. import timing

__all__ = ["SIZES", "template", "route", "size_of"]

SIZES = (2, 4, 8)
_TRIES = 12            # places tried per balancer, at most
#: places tried after one placed with a flaw (a part short, or on one lane). Where they are spent
#: and every balancer placed so far has a flaw, each balancer not tried yet is placed at its first
#: place that places, and the flawless one of fewest pieces is kept (fix pass 28: a 4-belt
#: balancer flawed at every place ended the search before the others, one of them flawless)
_AFTER = 6
#: a balancer whose first places all place nothing is left after this many: every place it is
#: offered (``_TRIES``) since pass 43. (It was 4: the farther places were taken to fail where the
#: near ones did. With each gathering belt's lane check reading its own pieces (``pairs``), a
#: belt that needs both lanes is placed so, which takes more room than the one-lane placing the
#: check's mixed-up keys made of it, and hourglass-32to32 round 3 places at its fifth place.) The
#: search's time is bounded by ``_ROUTES``
_GIVE_UP = 12
#: the most belt routes (``route._route_one``) one balancer search spends, all sizes and places
#: together: past it the search stops with what it placed (the least flawed) or fails saying so
_ROUTES = 480
_KEEP_OFF = 2          # tiles kept free around the net's own machines
_DX, _DY = (0, 1, 0, -1), (-1, 0, 1, 0)     # N E S W
_HEAD = {"N": 0, "E": 1, "S": 2, "W": 3}

_CACHE = {}


def _data_path(fname):
    """A balancer's file in the chosen data set (``fk.facts.pack.path``: the base set's where
    the chosen one lacks it)."""
    from ...facts import pack
    return pack.path("balancers", fname)


def template(belts, small=False, mix=False):
    """The measured balancer of ``belts`` belts (``small``: the fewest splitter columns, balanced
    but not throughput-unlimited; ``mix``: a lane mixer on each output): -> [(name, cx, cy,
    heading, attrs)] flowing east, inputs on the west edge (``as=i0`` north), outputs on the east
    edge; or None where the facts hold none."""
    fname = (f"b{belts}{'-mix' if mix else ''}{'-small' if small and belts > 2 else ''}.txt")
    path = _data_path(fname)
    if path in _CACHE:
        return _CACHE[path]
    if not os.path.exists(path):
        _CACHE[path] = None
        return None
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if not line or line.startswith("positions"):
                continue
            w = line.split()
            attrs = dict(x.split("=", 1) for x in w[4:] if "=" in x)
            rows.append((w[0], float(w[1]), float(w[2]), _HEAD[w[3]], attrs))
    _CACHE[path] = rows
    return rows


def _turned(cat, rows, r):
    """``rows`` turned ``r`` quarter turns clockwise, its tiles from (0, 0): -> ([(name, cell,
    heading, attrs)], tiles, w, h). The facts hold each entity by its game centre: it is turned
    as a point, then read as the origin cell it stands on (the game boundary, G7)."""
    out = []
    for name, x, y, h, attrs in rows:
        for _ in range(r):
            x, y = -y, x
        out.append((name, cat.origin_of(name, x, y, ((h + r) % 4) * 4), (h + r) % 4, attrs))
    tiles = []
    for name, cell, h, attrs in out:
        tiles.append(cat.cells(name, cell, h * 4))
    mx = min(t[0] for ts in tiles for t in ts)
    my = min(t[1] for ts in tiles for t in ts)
    shifted = [(name, (c[0] - mx, c[1] - my), h, attrs) for name, c, h, attrs in out]
    allt = {(t[0] - mx, t[1] - my) for ts in tiles for t in ts}
    w = max(t[0] for t in allt) + 1
    hh = max(t[1] for t in allt) + 1
    return shifted, allt, w, hh


def _ports(rows, which):
    """[(tile, heading)] of the template's ``i<k>`` (``which`` "i") or ``o<k>`` belts, k in order."""
    got = {}
    for name, cell, h, attrs in rows:
        a = attrs.get("as", "")
        if a.startswith(which) and a[1:].isdigit():
            got[int(a[1:])] = (tuple(cell), h)
    return [got[k] for k in sorted(got)]


def _mid(rect):
    return ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2)


def _centroid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def _d(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _groups(items, sizes):
    out, i = [], 0
    for s in sizes:
        out.append(items[i:i + s])
        i += s
    return out


def _deal(flat, fn, job, n_in, n_out):
    """The driver groups (``n_in``, rates as even as they come) and the consumer groups
    (``n_out``, needs as even as they come), each in order along the way they stand."""
    from .route import _driver_rate
    from .ribbons import _along, _partition

    def at(entry):
        e = entry[0]
        return _mid(e[1]) if isinstance(e[0], str) else tuple(e[0])
    drv = _along([(entry, path) for entry, path in job.drv], at)
    rates = [_driver_rate(flat, fn, e, p) for e, p in drv]
    dgroups = _groups(drv, _partition(rates, n_in))
    cons = [(t, "goal") for t in job.goals] + [(t, "tap") for t in job.taps]

    def cat_at(c):
        t, kind = c
        return tuple(t[0]) if kind == "goal" else _mid(t[1])
    cons = _along(cons, cat_at)
    needs = []
    for t, kind in cons:
        need = 0.0
        if kind == "tap":
            m = flat.machines.get(t[0])
            need = sum(r for i, r in (m.needs.items() if m else ()) if i in set(fn.items))
            if not need:
                stated = getattr(fn, "stated", None) or {}
                need = sum(stated.get(("consumer", t[0], i), 0.0) for i in fn.items)
        needs.append(need)
    mean = (sum(needs) / len(needs)) if any(needs) else 1.0
    needs = [x if x > 0 else mean for x in needs]
    cgroups = _groups(cons, _partition(needs, n_out))
    dpts = [_centroid([at(ep) for ep in g]) for g in dgroups]
    cpts = [_centroid([cat_at(c) for c in g]) for g in cgroups]
    return dgroups, cgroups, dpts, cpts, sum(rates)


def _keep_off(job):
    """The tiles within ``_KEEP_OFF`` of the net's own machines and its belt ends."""
    out = set()
    for _k, r in list(job.sources) + list(job.taps):
        for x in range(r[0] - _KEEP_OFF, r[2] + _KEEP_OFF):
            for y in range(r[1] - _KEEP_OFF, r[3] + _KEEP_OFF):
                out.add((x, y))
    for t in job.ends():
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                out.add((t[0] + dx, t[1] + dy))
    return out


def _assign(pts, ports):
    """The order of ``ports`` to give the groups at ``pts`` (in order): straight or reversed,
    whichever walks less: -> (cost, [port per group])."""
    best = None
    k = len(pts)
    for order in (ports[:k], list(reversed(ports))[:k], ports[-k:], list(reversed(ports[:k]))):
        c = sum(_d(p, o[0]) for p, o in zip(pts, order))
        if best is None or c < best[0]:
            best = (c, order)
    return best


def _places(cat, grid, box, rows, dpts, cpts, keep):
    """Every place and turn the balancer stands on free ground: -> [(cost, ents spec, ins, outs)],
    cheapest first. ``ins``/``outs``: [(tile, heading)] per group."""
    x0, y0, x1, y1 = box
    out = []
    for r in range(4):
        spec, tiles, w, h = _turned(cat, rows, r)
        ins, outs = _ports(spec, "i"), _ports(spec, "o")
        # the tile behind each input and ahead of each output, from the balancer's origin
        backs = [((t[0] - _DX[hd], t[1] - _DY[hd]), hd) for t, hd in ins]
        fronts = [((t[0] + _DX[hd], t[1] + _DY[hd]), hd) for t, hd in outs]
        need = list(tiles) + [t for t, _h in backs] + [t for t, _h in fronts]
        for ox in range(x0, x1 - w + 1):
            for oy in range(y0, y1 - h + 1):
                ok = True
                for t in need:
                    tt = (t[0] + ox, t[1] + oy)
                    if grid.blocked(tt) or tt in keep:
                        ok = False
                        break
                if not ok:
                    continue
                b = [((t[0] + ox, t[1] + oy), hd) for t, hd in backs]
                f = [((t[0] + ox, t[1] + oy), hd) for t, hd in fronts]
                ci, gi = _assign(dpts, b)
                co, go = _assign(cpts, f)
                out.append((ci + co, r, ox, oy, spec, gi, go))
    out.sort(key=lambda p: (p[0], p[1], p[2], p[3]))
    return out


def _spread(places, n):
    """At most ``n`` of ``places`` (cheapest first), each at least 3 tiles from those before it
    in the same turn."""
    got = []
    for p in places:
        if all(q[1] != p[1] or abs(q[2] - p[2]) + abs(q[3] - p[3]) >= 3 for q in got):
            got.append(p)
            if len(got) >= n:
                break
    return got


def route(cat, rib, ents, frames, js, box, limit, terrain=(), avoid=(), allow=frozenset(), *,
          ctx, flat):
    """Place wide net ``rib`` (a ribbon of kind "wide") as gathered belts, a balancer and dealt
    belts: -> ({net: [carriers]}, {net: text}, summary) or (None, reason, None)."""
    with timing.span("balancer: placement search"):
        return _route(cat, rib, ents, frames, js, box, limit, terrain, avoid, allow, ctx=ctx,
                      flat=flat)


def size_of(summary):
    """The balancer a placing's summary line names (``balancer  net: b4...``) as its rank in the
    order the balancers are tried (``RANKS``): its size for the small one (or the only one, b2),
    its size and a half for the throughput-unlimited one of a size that has a small one; or
    None."""
    import re
    m = re.match(r"balancer\s+\S+: b(\d+)(\S*)", summary or "")
    if not m:
        return None
    n = int(m[1])
    return n if "-small" in m[2] or n == 2 else n + 0.5


#: N3 (card 0031): the balancers in the order they are tried: each size's small one (fewest
#: splitters) first, its throughput-unlimited one only where the small one finds no place or the
#: judge finds its placing short (``unit._search`` asks for the next rank)
RANKS = (2, 4, 4.5, 8, 8.5)


def rank_text(rank):
    """A rank of ``RANKS`` in words: ``4``, ``4 (throughput unlimited)``."""
    return f"{int(rank)}" + (" (throughput unlimited)" if rank != int(rank) else "")


def _route(cat, rib, ents, frames, js, box, limit, terrain=(), avoid=(), allow=frozenset(), *,
           ctx, flat):
    from .ribbons import _ground, _keyed
    from .route import NetJob, _Bounded, _driver_rate, _lane_cap, _route_one, _ug_spans
    net = rib.nets[0]
    fn = flat.nets[net]
    job = js[net]
    belts = rib.n
    what = f"net {net} width {fn.width} ({belts} belts)"
    if job.parts or job.fluid:
        return None, f"{what}: a wide net is belts, one net on all of them", None
    size = next((s for s in SIZES if s >= belts), None)
    if size is None:
        return None, (f"{what}: every driver must reach every consumer (the default reach), and "
                      f"no measured balancer joins {belts} belts (the facts hold "
                      f"{', '.join(str(s) for s in SIZES)}); write `any` on the net where each "
                      f"consumer may take from its own share of the drivers"), None
    ndrv = len(job.drv)
    ncons = len(job.goals) + len(job.taps)
    if ndrv < belts or ncons < belts:
        return None, (f"{what}: {ndrv} drivers and {ncons} consumers are placed; each belt needs "
                      f"one of each"), None
    lane = getattr(fn, "lane_cap", None) or _lane_cap(cat)
    # N2 (card 0019, pass 43): the sizes that hold the belts, smallest first, from the smallest
    # the flow needs (``Problem._bal_min``: the router asks for a larger one where the judge found
    # the smaller one's placing short of an ask, ``unit._search``); the first size that places is
    # returned, its places and orders tried as below
    least = (getattr(flat, "_bal_min", None) or {}).get(net, 0)
    plans, refused = [], []
    for s in SIZES:
        if s < belts or s < int(least):
            continue
        n_in, n_out = min(s, ndrv), min(s, ncons)
        dgroups, cgroups, dpts, cpts, total = _deal(flat, fn, job, n_in, n_out)
        worst = max(sum(_driver_rate(flat, fn, e, p) for e, p in g) for g in dgroups)
        if worst > 2 * lane + 1e-9:
            refused.append(f"gathered into {n_in} belts one gets {worst:.1f}/s, more than its "
                           f"two lanes ({2 * lane:.1f}/s)")
            continue
        plans.append((s, n_in, n_out, dgroups, cgroups, dpts, cpts))
    if not plans:
        return None, f"{what}: " + ("; ".join(refused) or
                                    f"no balancer of {least} belts or more is measured"), None
    terrain = frozenset(terrain)
    spans = _ug_spans(cat, ents)
    ends = set(job.ends())
    base = _ground(cat, ents, frames, js, rib.nets, terrain, avoid) - ends
    grid = _Bounded(base, box, spans, ctx=ctx)
    keep = _keep_off(job)
    tried = []
    spent = [0]             # belt routes spent (``_ROUTES``)
    # `balance lane` (N3): each output's lanes even too, the balancers with a lane mixer
    mix = getattr(fn, "mode", None) == "balance" and getattr(fn, "level", None) == "lane"
    for size, n_in, n_out, dgroups, cgroups, dpts, cpts in plans:
        if spent[0] >= _ROUTES:
            break
        variants = []
        # N3 (card 0031): the small one first; the throughput-unlimited one where it finds no
        # place, or alone where the judge found the small one's placing short (rank size + 0.5)
        for small in (True, False):
            if small and (size == 2 or least == size + 0.5):
                continue
            rows = template(size, small, mix)
            if rows is not None:
                variants.append((size, n_in, n_out, dgroups, cgroups, dpts, cpts, small, mix, rows))
        got = _route_size(cat, net, job, fn, flat, belts, variants, grid, box, keep, ents, frames,
                          js, limit, terrain, avoid, allow, ctx, NetJob, _route_one, spent, tried)
        if got is not None:
            return got
    ss = sorted({p[0] for p in plans})
    sizes = (", ".join(str(s) for s in ss[:-1]) + " or " if len(ss) > 1 else "") + str(ss[-1])
    return None, (f"{what}: every driver must reach every consumer (the default reach), so its "
                  f"belts are joined by a balancer of {sizes} belts; none was placed: "
                  + "; ".join(tried)), None


def _route_size(cat, net, job, fn, flat, belts, variants, grid, box, keep, ents, frames, js,
                limit, terrain, avoid, allow, ctx, NetJob, _route_one, spent, tried):
    """The balancers of one size (``variants``: its plain and small templates) at their places:
    -> the first flawless placing, else the least flawed (``_AFTER``, the fallback below), else
    None (``tried`` says why)."""
    from .ribbons import _keyed
    best = None             # (flaws, result) the first placed with a flaw, kept while others are tried
    after = 0               # places tried since
    fallback = False        # ``_AFTER`` spent with a flaw: each other balancer at one place
    clean = []              # (pieces, result) flawless, placed in the fallback
    # the places of each balancer are placed in the nearest-first order alone; the two other orders
    # (as the groups stand, reversed) only where that placed nothing anywhere, at the places it tried
    seen = {}
    for orders in ((0,), (1, 2)):
        if best is not None or spent[0] >= _ROUTES:
            break
        for size, n_in, n_out, dgroups, cgroups, dpts, cpts, small, mix, rows in variants:
            label = f"b{size}{'-mix' if mix else ''}{'-small' if small else ''}"
            if orders == (0,):
                places = _spread(_places(cat, grid, box, rows, dpts, cpts, keep), _TRIES)
                if not places:
                    tried.append(f"{label}: no free place for it in the box")
                    continue
            else:
                places = seen.get(label, ())
                if not places:
                    continue
                label_t = label + " in the other orders"
            last, n_tried, n_placed, left = None, 0, 0, ""
            for place in places:
                cost, r, ox, oy, spec, gin, gout = place
                if fallback:
                    if n_placed:
                        break           # its first place that places is enough
                elif best is not None:
                    after += 1
                    if after > _AFTER:
                        break
                if n_tried >= _GIVE_UP and not n_placed:
                    left = (f" (the first {n_tried} placed nothing: the {len(places) - n_tried} "
                            "farther places were not tried)")
                    break
                if spent[0] >= _ROUTES:
                    left = f" (the search's {_ROUTES} belt routes were spent)"
                    break
                n0 = spent[0]
                n_tried += 1
                if orders == (0,):
                    seen.setdefault(label, []).append(place)
                got = _place(cat, net, job, fn, flat, spec, ox, oy, gin, gout, dgroups, cgroups,
                           ents, frames, js, box, limit, terrain, avoid, allow, ctx, NetJob,
                           _route_one, spent, orders)
                timing.note(f"balancer {net} {label} orders {orders} place {ox},{oy} r{r} "
                            f"cost {cost}: " + (f"failed ({got[:90]})" if isinstance(got, str)
                                                else f"placed, {got[2]} flaws")
                            + f", {spent[0] - n0} routes")
                if isinstance(got, str):
                    last = got
                    continue
                n_placed += 1
                carriers, texts, flaws = got
                n_split = sum(1 for e in carriers if e.name == "splitter")
                text = (f"{belts} belts joined by a balancer of {size} ({label}, {n_split} "
                        f"splitters) at {ox},{oy}: its drivers gathered in {n_in} groups, its "
                        f"consumers dealt out in {n_out}; " + "; ".join(texts))
                summary = (f"balancer  {net}: {label} at {ox},{oy} turned {r}, {n_in} belts in, "
                           f"{n_out} out (every driver reaches every consumer, N3)")
                res = ({net: _keyed(net, carriers)}, {net: text}, summary)
                if not flaws:
                    if not fallback:
                        return res
                    clean.append((len(carriers), len(clean), res))
                    continue
                if best is None or flaws < best[0]:
                    best = (flaws, res)
            tried.append(f"{label if orders == (0,) else label_t}: {n_tried} places tried{left}, "
                         f"the last: {last}")
            if spent[0] >= _ROUTES:
                break
            if best is not None and after > _AFTER:
                # TEST: N3 N4 tests/test_router_p28_fixes.py (wide(4, 5): the 4-belt balancer
                #       short at every place, the 2-belt one flawless)
                fallback = True
    if clean:
        return min(clean)[2]
    if best is not None:
        return best[1]
    return None


def _place(cat, net, job, fn, flat, spec, ox, oy, gin, gout, dgroups, cgroups, ents, frames, js,
         box, limit, terrain, avoid, allow, ctx, NetJob, _route_one, spent=None, orders=None):
    """The balancer at ``ox, oy`` with its gathering and dealing belts: -> (carriers, texts) or a
    reason. ``orders``: the indices of ``_orders`` to try (None: all); ``spent``: the search's
    belt routes so far, [n]."""
    from .route import _driver_rate, _lane_cap
    bal = []
    for k, (name, cell, h, attrs) in enumerate(spec):
        a = {"net": net}
        if attrs.get("ug"):
            a["ug"] = attrs["ug"]
        bal.append(fkpmod.at(cat, f"~{net}/z{k}", name, (cell[0] + ox, cell[1] + oy), h * 4, a))
    parts = []
    lane = getattr(fn, "lane_cap", None) or _lane_cap(cat)
    for k, (g, (tile, h)) in enumerate(zip(dgroups, gin)):
        p = NetJob(net, goals=[(tile, h)], owners=list(job.owners), drops=dict(job.drops))
        for entry, path in g:
            (p.sources if isinstance(entry[0], str) else p.starts).append(entry)
            p.drv.append((entry, path))
        rates = {(e[0] if isinstance(e[0], str) else tuple(e[0])): _driver_rate(flat, fn, e, pa)
                 for e, pa in g}
        if len(g) >= 2 and sum(rates.values()) > lane + 1e-9:
            p.wide, p.rates, p.items = True, rates, tuple(fn.items)
        parts.append(("in", k, p, _d(_centroid([_at(e) for e, _pa in g]), tile)))
    for k, (g, (tile, h)) in enumerate(zip(cgroups, gout)):
        p = NetJob(net, starts=[(tile, h)], owners=list(job.owners))
        for t, kind in g:
            (p.goals if kind == "goal" else p.taps).append(t)
        parts.append(("out", k, p, _d(_centroid([_cat_at(c) for c in g]), tile)))
    why, best = None, None
    timing.count("balancer: places placed")
    for k_order, order in enumerate(_orders(parts)):
        if orders is not None and k_order not in orders:
            continue
        if spent is not None and spent[0] >= _ROUTES:
            why = why or f"at {ox},{oy}: the search's {_ROUTES} belt routes were spent"
            break
        got = _place_order(cat, net, order, list(ents) + bal, frames, js, box, limit, terrain, avoid,
                         allow, ctx, _route_one, spent)
        timing.note(f"  order {k_order}: " + ("failed" if isinstance(got, str)
                                              else f"placed, {got[2]} flaws"))
        if isinstance(got, str):
            why = why or f"at {ox},{oy}: {got}"
            continue
        placed, texts, flaws = got
        if best is None or flaws < best[2]:
            best = (bal + placed, texts[:1], flaws)
        if not flaws:
            break
    return best if best is not None else why


def _at(entry):
    return _mid(entry[1]) if isinstance(entry[0], str) else tuple(entry[0])


def _cat_at(c):
    t, kind = c
    return tuple(t[0]) if kind == "goal" else _mid(t[1])


def _orders(parts):
    """The orders the gathering and dealing belts are placed in: each side nearest its balancer
    end first (a far group's belt placed first runs past a near group's machines and takes the
    tiles their hands need), then in the order they stand, then the other way."""
    ins = [p for p in parts if p[0] == "in"]
    outs = [p for p in parts if p[0] == "out"]
    near = lambda ps: sorted(ps, key=lambda p: (p[3], p[1]))
    out, seen = [], set()
    for o in (near(ins) + near(outs), ins + outs, ins[::-1] + outs[::-1]):
        key = tuple((p[0], p[1]) for p in o)
        if key not in seen:
            seen.add(key)
            out.append(o)
    return out


def _place_order(cat, net, parts, ents, frames, js, box, limit, terrain, avoid, allow, ctx,
               _route_one, spent=None):
    now = list(ents)
    placed_all, texts, flaws = [], [], 0
    for i, (side, k, p, _dist) in enumerate(parts):
        sub = {key: v for key, v in js.items() if key != net}
        for m, (_s, _k, q, _d2) in enumerate(parts):
            if m != i:
                sub[f"{net}#{m}"] = q
        sub[net] = p
        timing.count("balancer: belt routes (_route_one)")
        if spent is not None:
            spent[0] += 1
        got, text = _route_one(cat, p, now, frames, sub, box, limit, terrain, avoid, None, allow,
                               ctx=ctx)
        if got is None:
            return f"{'the gathering belt' if side == 'in' else 'the dealing belt'} {k}: {text}"
        placed_all += got
        now += got
        texts.append(text)
        # a flaw: the search left a consumer short, or placed a wide group on one lane
        if p.short or any(str(n).startswith("one lane") for n in p.notes):
            flaws += 1
    return placed_all, texts, flaws
