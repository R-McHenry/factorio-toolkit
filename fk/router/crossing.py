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

__all__ = ["route_unit", "route_net", "to_carried", "from_carried", "settings_of", "Carried",
           "Stopped"]

#: the stand-in carrier of an edge port nothing stands at
_BELT, _PIPE = "transport-belt", "pipe"
#: what the player may stand on an edge port's own cell for the route to join there: a belt or
#: a pipe of theirs. Anything else (a chest the module's own inserter empties) is no end: the
#: route ends at the edge as it would with the cell empty (G14, F1)
_EDGE_CARRIERS = frozenset({"transport-belt", "underground-belt", "splitter", "loader",
                            "loader-1x1", "pipe", "pipe-to-ground", "pump", "storage-tank"})
#: what a route piece costs, for ``RouteRec.cost`` (turn-invariant: a count of pieces, G26)
_PRICE = {"transport-belt": 1.0, "underground-belt": 6.0, "splitter": 3.0, "pipe": 1.0,
          "pipe-to-ground": 6.0}
_HAND = 2.0
#: the name of the temporary node a unit is searched in (G26)
_VIEW = "~view"
#: how far past everything the search may wander
_MARGIN = 8


class Stopped(Exception):
    """The stop request answered true between nets (B6)."""


# -- the carried forms, made here -----------------------------------------------------------------

class _Machine:
    """One end of a net as the carried router reads it (``carried/__init__`` section 2)."""

    def __init__(self, key, inst, prototype, recipe=None):
        self.key, self.inst, self.kind = key, inst, "Literal"
        self.prototype, self.recipe = prototype, recipe
        self.needs, self.makes = {}, {}
        self.takes, self.sink, self.drain, self.source, self.duty = None, False, None, False, 1.0
        self.extra = {}

    def accepts(self, item):
        return self.takes is None or item in self.takes


class _FNet:
    def __init__(self, name):
        self.name = name
        self.items, self.drivers, self.consumers = [], [], []
        self.width, self.lane = 1, None
        self.line, self.declared, self.scope = 0, True, ""
        self.stated, self.intermittent = {}, set()
        self.any, self.mode, self.level, self.straight = False, None, None, False
        self.when, self.group, self.chain, self.hold = None, None, None, False
        self.lane_cap = None            # the lane a wide net is dealt out at (P2), None: the lowest tier

    @property
    def sushi(self):
        return len(self.items) > 1


class _Inst:
    def __init__(self, path, box):
        self.path, self.kind, self.params, self.kparams, self.core = path, "Literal", {}, {}, None
        self.hints, self.machines, self.module, self.scope = {}, [], None, None
        self.box, self.shape = None, None
        self.literal = ((), tuple(box), "")
        self.auto, self.when, self.line = False, None, 0


class _Flat:
    def __init__(self, name):
        self.name, self.path = name, None
        self.machines, self.nets, self.insts, self.scopes, self.ports = {}, {}, {}, {}, {}
        self.sealed, self.port_tiles, self.port_records = set(), {}, {}
        self.pairs, self.lane_of, self._in_hold, self._out_hold = {}, {}, {}, {}
        self.leftovers = {}     # {net: items another lane of its belt passes on to its ends}
        self.each, self.bundles, self.chain, self.stacks, self.dnp = {}, {}, set(), {}, set()
        self.buffers, self.literal_names, self.asserts = {}, {}, []
        self.circuit, self.ladders, self.net_ladders = None, {}, {}

    def is_dnp(self, key):
        return False

    def resolve_ref(self, ref, scope=""):
        return None, []


@dataclass
class Carried:
    """The carried router's inputs for one call, with what is needed to read its answer."""
    flat: object
    layout: object                      # carried fkp.Layout
    cat: object
    asks: object
    bounds: tuple
    blocked: frozenset
    net_settings: dict
    limit: int
    ug: str
    costs: dict
    hands_allow: list | None
    seeds: dict                         # {net: [fkp.Entity]}
    patch: dict
    keep: tuple
    node: object                        # the project layout's node
    source: object                      # the project layout the call started from
    groups: dict                        # {name: standing.Group} given to the router
    fresh: tuple                        # nets laid with nothing standing
    standing_ends: dict = field(default_factory=dict)
    failed: dict = field(default_factory=dict)      # {net: why}: not given to the router
    chosen: dict = field(default_factory=dict)      # {net: ((port, Edge), ...)}
    stand_ins: frozenset = frozenset()  # keys of stand-in entities
    originals: dict = field(default_factory=dict)   # {net: [project Entity]} player's pieces
    stale: dict = field(default_factory=dict)       # {net: why}: the judge says it falls short
    no_ground: frozenset = frozenset()  # nets whose effort does not allow going underground (P2)
    joined: set = field(default_factory=set)        # nets the player's own pieces already join
    lane_names: dict = field(default_factory=dict)  # {group: {carried lane net or pair: the layout's name}}
    parts: dict = field(default_factory=dict)       # {carried net of a cut group: the group} (_split)
    notes: dict = field(default_factory=dict)       # {group: text}: added to its reason if it fails
    kept_seeds: dict = field(default_factory=dict)  # {net: the player's pieces in its patch} (S4)


# -- settings -------------------------------------------------------------------------------------

def settings_of(options, net: str, scope: str):
    """An ``Options`` value as the carried router's settings for one net (P2, H3): the choices
    of ``routesettings.NetSettings``. Inserter kinds the effort does not name are off; sharing
    follows ``Options.share``."""
    from .carried import handopts, routesettings
    eff = options.effort.of(net, scope)
    far = handopts.Choice("last")
    types = {}
    allowed = tuple(eff.inserters)
    if allowed:
        for name in handopts.RUNGS + ("long-handed-inserter",):
            if name not in allowed:
                types[name] = handopts.Choice("off")
        if "long-handed-inserter" not in allowed:
            far = handopts.Choice("off")
    share = handopts.Choice("auto" if options.share.of(net, scope) else "off")
    return routesettings.NetSettings(hands=handopts.Settings(types=types, far=far),
                                     ground=handopts.Choice("negotiate"), share=share)


def _hands_allow(options, scope_nets):
    """The short hand kinds the effort allows, or None for every kind (P2)."""
    from .carried import handopts
    out = None
    for net, scope in scope_nets:
        eff = options.effort.of(net, scope)
        if eff.inserters:
            kinds = {n for n in eff.inserters if "long" not in n}
            out = kinds if out is None else out | kinds
        else:
            return None
    return None if out is None else [n for n in handopts.RUNGS if n in out]


# -- the way in -----------------------------------------------------------------------------------

def _fkp_entity(fkp, e, node):
    piece = e.piece if e.piece.node is node else e.piece.in_(node)
    return fkp.Entity(e.key, e.name, piece, dict(e.attrs))


def _project_entity(e, node):
    piece = e.piece if e.piece.node is node else e.piece.in_(node)
    return Entity(e.key, e.name, piece, tuple(sorted((k, str(v)) for k, v in e.attrs.items())))


def _unit_cells(layout, cat, owners_in):
    return [layout.cells(cat, e) for e in layout.entities.values() if owners_in(e)]


def _leaf_area_cells(design, node) -> set:
    """The cells of every instance that has no instance inside it and states an area (M14)."""
    parents = {i.parent for i in design.instances.values() if i.parent}
    out = set()
    for p, inst in design.instances.items():
        if p in parents or inst.area is None:
            continue
        a = inst.area.in_(node)
        if hasattr(a, "tuple"):
            out |= set(C.box_cells(a.tuple(node)))
        else:
            out |= set(a.cells(node))
    return out


def _owner_rot(layout, owner):
    rec = layout.insts.get(owner)
    return int(rec.rot) % 4 if rec is not None else 0


def _area_cells(design, path, node):
    inst = design.instances.get(path)
    if inst is None or inst.area is None:
        return set()
    a = inst.area.in_(node)
    return set(C.box_cells(a.tuple(node))) if hasattr(a, "tuple") else set(a.cells(node))


def _scope_cells(design, scopes, node):
    """The cells the route pieces of nets written in ``scopes`` may stand on (I1, M13): the union
    of each scope's stated area (the nearest enclosing module that states one; the design's own
    box for the top level), in ``node``. None when a scope has no stated area above it: nothing
    bounds that net's pieces."""
    # TEST: I1 M13 a lane pair between two edge ports of the design's box lays no piece outside
    #       the box (tests/test_router_box.py)
    out = set()
    for scope in set(scopes):
        path, cells = scope, None
        while path:
            inst = design.instances.get(path)
            if inst is not None and inst.area is not None:
                cells = _area_cells(design, path, node)
                break
            path = inst.parent if inst is not None and inst.parent else ""
        if cells is None and not path:
            area = getattr(design, "area", None)
            if area is None:
                return None
            a = area.in_(node)
            cells = set(C.box_cells(a.tuple(node))) if hasattr(a, "tuple") else set(a.cells(node))
        out |= cells
    return out


def _choose_edge(design, layout, cat, conn, anchor, taken, cellsets=None):
    """An unpinned edge port's edge (G14): the cell of the instance's area on the port's side,
    with the cell across it free, nearest ``anchor`` (the other ends' centre; the area's centre
    with none), ties by cell. Returns ((x, y), side) or None."""
    port = design.ports[conn.port]
    side = (port.side or "")[:1]
    if side not in "nesw" or not side:
        return None
    area = _area_cells(design, port.instance, layout.node)
    if not area:
        return None
    dx, dy = C.side_step(side)
    best = None
    ax, ay = anchor if anchor is not None else (
        sum(c[0] for c in area) / len(area), sum(c[1] for c in area) / len(area))
    for c in sorted(area):
        out = (c[0] + dx, c[1] + dy)
        if out in area or out in taken or c in taken:
            continue
        here = (cellsets or {}).get(c)
        if here is not None and cat.size(here.name) != (1, 1):
            continue                      # the carried form meets a one-cell carrier only
        d = (abs(out[0] - ax) + abs(out[1] - ay), c)
        if best is None or d < best[0]:
            best = (d, c)
    return None if best is None else (best[1], side)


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
        problems, chosen = [], []
        reduced, is_joined = _reduce(g, base_graph, layout, cat, cellsets,
                                     _port_cells(design, gs, layout.node))
        ends = []                   # (conn, machine key, items)
        belt_ends = set()           # ends that are a belt passing the items on (not a machine)
        carrier_ends = set()        # ... of those, the player's belts an end was moved onto
        for c in reduced:
            if isinstance(c, _Carrier):
                key, items = _carrier_end(flat, lay, layout, c), c.items
                c = c.conn
                belt_ends.add(id(c))
                carrier_ends.add(id(c))
            else:
                if c.edge is not None and not (c.fluid or g.fluid):
                    belt_ends.add(id(c))
                got = _end(design, layout, cat, flat, lay, c, g, anchors, cellsets,
                           taken_by_edges, stand, options, problems, chosen)
                if got is None:
                    continue
                key, items = got
            ends.append((c, key, items))
        # the lanes the ports of the net state (F1, M20): `in a | b` puts a on the left lane and
        # b on the right all the way, so the net is laid as a lane pair (the carried `A|B`)
        lanes, clash = _lane_group(design, g)
        if clash:
            problems.append("the ports of the net state its lanes two ways: " + "; ".join(clash))
        item_lane = {i: ln for ln in ("L", "R") for i in lanes[ln]} if lanes else {}
        ends, lane_free = _live_lanes(design, ends, belt_ends,
                                      flatmod.lane_plan(design, g.parts)[0])
        used = {item_lane[i] for _c, _k, its in ends for i in its if i in item_lane}
        paired = bool(lanes) and len(used) == 2 and all(
            i in item_lane for _c, _k, its in ends for i in its) and base == g0.name
        if problems:
            out.failed[g.name] = "; ".join(problems)
            continue
        # F1, P2: one-lane lines whose sum no lane holds are joined lane by lane (``_driver_lanes``)
        split = None
        if not paired and base == g0.name and g.name not in seeds:
            split = _driver_lanes(design, g, ends, belt_ends, base_graph, layout, cat, options)
        if split:
            paired = True
            patch.pop(g.name, None)
            out_stale.pop(g.name, None)
        # F1, H1: a lane pair whose two lanes meet at no end (no end holds items of both: the PU
        # line's red circuits come in to the head and its units leave from the tail, on one
        # belt the player laid) is two one-lane nets: each laid alone onto its lane, never one
        # pair job asked to bring both lanes to every consumer
        # TEST: F1 H1 chain-puchain's group: two one-lane nets, each laid onto its lane
        apart = paired and not split and not any(
            len({item_lane[i] for i in its if i in item_lane}) == 2 for _c, _k, its in ends)
        if apart:
            patch.pop(g.name, None)
            out_stale.pop(g.name, None)
        names = {"L": f"{g.name}:L", "R": f"{g.name}:R"} if paired else {}
        fns = {ln: _FNet(names[ln]) for ln in names} if paired else {None: _FNet(base)}
        for fn in fns.values():
            fn.scope, fn.hold = g.scope, g.hold
            _reach(fn, g.reach)
        # what each item is asked of the net's drivers: a connection's figure is shared among
        # its items by what the drivers bring of each (equal where that is not known)
        brought = {}
        for c, key, items in ends:
            if c.role == DRIVER:
                for i in items:
                    brought[i] = brought.get(i, 0.0) + c.figure / max(1, len(items))
        for c, key, items in ends:
            role = "driver" if c.role == DRIVER else "consumer"
            m = flat.machines[key]
            weight = {i: 1.0 / max(1, len(items)) for i in items}
            if paired and not split and c.role != DRIVER \
                    and all(brought.get(i, 0.0) > 0 for i in items):
                tot = sum(brought[i] for i in items)
                weight = {i: brought[i] / tot for i in items}
            for item, ln, part in _lane_targets(items, c, paired, split, item_lane):
                fn = fns[ln]
                if item not in fn.items:
                    fn.items.append(item)
                (fn.drivers if role == "driver" else fn.consumers).append((key, item))
                # a consumer of a lane pair is the pair's: both lanes arrive at it together
                held = f"{names['L']}|{names['R']}" if paired and not apart \
                    and role != "driver" else fn.name
                hold = (flat._out_hold if role == "driver" else flat._in_hold).setdefault(
                    (key, item), [])
                if held not in hold:
                    hold.append(held)
                rate = c.figure * weight[item] * part
                book = m.makes if role == "driver" else m.needs
                book[item] = book.get(item, 0.0) + rate
                if c.intermittent:
                    fn.intermittent.add((role, key, item))
                if c.figure > 0 and not c.intermittent:
                    fn.stated[(role, key, item)] = rate
                if boost and c.role == DRIVER and c.port in boost:
                    rate *= boost[c.port]       # the hands sized for the busy lane (F1)
                rows.append((fn.name, role, key, item, rate, c))
        if any(not fn.drivers or not fn.consumers for fn in fns.values()):
            if is_joined and not paired:
                out.joined.add(g.name)
                continue
            out.failed[g.name] = ("no " + ("driver" if not any(f.drivers for f in fns.values())
                                           else "consumer")
                                  + " end of the net could be placed")
            continue
        eff = options.effort.of(g.name, g.scope)
        lane_rate = _top_rate(cat, eff) / 2.0
        if not paired:
            fn = fns[None]
            # a sushi net (N7) goes to the carried router as one net of all its items, which it
            # lays as one mixed belt (its ``sushi``); the carriers its rates would need are not
            # worked out (N10): its asks are 0, so it is one belt wide
            # TEST: N10 a sushi net of gear and plate is laid as one belt, whatever its drivers'
            #       rates, and every item rides it to the buffer at its end
            if eff.width and g.total > lane_rate * 2 and not getattr(g, "sushi", False):
                fn.width = 2 * max(1, int(math.ceil(g.total / (2 * lane_rate) - 1e-9)))
                if getattr(fn, "any", False):
                    # N2, N4, F1: an `any` net is laid as separate belts (``ribbons``), each
                    # gathering its share of the drivers, whose hands drop from one side onto
                    # the belt's far lane: each belt's hand drivers must fit one lane (16
                    # drivers of 2/s on two fast belts put 16/s on a lane of 15, and the last
                    # hand of each belt drops 1/s). A driver that is a belt end loaded on both
                    # lanes brings a whole belt: only the one-lane drivers' share is reckoned
                    # a lane a belt (N3: `any` keeps the belts apart; it does not halve them)
                    # TEST: N2 N3 tests/test_router_pass25_any_belts.py
                    whole = _whole_belt_share(g, ends, belt_ends, base_graph, cat)
                    one = g.total * (1.0 - whole)
                    fn.width = 2 * max(1, int(math.ceil(g.total / (2 * lane_rate) - 1e-9)),
                                       int(math.ceil(one / lane_rate - 1e-9)))
                # P2: the belts are dealt out at the lane of the fastest tier the effort allows,
                # the tier the width was reckoned at (``retier`` lays it); the carried router's
                # own lane is the lowest tier's
                fn.lane_cap = lane_rate
            if eff.lanes:
                lns = {c.lane for c in g.conns if c.lane}
                fn.lane = lns.pop() if len(lns) == 1 else None
            only = flatmod.lane_plan(design, g.parts)[0]
            il = {i: ln for ln in ("L", "R") for i in only[ln]} if only else {}
            one = {il[i] for _c, _k, its in ends for i in its if i in il}
            if len(one) == 1 and all(i in il for _c, _k, its in ends for i in its) \
                    and not lane_free:
                fn.lane = next(iter(one))       # a net of one lane's items rides that lane (F1)
        elif apart:
            # each lane a net of its own, held to its lane where it ends on a belt (the pair's
            # belt goes on from there with both lanes), else free (the units' part to a port that
            # states one item, as ``_live_lanes`` reads it). A consumer end moved onto the
            # player's belt (``_reduce``: the machines that belt feeds) names the machine's port,
            # not the pair port, but it is the pair's belt all the same: the head part of a line
            # fed by two red-circuit lines is held to the left lane, or the carried router
            # side-loads the second line onto the right one, where the units go (F1, H1)
            # TEST: F1 H1 tests/test_router_pass25_pair_two_feeds.py
            for ln, fn in fns.items():
                held = any(c.role != DRIVER and id(c) in belt_ends
                           and (id(c) in carrier_ends or len(getattr(
                               design.ports.get(c.port), "items", None) or ()) != 1)
                           and any(item_lane.get(i) == ln for i in its)
                           for c, _k, its in ends)
                fn.lane = ln if held else None
                # the other lane's items ride the same belt of the player's to this net's ends
                # (the units' part takes the PU line's tail, red circuits left over on its left
                # lane): passed on there, not put there by this net (F1, H1; as the judge reads
                # a pair port's lane, ``leaks.lane_faults``)
                # TEST: F1 H1 tests/test_router_pass25_pair_two_feeds.py
                flat.leftovers[fn.name] = tuple(sorted(lanes["R" if ln == "L" else "L"]))
            out.lane_names.setdefault(g.name, {}).update(
                {names["L"]: g.name, names["R"]: g.name})
        else:
            if not split:
                note = _lane_apart(design, g, lanes)
                if note:
                    out.notes[g.name] = note
            lane_names = {"L": g.name, "R": g.name} if split else \
                _lane_names(design, g, names, lanes)
            pair = f"{names['L']}|{names['R']}"
            flat.pairs[pair] = (names["L"], names["R"])
            flat.lane_of.update({names["L"]: pair, names["R"]: pair})
            out.lane_names.setdefault(g.name, {}).update(
                {names["L"]: lane_names["L"], names["R"]: lane_names["R"], pair: g.name})
        for fn in fns.values():
            flat.nets[fn.name] = fn
        out.groups[g0.name] = g0
        out.chosen[g0.name] = out.chosen.get(g0.name, ()) + tuple(chosen)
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


# -- belt tiers (P2) ------------------------------------------------------------------------------

_TIER_PREFIX = ("", "fast-", "express-", "turbo-")


def _tiers(cat, eff):
    """The belts the effort allows, slowest first: the lowest and every ``Effort.tier`` name."""
    names = ["transport-belt"] + [t for t in eff.tier if t != "transport-belt"]
    return sorted(set(names), key=lambda n: cat.belt_throughput(n))


def _top_rate(cat, eff):
    return max(cat.belt_throughput(n) for n in _tiers(cat, eff))


def _lane_cap_of(cat, name):
    """Items/s one lane of a belt piece of ``name`` carries (half its throughput)."""
    return cat.belt_throughput(name) / 2.0


def _lane_need(design, g):
    """What the fuller lane of a lane pair must be able to carry (F1), or None for a group that
    is no pair: each driver's figure shared among its items, summed per lane of
    ``flat.lane_plan``, the last drop given its room by the bound of ``rates.onto_busy_lane``
    (``rates.lane_room_for``: the load before it and its rate). Each item keeps its lane, so the
    item's lane, not the belt, is its room."""
    # TEST: F1 P2 three hands of 2.5/s onto one lane of a pair ask a lane of 7.5/s
    from ..facts import rates
    if design is None:
        return None
    lanes = _lane_group(design, g)[0]
    if lanes is None:
        return None
    shares = {"L": [], "R": []}
    for c in g.conns:
        its = _flat(c.items)
        if c.role != DRIVER or not its or not c.figure or math.isnan(c.figure):
            continue
        for i in its:
            for ln in ("L", "R"):
                if i in lanes[ln]:
                    shares[ln].append(c.figure / len(its))
    out = 0.0
    for ln, xs in shares.items():
        if not xs:
            continue
        top = max(xs)
        if len(xs) == 1:
            out = max(out, top)
            continue
        out = max(out, rates.lane_room_for(top, sum(xs) - top))
    return out


def retier(layout, groups, options, cat, nets, design=None):
    """The layout with the belts, undergrounds and splitters the toolkit laid for ``nets`` made
    the slowest allowed tier that carries what the net asks of one belt (P2: tiers beyond the
    lowest only when the effort names them; S3: the player's pieces are never changed). A lane
    pair's belt must carry its fuller lane twice over (F1: each item keeps its lane)."""
    # TEST: F1 P2 a lane pair whose one lane asks more than a yellow lane gets the next tier
    swaps = []
    for g in groups:
        if g.name not in nets:
            continue
        eff = options.effort.of(g.name, g.scope)
        if not eff.tier:
            continue
        top = _top_rate(cat, eff)
        belts = max(1, int(math.ceil(g.total / top - 1e-9))) if eff.width else 1
        need = g.total / belts
        lane = _lane_need(design, g)
        if lane is None:
            lane = _lines_lane_need(design, layout, g, options, cat)
        if lane is not None:
            need = max(need, 2 * lane)
        tiers = _tiers(cat, eff)
        pick = next((n for n in tiers if cat.belt_throughput(n) >= need - 1e-9), tiers[-1])
        pre = pick[:-len("transport-belt")]
        for e in layout.route_of(g.name):
            if e.owned_by == "player":
                continue
            kind = next((k for k in ("underground-belt", "splitter", "transport-belt")
                         if e.name.endswith(k)), None)
            if kind is None:
                continue
            name = pre + kind
            if name != e.name and cat.has_entity(name):
                swaps.append(Entity(e.key, name, e.piece, e.attrs))
    return layout.with_entities(add=swaps) if swaps else layout


# -- ends the player's own pieces already serve ---------------------------------------------------

@dataclass(frozen=True)
class _Carrier:
    """An end that stands on the player's own carrier: the head of the belts that feed a
    consumer, or the tail of the belts a driver drops on (the router joins the carrier, it never
    replaces it)."""
    role: str
    entity: object                  # project Entity (a 1x1 belt of the layout)
    e_head: int
    items: tuple
    conn: object                    # a FlatConn to read the figure from


_FEED = ("pickup", "drop", "mine")


def _belts_of(g, key, drivers):
    """The belts of the player's own that feed machine ``key`` through inserters (consumer) or
    that its inserters drop on (driver)."""
    out = set()
    if key not in g.nodes:
        return out
    if drivers:
        for ins, via in g.succ.get(key, ()):
            if via == "mine" and g.nodes[ins].carrier:          # a drill drops on a belt itself
                out.add(ins)
            elif via == "pickup":
                out |= {b for b, v in g.succ.get(ins, ()) if v == "drop" and g.nodes[b].carrier}
    else:
        for ins, via in g.pred.get(key, ()):
            if via == "drop":
                out |= {b for b, v in g.pred.get(ins, ()) if v == "pickup" and g.nodes[b].carrier}
    return out


def _closure(g, start, forward):
    adj = g.succ if forward else g.pred
    seen, todo = set(start), list(start)
    while todo:
        for k, via in adj.get(todo.pop(), ()):
            if via in _FEED or k in seen or g.nodes[k].kind not in (
                    "transport-belt", "underground-belt", "splitter"):
                continue
            seen.add(k)
            todo.append(k)
    return seen


def _port_cells(design, gs, node):
    """{group name: the inside cells of the edge ports its nets name} in ``node``: where a
    group's belts pass through a module's boundary (used to tell which of a machine's player
    belts is whose, ``_reduce``)."""
    out = {}
    for g in gs:
        cells = set()
        for p in g.parts:
            n = design.nets.get(p)
            for c in (n.connections if n is not None else ()):
                port = design.ports.get(c.port)
                if port is None or port.kind != EDGE or port.edge is None:
                    continue
                try:
                    (x, y), _side = port.edge.in_(node).at(node)
                except Exception:               # noqa: BLE001 - an edge in no node of the tree
                    continue
                cells.add((x, y))
        out[g.name] = cells
    return out


_BELT_KINDS = ("transport-belt", "underground-belt", "splitter")


def _split(design, table, layout, g, graph, cellsets):
    """A group cut where it passes through the player's own belts (N1, S3, J7): [(carried net
    name, sub-group)], or [(g.name, g)] when it is not cut.

    A port two nets of the group meet at, where a module's own net (written inside the port's
    module) meets a net outside it and the player's belt stands on the port's inside cell, is a
    place the player's belts carry the net through (a hand-laid balancer, a cell's own belt).
    There the group is cut: the nets outside are routed to that belt (an end each side), the
    nets inside are left to the player's belts. The cut is made only when every part inside is
    carried whole by the player's belts: each of its consumers' belts is reached from a belt
    where items come in, and each driver's belt reaches a belt where they leave. The first
    component keeps the group's name; the others are ``<group>:p<k>``."""
    # TEST: N1 S3 a hand-laid balancer between the design's ends: the router lays only the belts
    #       from each end to the balancer's ports, and the net flows through its belts
    from ..judge import flat as fl
    nets = [design.nets[p] for p in g.parts if p in design.nets]
    if len(nets) < 2:
        return [(g.name, g)]
    node = layout.node
    at = {}
    for n in nets:
        for c in n.connections:
            at.setdefault(c.port, []).append((n, c))
    cut = {}                                    # port -> the belt entity on its inside cell
    for p, rows in at.items():
        if len(rows) < 2:
            continue
        port = design.ports.get(p)
        if port is None or port.kind != EDGE or port.edge is None:
            continue
        inner = [n for n, _c in rows if n.scope == port.instance]
        outer = [n for n, _c in rows if n.scope != port.instance]
        if not inner or not outer:
            continue
        try:
            (x, y), _side = port.edge.in_(node).at(node)
        except Exception:                       # noqa: BLE001 - an edge in no node of the tree
            continue
        ent = cellsets.get((x, y))
        if ent is None or owner_kind(ent.owner) != "instance" or ent.key not in graph.nodes:
            continue
        kinds = ("pipe", "pipe-to-ground") if g.fluid else ("transport-belt", "underground-belt")
        if not any(ent.name.endswith(k) for k in kinds):
            continue                            # the carried form meets a one-cell carrier only
        cut[p] = ent
    if not cut:
        return [(g.name, g)]
    parent = {n.path: n.path for n in nets}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for p, rows in at.items():
        if len(rows) < 2:
            continue
        port = design.ports.get(p)
        if p in cut:
            for side in (True, False):
                ms = [n for n, _c in rows if (n.scope == port.instance) == side]
                for m in ms[1:]:
                    parent[find(m.path)] = find(ms[0].path)
        else:
            for n, _c in rows[1:]:
                parent[find(n.path)] = find(rows[0][0].path)
    comps = {}
    for n in nets:
        comps.setdefault(find(n.path), []).append(n)
    # each component's ends: the group's own ends of its nets, and an end at each cut port's belt
    out = []
    carried_inside = True
    for root in sorted(comps, key=lambda r: min(n.path for n in comps[r])):
        ms = comps[root]
        paths = {n.path for n in ms}
        own = [c for c in g.conns if c.part in paths]
        conns = list(own)
        belts = []                              # (role, belt key) of the cut ports, as this side sees them
        hands = []                              # the inside's ends at the player's belts (below)
        inside = True
        for p, ent in cut.items():
            for n, c in at[p]:
                if n.path in paths:
                    port = design.ports[p]
                    fc = st._conn(design, table, node, g.name, n, c, fl)
                    if n.scope != port.instance:
                        inside = False
                        conns.append(dataclasses.replace(fc, inner=False))
                    else:
                        hands.append((fc, ent))
                    belts.append((c.role, ent.key))
        carried = _carried_fluid if g.fluid else _carried
        if belts and carried(graph, layout, cellsets, own, belts):
            continue                            # the player's belts carry it whole
        if inside:
            # S3, M17: the player's belts reach the port but not every end inside it (the hand
            # into a machine is not the player's): the inside is routed as its own part, each cut
            # port's end being the belt of the player's line nearest the part's other ends, which
            # the router reaches with a hand as it reaches any machine
            # only where every machine end of the part lacks the player's hands (the hand is
            # what is missing); any other shortfall leaves the group whole, as before
            ends = []
            if not g.fluid and own and all(_hand_missing(graph, layout, cellsets, c) for c in own):
                ends = [_line_end(graph, layout, cellsets, fc, ent, own) for fc, ent in hands]
            if not ends or any(e is None for e in ends):
                carried_inside = False
                continue
            conns.extend(ends)
        out.append((ms, tuple(conns), inside))
    if not carried_inside or not out:
        return [(g.name, g)]
    # the parts outside first: the first part keeps the group's name and is the one laid as a
    # lane pair (F1); an inside part is a hand from the player's belt
    out = [(ms, conns) for ms, conns, _inside in sorted(out, key=lambda r: r[2])]
    res = []
    for k, (ms, conns) in enumerate(out):
        name = g.name if k == 0 else f"{g.name}:p{k}"
        res.append((name, dataclasses.replace(g, parts=tuple(sorted(n.path for n in ms)),
                                              conns=conns)))
    return res


def _line_end(graph, layout, cellsets, fc, ent, own):
    """The end of a module's inside part at the player's belt line through its edge port
    (``_split``): ``fc`` (the port as the inside net reads it) moved onto the belt of the line
    from the port (downstream for items coming in, upstream for items going out) nearest the
    part's own ends, as a machine the router lays a hand at. None when there is no such belt."""
    line = _closure(graph, {ent.key}, fc.role == DRIVER)
    pts = [x for c in own for x in c.cells]
    for c in own:
        e = layout.entities.get(c.machine) if c.machine else None
        if e is not None:
            pts.extend(cellsets_of(layout, e, cellsets))
    best = None
    for k in sorted(line):
        e = layout.entities.get(k)
        if e is None or not e.name.endswith("transport-belt"):
            continue
        x, y = layout.xy(e)
        d = min((abs(x - px) + abs(y - py) for px, py in pts), default=0)
        if best is None or (d, (x, y)) < best[0]:
            best = ((d, (x, y)), e)
    if best is None:
        return None
    e = best[1]
    return dataclasses.replace(fc, machine=e.key, edge=None, cells=(layout.xy(e),), inner=False)


def _hand_missing(graph, layout, cellsets, c):
    """Is ``c`` a machine end no inserter of the player's serves (``_split``)?"""
    if c.edge is not None:
        return False
    ent = layout.entities.get(c.machine) if c.machine else None
    if ent is None:
        ent = next((cellsets[x] for x in c.cells if x in cellsets), None)
    if ent is None or ent.key not in graph.nodes:
        return False
    adj = graph.succ if c.role == DRIVER else graph.pred
    via = "pickup" if c.role == DRIVER else "drop"
    return not any(v == via for _k, v in adj.get(ent.key, ()))


def cellsets_of(layout, e, cellsets):
    """The cells entity ``e`` covers, read from ``cellsets`` ({cell: entity})."""
    return [c for c, x in cellsets.items() if x.key == e.key]


def _carried(graph, layout, cellsets, conns, belts):
    """Do the player's belts carry a part of a group whole: every consumer of it reached from a
    belt where items come in, every driver's belt reaching one where they leave? ``belts`` are
    (role, key) of its cut ports (role as the part's own net reads the port)."""
    come = {k for r, k in belts if r == DRIVER}
    leave = {k for r, k in belts if r != DRIVER}
    reach = _closure(graph, come, True) if come else set()
    for c in conns:
        if c.edge is not None:
            if c.figure <= 0:
                continue                        # an open end owed joining only
            return False
        ent = layout.entities.get(c.machine) if c.machine else None
        if ent is None:
            ent = next((cellsets[x] for x in c.cells if x in cellsets), None)
        if ent is None:
            return False
        mine = _belts_of(graph, ent.key, c.role == DRIVER)
        if not mine:
            return False
        if c.role == DRIVER:
            if not (_closure(graph, mine, True) & leave):
                return False
        elif not (mine & reach):
            return False
    for k in leave:
        if k not in reach:
            return False
    return True


def _carried_fluid(graph, layout, cellsets, conns, belts):
    """``_carried`` for a fluid group: do the player's pipes carry a part whole, every consumer's
    fluid box reached from a pipe where the fluid comes in, every driver's box reaching one where
    it leaves? (N1, S3: the player's pipes up to a machine's connection are the route there.)"""
    def boxes(key):
        return {nid for nid in graph.boxes if nid[0] == key}
    come = set().union(*(boxes(k) for r, k in belts if r == DRIVER))
    leave = set().union(*(boxes(k) for r, k in belts if r != DRIVER))
    reach = graph.fluid_reach(come) if come else set()
    for c in conns:
        ent = layout.entities.get(c.machine) if c.machine else None
        if ent is None:
            ent = next((cellsets[x] for x in c.cells if x in cellsets), None)
        if ent is None:
            if c.edge is not None and c.figure <= 0:
                continue                        # an open end owed joining only
            return False
        mine = boxes(ent.key)
        if not mine:
            return False
        if c.role == DRIVER:
            if not (graph.fluid_reach(mine) & leave):
                return False
        elif not (mine & reach):
            return False
    return all(b in reach for b in leave) if come else True


def _reduce(g, graph, layout, cat, cellsets, port_cells=None):
    """The ends of a group the router has to serve (A3, S3). A cell-port end whose machine the
    player's own inserters already feed (or empty) is replaced by the head of the belts that
    feed it (or the tail of the belts it drops on): the router joins that carrier. A consumer
    every driver already reaches through the player's belts needs nothing. An end of the
    module's own boundary that is owed joining only is dropped."""
    conns = [c for c in g.conns if not (c.inner and c.figure <= 0)]
    for role in (DRIVER, None):
        # an end owed joining only is still an end where the net has no other of its role: a
        # sushi net's driver at the design's edge port asks 0 (N10) and is its only driver
        if not any((c.role == DRIVER) == (role == DRIVER) for c in conns):
            conns += [c for c in g.conns if c.inner and c.figure <= 0
                      and (c.role == DRIVER) == (role == DRIVER)]
    conns = [c for c in g.conns if c in conns]
    info = {}
    for c in conns:
        if c.fluid or g.fluid:
            # a fluid end is the machine's fluid box: the belts and inserters of the player's
            # that feed the same machine items are another net's, never this one's end (S3)
            continue
        if c.cells or c.machine:
            ent = layout.entities.get(c.machine) if c.machine else None
            if ent is None:
                ent = next((cellsets[x] for x in c.cells if x in cellsets), None)
            if ent is not None:
                info[id(c)] = (ent, _belts_of(graph, ent.key, c.role == DRIVER))
    drv_reach = []
    for c in conns:
        if c.role == DRIVER and info.get(id(c), (None, ()))[1]:
            drv_reach.append(_closure(graph, info[id(c)][1], True))
        elif c.role == DRIVER:
            drv_reach.append(None)
    all_player = bool(drv_reach) and all(r is not None for r in drv_reach)
    out, dropped = [], 0
    seen_end = set()
    for c in conns:
        ent, belts = info.get(id(c), (None, set()))
        if not belts:
            out.append(c)
            continue
        if c.role != DRIVER and all_player and all(r & belts for r in drv_reach):
            dropped += 1
            continue
        forward = c.role == DRIVER
        net = _closure(graph, belts, forward)
        adj = graph.succ if forward else graph.pred
        belt_kinds = ("transport-belt", "underground-belt", "splitter")
        ends = sorted(k for k in net if graph.nodes[k].kind == "transport-belt"
                      and not any(v not in _FEED and graph.nodes[b].kind in belt_kinds
                                  for b, v in adj.get(k, ())))
        if not ends:
            out.append(c)
            continue
        if port_cells and len(ends) > 1:
            # a machine fed by several of the player's belts (two input belts of a cell): the
            # head of the belt line that passes this group's own boundary ports, never one that
            # passes another group's (N1, S3: each belt keeps the net written for it)
            mine = port_cells.get(g.name, set())
            theirs = set().union(*(v for k, v in port_cells.items() if k != g.name))

            def line(k):
                return {layout.xy(layout.entities[b]) for b in _closure(graph, {k}, not forward)
                        if b in layout.entities}
            own = [k for k in ends if line(k) & mine]
            ends = own or [k for k in ends if not line(k) & theirs] or ends
        key = ends[0]
        if key in seen_end:
            # several machines fed from one belt of the player's: one end that carries every
            # item they take (a lane pair needs a consumer on each lane, F1)
            k0 = next(i for i, x in enumerate(out) if isinstance(x, _Carrier)
                      and x.entity.key == key and x.conn.role == c.role)
            x = out[k0]
            items = tuple(dict.fromkeys(tuple(x.items) + tuple(c.items)))
            out[k0] = dataclasses.replace(x, items=items)
            continue
        seen_end.add(key)
        node = graph.nodes[key]
        d = (node.dir // 4) % 4
        e_head = d if forward else (d + 2) % 4
        out.append(_Carrier(c.role, layout.entities[key], e_head, c.items, c))
    roles = [x.conn.role if isinstance(x, _Carrier) else x.role for x in out]
    joined = bool(dropped) and all(r == DRIVER for r in roles)
    return out, joined


def _carrier_end(flat, lay, layout, c: _Carrier):
    """Register the player's carrier ``c.entity`` as a named belt end of its owner."""
    ent = c.entity
    owner = key_owner(ent.key)
    x, y = layout.xy(ent)
    _need_inst(flat, lay, layout, owner, at=(x, y))
    rot = _owner_rot(layout, owner) if owner in layout.insts else 0
    m = flat.machines.get(ent.key)
    if m is None:
        m = _Machine(ent.key, owner, ent.name)
        m.extra["belt_end"] = True
        m.extra["lit_port"] = C.SIDES[(c.e_head - rot) % 4]
        flat.machines[ent.key] = m
        flat.insts[owner].machines.append(ent.key)
        flat.literal_names.setdefault(owner, {})[ent.key.rsplit("/", 1)[-1]] = ent.key
    return ent.key


def _reach(fn, reach):
    words = (reach or "").split()
    if not words:
        return
    if words[0] == "any":
        fn.any = True
        return
    if words[0] in ("reach", "balance"):
        fn.mode = words[0]
    if words[-1] in ("belt", "lane"):
        fn.level = words[-1]


def _end(design, layout, cat, flat, lay, c, g, anchors, cellsets, taken, stand, options, problems,
         chosen):
    """One connection as an end of the carried net: (machine key, items), or None with a
    problem named."""
    from .carried import fkp
    port = design.ports.get(c.port)
    if port is None:
        problems.append(f"{c.port}: no such port")
        return None
    items = tuple(c.items) or tuple(port.items and _flat(port.items) or ())
    if not items:
        problems.append(f"{c.port}: the connection names no item")
        return None
    if port.kind == CELL:
        ent = layout.entities.get(c.machine) if c.machine else None
        if ent is None:
            ent = next((cellsets[x] for x in c.cells if x in cellsets), None)
        if ent is None:
            problems.append(f"{c.port}: no entity stands on its cells")
            return None
        if c.fluid or g.fluid:
            alt = _pipe_continue(flat, layout, ent, items, c.role, g, design, options)
            if alt is not None:
                return _pipe_end(flat, lay, layout, alt[0], alt[1], g), items
        _machine_end(flat, lay, layout, ent)
        return ent.key, items
    if port.kind != EDGE:
        problems.append(f"{c.port}: a {port.kind} port is not a route's end")
        return None
    if c.edge is None and c.machine and c.machine in layout.entities \
            and owner_kind(key_owner(c.machine)) == "instance":
        # an edge port's inside end moved onto the player's belt line (``_split``, S3): the belt
        # is an end as a machine is, met by a hand
        _machine_end(flat, lay, layout, layout.entities[c.machine])
        return c.machine, items
    edge = c.edge
    if edge is None:
        pts = [p for p in anchors.get(g.name, ())]
        anchor = (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)) \
            if pts else None
        edge = _choose_edge(design, layout, cat, c, anchor, taken, cellsets)
        if edge is None:
            problems.append(f"{c.port}: no edge could be chosen on side {port.side!r}")
            return None
        chosen.append((c.port, layout.node.edge(edge[0][0], edge[0][1], edge[1])))
        taken.add(edge[0])
        taken.add((edge[0][0] + C.side_step(edge[1])[0], edge[0][1] + C.side_step(edge[1])[1]))
    (cx, cy), side = edge
    h = C.SIDES.index(side)
    sx, sy = C.side_step(side)
    if c.inner:
        e_head = (h + 2) % 4                 # the heading the carried form calls the edge's
        px, py = cx + sx, cy + sy            # the cell its "entity" stands on
    else:
        e_head = h
        px, py = cx, cy
    fluid = bool(c.fluid or g.fluid)
    key = f"@{c.port}{'#in' if c.inner else ''}/p"
    real = cellsets.get((px, py))
    if fluid and real is not None and cat.size(real.name) != (1, 1) \
            and cat.has_fluid_boxes(real.name):
        # a fluid port on a machine's own edge: the end is the machine's fluid box, which the
        # router joins at its connection tile. A stand-in pipe on the port's cell would stand on
        # the machine itself and take the connection tile from the net
        alt = _pipe_continue(flat, layout, real, items, c.role, g, design, options)
        if alt is not None:
            # the player's pipe on the box's connection tile: the route continues from it (S3)
            return _pipe_end(flat, lay, layout, alt[0], alt[1], g), items
        _machine_end(flat, lay, layout, real)
        # where the port stands on the machine: a box several nets end at (a tank) gives each net
        # the connection its own port names
        flat.__dict__.setdefault("end_edge", {})[(g.name, real.key)] = ((cx, cy), (cx + sx, cy + sy))
        return real.key, items
    if real is not None and owner_kind(key_owner(real.key)) == "instance" \
            and key_owner(real.key) in layout.insts and cat.size(real.name) == (1, 1) \
            and cat.kind(real.name) in _EDGE_CARRIERS:
        key, owner = real.key, key_owner(real.key)
        if fluid and key in lay.entities:
            # the player's pipe the route continues from (S3) names the net in the carried
            # layout, as a stand-in does: the router reads the pipe it joins as the net's own
            lay.entities[key].attrs.setdefault("net", g.name)
    else:
        owner = key_owner(key)
        if key not in lay.entities:
            name = _PIPE if fluid else _BELT
            flow = e_head if c.role == DRIVER else (e_head + 2) % 4
            # a stand-in pipe names the net, so the router reads the pipe that joins it as the net's
            # own and not as another net's
            lay.entities[key] = lay.entity(key, name, px, py, None if fluid else flow * 4,
                                           {"net": g.name} if fluid else {})
            stand[key] = True
    rot = _owner_rot(layout, owner) if owner in layout.insts else 0
    letter = C.SIDES[(e_head - rot) % 4]
    _need_inst(flat, lay, layout, owner, at=(px, py))
    m = flat.machines.get(key)
    if m is None:
        m = _Machine(key, owner, lay.entities[key].name)
        m.extra["pipe_end" if fluid else "belt_end"] = True
        m.extra["lit_port"] = letter
        flat.machines[key] = m
        flat.insts[owner].machines.append(key)
        flat.literal_names.setdefault(owner, {})[key.rsplit("/", 1)[-1]] = key
    return key, items


_PIPES = ("pipe", "pipe-to-ground")


def _pipe_continue(flat, layout, ent, items, role, g, design, options):
    """Where the route of a fluid net meets machine ``ent`` through the player's own pipes
    (S3): the box the net ends at has every connection tile taken, and a pipe of the player's
    (an instance's) on one of them joins it. -> (the pipe entity of that pipe network with a free
    cell beside it, nearest the net's other ends, the heading N E S W = 0..3 to that cell), or
    None where the router may meet the box itself."""
    graph = flat.__dict__.get("_graph")
    if graph is None:
        return None
    node = layout.node
    want = ("input", "input-output") if role != DRIVER else ("output", "input-output")
    mine = [nid for nid, b in graph.boxes.items() if nid[0] == ent.key
            and (b.fluid is None or b.fluid in items) and b.production in want]
    if not mine:
        return None
    cellsets = flat.__dict__["_cellsets"]
    starts = set()
    for nid in mine:
        free = False
        for c in graph.boxes[nid].conns:
            if c.type != "normal":
                continue
            here = cellsets.get(tuple(c.target))
            if here is None:
                free = True
            elif here.name in _PIPES and owner_kind(here.owner) == "instance":
                starts.add(here.key)
        if free:
            return None                       # the router can join the box at a free tile
    if not starts:
        return None
    # the player's pipe network joined to the box
    adj = {}
    for a, b, _via in graph.joins:
        adj.setdefault(a[0], set()).add(b[0])
        adj.setdefault(b[0], set()).add(a[0])
    seen, todo = set(starts), list(starts)
    while todo:
        for k in adj.get(todo.pop(), ()):
            n = graph.nodes.get(k)
            if k in seen or n is None or n.name not in _PIPES or \
                    owner_kind(layout.entities[k].owner) != "instance":
                continue
            seen.add(k)
            todo.append(k)
    ground = flat.__dict__.get("_ground")
    if ground is None:
        ground = set(options.keep_off) | _leaf_area_cells(design, node)
        flat.__dict__["_ground"] = ground
    allowed = _scope_cells(design, [g.scope], node)
    pts = flat.__dict__.get("_anchors", {}).get(g.name, ())
    ax = sum(p[0] for p in pts) / len(pts) if pts else 0.0
    ay = sum(p[1] for p in pts) / len(pts) if pts else 0.0
    best = None
    for k in sorted(seen):
        e = layout.entities[k]
        if e.name != "pipe":
            continue
        x, y = layout.xy(e)
        for h in range(4):
            dx, dy = C.side_step(C.SIDES[h])
            t = (x + dx, y + dy)
            if t in cellsets or t in ground or (allowed is not None and t not in allowed):
                continue
            d = (abs(t[0] - ax) + abs(t[1] - ay), (x, y), h)
            if best is None or d < best[0]:
                best = (d, e, h)
    return None if best is None else (best[1], best[2])


def _pipe_end(flat, lay, layout, pipe, h, g):
    """Register the player's pipe ``pipe`` as the net's end, met from its side ``h`` (S3)."""
    key, owner = pipe.key, key_owner(pipe.key)
    if key in lay.entities:
        lay.entities[key].attrs.setdefault("net", g.name)
    rot = _owner_rot(layout, owner) if owner in layout.insts else 0
    _need_inst(flat, lay, layout, owner, at=layout.xy(pipe))
    m = flat.machines.get(key)
    if m is None:
        m = _Machine(key, owner, pipe.name)
        m.extra["pipe_end"] = True
        m.extra["lit_port"] = C.SIDES[(h - rot) % 4]
        flat.machines[key] = m
        flat.insts[owner].machines.append(key)
        flat.literal_names.setdefault(owner, {})[key.rsplit("/", 1)[-1]] = key
    return key


def _lane_group(design, g):
    """(plan, clash) for a group laid as a lane pair: the plan of ``flat.lane_plan`` when the
    drivers put items on both of its lanes and no item of the net is outside it; else None."""
    # TEST: F1 M20 a net whose ports state `in a | b` is laid as a lane pair: every belt of it
    #       holds a on the left lane and b on the right, and the judge finds no lane fault
    # TEST: S2 N6 a lane pair whose asks grow is grown over what stands (GROWN), kept when it
    #       still serves (KEPT), laid again only when growth fails
    lanes, clash = flatmod.lane_plan(design, g.parts)
    if not lanes:
        return None, clash
    every, drive = set(), set()
    for p in g.parts:
        n = design.nets.get(p)
        for c in (n.connections if n is not None else ()):
            its = set(_flat(c.items))
            every |= its
            if c.role == DRIVER:
                drive |= its
    inside = lanes["L"] | lanes["R"]
    if not every <= inside or not (drive & lanes["L"]) or not (drive & lanes["R"]):
        return None, clash
    return lanes, clash


def _lane_apart(design, g, lanes):
    """A text where a lane pair's one lane joins nets that meet only through its other lane, or
    "" (J2, F1, found with chain-purchain). Nets are joined where they meet at a port (J7), and at
    a pair port the two lanes' nets meet too: two sealed rail lines whose steel comes in on the
    right lane of each line's own rail maker, beside the stone of one net on the left, are one
    group, and laid as one pair each line's steel is owed to every rail maker of the group, the
    other line's included. Read lane by lane (a net carries a lane where its drivers put that
    lane's items on, else where its connections name them), the steel is two nets. The router
    still lays the group as the language joins it; this says why it may find no way."""
    # TEST: J2 F1 tests/test_router_pass18_stone_reason.py
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    carries, at = {}, {}
    for p in g.parts:
        n = design.nets.get(p)
        if n is None:
            continue
        drv = {i for c in n.connections if c.role == DRIVER for i in _flat(c.items)}
        every = {i for c in n.connections for i in _flat(c.items)}
        mine = set()
        for ln in ("L", "R"):
            if drv & lanes[ln] or (not drv & (lanes["L"] | lanes["R"]) and every & lanes[ln]):
                mine.add(ln)
                find((p, ln))
        carries[p] = mine
        for c in n.connections:
            at.setdefault(c.port, []).append(p)
    for port, ps in at.items():
        for ln in ("L", "R"):
            on = [p for p in ps if ln in carries.get(p, ())]
            for p in on[1:]:
                parent[find((p, ln))] = find((on[0], ln))
    side = {"L": "left", "R": "right"}
    for ln in ("L", "R"):
        comps = {}
        for p, mine in carries.items():
            if ln in mine:
                comps.setdefault(find((p, ln)), []).append(p)
        if len(comps) < 2:
            continue
        named = [min(ps, key=lambda x: (x.count("/"), x)) for ps in comps.values()]
        return (f"the {side[ln]} lane ({', '.join(sorted(lanes[ln]))}) joins {len(comps)} nets "
                f"that meet only through the {side['R' if ln == 'L' else 'L']} lane's nets at the "
                f"pair ports ({', '.join(sorted(named)[:4])}): laid as one lane pair, each of them "
                f"is owed to every consumer of the pair, the others' included")
    return ""


def _lane_targets(items, c, paired, split, item_lane):
    """[(item, lane, share of the connection's figure)]: where each item of end ``c`` goes in the
    carried netlist. A net that is no pair has one net (lane None); a lane pair of the design puts
    each item on its lane (F1); a net joined lane by lane (``_driver_lanes``) puts each driver on
    its line's lane and asks each consumer on both lanes in proportion to what each lane brings."""
    if not paired:
        return [(i, None, 1.0) for i in items]
    if not split:
        return [(i, item_lane.get(i), 1.0) for i in items]
    if c.role == DRIVER:
        return [(i, split[id(c)], 1.0) for i in items]
    return [(i, ln, split[ln]) for i in items for ln in ("L", "R")]


def _belt_end_loads(g, drivers, graph, cat):
    """{id(driver conn): [rate, {"L", "R"}]}: for each belt-end driver of ``drivers`` ([(conn,
    carried key)]), what the net's machines that reach its belt bring onto it and on which
    lanes, read by the judge's lane graph on the standing layout (``graph``); a driver no
    machine reaches is left out. None where no lane graph can be built (no force stated)."""
    from ..judge import lanes as lanesmod
    try:
        lg = lanesmod.build(graph, cat)
    except Exception:                           # noqa: BLE001 - no force stated: no lane reading
        return None
    load = {}
    for c in g.conns:
        if c.role != DRIVER or c.figure <= 0 or not c.machine:
            continue
        if (c.machine, "") not in lg.nodes:
            continue
        got = lanesmod.reach(lg, [(c.machine, "")])
        for d, k in drivers:
            hit = [ln for ln in ("L", "R") if (k, ln) in got]
            if hit:
                load.setdefault(id(d), [0.0, set()])
                load[id(d)][0] += c.figure
                load[id(d)][1].update(hit)
    return load


def _whole_belt_share(g, ends, belt_ends, graph, cat):
    """The share (0 to 1) of an `any` net's drivers' figures that come from belt ends loaded on
    both lanes (N2, N3; router pass 25): the player's belt of a line whose hands fill both its
    lanes (read by the lane graph, ``_belt_end_loads``), or an edge port that states no lane.
    Such a driver brings a whole belt, which its own belt of the net carries on; a hand, or a
    belt loaded on one lane, drops onto one lane of the belt it joins."""
    drivers = [(c, k) for c, k, _its in ends if c.role == DRIVER]
    if not drivers or g.fluid:
        return 0.0
    ends_of = [(c, k) for c, k in drivers if id(c) in belt_ends]
    load = (_belt_end_loads(g, ends_of, graph, cat) or {}) if ends_of else {}
    both = every = 0.0
    for c, _k in drivers:
        rate = max(float(c.figure or 0.0), 0.0)
        every += rate
        if id(c) not in belt_ends:
            continue
        if id(c) in load:
            if load[id(c)][1] == {"L", "R"}:
                both += rate
        elif c.edge is not None and c.machine is None and c.lane not in ("L", "R"):
            both += rate
    return both / every if every > 0 else 0.0


def _driver_lanes(design, g, ends, belt_ends, graph, layout, cat, options, lines=2):
    """{id(driver conn): "L" | "R", "L": share, "R": share} for a net to be laid lane by lane, or
    None (F1, P2, decided here). The net's drivers are belts that each carry its one item on one
    lane only (a line of furnaces whose hands drop on the far lane of its belt), and their sum is
    more than one lane of the fastest belt the effort allows: joined by the carried router as one
    net, the lines are side-loaded onto one lane, which carries a lane's worth (bay-ldsbay's two
    copper lines: 27.8/s asked, 15/s on a fast lane). Laid as a lane pair of two nets of the same
    item instead, each line keeps a lane of its own to the consumers. Each driver goes to the
    lighter lane, largest first; every lane must hold what its lines bring. Only where choosing
    lanes is in the effort (P2), the item is one, and the net's ports state no lanes. ``lines=1``
    (``retier``) reads a single line too: its lane is its room; its result holds only "load"."""
    # TEST: F1 P2 tests/test_router_pass18_lane_merge.py
    eff = options.effort.of(g.name, g.scope)
    if not eff.lanes or g.fluid or getattr(g, "sushi", False):
        return None
    items = {i for _c, _k, its in ends for i in its}
    drivers = [(c, k) for c, k, _its in ends if c.role == DRIVER]
    if len(items) != 1 or len(drivers) < lines or any(id(c) not in belt_ends for c, _k in drivers):
        return None
    top = _top_rate(cat, eff) / 2.0
    low = cat.belt_throughput(_tiers(cat, eff)[0]) / 2.0
    total = g.total or 0.0
    if total <= low * (1 + 1e-6):
        return None                             # one lane of the lowest tier holds it all
    load = _belt_end_loads(g, drivers, graph, cat)
    if load is None:
        return None
    for d, k in drivers:
        if id(d) not in load:
            if d.lane in ("L", "R") and d.figure > 0:
                load[id(d)] = [d.figure, {d.lane}]
            else:
                return None
        if len(load[id(d)][1]) != 1:
            return None                         # a line on both lanes: nothing to keep apart
        # a line brings at most what its own belt's lane carries (chain-puchain's green lines:
        # four cells make 34.6/s onto one express lane of 22.5/s); read as the machines' sum, two
        # such lines were refused a lane each and side-loaded onto one lane, half the ask (F1)
        # TEST: F1 P2 tests/test_router_pass25_pair_two_feeds.py
        own = layout.entities.get(k) if layout is not None else None
        if own is not None and cat.has_entity(own.name) and cat.entity(own.name).get("belt_speed"):
            load[id(d)][0] = min(load[id(d)][0], _lane_cap_of(cat, own.name))
    out, side = {}, {"L": 0.0, "R": 0.0}
    for d, _k in sorted(drivers, key=lambda dk: (-load[id(dk[0])][0], dk[0].port)):
        ln = min(("L", "R"), key=lambda x: (side[x], x))
        out[id(d)] = ln
        side[ln] += load[id(d)][0]
    if len(drivers) == 1:
        return {"load": {ln: min(v, total) for ln, v in side.items()}}
    if min(side.values()) <= 0 or max(min(v, total) for v in side.values()) > top * (1 + 1e-6):
        return None
    both = side["L"] + side["R"]
    out["L"], out["R"] = side["L"] / both, side["R"] / both
    out["load"] = {ln: min(v, total) for ln, v in side.items()}
    return out


def _lines_lane_need(design, layout, g, options, cat):
    """What the fuller lane must carry where group ``g`` is laid lane by lane
    (``_driver_lanes``, read again from the laid layout for ``retier``), or None: the most a
    lane's lines bring, at most the net's total (P2, F1). Each line keeps its own lane, so the
    lane, not the belt, is its room: two rail makers of 9.5/s each on one belt asked 14.4/s in all
    need a fast belt, not a yellow one."""
    from ..judge import carriers as carriersmod
    if design is None or _lane_group(design, g)[0] is not None:
        return None
    eff = options.effort.of(g.name, g.scope)
    if not eff.lanes:
        return None
    base = layout.with_entities(remove=[k for k, e in layout.entities.items()
                                        if owner_kind(e.owner) == "net"
                                        and e.owned_by != "player"])
    graph = carriersmod.graph(base, cat)
    cellsets = {}
    for e in base.entities.values():
        for c in base.cells(cat, e):
            cellsets.setdefault(c, e)
    reduced, _j = _reduce(g, graph, base, cat, cellsets)
    ends, belt_ends = [], set()
    for c in reduced:
        if isinstance(c, _Carrier):
            ends.append((c.conn, c.entity.key, c.items))
            belt_ends.add(id(c.conn))
        else:
            ends.append((c, None, tuple(_flat(c.items))))
            if c.edge is not None and not (c.fluid or g.fluid):
                belt_ends.add(id(c))
    split = _driver_lanes(design, g, ends, belt_ends, graph, base, cat, options, lines=1)
    return max(split["load"].values()) if split else None


def _live_lanes(design, ends, belt_ends, plan):
    """(ends, free): ``ends`` [(conn, key, items)] with the items of a dead lane taken off the
    belt ends (F1, H1). A pair port's two lanes may belong to two nets that flow the same way
    along the belt (the PU cell: red circuits in on the left lane to the machine's hand, units
    out on the right from its other hand). Where a part of the group has a lane whose items only
    one role of the part names (a belt end at the head of the cells, whose right lane nothing
    upstream fills; the belt end at their tail, whose left lane is what the machines left over),
    that lane is no flow of the part: a belt end there passes it on and is not its end, so the
    part is laid on its live lane alone. A machine's end keeps its items (a consumer of an item no
    driver brings stays short).

    ``free`` is True where a lane was taken off and no consumer end of the part is a port that
    states two lanes: the live lane's items already ride their lane on the driver's belt and
    nothing downstream asks for a lane, so the part is not held to one (a held lane makes the
    carried router side-load the belt onto it, pouring the dead lane's leftovers onto it)."""
    # TEST: F1 H1 tests/test_router_pass18_pair_feed_take.py
    if not plan or not belt_ends:
        return ends, False
    lane = {i: ln for ln in ("L", "R") for i in plan[ln]}
    drive = {lane[i] for c, _k, its in ends if c.role == DRIVER for i in its if i in lane}
    take = {lane[i] for c, _k, its in ends if c.role != DRIVER for i in its if i in lane}
    live = drive & take
    if not live or live == {"L", "R"}:
        return ends, False
    out = []
    for c, key, its in ends:
        if id(c) in belt_ends:
            keep = tuple(i for i in its if i not in lane or lane[i] in live)
            if not keep:
                continue
            its = keep
        out.append((c, key, its))

    def two_lanes(c):
        port = design.ports.get(c.port)
        return port is not None and len(port.items or ()) == 2
    free = not any(c.role != DRIVER and id(c) in belt_ends and two_lanes(c) for c, _k, _i in out)
    return out, free


def _lane_names(design, g, names, lanes):
    """The layout's name for each lane of a lane pair (F1): a net of the group whose drivers put
    only that lane's items on (the group's own name when it is one), else the group's name. The
    pair's owner names the group, so the group's route is found by its name (``route_of``)."""
    out = {}
    for ln in ("L", "R"):
        cands = []
        for p in g.parts:
            n = design.nets.get(p)
            drv = {i for c in (n.connections if n is not None else ()) if c.role == DRIVER
                   for i in _flat(c.items)}
            if drv and drv <= lanes[ln]:
                cands.append(p)
        out[ln] = g.name if g.name in cands else (sorted(cands)[0] if cands else g.name)
    if g.name not in out.values():
        out["R"] = g.name
    return out


def _pair_names(design, g, lanes):
    """(the carried pair net of lane group ``g``, {the layout's lane name: the carried lane
    net}) (F1, S2): the inverse of ``_lane_names``."""
    names = {"L": f"{g.name}:L", "R": f"{g.name}:R"}
    ln = _lane_names(design, g, names, lanes)
    return f"{names['L']}|{names['R']}", {ln["L"]: names["L"], ln["R"]: names["R"]}


def _own_seed(fkp, e, net):
    """A seed of net ``net`` as the carried router reads it (S3, S4, H4): a shared belt names its
    lanes ``rider|host``, which the carried router takes for a lane pair's own belt, not the
    net's, and lays the net again beside its seeds. Handed over named by the net alone, the
    route grows from them; the player's piece comes back as it stood (``from_carried``)."""
    # TEST: H4 S3 tests/test_router_pass18_h4_seeds.py
    v = e.attrs.get("net")
    if not isinstance(v, str) or ("|" not in v and "+" not in v):
        return e
    if net not in v.replace("+", "|").split("|"):
        return e
    attrs = dict(e.attrs)
    if "|" in v and "+" not in v:
        # its own lane only: the rider's lane named by no net (a stranger's hand dropping there
        # is no spill onto the net's own lane)
        attrs["net"] = "|".join(net if x == net else "" for x in v.split("|"))
    else:
        attrs["net"] = net
    return fkp.Entity(e.key, e.name, e.piece, attrs)


def _pair_entity(fkp, e, back):
    """A standing piece of a lane pair with its owner and ``net`` called by the carried lane
    nets (``back``), so the carried router reads it as the pair's own."""
    def fix(v):
        return "|".join(back.get(n, n) for n in v.split("|"))
    key = e.key
    if key.startswith("~") and "/" in key:
        owner, rest = key.split("/", 1)
        key = "~" + fix(owner[1:]) + "/" + rest
    attrs = dict(e.attrs)
    if isinstance(attrs.get("net"), str):
        attrs["net"] = fix(attrs["net"])
    return fkp.Entity(key, e.name, e.piece, attrs)


def _patched(car, net):
    """Was group ``net`` handed to the carried router as a patch (its own or its lane pair's)?"""
    return net in car.patch or any(c in car.patch for c in car.lane_names.get(net, {})
                                   if "|" in c)


def _machine_end(flat, lay, layout, ent):
    """Register the layout's entity ``ent`` as a machine of the carried netlist (an end of nets)."""
    owner = key_owner(ent.key)
    _need_inst(flat, lay, layout, owner)
    m = flat.machines.get(ent.key)
    if m is None:
        m = _Machine(ent.key, owner, ent.name, ent.attr("recipe"))
        flat.machines[ent.key] = m
        flat.insts[owner].machines.append(ent.key)
        flat.literal_names.setdefault(owner, {})[ent.key.rsplit("/", 1)[-1]] = ent.key
    return m


def _flat(items):
    out = []
    for i in items:
        out.extend(i if isinstance(i, (tuple, list)) else (i,))
    return tuple(dict.fromkeys(str(i) for i in out))


def _need_inst(flat, lay, layout, owner, at=None):
    """The carried instance records of an owner of an end: a flat ``Inst`` and a layout one."""
    from .carried import fkp
    if owner in flat.insts:
        return
    rec = layout.insts.get(owner)
    box = (0, 0, 0, 0)
    if rec is not None and isinstance(rec.area, tuple) and len(rec.area) == 4 \
            and all(isinstance(v, int) for v in rec.area):
        box = tuple(rec.area)
    flat.insts[owner] = _Inst(owner, box)
    if owner not in lay.insts:
        x, y = (rec.x, rec.y) if rec is not None else (at or (0, 0))
        lay.insts[owner] = fkp.Inst(owner, "Literal", {}, x, y,
                                    int(rec.rot) % 4 if rec is not None else 0, "")


def _ask_table(flat, rows, groups):
    """The project's figures as the carried sizing table (A3): a row for each end and item, a
    total for each net. A connection owed joining only has no figure."""
    from .carried import steps
    out, nets = [], {}
    for name, role, key, item, rate, c in rows:
        out.append(steps.AskRow(
            net=name, connection=key, role=role, item=item,
            rate=(rate if rate > 0 else None) if not math.isnan(rate) else None,
            stated=c.source == "written", intermittent=bool(c.intermittent),
            kind="holder", basis=c.source or "recipe", own=c.figure or None))
    for name in flat.nets:
        g = groups.get(name)
        sup = sum(r.rate or 0.0 for r in out if r.net == name and r.role == "driver")
        dem = sum(r.rate or 0.0 for r in out if r.net == name and r.role == "consumer")
        items = {}
        for r in out:
            if r.net != name:
                continue
            s, d = items.get(r.item, (0.0, 0.0))
            items[r.item] = (s + (r.rate or 0.0), d) if r.role == "driver" \
                else (s, d + (r.rate or 0.0))
        if g is None:                           # one lane of a pair: what its own items ask
            nets[name] = steps.AskNet(name, sup or None, dem or None, dem or sup, items)
            continue
        nets[name] = steps.AskNet(name, sup if g.supply is not None or sup else None,
                                  dem if g.need is not None or dem else None,
                                  g.total, items)
    return steps.AskTable(out, nets, "fk.asks table")


# -- the way out ----------------------------------------------------------------------------------

def from_carried(car: Carried, res, landed, unit: str, plan=None, stopped=False):
    """The carried router's result -> (new layout, RouteRec rows, findings).

    ``res`` is the carried ``Routed`` (None when the call was stopped before it returned, then
    ``landed`` {net: carriers} holds the nets told to ``on_net``); the carriers become project
    entities in the layout's system, keyed ``~net/...``. A player's piece comes back as the
    player's own entity (S3)."""
    node = car.node
    src = car.source
    new_rows = {}
    names = _lane_alias(car)
    def put(e0):
        # a lane pair's two lane nets are both called by the group's name: two pieces the carried
        # router numbered alike on its two lanes (``~out:L/b0``, ``~out:R/b0``) would take one
        # key, and one piece would be lost (chain-puchain's head belt, grown on its lane while the
        # tail's pieces stood). The later one is keyed again by its carried lane.
        e = _renamed(_part_renamed(e0, car.parts), names)
        if e.key in new_rows and e.key != e0.key:
            tag = key_owner(e0.key)[1:].rsplit(":", 1)[-1].lower() or "x"
            n, fresh = 1, f"{e.key}{tag}"
            while fresh in new_rows:
                n += 1
                fresh = f"{e.key}{tag}{n}"
            e = type(e)(fresh, e.name, e.piece, e.attrs)
        new_rows[e.key] = e
    if res is not None:
        for k, e in res.layout.entities.items():
            if k in car.stand_ins or k in car.layout.entities:
                continue
            if owner_kind(key_owner(k)) == "net":
                put(e)
    else:
        for net, rows in landed.items():
            for e in rows:
                put(e)
    # a net that may not go underground (P2) and whose route does: no route is found for it
    failed_here = {}
    for n in sorted(car.no_ground & set(car.groups)):
        tunnels = [k for k in new_rows if n in _owner_nets(key_owner(k))
                   and ("underground" in new_rows[k].name or "pipe-to-ground" in new_rows[k].name)]
        if tunnels:
            failed_here[n] = ("the route needs to go underground, which is off for this net "
                              "(effort.ground)")
            for k in [k for k in new_rows if n in _owner_nets(key_owner(k))]:
                del new_rows[k]
    # the player's own pieces keep their keys and attributes
    player = {}
    for net, es in car.originals.items():
        for e in es:
            player[(e.name, src.xy(e), src.dir(e))] = e
    # S3: a key the player's own piece holds is never taken by a new piece of the route (the
    # carried router numbers its pieces afresh, and a seeded belt it did not keep would be
    # replaced, silently, by a toolkit belt of the same key on another cell)
    held = {e.key for es in car.originals.values() for e in es} | {
        e.key for e in src.entities.values() if e.owned_by == "player"}
    taken = set(src.entities) | set(new_rows)
    entities, by_net = {}, {}
    for k, e in sorted(new_rows.items()):
        pe = _project_entity(e, node)
        sig = (pe.name, pe.piece.xy(node), pe.piece.dir(node))
        if sig in player:
            pe = player.pop(sig)
        elif pe.key in held:
            n, fresh = 1, f"{pe.key}r"
            while fresh in taken or fresh in held:
                n += 1
                fresh = f"{pe.key}r{n}"
            taken.add(fresh)
            pe = Entity(fresh, pe.name, pe.piece, pe.attrs)
        entities[pe.key] = pe
        for n in dict.fromkeys(_owner_nets(pe.owner)):
            by_net.setdefault(n, []).append(pe.key)
    for e in player.values():                       # a player's piece the router left out (S3)
        entities.setdefault(e.key, e)
        for n in _owner_nets(e.owner):
            by_net.setdefault(n, []).append(e.key)
    group_of = {c: g for g, m in car.lane_names.items() for c in m}
    group_of.update(car.parts)
    rides = {group_of.get(n, n): [group_of.get(h, h) for h in hs]
             for n, hs in (getattr(res, "rides", {}) or {}).items()}
    riders = {}
    for n, hosts in rides.items():
        for h in hosts:
            riders.setdefault(h, []).append(n)
    for k, e in list(entities.items()):
        n = _owner_nets(e.owner)[0] if _owner_nets(e.owner) else None
        if n in rides and rides[n] and not e.attr("host"):
            entities[k] = e.with_attrs(host=sorted(rides[n])[0])

    searched = set(car.groups) | {n for m in car.lane_names.values() for c, n in m.items()
                                  if c in names}
    drop = [e.key for e in src.entities.values()
            if owner_kind(e.owner) == "net" and (set(_owner_nets(e.owner)) & searched)
            and e.owned_by != "player"]
    layout = src.with_entities(add=entities.values(), remove=drop)
    layout = layout._replace(nets=tuple(sorted(set(layout.nets) | searched)))

    failed = {group_of.get(n, n): w for n, w in
              (getattr(res, "failed", {}) or {}).items()} if res is not None else {}
    failed.update(car.failed)
    failed.update(failed_here)
    for n in list(failed):
        if n in car.notes and car.notes[n] not in failed[n]:
            failed[n] = f"{failed[n]}; {car.notes[n]}"      # J2: why, where the crossing knows
    routed = {group_of.get(n, n) for n in
              (set(getattr(res, "routed", ()) or ()) | set(getattr(res, "passthrough", ()) or ()))}
    kept = {group_of.get(n, n) for n in (getattr(res, "kept", ()) or ())}
    patched = {group_of.get(n, n) for n in (getattr(res, "patched", {}) or {})}
    again = {group_of.get(n, n): w for n, w in (getattr(res, "again", {}) or {}).items()}
    recs, found = [], []
    cat = car.cat
    for name in sorted(set(car.groups) | set(car.failed) | set(car.joined)):
        keys = tuple(sorted(by_net.get(name, ())))
        word = plan.word(name) if plan is not None else None
        if name in car.joined and name not in car.groups and name not in failed:
            # B8 S3 S4: the player's own pieces (seeds, a held route, a module's belts) join
            # every consumer: nothing is laid, and the net still has its row
            recs.append(RouteRec(name, KEPT, unit, keys, reason=(
                "the player's own pieces join the net; nothing laid (S3)"),
                edges=tuple(car.chosen.get(name, ()))))
            continue
        if name in failed:
            why = failed[name]
            state = UNFINISHED if "gave up" in why else FAILED
            found.append(Finding("unrouted" if state == FAILED else "unfinished", name, why,
                                 step="route"))
            recs.append(RouteRec(name, state, unit, keys, reason=why,
                                 edges=tuple(car.chosen.get(name, ())),
                                 posed=name not in car.failed))
            continue
        if name in patched or (word == st.GROW and name in kept):
            state = GROWN if name in patched else KEPT
        elif word == st.HELD:
            state = HELD
        elif name in kept:
            state = KEPT
        elif name in routed or keys:
            state = ROUTED
        elif stopped:
            recs.append(RouteRec(name, UNFINISHED, unit, reason="stopped before it was reached (B6)"))
            continue
        else:
            state = FAILED
            found.append(Finding("unrouted", name, "the router laid no piece", step="route"))
        cost = 0.0
        for k in keys:
            e = entities[k]
            cost += _PRICE.get(e.name, _HAND if "inserter" in e.name else 1.0)
        host = sorted(rides.get(name, ()))
        recs.append(RouteRec(name, state, unit, keys, host=host[0] if host else None,
                             riders=tuple(sorted(riders.get(name, ()))), cost=cost,
                             reason=again.get(name, "") if state != KEPT else "",
                             edges=tuple(car.chosen.get(name, ()))))
    return layout, tuple(recs), tuple(found)


def _owner_nets(owner: str) -> list:
    return [x for x in owner[1:].replace("+", "|").split("|") if x] \
        if owner.startswith("~") else []


def _lane_alias(car) -> dict:
    """{a lane net the carried router was given: the layout's name for it} (a lane pair's two
    nets carry the group's name and the name of a net of it, ``_lane_names``)."""
    return {c: n for m in car.lane_names.values() for c, n in m.items() if ":" in c
            and "|" not in c}


def _part_renamed(e, parts):
    """A carried entity of a cut group's part ``<group>:p<k>`` keyed and named by the group:
    ``~<group>:p1/b0`` -> ``~<group>/p1.b0`` (``_split``)."""
    if not parts:
        return e
    owner, _, rest = e.key.partition("/")
    c = owner[1:]
    if c not in parts:
        return e
    g = parts[c]
    tag = c[len(g) + 1:]

    def net(v):
        # a part laid on one lane names it `<part>|` or `|<part>` (F1): each lane's name
        if not isinstance(v, str):
            return v
        return "|".join("+".join(g if x == c else x for x in lane.split("+"))
                        for lane in v.split("|"))
    attrs = {k: (net(v) if k == "net" else v) for k, v in e.attrs.items()}
    return type(e)(f"~{g}/{tag}.{rest}", e.name, e.piece, attrs)


def _renamed(e, names):
    """A carried entity with the lane nets in its key and attributes called by the layout's names."""
    if not names:
        return e
    import re
    pat = re.compile("|".join(re.escape(n) for n in sorted(names, key=len, reverse=True)))

    def fix(t):
        return pat.sub(lambda m: names[m.group(0)], t) if isinstance(t, str) else t
    key = fix(e.key)
    attrs = {k: fix(v) for k, v in e.attrs.items()}
    if key == e.key and attrs == e.attrs:
        return e
    return type(e)(key, e.name, e.piece, attrs)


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


@dataclass
class Prepared:
    """One unit's call made ready (U2): the carried router's inputs in the frame the search runs
    in, and ``key``, the content key of everything the search reads. A call with the same key
    gives the same routes."""
    key: str
    car: Carried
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
        for e in rows:
            k, name, x, y, d, attrs = e.row(car.node)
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
    car = to_carried(design, layout, table, options, catalog, gs, plan, units)
    key = _carried_key(car, plan, unit, nets, records)
    return Prepared(key, car, layout, plan, options, sub, back)


def route_unit(design, layout, table, unit: str, nets, records, options, stop=None,
               progress=None, catalog=None, plan=None, units=(), prepared=None):
    """Search routes for ``nets`` (group names) of one unit. Returns (layout, routes, unit
    record, findings, finished). ``prepared`` is what ``prepare`` gave for these arguments."""
    # TEST: G22 every number handed to the router is read by naming the layout's system
    # TEST: G26 the crossing gives rotated routes of equal cost for a design at turns 0-3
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


def _search(design, layout, table, unit, nets, options, stop, progress, catalog, plan, units,
            car, key):
    """The search itself, in the frame ``layout`` is in."""
    from .result import UnitRec
    gs = [g for g in st.groups(design, layout, table, units) if g.name in set(nets)]
    with timing.span("kernel: first search"):
        res, landed, stopped = _call(car, options, stop, progress)
    with timing.span("from_carried"):
        new, recs, found = from_carried(car, res, landed, unit, plan, stopped)
    def lay_again(new, names, recs, found, stopped):
        """``names`` laid again from nothing on ``new``: the layout, the rows and findings with
        theirs put in place of the first search's, and whether the search was stopped."""
        plan2 = st.Plan(layout=new, nets=tuple((n, st.FRESH if n in names else w, why)
                                               for n, w, why in plan.nets))
        gs2 = [g for g in gs if g.name in names]
        base = new.with_entities(remove=[e.key for n in names for e in new.route_of(n)
                                         if e.owned_by != "player"])
        with timing.span("grow: lay again (search)"):
            car2 = to_carried(design, base, table, options, catalog, gs2, plan2, units)
            res2, landed2, stopped = _call(car2, options, stop, progress)
            lay2, recs2, found2 = from_carried(car2, res2, landed2, unit, plan2, stopped)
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
            if _met(design, new, table, n, catalog, gs, options) is not False:
                continue
            lay2, recs2, found2, stop2 = lay_again(new, [n], recs, found, stopped)
            if not stop2 and _met(design, lay2, table, n, catalog, gs, options) is True:
                new, recs, found = lay2, recs2, found2
        new, recs, found = _riders_kept(design, layout, table, catalog, plan, new, recs, found)
    if not stopped:
        with timing.span("busy_again (all)"):
            new, recs, found, stopped = _busy_again(design, layout, table, unit, options,
                                                    catalog, plan, units, gs, new, recs, found,
                                                    stop, progress)
    recs = tuple(sorted(recs, key=lambda r: r.net))
    hull = _hull(design, new, catalog, unit, [r.net for r in recs])
    rec = UnitRec(unit, key, hull=hull, nets=tuple(sorted(nets)))
    return new, recs, rec, found, not stopped


def _riders_kept(design, layout, table, catalog, plan, new, recs, found):
    """H2, H4, S2: a rider sent to be judged again because its host changed (``standing.plan``:
    GROW, "its host ... changed") is judged on its host's new route with its own standing pieces:
    where they still meet it there, they stand and it rides on (KEPT), instead of the belt of its
    own the search laid it. The host's new pieces that the rider's items reach name the rider on
    that lane, as the host's shared pieces do (``rider|host``). (The host grown from seeds on the
    shared belt, router pass 18: the rider's hand stood on the seeds, and it was laid a belt of
    its own.) -> (layout, rows, findings)."""
    # TEST: H2 H4 tests/test_router_pass25_rider_rides.py
    if plan is None:
        return new, recs, found
    by = {r.net: r for r in recs}
    for r in list(recs):
        n = r.net
        if plan.word(n) != st.GROW or r.state == FAILED:
            continue
        old = [e for e in layout.route_of(n) if e.owned_by != "player"]
        hosts = {e.attr("host") for e in old}
        if not old or len(hosts) != 1 or None in hosts:
            continue
        (h,) = hosts
        if h not in by or by[h].state == FAILED:
            continue
        mine = [e.key for e in new.route_of(n) if e.owned_by != "player"]
        if any(e.key in new.entities and e.key not in mine for e in old):
            continue                        # its keys taken by another piece: laid as found
        cand = new.with_entities(remove=mine, add=old)
        cand = _name_rider(cand, catalog, n, h, old)
        if cand is None:
            continue
        try:
            ok = net_met(design, cand, table, n, catalog=catalog) is True and \
                net_met(design, cand, table, h, catalog=catalog) is not False
        except NotImplementedError:
            ok = False
        timing.note(f"rider {n} on {h}: {'rides' if ok else 'laid its own'}")
        if not ok:
            continue
        new = cand
        keys = tuple(sorted(e.key for e in new.route_of(n)))
        by[n] = dataclasses.replace(r, state=KEPT, keys=keys, host=h,
                                    reason=f"rides its host {h}'s route as it stands now (H2)")
        hk = tuple(sorted(e.key for e in new.route_of(h)))
        by[h] = dataclasses.replace(by[h], keys=hk,
                                    riders=tuple(sorted(set(by[h].riders) | {n})))
        found = tuple(f for f in found if f.where != n)
    return new, tuple(by[r.net] for r in recs), found


def _name_rider(layout, cat, rider, host, pieces):
    """``layout`` with each of ``host``'s own toolkit belt pieces that the items ``rider``'s
    hands among ``pieces`` drop reach named ``rider`` on that lane (``rider|host`` from the left),
    as the host's shared pieces are; None where no lane graph can be read."""
    from ..judge import carriers as carriersmod, lanes as lanesmod
    try:
        lg = lanesmod.build(carriersmod.graph(layout, cat), cat)
    except Exception:                           # noqa: BLE001 - no force stated: no lane reading
        return None
    starts = [(e.key, "") for e in pieces if "inserter" in e.name and (e.key, "") in lg.nodes]
    if not starts:
        return None
    got = lanesmod.reach(lg, starts)
    renamed = []
    for e in layout.route_of(host):
        if e.owned_by == "player" or e.attr("net") != host or "inserter" in e.name:
            continue
        lanes_ = [ln for ln in ("L", "R") if (e.key, ln) in got]
        if len(lanes_) == 1:
            label = f"{rider}|{host}" if lanes_[0] == "L" else f"{host}|{rider}"
            renamed.append(e.with_attrs(net=label))
    return layout.with_entities(add=renamed) if renamed else layout


#: the most a driver end's hands are sized above its figure for a busy lane (``_busy_again``)
_BUSY_BOOST = 3.0


#: the judge's readings of one net the router made last, by content (``judge_net``): a few, so a
#: reading the router asks for twice (the growth test's and the busy-lane pass's of one layout;
#: a second laying that came out as the first) is made once
_JUDGED: dict = {}
_JUDGED_MAX = 24


def _attr_word(v):
    try:
        hash(v)
        return v
    except TypeError:
        return repr(v)


def _layout_sig(layout) -> tuple:
    """Everything of ``layout`` the judge reads, as one hashable value: its entities (key, name,
    cell, direction, node, attributes), instances, nets, wires and area."""
    rows = []
    for k, e in layout.entities.items():
        p = e.piece
        rows.append((k, e.name, p._x, p._y, p._d, id(p._node), _attr_word(e.attrs)))
    rows.sort(key=lambda r: r[0])
    insts = tuple(sorted((p, r.kind, r.x, r.y, r.rot, _attr_word(r.area))
                         for p, r in layout.insts.items()))
    return (id(layout.node), tuple(rows), insts, tuple(layout.nets), _attr_word(layout.wires),
            _attr_word(layout.area))


def judge_net(design, layout, table, net, catalog=None):
    """The judge's reading of ``net`` on ``layout`` (``fk.judge.calls.judge_net``), made once for
    one content: the same design, table and catalog objects and a layout of the same entities
    give the reading made before. The readings are the router's to keep a result or not (S2, F1);
    a reading costs seconds where a net cannot be carried whole (the judge's first come)."""
    from ..judge import calls as judgecalls
    key = (id(design), id(table), id(catalog), net, _force.stated(), _layout_sig(layout))
    got = _JUDGED.get(key)
    if got is not None and got[0] is design and got[1] is table and got[2] is catalog:
        timing.count("judge readings reused")
        _JUDGED[key] = _JUDGED.pop(key)          # most recent last
        return got[3]
    with timing.span("judge readings made"):
        j = judgecalls.judge_net(design, layout, table, net, catalog=catalog)
    _JUDGED[key] = (design, table, catalog, j, layout.node)
    while len(_JUDGED) > _JUDGED_MAX:
        _JUDGED.pop(next(iter(_JUDGED)))
    return j


def net_met(design, layout, table, net, catalog=None):
    """Is ``net`` met on ``layout`` (S2: routed, connected, leaking nothing, its asks met)? True,
    False, or None when the judge has nothing on it: the judge's cheap reading
    (``fk.judge.calls.net_met``, the same answer as ``standing._satisfied`` of ``judge_net``,
    stopping at "not met" without the per-end solves), made once for one content as
    ``judge_net``'s readings are; a full reading of the same content already made answers it."""
    # TEST: S2 tests/test_router_pass25_net_met.py the router's met test is the judge's net_met
    from ..judge import calls as judgecalls
    sig = (id(design), id(table), id(catalog), net, _force.stated(), _layout_sig(layout))
    full = _JUDGED.get(sig)
    if full is not None and full[0] is design and full[1] is table and full[2] is catalog:
        timing.count("judge readings reused")
        return st._satisfied(full[3], net)
    key = ("met",) + sig
    got = _JUDGED.get(key)
    if got is not None and got[0] is design and got[1] is table and got[2] is catalog:
        timing.count("judge readings reused")
        _JUDGED[key] = _JUDGED.pop(key)
        return got[3]
    with timing.span("judge met readings made"):
        ok = judgecalls.net_met(design, layout, table, net, catalog=catalog)
    _JUDGED[key] = (design, table, catalog, ok, layout.node)
    while len(_JUDGED) > _JUDGED_MAX:
        _JUDGED.pop(next(iter(_JUDGED)))
    return ok


def _shortfall(judged, net):
    """{driver port: figure / what its end can carry} of ``net``'s drivers the judge says cannot
    put out their figure with the whole net drawing (``together``: a drop onto a busy lane is
    short only with the others loading the lane), and the net's whole shortfall (the asks less what the route can
    carry at each connection), from a ``Judged``."""
    from ..config import met as _met_ask
    short, gap = {}, 0.0
    for r in getattr(judged, "rows", ()):
        if r.net != net or r.intermittent or not r.asked:
            continue
        got = r.got or 0.0
        gap += max(0.0, r.asked - got)
        if r.role == DRIVER and r.got is not None and not _met_ask(r.asked, got):
            short[r.port] = min(_BUSY_BOOST, r.asked / max(got, 1e-6))
    return short, gap


def _busy_again(design, layout, table, unit, options, catalog, plan, units, gs, new, recs,
                found, stop, progress):
    """F1, P2: a net the judge says is short at a driver end is laid once more with that end's
    hands sized for its figure over what the end could carry (more hands; where the effort
    allows, another lane or belt is the search's to find). Under the plain bound of
    ``rates.onto_busy_lane`` (a drop delivers at most the lesser of its rate and the lane's room
    past it) more hands help where the hands are the limit, and the judge's second reading
    keeps the second laying only when the net is met, or short by less: where the lane's room
    is the limit it changes nothing and is dropped."""
    # TEST: F1 P2 a driver short on a busy lane gets more hands when the effort allows them
    out_new, out_recs, out_found, stopped = new, recs, found, False
    for r in recs:
        if r.state == FAILED:
            continue
        net = r.net
        try:
            with timing.span("busy_again: judge before"):
                j1 = judge_net(design, retier(out_new, gs, options, catalog, {net}, design),
                               table, net, catalog=catalog)
        except NotImplementedError:
            continue
        if st._satisfied(j1, net):
            timing.note(f"busy_again {net}: met")
            continue
        boost, gap1 = _shortfall(j1, net)
        if not boost:
            timing.note(f"busy_again {net}: short {gap1:.3f}, no driver end short")
            continue
        gs2 = [g for g in gs if g.name == net]
        if not gs2:
            continue
        base = out_new.with_entities(remove=[e.key for e in out_new.route_of(net)
                                             if e.owned_by != "player"])
        plan2 = None if plan is None else st.Plan(
            layout=base, nets=tuple((n, st.FRESH if n == net else w, why)
                                    for n, w, why in plan.nets))
        with timing.span("busy_again: search again"):
            car2 = to_carried(design, base, table, options, catalog, gs2, plan2, units,
                              boost=boost)
            res2, landed2, stop2 = _call(car2, options, stop, progress)
        if stop2:
            stopped = True
            break
        lay2, recs2, found2 = from_carried(car2, res2, landed2, unit, plan2, False)
        rec2 = next((x for x in recs2 if x.net == net), None)
        if rec2 is None or rec2.state == FAILED:
            continue
        try:
            with timing.span("busy_again: judge after"):
                j2 = judge_net(design, retier(lay2, gs, options, catalog, {net}, design),
                               table, net, catalog=catalog)
        except NotImplementedError:
            continue
        _b2, gap2 = _shortfall(j2, net)
        timing.note(f"busy_again {net}: boost {boost} gap {gap1:.3f} -> {gap2:.3f}, "
                    f"satisfied {st._satisfied(j2, net)}")
        if st._satisfied(j2, net) or gap2 < gap1 - 1e-6:
            out_new = lay2
            out_recs = tuple(x for x in out_recs if x.net != net) + (rec2,)
            out_found = tuple(f for f in out_found if f.where != net) + tuple(
                f for f in found2 if f.where == net)
    return out_new, out_recs, out_found, stopped


def _met(design, layout, table, net, catalog, groups, options):
    """Does the judge say the route of ``net`` in ``layout`` connects, leaks nothing and meets the
    net's asks, once its pieces are the tier it needs (P2)? None when the judge has nothing on
    it."""
    with timing.span("grow: judge (_met)"):
        layout = retier(layout, groups, options, catalog, {net}, design)
        try:
            return net_met(design, layout, table, net, catalog=catalog)
        except NotImplementedError:
            return None


def _laid_again(r):
    import dataclasses
    return dataclasses.replace(r, reason=r.reason or "laid again: the standing route could not be grown")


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
