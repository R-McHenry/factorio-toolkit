"""The one crossing between the project's forms and the carried router's (G7 note, G22).

The carried router (``fk.router.carried``) keeps a private form: its own netlist records, a
layout in game centres, its own settings words. This module is the only code that imports it.
Going in, every number is read by naming the layout's system (G22) and converted; coming out,
the carriers the router laid become ``fk.layout.Entity`` rows keyed ``~net/...`` in the layout's
system, and its failures become findings (J2).

What crosses, in:

- the design's nets of the unit, with each connection's port resolved to cells or an edge (J7)
  and its figure from the ask table (A3);
- the standing layout: the player's entities, the standing routes with their owners (S1), the
  hulls of units already routed (B9);
- options: effort (P2), sharing (H3), cells to stay off (Z5), work limit (U5), the stop request
  and progress callbacks (B6).

Out: the route pieces, each net's state, cost and work, the unit's key parts and hull.

**How a design is handed over.** The carried router reads a netlist of old template kinds. Here
no instance is handed over as one: each entity stands in the layout as it is, and each end of a
net is a *named machine* of a Literal, which the router reaches as it reaches a Literal's
machines (an inserter beside it on a free tile).

- A **cell port** is the entity that stands on its cells (``Port.machine`` when the design names
  one). The router lays the inserter at it (M17).
- An **edge port** is the carrier across a frame edge. The router meets it on the cell across
  the edge from outside the module, and on the cell inside when the net is written inside the
  module (J7, ``FlatConn.inner``). Where an entity of the layout already stands on the cell
  that gives the carried form its tile, that entity is the end; where none does, a stand-in belt
  (a pipe for a fluid) of the owner ``@<port>`` is added to the carried layout for the length of
  the call and taken out of the result.
- An edge port with no edge pinned (G14) has its edge chosen here: the cell on the named side of
  the instance's area nearest the net's other ends, free of entities. The chosen edge is on
  ``RouteRec.edges``.
- Every instance's area that has no instance inside it is ground nothing else may take (M14); it
  is blocked, with the cells ``Options.keep_off`` names (Z5). The carried router is never given a
  sealed module: a unit is the set of nets written in it (M15), and the routes of the units
  inside it stand in the layout as ground.
"""
from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass, field

from .. import config
from .. import force as _force
from ..design.model import CELL, DRIVER, EDGE
from ..geom import cells as C
from ..geom import Transform
from ..layout.record import Entity, InstRec, key_owner, net_owner, owner_kind
from ..report import Finding
from .result import (FAILED, GROWN, HELD, KEPT, ROUTED, UNFINISHED, RouteRec)
from . import standing as st
from . import timing
from ..judge import flat as flatmod
from .problem import Carried, Stopped, _FNet, _Flat, _Inst, _Machine
from .ground import (_MARGIN, _area_cells, _choose_edge, _leaf_area_cells, _scope_cells,
                     _unit_cells)
from .settings import _hands_allow, settings_of
from .readings import _JUDGED, _JUDGED_MAX, _attr_word, _layout_sig, judge_net, net_met
from .answer import (_HAND, _PRICE, _lane_alias, _owner_nets, _part_renamed, _project_entity,
                     _renamed, from_carried)
from .ends import (_BELT, _BELT_KINDS, _EDGE_CARRIERS, _FEED, _PIPE, _PIPES, _Carrier,
                   _ask_table, _belts_of, _carried, _carried_fluid, _carrier_end, _closure,
                   _end, _flat, _hand_missing, _line_end, _machine_end, _need_inst,
                   _own_seed, _owner_rot, _pipe_continue, _pipe_end, _port_cells, _reach,
                   _reduce, _split, cellsets_of)
from .ends import pose as _pose_ends
from .lanes import (_belt_end_loads, _driver_lanes, _lane_apart, _lane_group, _lane_names,
                    _lane_targets, _lines_lane_need, _live_lanes, _pair_entity, _pair_names,
                    _patched, _whole_belt_share)
from .lanes import pose as _pose_lanes
from .tiers import _TIER_PREFIX, _lane_cap_of, _lane_need, _tiers, _top_rate, retier

__all__ = ["to_carried", "from_carried", "settings_of", "Carried", "Stopped"]


# -- the way in -----------------------------------------------------------------------------------

def _fkp_entity(fkp, e, node):
    piece = e.piece if e.piece.node is node else e.piece.in_(node)
    return fkp.Entity(e.key, e.name, piece, dict(e.attrs))


def to_carried(design, layout, table, options, catalog, gs, plan, units=(), seeds_in=None,
               fresh=(), keep=(), boost=None) -> Carried:
    """The carried router's inputs for the groups ``gs`` (``standing.Group``): their flat netlist,
    the layout, the sizing table and the settings. ``plan`` is the ``standing.Plan`` the groups
    were sorted by; the nets it sends to be grown or seeded have their standing pieces moved from
    the layout to the router's ``patch`` and ``seeds`` (S2, S4). ``boost``: {driver port: factor}
    the router sizes that driver end's hands for its figure times the factor (``_busy_again``:
    a drop onto a busy lane delivers less than the hand's rate, F1)."""
    from .carried import fkp, routesettings
    node = layout.node
    cat = catalog
    flat = _Flat(layout.name or design.name or "fk")
    ents = {}
    for k, e in layout.entities.items():
        ents[k] = _fkp_entity(fkp, e, node)

    # the standing pieces of nets that are searched again leave the layout and go as patch/seeds
    patch, seeds, originals, out_stale, kept = {}, {}, {}, {}, {}
    names = {g.name for g in gs}
    for g in gs:
        word = plan.word(g.name) if plan is not None else st.FRESH
        route = layout.route_of(g.name)
        mine = [e for e in route if e.owned_by != "player"]
        player = [e for e in route if e.owned_by == "player"]
        lanes0 = _lane_group(design, g)[0]
        if lanes0 is not None:
            # a lane pair (F1) under the standing rules (S2, N6): one sorted GROW goes to the
            # carried router as a patch of its pair net ``<g>:L|<g>:R``, the pieces called by the
            # carried names; a fresh one is laid whole. A piece of the player's stays as ground
            if word == st.GROW and mine:
                pair, back = _pair_names(design, g, lanes0)
                patch[pair] = [_pair_entity(fkp, ents[e.key], back) for e in mine
                               if e.key in ents]
                out_stale[pair] = ("the judge says the standing route falls short of what the "
                                   "net asks now (S2)")
            for e in mine:
                ents.pop(e.key, None)
            continue
        if word in (st.GROW,) and mine:
            # S3, S4, H4: a net with seeds of the player's grows from its seeds (the carried
            # router's seeded search, its own pieces laid again around them); patched from its own
            # pieces alone, it was laid again beside the seeds, which then carried nothing
            patch[g.name] = [ents[e.key] for e in mine if e.key in ents]
            # the judge says the route falls short of its asks (S2): the router grows it over
            # what stands even where it finds the route whole by its own reading
            out_stale[g.name] = ("the judge says the standing route falls short of what the "
                                 "net asks now (S2)")
        elif word in (st.FRESH, st.GROW, st.SEEDED, st.DISCARD):
            pass
        if word == st.GROW and mine and player and g.name in patch and any(
                "|" in str(e.attr("net") or "") or "+" in str(e.attr("net") or "")
                for e in player):
            # S3, S4, H4: seeds on a shared belt (another net rides them) are part of the
            # committed route that is grown: they go with the toolkit's pieces in the patch and
            # are kept whole (the carried router's ``kept_seeds``). Handed over as seeds beside a
            # patch, the patch grew from the toolkit's pieces alone and laid the host again one
            # row over, the seeds left idle. (Plain seeds keep the seeded search: S7's gap
            # upstream of a patched belt is filled there, and the patch's growth detoured.)
            own = [_own_seed(fkp, ents[e.key], g.name) for e in player]
            patch[g.name] = patch[g.name] + own
            kept[g.name] = own
            originals[g.name] = list(player)
        elif word in (st.SEEDED, st.GROW, st.HELD) and player:
            seeds[g.name] = [_own_seed(fkp, ents[e.key], g.name) for e in player]
            originals[g.name] = list(player)
        for e in route:
            ents.pop(e.key, None)
        if word == st.FRESH or word == st.DISCARD:
            for e in mine:
                ents.pop(e.key, None)
    for net, rows in (seeds_in or {}).items():
        seeds.setdefault(net, []).extend(rows)

    lay = fkp.Layout("factory", layout.name or "fk", node=node)
    insts = {}
    for path, rec in layout.insts.items():
        insts[path] = fkp.Inst(path, "Literal", {}, rec.x, rec.y, int(rec.rot) % 4, "")
    lay.insts = insts
    lay.entities = ents

    figures = {}
    out = Carried(flat=flat, layout=lay, cat=cat, asks=None, bounds=(0, 0, 0, 0),
                  blocked=frozenset(), net_settings={}, limit=int(options.work or 60000),
                  ug="yellow", costs={}, hands_allow=None, seeds=seeds, patch=patch,
                  keep=tuple(keep), node=node, source=layout, groups={}, fresh=tuple(fresh),
                  originals=originals, stale=out_stale, kept_seeds=kept)

    # ends -> machines -------------------------------------------------------------------------
    stand = {}
    cellsets = {}
    for e in layout.entities.values():
        for c in layout.cells(cat, e):
            cellsets.setdefault(c, e)
    anchors = {}
    for g in gs:
        pts = []
        for c in g.conns:
            if c.cells:
                pts.append(c.cells[0])
            elif c.edge is not None:
                (x, y), side = c.edge
                dx, dy = C.side_step(side)
                pts.append((x + dx, y + dy))
        anchors[g.name] = pts
    from ..judge import carriers as carriersmod
    # S4 S5: a net's own seeds (a held route that does not connect, the player's seed pieces)
    # go to the router as its seeds, the route grown through them: they are no player's belt
    # an end is moved onto (``_reduce``), which would leave the net with ends on pieces the
    # carried layout no longer holds
    seeded = {e.key for rows in seeds.values() for e in rows}
    base_graph = carriersmod.graph(layout.with_entities(
        remove=[k for k, e in layout.entities.items()
                if owner_kind(e.owner) == "net" and (e.owned_by != "player" or k in seeded)]),
        cat)
    flat.__dict__.update(_graph=base_graph, _cellsets=cellsets, _anchors=anchors)
    rows = []                       # (name, role, key, item, rate, conn) for the sizing table
    taken_by_edges = set()
    work = []
    for g0 in sorted(gs, key=lambda g: g.name):
        # a group the player's own belts carry through (a module's hand-laid belts) is routed
        # as its parts outside them, each to the player's belt at the port (N1, S3)
        parts = _split(design, table, layout, g0, base_graph, cellsets)
        if len(parts) > 1 or parts[0][1] is not g0:
            patch.pop(g0.name, None)
            out_stale.pop(g0.name, None)
        for base, g in parts:
            work.append((base, g0, g))
    for base, g0, g in work:
        if base != g0.name:
            out.parts[base] = g0.name
        problems, chosen, is_joined, ends, belt_ends, carrier_ends = _pose_ends(
            design, layout, cat, flat, lay, gs, g, base_graph, cellsets, anchors, taken_by_edges,
            stand, options)
        _pose_lanes(design, layout, cat, flat, out, options, g0, base, g, ends, belt_ends,
                    carrier_ends, problems, chosen, is_joined, seeds, patch, out_stale, base_graph,
                    rows, boost)
    for m in flat.machines.values():
        drives = any(k == m.key for fn in flat.nets.values() for k, _i in fn.drivers)
        takes = any(k == m.key for fn in flat.nets.values() for k, _i in fn.consumers)
        if drives and not takes:
            m.source, m.makes = True, {}
        elif takes and not drives:
            m.sink, m.needs = True, {}
        if m.takes is None and m.recipe and cat.has_recipe(m.recipe):
            # what a hand puts into it: its recipe's items (``World.takes`` adds what the game
            # lets a hand put in beyond them, ``Catalog.hand_takes``). Unset, every machine
            # took anything, so another net's item on a host's lane read as picked into any
            # consumer beside it and no host was ever usable (H1, H3)
            # TEST: H1 H3 tests/test_router_p26_h3_sharing.py (the copper net rides the gears)
            m.takes = frozenset(i["name"] for i in cat.recipe(m.recipe).get("ingredients") or ()
                                if i.get("type") != "fluid")
    out.stand_ins = frozenset(stand)
    # a lane group's patch that the ends did not make a pair is laid whole (F1, S2)
    for k in [k for k in patch if "|" in k and k not in flat.pairs]:
        patch.pop(k)
        out_stale.pop(k, None)
    out.asks = _ask_table(flat, rows, out.groups)

    # the ground ---------------------------------------------------------------------------------
    blocked = set(options.keep_off) | _leaf_area_cells(design, node)
    out.blocked = frozenset(blocked)
    box = None
    for e in lay.entities.values():
        b = cat.box(e.name, e.piece.xy(node), e.piece.dir(node))
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]),
                                     max(box[2], b[2]), max(box[3], b[3]))
    pts = [p for g in out.groups.values() for c in g.conns for p in (
        [c.cells[0]] if c.cells else ([c.edge[0]] if c.edge else []))]
    for x, y in pts:
        box = (x, y, x, y) if box is None else (min(box[0], x), min(box[1], y),
                                                max(box[2], x), max(box[3], y))
    box = box or (0, 0, 0, 0)
    lay.box = tuple(box)
    out.bounds = (box[0] - _MARGIN, box[1] - _MARGIN, box[2] + _MARGIN, box[3] + _MARGIN)
    # I1, M13, M14: a route piece is owned by its net, and a net stands in the module it is
    # written in: no piece is laid outside the stated area of that module (the design's own box
    # for a net of the top level). The cells past it inside the search's bounds are ground, all
    # but the cells an end of the call stands on (a stand-in across an edge port of the box)
    allowed = _scope_cells(design, [g.scope for g in out.groups.values()], node)
    if allowed is not None:
        ends_at = set()
        for e in lay.entities.values():
            if e.key in stand or e.key in flat.machines:
                ends_at |= set(C.box_cells(cat.box(e.name, e.piece.xy(node), e.piece.dir(node))))
        x0, y0, x1, y1 = out.bounds
        outside = {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)
                   if (x, y) not in allowed and (x, y) not in ends_at}
        out.blocked = frozenset(set(out.blocked) | outside)

    # settings -----------------------------------------------------------------------------------
    scopes = [(g.name, g.scope) for g in out.groups.values()]
    base = settings_of(options, "", "")
    ns = {"": base}
    for net, scope in scopes:
        s = settings_of(options, net, scope)
        if s != base:
            ns[net] = s
    out.net_settings = ns
    out.hands_allow = _hands_allow(options, scopes)
    tiers = [t for n, s in scopes for t in options.effort.of(n, s).tier]
    out.ug = next((t for t in ("turbo", "blue", "red") if t in tiers), "yellow")
    # going underground is off (P2) for a net whose effort does not ask for it. The search is
    # priced off tunnels, and `from_carried` takes a route that still tunnels as not found: the
    # carried search has no way to refuse a tunnel outright
    out.no_ground = frozenset(n for n, s in scopes if not options.effort.of(n, s).ground)
    if out.no_ground:
        out.costs = {"ug": 1000.0}
    # an inserter moving a net along (a carry hand) passes what one inserter passes (N2)
    hand = max(cat.inserter_throughput(n) for n in ("fast-inserter", "inserter")
               if cat.has_entity(n))
    if any(g.total > hand for g in out.groups.values()):
        out.costs = dict(out.costs, carry=None, long_carry=None)
    return out


# -- the calls ------------------------------------------------------------------------------------

def _call(car: Carried, options, stop, progress):
    """Run the carried router. Returns (carried Routed or None, {net: carriers landed},
    stopped?)."""
    from .carried import calls
    landed = {}

    def on_net(net, status, carriers, why, took):
        if status == "routed":
            landed[net] = list(carriers)
        if progress is not None:
            progress(f"{net}: {status}" + (f" ({why})" if why and status != "routed" else ""))

    if not car.flat.nets:
        return None, landed, False
    try:
        res = calls.route(
            car.flat, car.layout, car.cat, bounds=car.bounds, limit=car.limit,
            blocked=car.blocked, patch=car.patch or None, seeds=car.seeds or None,
            stale=car.stale or None, kept_seeds=car.kept_seeds or None,
            keep=car.keep, ug=car.ug, costs=car.costs or None, net_settings=car.net_settings,
            asks=car.asks, hands_allow=car.hands_allow, on_net=on_net, stop=stop,
            progress=progress, hand_size=tuple(_force.hands()))       # F2: the stated force
    except calls.Stopped:
        return None, landed, True
    return res, landed, False


