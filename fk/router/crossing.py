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
from .problem import Call, Machine, NetSpec, Owner, Problem, pose
from .ground import (_MARGIN, _area_cells, _choose_edge, _leaf_area_cells, _scope_cells,
                     _unit_cells)
from .ground import pose as _pose_ground
from .settings import _hands_allow, settings_of
from .settings import pose as _pose_settings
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

__all__ = ["from_carried", "settings_of", "Call"]


# -- the calls ------------------------------------------------------------------------------------

def _call(car: Call, options, stop, progress):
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


