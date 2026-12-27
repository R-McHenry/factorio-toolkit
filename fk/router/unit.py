"""One unit's call (B9, G26, U2): the frame it is searched in, its content key, the search,
its hull.

A unit is searched in the frame of the four quarter-turned views of its layout whose entities
sort first (``_frame_of``, G26), so every turn of a design is one problem to the search; its
results are turned back, the cells its texts name too (``_unframed``). ``prepare`` poses the call
and keys everything the search reads (U2); ``route_unit`` runs the search once and returns the
unit's record with its hull (B9).
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from ..geom import Transform
from ..layout.record import Entity, InstRec, owner_kind
from .. import force as _force
from . import standing as st
from . import timing
from .problem import Call, pose
from . import answer
from .answer import _owner_nets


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
    from ..compile import content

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
        tuple(sorted(car.blocked)), tuple(sorted(car.kept_off)), tuple(sorted(car.no_ground)),
        tuple(sorted(car.no_underground)), tuple(sorted(car.ug_ends)),
        tuple(sorted(car.stale.items())),
        tuple(sorted((n, pieces(v)) for n, v in car.patch.items())),
        tuple(sorted((n, pieces(v)) for n, v in car.seeds.items())),
        tuple(sorted(car.stand_ins)), tuple(car.keep), car.fresh,
        pieces(car.layout.entities.values()),
        tuple(sorted((p, r.x, r.y, r.rot) for p, r in car.layout.insts.items())),
        tuple(records))


def prepare(design, layout, table, unit: str, nets, records, options, catalog=None, plan=None,
            units=()) -> Prepared:
    """The call for ``nets`` (group names) of one unit, made ready and keyed (U2). The search runs
    in the frame ``_frame_of`` names; ``Prepared.key`` holds everything it reads."""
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
        from .options import Obstacles
        obs = options.obstacles
        options = dataclasses.replace(
            options,
            keep_off=frozenset(t.cell(*c) for c in options.keep_off),
            obstacles=Obstacles(
                blocked=frozenset(t.cell(*c) for c in obs.blocked),
                no_underground=frozenset(t.cell(*c) for c in obs.no_underground),
                ug_ends=tuple((t.cell(*xy), name, (h + t.rot) % 4, kind)
                              for xy, name, h, kind in obs.ug_ends),
            ),
        )
    every = st.groups(design, layout, table, units)
    gs = [g for g in every if g.name in set(nets)]
    car = pose(design, layout, table, options, catalog, gs, plan)
    others = _port_cells(g for g in every if g.name not in set(nets))
    car.blocked = frozenset(car.blocked) | others
    key = _carried_key(car, plan, unit, nets, records)
    return Prepared(key, car, layout, plan, options, sub, back)


def _port_cells(groups) -> frozenset:
    """The cell each edge port of ``groups`` needs its net's piece on (M16). A call holds the
    ports of the nets it does not search (``only``, ``skip``, another unit's) shut to the nets
    it does, as it holds its own nets' ends from each other: a route through one leaves that
    net no way to its port afterwards."""
    # TEST: S6 tests/test_router_keep_off_ends.py
    from ..judge.flat import across
    return frozenset(tuple(c.edge[0]) if c.inner else tuple(across(c.edge))
                     for g in groups for c in g.conns if c.edge is not None)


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
    hook, so what the nets placed before it were told to ``on_net`` stands; the search's answer of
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
                kept_seeds=rows(car.kept_seeds), hands_allow=car.hands_allow,
                no_underground=car.no_underground, ug_ends=car.ug_ends,
                kept_off=car.kept_off)
    except _Stopped:
        return None, landed, True
    finally:
        routemod.PROGRESS, routemod.PROGRESS_EVERY = was
    res.layout = rowsmod.leave(res.layout, cat, node)
    return res, landed, False


def _search(design, layout, table, unit, nets, options, stop, progress, catalog, plan, units,
            car, key):
    """The search itself, in the frame ``layout`` is in. Runs once with no judged retry loop."""
    from .result import UnitRec
    with timing.span("kernel: search"):
        res, landed, stopped = _call(car, options, stop, progress)
    with timing.span("answer.read"):
        new, recs, found = answer.read(car, res, landed, unit, plan, stopped)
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
