"""One unit's call (B9, G26, U2): the frame it is searched in, its content key, the search and
the second loop, its hull.

A unit is searched in the frame of the four quarter-turned views of its layout whose entities
sort first (``_frame_of``, G26), so every turn of a design is one problem to the search; its
results are turned back, the cells its texts name too (``_unframed``). ``prepare`` poses the call
and keys everything the search reads (U2); ``route_unit`` searches, settles (``again``) and
returns the unit's record with its hull (B9).
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from ..geom import Transform
from ..layout.record import Entity, InstRec, owner_kind
from .. import force as _force
from .result import FAILED, GROWN, KEPT
from . import standing as st
from . import timing
from .problem import Call
from . import answer
from .answer import _owner_nets
from .lanes import _patched
from .again import _busy_again, _laid_again, _met, _riders_kept
from .problem import pose


#: the name of the temporary node a unit is searched in (G26)
_VIEW = "~view"


@dataclass
class Prepared:
    """One unit's call made ready (U2): the search's inputs in the frame the search runs
    in, and ``key``, the content key of everything the search reads. A call with the same key
    gives the same routes."""
    key: str
    car: Call
    layout: object                  # the layout in the search's frame
    plan: object
    options: object                 # the options in that frame
    frame: object                   # the temporary node the search runs in, or None for the layout's own
    back: object                    # the transform from that frame to the layout's node


def _frame_signature(layout, t, node):
    """The entities of ``layout`` as a node placed by ``t`` sees them, as one sorted tuple,
    shifted to its own corner: two layouts that are one turned copy of the other give the same
    tuple in the frames that undo the turn."""
    rows = []
    for k, e in layout.entities.items():
        p = e.piece._apply(t, node)
        rows.append((p._x, p._y, k, e.name, -1 if p._d is None else p._d))
    if not rows:
        return ()
    x0, y0 = min(r[0] for r in rows), min(r[1] for r in rows)
    return tuple(sorted((x - x0, y - y0, k, n, d) for x, y, k, n, d in rows))


def _view(node, turn):
    """A node placed in ``node`` at its origin, turned ``turn`` quarter turns. It is left out of
    the parent's children, so the tree is as it was; its values still convert with the tree's."""
    from ..geom import Node
    sub = Node(_VIEW, node, Transform(0, 0, turn))
    del node.children[_VIEW]
    return sub


def _frame_of(layout):
    """The frame a unit is searched in (G26): of the four quarter-turned views of the layout the
    one whose entities sort first. The carried search breaks ties and orders its work by cell,
    so a design placed at another turn is a different problem to it; seen in this frame every
    turn of a design is the same one. -> (the turn, 0 to 3)."""
    if layout.node is None or not layout.entities:
        return 0
    node, best, pick = layout.node, None, 0
    for m in range(4):
        sub = _view(node, m)
        sig = _frame_signature(layout, node.to_node(sub), sub)
        if best is None or sig < best:
            best, pick = sig, m
    return pick


def _rebased(layout, sub, t):
    """``layout`` read in the node ``sub`` (``t`` takes the layout's node to it)."""
    ents = {k: Entity(k, e.name, e.piece._apply(t, sub), e.attrs)
            for k, e in layout.entities.items()}
    insts = {p: InstRec(p, r.kind, *t.cell(r.x, r.y), (r.rot + t.rot) % 4, r.area)
             for p, r in layout.insts.items()}
    return layout._replace(node=sub, entities=ents, insts=insts)


def _carried_key(car, plan, unit, nets, records):
    """The content key of what a search reads (U2): the nets' ends with their figures and the
    ask rows, the settings that apply, the standing pieces the search grows or starts from, the
    ground it must keep off (every other entity, the cells to stay off, the other units' records)
    and what each net is to do."""
    from ..build import content

    def pieces(rows):
        out = []
        for e in rows:                  # the search's rows (``rows.Entity``)
            k, name, (x, y), d, attrs = e.key, e.name, e.cell, e.dir, e.attrs
            out.append((k, name, x, y, d, tuple(sorted((str(a), str(b)) for a, b in attrs.items()))))
        return tuple(sorted(out))
    return content.key(
        "route_unit", unit,
        tuple((n, getattr(plan, "word", lambda _: "")(n)) for n in sorted(nets)),
        tuple((n, car.groups[n]) for n in sorted(car.groups)),
        tuple(sorted(car.failed.items())), tuple(sorted(car.chosen.items())),
        car.asks.rows, tuple(sorted((n, a) for n, a in car.asks.nets.items())),
        tuple(sorted((n, s) for n, s in car.net_settings.items())),
        car.hands_allow, car.ug, tuple(sorted(car.costs.items())), car.limit, car.bounds,
        tuple(sorted(car.blocked)), tuple(sorted(car.no_ground)), tuple(sorted(car.stale.items())),
        tuple(sorted((n, pieces(v)) for n, v in car.patch.items())),
        tuple(sorted((n, pieces(v)) for n, v in car.seeds.items())),
        tuple(sorted(car.stand_ins)), tuple(car.keep), car.fresh,
        pieces(car.layout.entities.values()),
        tuple(sorted((p, r.x, r.y, r.rot) for p, r in car.layout.insts.items())),
        tuple(records))


def prepare(design, layout, table, unit: str, nets, records, options, catalog=None, plan=None,
            units=()) -> Prepared:
    """The call for ``nets`` (group names) of one unit, made ready and keyed (U2). The search runs
    in the frame ``_frame_of`` names; ``Prepared.key`` covers everything it reads."""
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()
    turn = _frame_of(layout)
    node, sub, back = layout.node, None, None
    if turn:
        sub = _view(node, turn)
        t = node.to_node(sub)
        back = sub.to_node(node)
        layout = _rebased(layout, sub, t)
        if plan is not None:
            plan = st.Plan(_rebased(plan.layout, sub, t), plan.nets)
        options = dataclasses.replace(
            options, keep_off=frozenset(t.cell(*c) for c in options.keep_off))
    gs = [g for g in st.groups(design, layout, table, units) if g.name in set(nets)]
    car = pose(design, layout, table, options, catalog, gs, plan)
    key = _carried_key(car, plan, unit, nets, records)
    return Prepared(key, car, layout, plan, options, sub, back)


def route_unit(design, layout, table, unit: str, nets, records, options, stop=None,
               progress=None, catalog=None, plan=None, units=(), prepared=None):
    """Search routes for ``nets`` (group names) of one unit. Returns (layout, routes, unit
    record, findings, finished). ``prepared`` is what ``prepare`` gave for these arguments."""
    # TEST: G22 every number handed to the router is read by naming the layout's system
    # TEST: G26 the router gives rotated routes of equal cost for a design at turns 0-3
    # TEST: U2 a change to the ask rows, the options or the ground alone gives another key
    if catalog is None:
        from ..facts.catalog import Catalog
        catalog = Catalog.load()
    prep = prepared or prepare(design, layout, table, unit, nets, records, options, catalog, plan,
                               units)
    node = layout.node
    out = _search(design, prep.layout, table, unit, nets, prep.options, stop, progress, catalog,
                  prep.plan, units, prep.car, prep.key)
    if prep.frame is None:
        return out
    # back to the layout's own frame: pieces, chosen edges
    new, recs, rec, found, finished = out
    t = prep.back
    ents = {k: Entity(k, e.name, e.piece._apply(t, node), e.attrs)
            for k, e in new.entities.items()}
    new = new._replace(node=node, entities=ents, insts=layout.insts)
    recs = tuple(dataclasses.replace(r, edges=tuple((p, e.in_(node)) for p, e in r.edges),
                                     reason=_unframed(r.reason, t))
                 for r in recs)
    found = tuple(_finding_unframed(f, t) for f in found)
    return new, recs, rec, found, finished


#: a cell the router names in a text ("at 3,-4", "share 3,-4"): two integers joined by a comma
_CELL_TEXT = None


def _unframed(text, t):
    """``text`` with every cell it names turned from the searched frame to the layout's (G26):
    the router writes "at x,y" in the frame it searched in."""
    # TEST: G26 a router text naming a cell names the same cell for a design at turns 0-3
    global _CELL_TEXT
    if not text or t is None:
        return text
    if _CELL_TEXT is None:
        import re
        _CELL_TEXT = re.compile(r"(?<![\w.,-])(-?\d+),(-?\d+)(?![\w.,])")

    def fix(m):
        x, y = t.cell(int(m.group(1)), int(m.group(2)))
        return f"{x},{y}"
    return _CELL_TEXT.sub(fix, text)


def _finding_unframed(f, t):
    out = f
    for name in ("msg", "advice", "where"):
        v = getattr(f, name, None)
        if isinstance(v, str):
            w = _unframed(v, t)
            if w != v:
                out = dataclasses.replace(out, **{name: w})
    return out


class _Stopped(Exception):
    """The stop request answered true between nets (B6). Raised from the search's own per-net
    hook, so what the nets laid before it were told to ``on_net`` stands; the search's answer of
    the stopped call is not returned."""


def _call(car: Call, options, stop, progress):
    """Run the search on call ``car`` (``route.route_layout``). Returns (the search's Routed or
    None, {net: carriers landed}, stopped?). ``stop`` (B6) is polled before each net is searched
    and each time one lands; ``progress`` is told a line of text, in place of
    ``route.PROGRESS``, for the length of the call."""
    from .search import avail as availmod, rows as rowsmod, route as routemod
    cat, node = car.cat, car.node
    landed = {}

    def on_net(net, status, carriers, why, took):
        if stop is not None and stop():
            raise _Stopped(f"stopped after {net}")
        carriers = [rowsmod.entity_out(cat, e, node) for e in carriers]
        if status == "routed":
            landed[net] = list(carriers)
        if progress is not None:
            progress(f"{net}: {status}" + (f" ({why})" if why and status != "routed" else ""))

    def asked(net, which, k, n):
        if stop():
            raise _Stopped(f"stopped before {net}")
        return None

    if not car.flat.nets:
        return None, landed, False

    def rows(table):
        """{net: rows} -> {net: copies of them}, None for none (the search's own to change)."""
        return {n: [rowsmod.row_copy(e) for e in v] for n, v in table.items()} if table else None
    was = (routemod.PROGRESS, routemod.PROGRESS_EVERY)
    if progress is not None:
        routemod.PROGRESS = progress
    try:
        with availmod.using(None):
            res = routemod.route_layout(
                car.flat, rowsmod.copied(car.layout), cat, bounds=rowsmod.box_in(car.bounds),
                limit=car.limit, blocked=car.blocked, patch=rows(car.patch), ug=car.ug,
                on_net=on_net, on_reach=asked if stop is not None else None,
                seeds=rows(car.seeds), keep=car.keep, stale=car.stale or None,
                hand_size=tuple(_force.hands()),        # F2: the stated force
                costs=car.costs or None, net_settings=car.net_settings, asks=car.asks,
                kept_seeds=rows(car.kept_seeds), hands_allow=car.hands_allow)
    except _Stopped:
        return None, landed, True
    finally:
        routemod.PROGRESS, routemod.PROGRESS_EVERY = was
    res.layout = rowsmod.leave(res.layout, cat, node)
    return res, landed, False


def _search(design, layout, table, unit, nets, options, stop, progress, catalog, plan, units,
            car, key):
    """The search itself, in the frame ``layout`` is in."""
    from .result import UnitRec
    gs = [g for g in st.groups(design, layout, table, units) if g.name in set(nets)]
    with timing.span("kernel: first search"):
        res, landed, stopped = _call(car, options, stop, progress)
    with timing.span("answer.read"):
        new, recs, found = answer.read(car, res, landed, unit, plan, stopped)
    sizes = dict(getattr(res, "balancers", None) or {})     # {carried net: balancer size}
    last_sizes = {}                                         # the last ``lay_again``'s

    def lay_again(new, names, recs, found, stopped, shared=(), bal_min=None):
        """``names`` laid again from nothing on ``new``: the layout, the rows and findings with
        theirs put in place of the first search's, and whether the search was stopped."""
        plan2 = st.Plan(layout=new, nets=tuple((n, st.FRESH if n in names else w, why)
                                               for n, w, why in plan.nets))
        gs2 = [g for g in gs if g.name in names]
        base = new.with_entities(remove=[e.key for n in names for e in new.route_of(n)
                                         if e.owned_by != "player"])
        with timing.span("grow: lay again (search)"):
            car2 = pose(design, base, table, options, catalog, gs2, plan2, shared=shared,
                        bal_min=bal_min)
            res2, landed2, stopped = _call(car2, options, stop, progress)
            last_sizes.clear()
            last_sizes.update(getattr(res2, "balancers", None) or {})
            if bal_min is None:
                # the nets laid again here: their balancers now are these
                for c in [c for c in sizes if car.parts.get(c, c) in names]:
                    del sizes[c]
                sizes.update(last_sizes)
            lay2, recs2, found2 = answer.read(car2, res2, landed2, unit, plan2, stopped)
        recs = tuple(r for r in recs if r.net not in names) + tuple(_laid_again(r) for r in recs2)
        found = tuple(f for f in found if f.where not in names) + found2
        return lay2, recs, found, stopped

    # S2: a standing route that connects and meets its asks is kept; one that must reach more or
    # carry more is grown from what stands (the router is told it is stale, so it grows a route
    # it finds whole by its own reading). Only a route that cannot be grown is laid again, and
    # the row says so: a growth the router could not make, or one that leaves the judge's asks
    # unmet and that laying the net again meets.
    if plan is not None and not stopped:
        failed_grow = [r.net for r in recs if plan.word(r.net) == st.GROW
                       and r.state == FAILED and _patched(car, r.net)]
        if failed_grow:
            new, recs, found, stopped = lay_again(new, failed_grow, recs, found, stopped)
        grown = [r.net for r in recs if plan.word(r.net) == st.GROW and _patched(car, r.net)
                 and r.state in (GROWN, KEPT) and not stopped]
        for n in grown:
            if _met(design, new, table, n, catalog, gs, options, layout) is not False:
                continue
            lay2, recs2, found2, stop2 = lay_again(new, [n], recs, found, stopped)
            if not stop2 and _met(design, lay2, table, n, catalog, gs, options, layout) is True:
                new, recs, found = lay2, recs2, found2
        new, recs, found = _riders_kept(design, layout, table, catalog, plan, new, recs, found)
    if plan is not None and not stopped:
        # F1, H1 (pass 38): nets held to one lane whose ends share belts with other nets'
        # lanes, where any of them failed: laid again one at a time, the net with the fewest
        # shared ends first, so the partners stand when the net that meets several of them is
        # laid, and it meets each partner's belt on its own lane (a host). Kept where fewer of
        # them fail
        ends_of = {}
        for n, k in getattr(car.flat, "shared_ends", ()):
            ends_of.setdefault(n, set()).add(k)
        cluster = sorted(ends_of, key=lambda n: (len(ends_of[n]), n))
        failed = {r.net for r in recs if r.state == FAILED}
        if set(cluster) & failed and len(cluster) > 1:
            cur = new.with_entities(remove=[e.key for n in cluster for e in new.route_of(n)
                                            if e.owned_by != "player"])
            recs2, found2, stop2 = recs, found, stopped
            for n in cluster:
                cur, recs2, found2, stop2 = lay_again(cur, [n], recs2, found2, stop2,
                                                      shared=car.flat.shared_ends)
                if stop2:
                    break
            still = {r.net for r in recs2 if r.state == FAILED}
            if not stop2 and len(set(cluster) & still) < len(set(cluster) & failed):
                new, recs, found = cur, recs2, found2
    chosen = {}                     # {carried net: the smallest balancer size it may take}
    if not stopped:
        # N2 (card 0019, pass 43): a wide net is laid with the smallest balancer that holds its
        # belts first; where the judge finds that laying short of an ask, it is laid with the
        # next size, and the first size whose laying meets every ask is kept. Where none does,
        # the laying the judge finds least short is kept (the smaller on a tie)
        # TEST: N2 tests/test_router_p43_balancer_size.py hourglass-16to16 r3 lays the 2-belt
        #       balancer; a design whose 2-belt laying is short keeps the 4-belt one
        from .search.widebal import SIZES
        from .tiers import retier
        from .readings import judge_net
        from .again import _shortfall
        by_group = {}
        for cnet, size in sorted(sizes.items()):
            by_group.setdefault(car.parts.get(cnet, cnet), {})[cnet] = size
        for g, parts in sorted(by_group.items()):
            rec = next((r for r in recs if r.net == g), None)
            if rec is None or rec.state == FAILED or stopped:
                continue

            def reading(lay):
                try:
                    j = judge_net(design, retier(lay, gs, options, catalog, {g}, design,
                                                 standing=layout), table, g, catalog=catalog)
                except NotImplementedError:
                    return None, 0.0
                return st._satisfied(j, g), _shortfall(j, g)[1]
            ok, gap = reading(new)
            timing.note(f"balancer size {g}: {parts} met {ok} gap {gap:.3f}")
            if ok is not False:
                continue
            keep = (gap, new, recs, found, dict(parts))
            cur = dict(parts)
            while not stopped:
                ask = {c: next((s for s in SIZES if s > z), None) for c, z in cur.items()}
                if any(v is None for v in ask.values()):
                    break
                lay2, recs2, found2, stop2 = lay_again(new, [g], recs, found, stopped,
                                                       bal_min=dict(chosen, **ask))
                if stop2:
                    stopped = True
                    break
                rec2 = next((r for r in recs2 if r.net == g), None)
                got = {c: last_sizes.get(c) for c in ask}
                if rec2 is None or rec2.state == FAILED or any(v is None for v in got.values()):
                    break                   # no larger balancer lays
                ok2, gap2 = reading(lay2)
                timing.note(f"balancer size {g}: {got} met {ok2} gap {gap2:.3f}")
                if ok2 or gap2 < keep[0] - 1e-6:
                    keep = (gap2, lay2, recs2, found2, dict(got))
                if ok2:
                    break
                cur = got
            _gap, new, recs, found, kept_sizes = keep
            if kept_sizes != parts:
                why = (f"laid with a balancer of {', '.join(map(str, sorted(set(kept_sizes.values()))))}"
                       f" belts: the judge finds the laying with "
                       f"{', '.join(map(str, sorted(set(parts.values()))))} short of an ask (N2)")
                recs = tuple(dataclasses.replace(r, reason=why) if r.net == g else r
                             for r in recs)
            chosen.update(kept_sizes)
    if not stopped:
        with timing.span("busy_again (all)"):
            new, recs, found, stopped = _busy_again(design, layout, table, unit, options,
                                                    catalog, plan, units, gs, new, recs, found,
                                                    stop, progress, bal_min=chosen)
    recs = tuple(sorted(recs, key=lambda r: r.net))
    hull = _hull(design, new, catalog, unit, [r.net for r in recs])
    rec = UnitRec(unit, key, hull=hull, nets=tuple(sorted(nets)))
    return new, recs, rec, found, not stopped


def _hull(design, layout, cat, unit, nets):
    """The cells the unit's entities and routes cover, in the unit's own system (B9, U2)."""
    node = layout.node
    try:
        own = design.node(unit) if unit else design.root
    except KeyError:                       # a design whose instances have no nodes of their own
        own = node
    cells = set()
    for e in layout.entities.values():
        o = e.owner
        inside = (o == unit or o.startswith(unit + "/")) if unit else owner_kind(o) == "instance"
        if owner_kind(o) == "net":
            inside = bool(set(_owner_nets(o)) & set(nets))
        if not inside:
            continue
        for c in layout.cells(cat, e):
            cells.add(node.cell(*c).in_(own).xy(own))
    return tuple(sorted(cells))


def route_net(design, layout, table, net: str, records, options, stop=None, catalog=None,
              plan=None, units=()):
    """Search a route for one net."""
    return route_unit(design, layout, table, "", [net], records, options, stop=stop,
                      catalog=catalog, plan=plan, units=units)
